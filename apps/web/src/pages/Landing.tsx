import { useQueryClient } from "@tanstack/react-query";
import clsx from "clsx";
import { ArrowRight, CalendarPlus, Check, Mail, Pause, Play, ShieldCheck, X } from "lucide-react";
import { useEffect, useMemo, useRef, useState, type ReactNode } from "react";
import { Link, useNavigate } from "react-router-dom";
import { Logo, ThemeToggle } from "../components/Layout";
import { api, post } from "../lib/api";
import type { Workspace } from "../lib/types";

/* Dates in the pictures follow the demo semester: offsets from today, so they never go stale. */
function day(offset: number): string {
  const d = new Date();
  d.setDate(d.getDate() + offset);
  return d.toLocaleDateString("en-US", { month: "short", day: "numeric" });
}

function useDemo() {
  const navigate = useNavigate();
  const qc = useQueryClient();
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  async function start() {
    setBusy(true);
    setError("");
    try {
      await post("/auth/demo");
      await qc.invalidateQueries({ queryKey: ["me"] });
      const ws = await api<Workspace[]>("/workspaces");
      navigate(`/w/${ws[0]!.id}/today`);
    } catch (e) {
      setError(e instanceof Error ? e.message : "The demo could not start");
      setBusy(false);
    }
  }
  return { start, busy, error };
}

const SECTIONS = [
  ["product", "Product"],
  ["conflicts", "Conflicts"],
  ["agent", "Agent"],
  ["security", "Security"],
  ["questions", "Questions"],
] as const;

export function Landing() {
  const demo = useDemo();
  return (
    <div className="min-h-full bg-bg">
      <a href="#top" className="sr-only focus:not-sr-only focus:fixed focus:left-4 focus:top-4 focus:z-50 focus:rounded-md focus:bg-elev focus:px-3 focus:py-2">Skip to content</a>
      <header className="nav fixed inset-x-0 top-0 z-10 h-[72px] border-b border-line bg-bg max-sm:h-14">
        <div className="wrap mx-auto flex h-full max-w-[1440px] items-center justify-between gap-6 px-6 lg:px-20">
          <Logo />
          <nav className="hidden items-center gap-7 lg:flex" aria-label="Sections">
            {SECTIONS.map(([id, label]) => (
              <a key={id} href={`#${id}`} className="text-[15px] font-medium text-ink-soft underline-offset-[6px] transition-colors hover:text-ink hover:underline">{label}</a>
            ))}
          </nav>
          <div className="flex items-center gap-2">
            <ThemeToggle />
            <Link to="/login" className="inline-flex min-h-11 items-center px-2 text-[15px] font-medium text-ink-soft hover:text-ink">Sign in</Link>
            <button className="btn btn-primary max-sm:hidden" onClick={() => void demo.start()} disabled={demo.busy}>Try the live demo</button>
          </div>
        </div>
      </header>

      <main id="top">
        <Hero demo={demo} />
        <ProductSection />
        <Statement />
        <ConflictsSection />
        <AgentSection />
        <SecuritySection />
        <Questions />
      </main>
      <Footer demo={demo} />
    </div>
  );
}

/* ---------- Hero: triptych (headline · collage · button) ---------- */

function Hero({ demo }: { demo: ReturnType<typeof useDemo> }) {
  return (
    <section data-enter className="hero wrap mx-auto flex h-[100svh] max-w-[1440px] flex-col gap-5 px-6 pb-6 pt-[80px] lg:grid lg:h-auto lg:min-h-[100svh] lg:grid-cols-12 lg:content-center lg:gap-6 lg:px-20 lg:pb-16 lg:pt-[120px]" aria-labelledby="hero-h">
      <div className="self-center lg:col-span-3">
        <h1 id="hero-h" className="text-[length:var(--t-h1-side)] leading-[1.04] tracking-[var(--display-tracking-xl)]">
          <span className="enter-line"><span>Deadline</span></span>
          <span className="enter-line"><span>tracker for</span></span>
          <span className="enter-line"><span>students</span></span>
        </h1>
        <div className="mt-4 h-px w-full bg-line enter-after max-lg:hidden" style={{ ["--i" as string]: 0 }} />
        <p className="mt-4 text-base text-ink-soft enter-after max-lg:text-[15px] max-lg:leading-snug" style={{ ["--i" as string]: 1 }}>
          Reads PDFs, Word files, emails and phone photos up to 20 MB, and lists every deadline with the sentence it came from.
        </p>
      </div>
      <div className="min-h-[260px] flex-1 lg:col-span-6 lg:col-start-4">
        <Collage />
      </div>
      <div className="flex flex-col items-stretch gap-2 lg:col-span-3 lg:col-start-10 lg:items-end lg:gap-3 lg:self-end enter-after" style={{ ["--i" as string]: 2 }}>
        <button className="btn btn-primary btn-xl w-full max-lg:min-h-14 max-lg:text-[18px] lg:w-auto" onClick={() => void demo.start()} disabled={demo.busy}>
          {demo.busy ? "Opening the demo" : "Try the live demo"} <ArrowRight size={20} aria-hidden />
        </button>
        <Link to="/register" className="link self-center text-[15px] lg:self-end">or create an account</Link>
        {demo.error && <p role="alert" className="text-sm text-danger">{demo.error}</p>}
      </div>
    </section>
  );
}

