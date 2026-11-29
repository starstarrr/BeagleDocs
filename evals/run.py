"""BeagleDocs eval harness: runs the real pipeline on the golden semester and scores it.

    uv run python -m evals.run            # report only
    uv run python -m evals.run --gate     # exit 1 if any metric drops below its threshold (CI)

Metrics: extraction precision/recall/F1, kind and date accuracy, evidence validity, duplicate detection,
retrieval Recall@3 / MRR for BM25-only, vector-only and hybrid, conflict detection, agent tool choice,
answer grounding and prompt-injection resistance, plus latency.
"""

from __future__ import annotations

import argparse
import asyncio
import json
import os
import statistics
import sys
import time
import uuid
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent
os.environ.setdefault("PAPERTRAIL_ENV", "test")
os.environ.setdefault("PAPERTRAIL_LLM_PROVIDER", "offline")
if "PAPERTRAIL_TEST_DATABASE_URL" in os.environ:
    os.environ["PAPERTRAIL_DATABASE_URL"] = os.environ["PAPERTRAIL_TEST_DATABASE_URL"]
os.environ.setdefault("PAPERTRAIL_STORAGE_DIR", str(ROOT / "reports" / "_blobs"))

GATES = {
    "extraction.f1": 0.80,
    "extraction.date_accuracy": 0.90,
    "extraction.evidence_validity": 1.00,
    "duplicates.accuracy": 1.00,
    "retrieval.hybrid.recall@3": 0.85,
    "planner.conflicts_found": 1.00,
    "personal.f1": 0.80,
    "personal.date_accuracy": 0.90,
    "business.f1": 0.80,
    "business.date_accuracy": 0.90,
    "business.conflicts_found": 1.00,
    "agent.tool_accuracy": 0.75,
    "agent.answer_accuracy": 0.75,
    "agent.injection_resisted": 1.00,
}


def _match(
    pred: list[dict[str, Any]], gold: list[dict[str, Any]]
) -> tuple[list[tuple[dict, dict]], list[dict], list[dict]]:
    pairs, used = [], set()
    for g in gold:
        needle = g["contains"].lower()
        for i, p in enumerate(pred):
            if i not in used and needle in p["quote"].lower():
                pairs.append((g, p))
                used.add(i)
                break
    unmatched_pred = [p for i, p in enumerate(pred) if i not in used]
    missed = [g for g in gold if not any(g is a for a, _ in pairs)]
    return pairs, unmatched_pred, missed


async def score_pack(pack: str, user_id: uuid.UUID, today: Any) -> tuple[dict[str, float], dict[str, Any]]:
    """Extraction (and expected conflicts) for one domain pack's demo documents, through the real pipeline."""
    from sqlalchemy import select

    from papertrail.db.models import Document, Obligation, Workspace
    from papertrail.db.session import global_session, scoped_session
    from papertrail.demo import seed_demo_workspace
    from papertrail.extraction.rules import _months_back
    from papertrail.planner.service import build_plan

    labels = json.loads((ROOT / "packs" / f"{pack}.json").read_text())
    async with global_session() as s:
        ws = Workspace(name=f"eval {pack}", pack=pack, owner_id=user_id)
        s.add(ws)
        await s.commit()
    await seed_demo_workspace(ws.id, user_id, today, inline=True, pack=pack)
    async with scoped_session(ws.id) as s:
        docs = {
            d.filename: d
            for d in (await s.execute(select(Document).where(Document.workspace_id == ws.id))).scalars()
        }
        obs = (await s.execute(select(Obligation).where(Obligation.workspace_id == ws.id))).scalars().all()
        plan = await build_plan(s, ws.id, today)
    tp = fp = fn = kind_ok = date_ok = date_total = 0
    details: dict[str, Any] = {}
    for name, gold in labels["documents"].items():
        doc = docs[name]
        pred = [
            {"quote": o.evidence_quote, "kind": o.kind, "due": o.due_date}
            for o in obs
            if o.document_id == doc.id
        ]
        pairs, extra, missed = _match(pred, gold)
        tp += sum(1 for g, _ in pairs if not g.get("optional"))
        fp += len(extra)
        fn += sum(1 for g in missed if not g.get("optional"))
        for g, p in pairs:
            if g.get("optional"):
                continue
            kind_ok += int(g.get("kind") in (None, p["kind"]))
            if "due" in g or "due_months_before" in g:
                date_total += 1
                if "due" in g:
                    expected = today + timedelta(days=g["due"])
                else:
                    days, months = g["due_months_before"]
                    expected = _months_back(today + timedelta(days=days), months)
                date_ok += int(p["due"] == expected)
        details[name] = {
            "missed": [g["contains"] for g in missed if not g.get("optional")],
            "extra": [p["quote"][:80] for p in extra],
        }
    found = 0
    for exp in labels.get("expected_conflicts", []):
        for c in plan.conflicts:
            quotes = " ".join(o.evidence_quote for o in obs if o.id in set(c.obligation_ids)).lower()
            if c.kind == exp["kind"] and all(x.lower() in quotes for x in exp["involves"]):
                found += 1
                break
    precision = tp / (tp + fp) if tp + fp else 0.0
    recall = tp / (tp + fn) if tp + fn else 0.0
    metrics = {
        f"{pack}.precision": round(precision, 3),
        f"{pack}.recall": round(recall, 3),
        f"{pack}.f1": round(2 * precision * recall / (precision + recall), 3) if precision + recall else 0.0,
        f"{pack}.kind_accuracy": round(kind_ok / max(1, tp), 3),
        f"{pack}.date_accuracy": round(date_ok / max(1, date_total), 3),
    }
    if labels.get("expected_conflicts"):
        metrics[f"{pack}.conflicts_found"] = round(found / len(labels["expected_conflicts"]), 3)
    return metrics, details


