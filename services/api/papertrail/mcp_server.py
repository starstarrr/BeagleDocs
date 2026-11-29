"""BeagleDocs MCP server: lets Kiro, Claude Desktop or any MCP client query your paper trail.

Runs locally over stdio and talks to a BeagleDocs deployment over HTTPS with your own session.

    PAPERTRAIL_URL=https://<host> PAPERTRAIL_EMAIL=... PAPERTRAIL_PASSWORD=... papertrail-mcp
    PAPERTRAIL_URL=http://localhost:8000 papertrail-mcp --demo     # sandbox workspace, no account

Tools are read-only or create approval cards; nothing is sent or changed without approval in the web app.
"""

from __future__ import annotations

import json
import os
import sys
from typing import Any

import httpx
from mcp.server.mcpserver import MCPServer

mcp = MCPServer(
    "papertrail",
    instructions="Query the user's BeagleDocs: deadlines, conflicts, cited document search, and the planning agent.",
)


class Client:
    def __init__(self) -> None:
        self.base = os.environ.get("PAPERTRAIL_URL", "http://localhost:8000").rstrip("/")
        self.http = httpx.AsyncClient(base_url=self.base, timeout=60, headers={"X-PaperTrail-CSRF": "1"})
        self.workspace: str | None = os.environ.get("PAPERTRAIL_WORKSPACE_ID")
        self.ready = False

    async def ensure(self) -> None:
        if self.ready:
            return
        if "--demo" in sys.argv:
            r = await self.http.post("/api/auth/demo")
        else:
            r = await self.http.post(
                "/api/auth/login",
                json={"email": os.environ["PAPERTRAIL_EMAIL"], "password": os.environ["PAPERTRAIL_PASSWORD"]},
            )
        r.raise_for_status()
        if not self.workspace:
            self.workspace = (await self.http.get("/api/workspaces")).json()[0]["id"]
        self.ready = True

    async def get(self, path: str, **params: Any) -> Any:
        await self.ensure()
        r = await self.http.get(f"/api/workspaces/{self.workspace}{path}", params=params)
        if r.status_code == 401:
            await self.http.post("/api/auth/refresh")
            r = await self.http.get(f"/api/workspaces/{self.workspace}{path}", params=params)
        r.raise_for_status()
        return r.json()


client = Client()


@mcp.tool()
async def whats_next(days: int = 14) -> str:
    """Obligations to work on in the next `days` days, in priority order (uses the dependency graph)."""
    plan = await client.get("/plan")
    focus = set(plan["focus"])
    rows = [o for o in plan["obligations"] if o["id"] in focus]
    if not rows:
        return "Nothing is due or needs starting soon."
    return "\n".join(
        f"- {o['title']} | due {o['due_date'] or 'no date'} | start by {o['latest_start'] or '-'} | {o['risk']} "
        f"| source: {o['document_name']}"
        for o in rows[:20]
    )


@mcp.tool()
async def conflicts() -> str:
    """Deadlines that cannot all be met: impossible dependency chains, wrong ordering, overloaded weeks."""
    plan = await client.get("/plan")
    return "\n".join(f"- [{c['severity']}] {c['message']}" for c in plan["conflicts"]) or "No conflicts."


@mcp.tool()
async def search_documents(query: str, k: int = 6) -> str:
    """Hybrid keyword + semantic search over the user's documents; returns cited passages."""
    hits = await client.get("/search", q=query, k=k)
    return "\n\n".join(f"[{h['filename']} p.{h['page']}] {h['text']}" for h in hits) or "No matches."


@mcp.tool()
async def ask_agent(question: str) -> str:
    """Ask the BeagleDocs agent (plans, checks conflicts, cites sources). Returns the answer with sources."""
    await client.ensure()
    answer, citations = "", []
    async with client.http.stream(
        "POST", f"/api/workspaces/{client.workspace}/agent/ask", json={"question": question}
    ) as r:
        r.raise_for_status()
        async for line in r.aiter_lines():
            if line.startswith("data: "):
                event = json.loads(line[6:])
                if event["type"] == "answer":
                    answer, citations = event["text"], event["citations"]
    sources = "\n".join(f"[{c['label']}] {c['filename']}: {c['quote'][:120]}" for c in citations)
    return answer + (f"\n\nSources:\n{sources}" if sources else "")


def main() -> None:
    mcp.run()


if __name__ == "__main__":
    main()