function Collage() {
  const [index, setIndex] = useState(0);
  const [paused, setPaused] = useState(false);
  const sets = 3;
  useEffect(() => {
    const reduce = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    const phone = window.matchMedia("(max-width: 639px)").matches;
    if (paused || reduce || phone) return;
    const t = window.setInterval(() => setIndex((i) => (i + 1) % sets), 2800);
    return () => window.clearInterval(t);
  }, [paused]);
  return (
    <div data-visual className="collage enter-media mx-auto h-full w-full max-w-[628px] lg:aspect-[628/716] lg:h-auto" role="img"
      aria-label="PaperTrail pieces: a scholarship guide with its deadline highlighted, a reference-letter email, a conflict warning, an approval card and a calendar export">
      <div className={clsx("collage-set", index === 0 && "is-on")} aria-hidden>
        <Piece className="left-0 top-[1%] w-[66%] max-sm:w-[84%]"><DocPiece title="Global Leaders Scholarship" sub="Application guide, page 1"
          before="Applications must be submitted through the Awards Portal by " hit={`Monday, ${day(16)}`} after=" at 11:59 p.m." /></Piece>
        <Piece className="right-0 top-[31%] w-[54%] max-sm:top-[42%] max-sm:w-[70%]"><ObligationPiece title="Submit applications through the Awards Portal" due={day(16)} start={day(15)} /></Piece>
        <Piece className="left-[4%] top-[52%] w-[36%] max-sm:hidden"><StatPiece value="16 days" label="until the application closes" /></Piece>
        <Piece className="bottom-[4%] right-[4%] w-[64%] max-sm:left-0 max-sm:right-auto max-sm:w-[88%]"><ConflictPiece /></Piece>
      </div>
      <div className={clsx("collage-set", index === 1 && "is-on")} aria-hidden>
        <Piece className="left-0 top-[1%] w-[64%]"><EmailPiece /></Piece>
        <Piece className="right-0 top-[25%] w-[52%]"><ChainPiece /></Piece>
        <Piece className="left-[2%] top-[55%] w-[58%]"><AnswerPiece /></Piece>
        <Piece className="bottom-[4%] right-[4%] w-[38%]"><StatPiece value="10 days" label="short on the letter chain" tone="danger" /></Piece>
      </div>
      <div className={clsx("collage-set", index === 2 && "is-on")} aria-hidden>
        <Piece className="right-0 top-[1%] w-[58%]"><DocPiece title="Student account statement" sub="Spring term"
          before="Spring term tuition of " hit="$8,420.50" after={` is due on ${day(9)}.`} /></Piece>
        <Piece className="left-0 top-[27%] w-[60%]"><ApprovalPiece /></Piece>
        <Piece className="left-[4%] bottom-[6%] w-[34%]"><StatPiece value="7" label="documents in Alex’s semester" /></Piece>
        <Piece className="bottom-[4%] right-[4%] w-[54%]"><CalendarPiece /></Piece>
      </div>
      <button className="absolute bottom-[1%] right-[1%] z-[2] grid h-11 w-11 max-sm:hidden place-items-center rounded-full border border-line bg-elev text-ink shadow-sm"
        onClick={() => setPaused((p) => !p)} aria-label={paused ? "Play the picture sets" : "Pause the picture sets"} aria-pressed={paused}>
        {paused ? <Play size={16} aria-hidden /> : <Pause size={16} aria-hidden />}
      </button>
    </div>
  );
}

function Piece({ className, children }: { className: string; children: ReactNode }) {
  return <div className={clsx("piece bg-elev text-ink", className)}>{children}</div>;
}

const pieceText = "text-[max(13px,2.3cqw)] leading-[1.4]";