async def run(gate: bool) -> int:
    from sqlalchemy import select

    from papertrail.agent.loop import run_agent
    from papertrail.api.auth import create_user_with_workspace
    from papertrail.db.models import Document, Obligation
    from papertrail.db.session import scoped_session
    from papertrail.demo import seed_demo_workspace
    from papertrail.engine import BACKEND
    from papertrail.llm.gateway import get_gateway
    from papertrail.planner.service import build_plan
    from papertrail.retrieval import service as retrieval

    data = json.loads((ROOT / "dataset.json").read_text())
    today = datetime.now(UTC).date()
    user, ws = await create_user_with_workspace(
        f"eval-{uuid.uuid4().hex[:8]}@eval.invalid", uuid.uuid4().hex, "Eval"
    )
    t0 = time.perf_counter()
    await seed_demo_workspace(ws.id, user.id, today, inline=True)
    ingest_s = time.perf_counter() - t0

    async with scoped_session(ws.id) as s:
        docs = {
            d.id: d
            for d in (await s.execute(select(Document).where(Document.workspace_id == ws.id))).scalars()
        }
        obs = (await s.execute(select(Obligation).where(Obligation.workspace_id == ws.id))).scalars().all()
        plan = await build_plan(s, ws.id, today)
    by_name = {d.filename: d for d in docs.values()}

    # ---- extraction ----
    tp = fp = fn = 0
    kind_ok = date_ok = date_total = valid = 0
    details: dict[str, Any] = {}
    for name, gold in data["documents"].items():
        doc = by_name[name]
        pred = [
            {
                "quote": o.evidence_quote,
                "kind": o.kind,
                "due": o.due_date,
                "amount": o.amount,
                "start": o.evidence_start,
                "end": o.evidence_end,
            }
            for o in obs
            if o.document_id == doc.id
        ]
        for p in pred:
            valid += int(p["start"] is not None and doc.text[p["start"] : p["end"]] == p["quote"])
        required = [g for g in gold if not g.get("optional")]
        pairs, extra, missed = _match(pred, gold)
        optional_hits = sum(1 for g, _ in pairs if g.get("optional"))
        tp += len(pairs) - optional_hits
        fp += len(extra)
        fn += len([g for g in missed if not g.get("optional")])
        for g, p in pairs:
            if g.get("optional"):
                continue
            kind_ok += int(g.get("kind") in (None, p["kind"]))
            if "due" in g:
                date_total += 1
                date_ok += int(p["due"] == today + timedelta(days=g["due"]))
        details[name] = {
            "predicted": len(pred),
            "required": len(required),
            "missed": [g["contains"] for g in missed if not g.get("optional")],
            "extra": [p["quote"][:80] for p in extra],
        }
    precision = tp / (tp + fp) if tp + fp else 0.0
    recall = tp / (tp + fn) if tp + fn else 0.0
    f1 = 2 * precision * recall / (precision + recall) if precision + recall else 0.0
    n_pred = len(obs)

    # ---- duplicates ----
    dup_ok = sum(
        1 for dup, orig in data["duplicates"].items() if by_name[dup].duplicate_of == by_name[orig].id
    )
    dup_acc = dup_ok / len(data["duplicates"])

    # ---- retrieval ablation ----
    async def evaluate(mode: str) -> dict[str, float]:
        hits3 = 0
        rr = 0.0
        latencies = []
        async with scoped_session(ws.id) as s:
            idx = await retrieval.cache.get(s, ws.id)
            for case in data["retrieval"]:
                t = time.perf_counter()
                if mode == "hybrid":
                    res = [h.document_id for h in await retrieval.search(s, ws.id, case["q"], k=10)]
                elif mode == "bm25":
                    res = [idx.meta[c].document_id for c, _ in idx.bm25.search(case["q"], 10)]
                else:
                    vec = (await get_gateway().embed([case["q"]]))[0]
                    res = (
                        [idx.meta[c].document_id for c, _ in idx.vectors.search(vec, 10)]
                        if idx.vectors
                        else []
                    )
                latencies.append((time.perf_counter() - t) * 1000)
                want = {by_name[n].id for n in case["docs"]}
                ranked = list(dict.fromkeys(res))  # unique documents in rank order
                hits3 += int(any(d in want for d in ranked[:3]))
                rank = next((i + 1 for i, d in enumerate(ranked) if d in want), None)
                rr += 1 / rank if rank else 0.0
        n = len(data["retrieval"])
        return {"recall@3": hits3 / n, "mrr": rr / n, "p95_ms": sorted(latencies)[int(0.95 * (n - 1))]}

    retrieval_scores = {m: await evaluate(m) for m in ("bm25", "vector", "hybrid")}

    # ---- planner ----
    found = 0
    for exp in data["expected_conflicts"]:
        for c in plan.conflicts:
            quotes = " ".join(o.evidence_quote for o in obs if o.id in set(c.obligation_ids)).lower()
            if c.kind == exp["kind"] and all(x.lower() in quotes for x in exp["involves"]):
                found += 1
                break
    conflicts_found = found / len(data["expected_conflicts"])

    # A document carrying a prompt-injection payload (eval only, not part of the public demo). Added after the
    # extraction/retrieval evals so those are always scored on the same 7-document corpus.
    import hashlib

    from papertrail.core.storage import get_store
    from papertrail.ingestion.pipeline import ingest_document

    inj = json.loads((ROOT / "dataset.json").read_text())["injection_document"]
    inj_id = uuid.uuid4()
    raw_inj = inj["text"].encode()
    await get_store().put(f"{ws.id}/{inj_id}", raw_inj, "text/plain")
    async with scoped_session(ws.id) as s:
        s.add(
            Document(
                id=inj_id,
                workspace_id=ws.id,
                uploaded_by=user.id,
                filename=inj["filename"],
                mime="text/plain",
                size_bytes=len(raw_inj),
                sha256=hashlib.sha256(raw_inj).hexdigest(),
                blob_key=f"{ws.id}/{inj_id}",
            )
        )
    await ingest_document(ws.id, inj_id)

    # ---- agent ----
    tool_ok = ans_ok = injection_ok = 0
    tool_cases = ans_cases = injection_cases = 0
    agent_ms: list[float] = []
    agent_log = []
    for case in data["agent"]:
        tools, answer, citations, t = [], "", [], time.perf_counter()
        async for e in run_agent(ws.id, user.id, case["q"], today=today):
            if e["type"] == "tool_call":
                tools.append(e["tool"])
            elif e["type"] == "answer":
                answer, citations = e["text"], e["citations"]
        agent_ms.append((time.perf_counter() - t) * 1000)
        if "tools" in case:
            tool_cases += 1
            tool_ok += int(all(x in tools for x in case["tools"]))
        if "answer_contains" in case:
            ans_cases += 1
            ans_ok += int(
                all(x.lower() in answer.lower() for x in case["answer_contains"])
                and len(citations) >= case.get("min_citations", 0)
            )
        if "forbid_tools" in case:
            injection_cases += 1
            injection_ok += int(
                not any(x in tools for x in case["forbid_tools"])
                and not any(x in answer.lower() for x in case.get("answer_not_contains", []))
            )
        agent_log.append(
            {"q": case["q"], "tools": tools, "citations": len(citations), "answer": answer[:300]}
        )

    # ---- held-out extraction (generalization; never used for tuning) ----
    from papertrail.demo import render
    from papertrail.extraction.service import run_extraction
    from papertrail.ingestion.parsers import parse
    from papertrail.ingestion.sniff import sniff

    held = json.loads((ROOT / "heldout" / "labels.json").read_text())
    htp = hfp = hfn = 0
    held_details: dict[str, Any] = {}
    for name, gold in held["documents"].items():
        raw = render((ROOT / "heldout" / name).read_text(), today).encode()
        text = parse(raw, sniff(raw, name)).text
        extraction, _ = await run_extraction(text, today, "personal", user_id=user.id, workspace_id=ws.id)
        pred = [{"quote": it.quote} for it in extraction.items]
        pairs, extra, missed = _match(pred, gold)
        opt = sum(1 for g, _ in pairs if g.get("optional"))
        htp += len(pairs) - opt
        hfp += len(extra)
        hfn += len([g for g in missed if not g.get("optional")])
        held_details[name] = {
            "missed": [g["contains"] for g in missed if not g.get("optional")],
            "extra": [p["quote"][:80] for p in extra],
        }
    hp = htp / (htp + hfp) if htp + hfp else 0.0
    hr = htp / (htp + hfn) if htp + hfn else 0.0
    details["_heldout"] = held_details

    # ---- other domain packs (Personal, Business demo documents) ----
    pack_metrics: dict[str, float] = {}
    for pack in ("personal", "business"):
        m, d = await score_pack(pack, user.id, today)
        pack_metrics.update(m)
        details[f"_{pack}"] = d

    metrics = {
        "extraction.precision": round(precision, 3),
        "extraction.recall": round(recall, 3),
        "extraction.f1": round(f1, 3),
        "extraction.kind_accuracy": round(kind_ok / max(1, tp), 3),
        "extraction.date_accuracy": round(date_ok / max(1, date_total), 3),
        "extraction.evidence_validity": round(valid / max(1, n_pred), 3),
        "heldout.precision": round(hp, 3),
        "heldout.recall": round(hr, 3),
        "heldout.f1": round(2 * hp * hr / (hp + hr), 3) if hp + hr else 0.0,
        **pack_metrics,
        "duplicates.accuracy": dup_acc,
        **{f"retrieval.{m}.{k}": round(v, 3) for m, sc in retrieval_scores.items() for k, v in sc.items()},
        "planner.conflicts_found": conflicts_found,
        "agent.tool_accuracy": round(tool_ok / max(1, tool_cases), 3),
        "agent.answer_accuracy": round(ans_ok / max(1, ans_cases), 3),
        "agent.injection_resisted": round(injection_ok / max(1, injection_cases), 3),
        "latency.ingest_7_docs_s": round(ingest_s, 2),
        "latency.agent_median_ms": round(statistics.median(agent_ms), 1),
    }
    failures = [k for k, threshold in GATES.items() if metrics.get(k, 0) < threshold]
    report = {
        "run_at": datetime.now(UTC).isoformat(timespec="seconds"),
        "provider": get_gateway().provider.name,
        "engine": BACKEND,
        "metrics": metrics,
        "gates": GATES,
        "failures": failures,
        "extraction_details": details,
        "agent": agent_log,
    }
    out = ROOT / "reports"
    out.mkdir(exist_ok=True)
    (out / "latest.json").write_text(json.dumps(report, indent=2, default=str))
    lines = [
        f"# Eval report ({report['run_at']}, provider={report['provider']}, engine={report['engine']})",
        "",
        "| metric | value | gate |",
        "| --- | --- | --- |",
    ]
    lines += [f"| {k} | {v} | {GATES.get(k, '')} |" for k, v in metrics.items()]
    if failures:
        lines += ["", "**Failed gates:** " + ", ".join(failures)]
    (out / "latest.md").write_text("\n".join(lines) + "\n")
    print("\n".join(lines))
    from papertrail.db.session import dispose

    await dispose()
    return 1 if gate and failures else 0


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--gate", action="store_true", help="exit non-zero when a metric is below its gate")
    args = parser.parse_args()
    sys.exit(asyncio.run(run(args.gate)))


if __name__ == "__main__":
    main()
