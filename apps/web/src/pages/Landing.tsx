import { useQueryClient } from "@tanstack/react-query";
import { ArrowRight, FileSearch, Ghost, GitBranch, ShieldCheck, Sparkles } from "lucide-react";
import { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { ThemeToggle } from "../components/Layout";
import { api, post } from "../lib/api";
import type { Workspace } from "../lib/types";

const FEATURES = [
  { icon: FileSearch, title: "Finds what's buried", text: "Every deadline, requirement and payment in your PDFs, letters and emails, with the exact sentence it came from." },
  { icon: GitBranch, title: "Sees the whole chain", text: "Connects documents into one graph and runs critical-path analysis, so you learn a deadline is impossible while you can still fix it." },
  { icon: Sparkles, title: "An agent that does the work", text: "Ask “what should I do this week?” and it plans, drafts emails and prepares calendar entries." },
  { icon: ShieldCheck, title: "You stay in control", text: "Anything that leaves PaperTrail waits for your approval. Citations are verified before you see them." },
];

export function Landing() {
  const navigate = useNavigate();
  const qc = useQueryClient();
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");

  async function tryDemo() {
    setBusy(true);
    setError("");
    try {
      await post("/auth/demo");
      await qc.invalidateQueries({ queryKey: ["me"] });
      const ws = await api<Workspace[]>("/workspaces");
      navigate(`/w/${ws[0]!.id}/today`);
    } catch (e) {
      setError(e instanceof Error ? e.message : "Could not start the demo");
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="relative min-h-full overflow-hidden">
      <div className="fog" aria-hidden />
      <header className="relative z-[1] mx-auto flex max-w-6xl items-center justify-between px-6 py-5">
        <div className="flex items-center gap-2 font-display text-xl"><Ghost className="ghost-float text-accent" /> PaperTrail</div>
        <div className="flex items-center gap-2">
          <ThemeToggle />
          <Link to="/login" className="btn btn-ghost">Sign in</Link>
        </div>
      </header>
      <main className="relative z-[1] mx-auto max-w-6xl px-6 pb-20 pt-12">
        <p className="mb-4 inline-flex items-center gap-2 rounded-full border border-line px-3 py-1 text-xs text-ink-soft">
          <Ghost size={12} /> Built for Kiroween 2026
        </p>
        <h1 className="max-w-3xl font-display text-5xl leading-tight tracking-tight md:text-6xl">
          Don't get haunted by a deadline buried in your paperwork.
        </h1>
        <p className="mt-5 max-w-2xl text-lg text-ink-soft">
          PaperTrail reads your scholarship guides, offer letters, permits and bills, connects them into one plan, and
          warns you before a deadline becomes impossible. Every answer points to the sentence it came from.
        </p>
        <div className="mt-8 flex flex-wrap items-center gap-3">
          <button className="btn btn-primary px-5 py-3 text-base" onClick={() => void tryDemo()} disabled={busy}>
            {busy ? "Summoning your demo…" : "Try the live demo"} <ArrowRight size={18} />
          </button>
          <Link to="/register" className="btn btn-outline px-5 py-3 text-base">Create an account</Link>
        </div>
        <p className="mt-3 text-xs text-ink-faint">No sign-up needed for the demo: a sample student semester with seven real-looking documents.</p>
        {error && <p className="mt-3 text-sm text-danger">{error}</p>}
        <div className="mt-16 grid gap-4 md:grid-cols-2 lg:grid-cols-4">
          {FEATURES.map(({ icon: Icon, title, text }) => (
            <div key={title} className="card p-5">
              <Icon className="mb-3 text-accent" size={22} aria-hidden />
              <h3 className="font-display text-lg">{title}</h3>
              <p className="mt-1 text-sm text-ink-soft">{text}</p>
            </div>
          ))}
        </div>
      </main>
    </div>
  );
}