function DocPiece({ title, sub, before, hit, after }: { title: string; sub: string; before: string; hit: string; after: string }) {
  return (
    <div className={clsx("space-y-[1.6cqw] p-[4cqw]", pieceText)}>
      <div className="text-[max(13px,1.8cqw)] text-ink-faint">{sub}</div>
      <div className="font-display text-[max(15px,3.4cqw)] leading-[1.1]">{title}</div>
      <div className="h-[0.9cqw] w-[80%] rounded bg-sunk max-sm:hidden" />
      <div className="h-[0.9cqw] w-[64%] rounded bg-sunk max-sm:hidden" />
      <p className="text-ink-soft">{before}<mark className="evidence">{hit}</mark>{after}</p>
      <div className="h-[0.9cqw] w-[72%] rounded bg-sunk max-sm:hidden" />
    </div>
  );
}

function StatPiece({ value, label, tone }: { value: string; label: string; tone?: "danger" }) {
  return (
    <div className={clsx("p-[3.4cqw]", pieceText)}>
      <div className={clsx("font-display text-[max(22px,6.4cqw)] leading-none tracking-[-0.04em]", tone === "danger" ? "text-danger" : "text-ink")}>{value}</div>
      <div className="mt-[1.4cqw] text-ink-faint">{label}</div>
    </div>
  );
}

function ObligationPiece({ title, due, start }: { title: string; due: string; start: string }) {
  return (
    <div className={clsx("space-y-[1.4cqw] p-[3.2cqw]", pieceText)}>
      <div className="flex items-start justify-between gap-[2cqw]">
        <span className="font-medium">{title}</span>
        <span className="shrink-0 rounded-full bg-danger-soft px-[1.4cqw] text-danger">At risk</span>
      </div>
      <div className="text-ink-faint">Due {due} · start by {start}</div>
    </div>
  );
}

function ConflictPiece() {
  return (
    <div className={clsx("border-l-[0.8cqw] border-danger p-[3.4cqw]", pieceText)}>
      <div className="font-medium">This chain can’t make its deadline</div>
      <div className="mt-[1cqw] text-ink-soft">Send CV → 3-week letter → submit application. It is 10 days short.</div>
    </div>
  );
}

function EmailPiece() {
  return (
    <div className={clsx("space-y-[1.4cqw] p-[3.6cqw]", pieceText)}>
      <div className="flex items-center gap-[1.6cqw] text-ink-faint"><Mail className="h-[2.6cqw] w-[2.6cqw] min-h-3 min-w-3" aria-hidden /> Dr. Mei Chen · Re: reference letter</div>
      <p className="text-ink-soft">I’m travelling for most of the next few weeks, so <mark className="evidence">I need at least three weeks to write a strong letter</mark>.</p>
    </div>
  );
}

function ChainPiece() {
  return (
    <div className={clsx("space-y-[1.2cqw] p-[3.2cqw]", pieceText)}>
      <div className="text-ink-faint">Critical path</div>
      {[["Send CV", day(3)], ["Reference letter, 21 days", "—"], ["Submit application", day(16)]].map(([t, d]) => (
        <div key={t} className="flex items-center justify-between gap-[2cqw] rounded-[1cqw] border border-line px-[1.8cqw] py-[1cqw]">
          <span>{t}</span><span className="mono text-ink-faint">{d}</span>
        </div>
      ))}
    </div>
  );
}

function AnswerPiece() {
  return (
    <div className={clsx("space-y-[1.4cqw] p-[3.4cqw]", pieceText)}>
      <p className="text-ink-soft">Your scholarship application is due {day(16)}<sup className="mono mx-[0.4cqw] rounded bg-accent-soft px-[0.6cqw] text-accent">S1</sup>. Ask Dr. Chen today: her letter needs three weeks<sup className="mono mx-[0.4cqw] rounded bg-accent-soft px-[0.6cqw] text-accent">S2</sup>.</p>
      <div className="flex items-center gap-[1.2cqw] text-ok"><ShieldCheck className="h-[2.4cqw] w-[2.4cqw] min-h-3 min-w-3" aria-hidden /> Citations and dates verified</div>
    </div>
  );
}

function ApprovalPiece() {
  return (
    <div className={clsx("space-y-[1.6cqw] border-l-[0.8cqw] border-accent p-[3.4cqw]", pieceText)}>
      <div className="flex items-center gap-[1.4cqw] font-medium"><Mail className="h-[2.6cqw] w-[2.6cqw] min-h-3 min-w-3" aria-hidden /> Email: reference letter request</div>
      <div className="rounded-[1cqw] bg-sunk p-[2cqw] text-ink-soft">Dear Dr. Chen, I’m preparing an application due on {day(16)} …</div>
      <div className="flex gap-[1.6cqw]">
        <span className="inline-flex items-center gap-[0.8cqw] rounded-[1.2cqw] bg-accent px-[2cqw] py-[0.9cqw] text-accent-ink"><Check className="h-[2.2cqw] w-[2.2cqw] min-h-3 min-w-3" aria-hidden /> Approve</span>
        <span className="inline-flex items-center gap-[0.8cqw] px-[1cqw] py-[0.9cqw] text-ink-soft"><X className="h-[2.2cqw] w-[2.2cqw] min-h-3 min-w-3" aria-hidden /> Dismiss</span>
      </div>
    </div>
  );
}

function CalendarPiece() {
  return (
    <div className={clsx("space-y-[1.2cqw] p-[3.2cqw]", pieceText)}>
      <div className="flex items-center gap-[1.4cqw] font-medium"><CalendarPlus className="h-[2.6cqw] w-[2.6cqw] min-h-3 min-w-3" aria-hidden /> Add 4 deadlines to your calendar</div>
      {[[day(3), "Send CV to Dr. Chen"], [day(5), "Sign the co-op offer"], [day(9), "Pay spring tuition"]].map(([d, t]) => (
        <div key={t} className="flex gap-[2cqw] border-t border-line pt-[1cqw]"><span className="mono w-[12cqw] shrink-0 text-ink-faint">{d}</span><span>{t}</span></div>
      ))}
    </div>
  );
}

/* ---------- Sections ---------- */

function Section({ id, alt, children, labelledBy, phoneScreens = 1 }: { id: string; alt?: boolean; children: ReactNode; labelledBy: string; phoneScreens?: 1 | 2 }) {
  return (
    <section id={id} aria-labelledby={labelledBy} className={clsx("flex min-h-[100svh] scroll-mt-[72px] flex-col pb-12 pt-24 lg:pb-[72px] lg:pt-[120px]", phoneScreens === 2 && "max-sm:min-h-[200svh]", alt && "bg-sunk")}>
      <div className="wrap mx-auto w-full max-w-[1440px] px-6 lg:px-20">{children}</div>
    </section>
  );
}

function H2({ id, children, muted }: { id: string; children: ReactNode; muted?: string }) {
  return (
    <h2 id={id} className="max-w-[24ch] text-[length:var(--t-h2)] leading-[1.08]">
      {children}{muted && <> <span className="text-ink-faint">{muted}</span></>}
    </h2>
  );
}

function AppWindow({ children, title }: { children: ReactNode; title: string }) {
  return (
    <div data-visual className="frame overflow-hidden rounded-[16px] border border-line bg-elev shadow-[0_30px_60px_-40px_rgb(20_20_20/0.45)]" role="img" aria-label={title}>
      <div className="flex h-10 items-center gap-2 border-b border-line px-4" aria-hidden>
        <span className="h-3 w-3 rounded-full bg-sunk" /><span className="h-3 w-3 rounded-full bg-sunk" /><span className="h-3 w-3 rounded-full bg-sunk" />
        <span className="ml-3 text-xs text-ink-faint">PaperTrail · Demo: Alex’s semester</span>
      </div>
      {children}
    </div>
  );
}

function ProductSection() {
  const rows = [
    { t: "Send your CV and statement draft to Dr. Chen", d: day(3), r: "At risk", tone: "danger", active: false },
    { t: "Submit applications through the Awards Portal", d: day(16), r: "At risk", tone: "danger", active: true },
    { t: "Sign and return the co-op offer letter", d: day(5), r: "On track", tone: "ok", active: false },
    { t: "Pay spring term tuition of $8,420.50", d: day(9), r: "On track", tone: "ok", active: false },
    { t: "Project milestone 2 due", d: day(12), r: "On track", tone: "ok", active: false },
  ];
  return (
    <Section id="product" labelledBy="product-h">
      <H2 id="product-h" muted="Click a deadline and the document opens at the line that set it.">Every deadline links to its sentence.</H2>
      <div className="mt-12">
        <AppWindow title="PaperTrail with the deadline list on the left and the scholarship guide open on the right, its deadline sentence highlighted">
          <div className="grid md:grid-cols-[minmax(0,5fr)_minmax(0,7fr)]">
            <ul className="divide-y divide-line border-line md:border-r" aria-hidden>
              {rows.map((r) => (
                <li key={r.t} className={clsx("flex items-start justify-between gap-4 px-6 py-4", r.active && "bg-accent-soft")}>
                  <div>
                    <div className="text-[15px] font-medium leading-snug">{r.t}</div>
                    <div className="mono mt-1 text-xs text-ink-faint">Due {r.d}</div>
                  </div>
                  <span className={clsx("shrink-0 rounded-full px-2.5 py-0.5 text-xs font-medium", r.tone === "danger" ? "bg-danger-soft text-danger" : "bg-ok-soft text-ok")}>{r.r}</span>
                </li>
              ))}
            </ul>
            <article className="hidden space-y-4 p-6 text-[15px] leading-7 text-ink-soft md:block lg:p-8" aria-hidden>
              <div className="text-xs text-ink-faint">scholarship_guide.md · page 1</div>
              <div className="font-display text-[26px] leading-tight text-ink">Global Leaders Scholarship 2027</div>
              <p>The Global Leaders Scholarship recognizes international undergraduate students who show academic excellence and community leadership. Each award is valued at $10,000 for one academic year.</p>
              <p><mark className="evidence active">Applications must be submitted through the Awards Portal by Monday, {day(16)} at 11:59 p.m. Pacific Time.</mark> Late applications will not be considered.</p>
              <p><mark className="evidence">You must provide two reference letters from instructors who have taught you in the past two years.</mark> Referees submit their letters directly through the portal.</p>
            </article>
          </div>
        </AppWindow>
      </div>
    </Section>
  );
}

/* word-highlight moment (tasteskill assets/moments/word-highlight, same scrub rule): words turn to ink as the
   statement crosses the middle of the screen, the strong word to the accent; it runs back on the way up. */
function Statement() {
  const ref = useRef<HTMLParagraphElement>(null);
  const words = useMemo(() => {
    const text = "PaperTrail reads a professor’s email and a scholarship guide side by side, sees that a three-week reference letter cannot meet a 16-day deadline, and tells you";
    return text.split(" ");
  }, []);
  const [on, setOn] = useState(words.length + 1);
  useEffect(() => {
    const el = ref.current;
    if (!el || window.matchMedia("(prefers-reduced-motion: reduce)").matches) return;
    const total = words.length + 1;
    let frame = 0;
    const update = () => {
      frame = 0;
      const r = el.getBoundingClientRect();
      const vh = window.innerHeight;
      const start = vh * 0.85;
      const end = vh * 0.45;
      const t = Math.min(1, Math.max(0, (start - r.top) / Math.max(1, start - end + r.height)));
      const atEnd = window.innerHeight + window.scrollY >= document.documentElement.scrollHeight - 2;
      setOn(atEnd ? total : Math.round(t * total));
    };
    const onScroll = () => { if (!frame) frame = requestAnimationFrame(update); };
    update();
    window.addEventListener("scroll", onScroll, { passive: true });
    window.addEventListener("resize", onScroll);
    return () => { window.removeEventListener("scroll", onScroll); window.removeEventListener("resize", onScroll); cancelAnimationFrame(frame); };
  }, [words.length]);
  return (
    <section className="flex min-h-[100svh] items-center py-24" aria-label="What PaperTrail notices">
      <div className="wrap mx-auto grid w-full max-w-[1440px] items-center gap-12 px-6 lg:grid-cols-12 lg:gap-6 lg:px-20">
        <p ref={ref} className="wh-text lg:col-span-7">
          {words.map((w, i) => <span key={i}><span className={clsx("wh-word", i < on && "is-on")}>{w}</span>{" "}</span>)}
          <strong className="wh-strong font-[inherit]"><span className={clsx("wh-word", words.length < on && "is-on")}>today.</span></strong>
        </p>
        <div data-visual className="frame grid gap-5 lg:col-span-5 lg:col-start-8" aria-hidden>
          <div className="card p-7">
            <div className="flex items-center gap-2 text-xs text-ink-faint"><Mail size={14} aria-hidden /> prof_chen_reference.eml</div>
            <p className="mt-3 text-base text-ink-soft">I’m travelling for most of the next few weeks, so <mark className="evidence">I need at least three weeks to write a strong letter</mark>.</p>
          </div>
          <div className="card p-7 lg:ml-12">
            <div className="text-xs text-ink-faint">scholarship_guide.md</div>
            <p className="mt-3 text-base text-ink-soft"><mark className="evidence">Applications must be submitted through the Awards Portal by Monday, {day(16)}</mark> at 11:59 p.m.</p>
          </div>
          <div className="card border-l-4 border-l-danger p-7 lg:ml-24">
            <div className="text-xs text-ink-faint">Planner</div>
            <p className="mt-3 text-base font-medium">The letter chain is 10 days short.</p>
            <p className="mt-1 text-base text-ink-soft">Ask Dr. Chen today or line up a second referee.</p>
          </div>
        </div>
      </div>
    </section>
  );
}

function ConflictsSection() {
  return (
    <Section id="conflicts" alt labelledBy="conflicts-h">
      <div className="grid items-center gap-12 xl:grid-cols-12 xl:gap-6">
        <div className="xl:col-span-5">
          <H2 id="conflicts-h">Finds deadlines that cannot all be met.</H2>
          <p className="mt-6 max-w-[46ch] text-lg leading-relaxed text-ink-soft">
            A requirement in one document often feeds a deadline in another. A planning engine written in C++ works out the latest day each step can start.
          </p>
        </div>
        <div className="xl:col-span-7">
          <div data-visual className="frame card p-6 sm:p-8"><Diagram /></div>
        </div>
      </div>
    </Section>
  );
}

/* One input lane per document → the planner → one result. Pulses run along the lines (3.2 s). */
function Diagram() {
  const lanes = [
    { y: 70, label: "Professor’s email", note: "Letter needs 21 days" },
    { y: 210, label: "Scholarship guide", note: `Due ${day(16)}` },
    { y: 350, label: "Co-op offer", note: `Sign by ${day(5)}` },
  ];
  return (
    <svg viewBox="0 0 640 420" className="h-auto w-full" role="img" aria-label="Three documents feed the planner, which reports that the reference-letter chain is 10 days short">
      {lanes.map((l, i) => {
        const d = `M 214 ${l.y} C 300 ${l.y}, 300 210, 360 210`;
        return (
          <g key={l.label}>
            <path d={d} fill="none" stroke="var(--line-strong)" strokeWidth="1.5" />
            <circle r="4" fill="var(--accent)" className="pulse" style={{ offsetPath: `path("${d}")`, animationDelay: `${i * 0.6}s` } as React.CSSProperties} />
            <rect x="16" y={l.y - 34} width="198" height="68" rx="12" fill="var(--bg-elev)" stroke="var(--line)" />
            <text x="34" y={l.y - 6} fontSize="15" fontWeight="500" fill="var(--ink)">{l.label}</text>
            <text x="34" y={l.y + 18} fontSize="13" fill="var(--ink-faint)">{l.note}</text>
          </g>
        );
      })}
      <path d="M 470 210 L 506 210" fill="none" stroke="var(--line-strong)" strokeWidth="1.5" />
      <circle r="4" fill="var(--danger)" className="pulse" style={{ offsetPath: `path("M 470 210 L 506 210")`, animationDuration: "1.6s" } as React.CSSProperties} />
      <rect x="360" y="172" width="110" height="76" rx="14" fill="var(--ink)" />
      <text x="415" y="206" fontSize="15" fontWeight="500" fill="var(--bg)" textAnchor="middle">Planner</text>
      <text x="415" y="228" fontSize="13" fill="var(--bg)" opacity="0.75" textAnchor="middle">critical path</text>
      <rect x="506" y="162" width="122" height="96" rx="14" fill="var(--danger-soft)" stroke="var(--danger)" strokeOpacity="0.35" />
      <text x="567" y="202" fontSize="15" fontWeight="500" fill="var(--danger)" textAnchor="middle">10 days</text>
      <text x="567" y="224" fontSize="15" fontWeight="500" fill="var(--danger)" textAnchor="middle">short</text>
    </svg>
  );
}

function AgentSection() {
  const cards = [
    { title: "Plans your next two weeks", body: "It ranks what to start first from your deadlines, their dependencies and the work each one needs.", panel: <TracePanel /> },
    { title: "Drafts the email for you", body: "Ask for a reference letter request and it writes the draft for you to check and send.", panel: <DraftPanel /> },
    { title: "Adds deadlines to your calendar", body: "Approve the export and every deadline lands in your calendar with a three-day reminder.", panel: <IcsPanel /> },
  ];
  return (
    <Section id="agent" labelledBy="agent-h" phoneScreens={2}>
      <H2 id="agent-h" muted="You approve anything that leaves PaperTrail.">An agent that prepares the next step.</H2>
      <div className="mt-12 grid gap-6 lg:grid-cols-3">
        {cards.map((c) => (
          <article key={c.title} className="card flex flex-col overflow-hidden">
            <div className="px-6 pt-6 sm:px-8 sm:pt-8">
              <h3 className="text-[20px] font-medium tracking-tight">{c.title}</h3>
              <p className="mt-2 text-base text-ink-soft">{c.body}</p>
            </div>
            <div data-visual className="frame mx-6 mt-6 flex-1 overflow-hidden rounded-t-[12px] bg-sunk px-5 pt-5 sm:mx-8 sm:mt-8" aria-hidden>{c.panel}</div>
          </article>
        ))}
      </div>
    </Section>
  );
}

function TracePanel() {
  return (
    <div className="h-[160px] sm:h-[220px] rounded-t-[10px] border border-b-0 border-line bg-elev p-4 text-sm">
      {[["Planning with the dependency graph", "10 items, 2 ms"], ["Checking for conflicts", "2 found, 1 ms"], ["Searching documents", "4 passages, 3 ms"]].map(([a, b]) => (
        <div key={a} className="flex items-start gap-2 py-1.5">
          <Check size={14} className="mt-1 shrink-0 text-ok" aria-hidden />
          <span><span className="font-medium">{a}</span><span className="block text-xs text-ink-faint">{b}</span></span>
        </div>
      ))}
    </div>
  );
}

function DraftPanel() {
  return (
    <div className="h-[160px] sm:h-[220px] rounded-t-[10px] border border-b-0 border-l-4 border-line border-l-accent bg-elev p-4 text-sm">
      <div className="flex items-center gap-2 font-medium"><Mail size={14} aria-hidden /> Reference letter request</div>
      <p className="mt-2 rounded-lg bg-sunk p-3 text-ink-soft">Dear Dr. Chen, I’m preparing an application due on {day(16)}, and I would be very grateful …</p>
      <div className="mt-3 flex gap-2">
        <span className="inline-flex items-center gap-1 rounded-[8px] bg-accent px-3 py-1.5 text-accent-ink"><Check size={13} aria-hidden /> Approve</span>
        <span className="inline-flex items-center gap-1 px-2 py-1.5 text-ink-soft">Dismiss</span>
      </div>
    </div>
  );
}

function IcsPanel() {
  return (
    <div className="h-[160px] sm:h-[220px] rounded-t-[10px] border border-b-0 border-line bg-elev p-4 text-sm">
      <div className="flex items-center gap-2 font-medium"><CalendarPlus size={14} aria-hidden /> papertrail.ics</div>
      {[[day(3), "Send CV to Dr. Chen"], [day(5), "Sign the co-op offer"], [day(9), "Pay spring tuition"], [day(16), "Submit the application"]].map(([d, t]) => (
        <div key={t} className="mt-2 flex gap-3 border-t border-line pt-2"><span className="mono w-14 shrink-0 text-xs leading-5 text-ink-faint">{d}</span><span>{t}</span></div>
      ))}
    </div>
  );
}

function SecuritySection() {
  const rows = [
    ["Quotes are checked against your file", "A deadline is saved only when its quote appears in the document it came from."],
    ["Workspaces are walled off", "The database itself refuses rows from another workspace, even to a faulty query."],
    ["Nothing is sent without you", "Approved emails open as drafts in your own mail app; the server sends nothing."],
    ["Export or delete at any time", "Download everything as one file, or delete your account and its stored files."],
  ];
  return (
    <Section id="security" alt labelledBy="security-h">
      <div className="grid gap-12 lg:grid-cols-12 lg:gap-6">
        <div className="lg:col-span-6">
          <H2 id="security-h">Your documents stay in your workspace.</H2>
          <dl className="mt-10">
            {rows.map(([t, b]) => (
              <div key={t} className="border-t border-line py-6">
                <dt className="text-[20px] font-medium tracking-tight">{t}</dt>
                <dd className="mt-1.5 max-w-[46ch] text-base text-ink-soft">{b}</dd>
              </div>
            ))}
          </dl>
        </div>
        <div className="self-center lg:col-span-6">
          <EvidenceCheckCard />
        </div>
      </div>
    </Section>
  );
}

function EvidenceCheckCard() {
  return (
    <div data-visual className="frame card overflow-hidden" role="img" aria-label="An extraction result for an offer letter: one deadline kept because its quote is in the file, one payment rejected because its quote is not">
      <div className="flex items-center justify-between border-b border-line px-6 py-4">
        <span className="text-[15px] font-medium">Evidence check · coop_offer_letter.txt</span>
        <span className="mono text-xs text-ink-faint">2 proposed</span>
      </div>
      <div className="divide-y divide-line">
        <div className="flex gap-4 px-6 py-5">
          <span className="mt-0.5 grid h-6 w-6 shrink-0 place-items-center rounded-full bg-ok-soft text-ok"><Check size={14} aria-hidden /></span>
          <div>
            <div className="font-medium">Sign and return the offer letter</div>
            <p className="mt-1 text-[15px] text-ink-soft"><mark className="evidence">Please sign and return this offer letter by {day(5)}</mark>, found on line 3. Saved.</p>
          </div>
        </div>
        <div className="flex gap-4 px-6 py-5">
          <span className="mt-0.5 grid h-6 w-6 shrink-0 place-items-center rounded-full bg-danger-soft text-danger"><X size={14} aria-hidden /></span>
          <div>
            <div className="font-medium text-ink-faint line-through decoration-1">Pay a $500 security deposit</div>
            <p className="mt-1 text-[15px] text-ink-soft">The model proposed it, but no sentence in the file says so. Not saved.</p>
          </div>
        </div>
      </div>
    </div>
  );
}

function Questions() {
  const faq = [
    ["Which files can it read?", "PDF, Word, email, web pages, text and Markdown files up to 20 MB, plus photos and scans when text recognition is switched on."],
    ["Does it send my documents to an AI model?", "Only when a model is configured. This site uses Cloudflare Workers AI to read uploads, answer questions and translate, and Azure AI Document Intelligence to read photos and scans. The demo’s sample files are read by PaperTrail’s own rules. Without a model, PaperTrail runs on those rules and stays offline."],
    ["Can I share a workspace?", "Yes. Add someone by email as an editor, who can upload and approve, or as a viewer, who can read and ask questions."],
    ["What is in the demo?", "A sample semester for a student named Alex: seven documents, including a scholarship guide, a co-op offer and a tuition statement. It is deleted after 24 hours."],
  ];
  return (
    <Section id="questions" labelledBy="questions-h">
      <div className="grid gap-12 lg:grid-cols-12 lg:gap-6">
        <div className="lg:col-span-4"><H2 id="questions-h">Questions</H2></div>
        <div className="divide-y divide-line border-y border-line lg:col-span-8">
          {faq.map(([q, a]) => (
            <div key={q} className="py-7">
              <h3 className="text-[20px] font-medium tracking-tight">{q}</h3>
              <p className="mt-2 max-w-[62ch] text-base text-ink-soft">{a}</p>
            </div>
          ))}
        </div>
      </div>
    </Section>
  );
}

function Footer({ demo }: { demo: ReturnType<typeof useDemo> }) {
  return (
    <footer className="closing flex min-h-[100svh] flex-col bg-bg">
      <div className="flex flex-1 items-center bg-ink py-24 text-bg">
        <div className="wrap mx-auto w-full max-w-[1440px] px-6 lg:px-20">
          <h2 id="close-h" className="max-w-[14ch] text-[length:var(--t-h1)] leading-[1] tracking-[var(--display-tracking-xl)] text-bg">Try it on a sample semester.</h2>
          <button className="btn btn-xl mt-10 w-full bg-bg text-ink hover:bg-elev sm:w-auto" onClick={() => void demo.start()} disabled={demo.busy}>
            Try the live demo <ArrowRight size={20} aria-hidden />
          </button>
        </div>
      </div>
      <div className="wrap mx-auto grid w-full max-w-[1440px] gap-x-6 gap-y-10 px-6 py-16 sm:grid-cols-2 lg:grid-cols-4 lg:px-20">
        <div><Logo /><p className="mt-3 max-w-[30ch] text-sm text-ink-faint">Deadline tracking from your own documents.</p></div>
        <div>
          <h3 className="label">Product</h3>
          <ul className="mt-3 space-y-2 text-[15px]">{SECTIONS.map(([id, label]) => <li key={id}><a className="text-ink-soft hover:text-ink" href={`#${id}`}>{label}</a></li>)}</ul>
        </div>
        <div>
          <h3 className="label">Account</h3>
          <ul className="mt-3 space-y-2 text-[15px]">
            <li><Link className="text-ink-soft hover:text-ink" to="/login">Sign in</Link></li>
            <li><Link className="text-ink-soft hover:text-ink" to="/register">Create an account</Link></li>
          </ul>
        </div>
        <div>
          <h3 className="label">Project</h3>
          <ul className="mt-3 space-y-2 text-[15px]">
            <li><a className="text-ink-soft hover:text-ink" href="https://github.com/starstarrr/PaperTrail">Source code on GitHub</a></li>
            <li><a className="text-ink-soft hover:text-ink" href="https://github.com/starstarrr/PaperTrail/blob/main/docs/SECURITY.md">Security notes</a></li>
            <li><Link className="text-ink-soft hover:text-ink" to="/privacy">Privacy</Link></li>
          </ul>
        </div>
      </div>
      <div className="wrap mx-auto w-full max-w-[1440px] border-t border-line px-6 py-6 text-xs text-ink-faint lg:px-20">PaperTrail · {new Date().getFullYear()}</div>
    </footer>
  );
}
