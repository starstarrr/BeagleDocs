import { useQueryClient } from "@tanstack/react-query";
import clsx from "clsx";
import { ArrowRight, CalendarPlus, Check, Mail, Pause, Play, ShieldCheck, X } from "lucide-react";
import { useEffect, useState, type ReactNode } from "react";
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
  // The landing's layout tokens (.landing in index.css) sit on <body>, so header, main and footer are the page's
  // own top-level blocks with no wrapper div between them.
  useEffect(() => {
    document.body.classList.add("landing");
    return () => document.body.classList.remove("landing");
  }, []);
  return (
    <>
      <a href="#top" className="sr-only focus:not-sr-only focus:fixed focus:left-4 focus:top-4 focus:z-50 focus:rounded-md focus:bg-elev focus:px-3 focus:py-2">Skip to content</a>
      <header className="nav fixed inset-x-0 top-0 z-10 h-[72px] border-b border-line bg-bg max-sm:h-14">
        <div className="wrap flex h-full items-center justify-between gap-6">
          <Logo />
          <nav className="hidden items-center gap-7 xl:flex" aria-label="Sections">
            {SECTIONS.map(([id, label]) => (
              <a key={id} href={`#${id}`} className="whitespace-nowrap text-[15px] font-medium text-ink-soft underline-offset-[6px] transition-colors hover:text-ink hover:underline">{label}</a>
            ))}
          </nav>
          <div className="flex items-center gap-2">
            <ThemeToggle />
            <Link to="/login" className="inline-flex min-h-11 items-center whitespace-nowrap px-2 text-[15px] font-medium text-ink-soft hover:text-ink">Sign in</Link>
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
    </>
  );
}

/* ---------- Hero: triptych (headline · collage · button) ---------- */

function Hero({ demo }: { demo: ReturnType<typeof useDemo> }) {
  return (
    <section data-enter className="hero flex h-[100svh] flex-col lg:h-auto lg:min-h-[100svh]" aria-labelledby="hero-h">
      <div className="wrap flex flex-1 flex-col pb-6 pt-[80px] lg:pb-16 lg:pt-[120px]">
      <div className="hero-text flex flex-1 flex-col gap-5 lg:grid lg:grid-cols-12 lg:content-center lg:gap-6">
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
        <Link to="/register" className="link inline-flex min-h-11 items-center self-center text-[15px] lg:self-end">or create an account</Link>
        {demo.error && <p role="alert" className="text-sm text-danger">{demo.error}</p>}
      </div>
      </div>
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
    <div data-visual data-ui className="collage enter-media mx-auto h-full w-full max-w-[628px] lg:aspect-[628/716] lg:h-auto" role="img"
      aria-label="BeagleDocs pieces: a scholarship guide with its deadline highlighted, a reference-letter email, a conflict warning, an approval card and a calendar export">
      <div className={clsx("collage-set", index === 0 && "is-on")} aria-hidden>
        <Piece className="left-0 top-[1%] w-[66%] max-sm:w-full"><DocPiece title="Global Leaders Scholarship" sub="Application guide, page 1"
          before="Applications must be submitted through the Awards Portal by " hit={`Monday, ${day(16)}`} after=" at 11:59 p.m." /></Piece>
        <Piece className="right-0 top-[31%] w-[54%] max-sm:top-[40%] max-sm:w-full"><ObligationPiece title="Submit applications through the Awards Portal" due={day(16)} start={day(15)} /></Piece>
        <Piece className="left-[4%] top-[52%] w-[36%] max-sm:hidden"><StatPiece value="16 days" label="until the application closes" /></Piece>
        <Piece className="bottom-[4%] right-[4%] w-[64%] max-sm:bottom-0 max-sm:left-0 max-sm:right-0 max-sm:w-full"><ConflictPiece /></Piece>
      </div>
      <div className={clsx("collage-set max-sm:hidden", index === 1 && "is-on")} aria-hidden>
        <Piece className="left-0 top-[1%] w-[64%]"><EmailPiece /></Piece>
        <Piece className="right-0 top-[25%] w-[52%]"><ChainPiece /></Piece>
        <Piece className="left-[2%] top-[55%] w-[58%]"><AnswerPiece /></Piece>
        <Piece className="bottom-[4%] right-[4%] w-[38%]"><StatPiece value="10 days" label="short on the letter chain" tone="danger" /></Piece>
      </div>
      <div className={clsx("collage-set max-sm:hidden", index === 2 && "is-on")} aria-hidden>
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

type Screens = { h?: 1 | 2; ht?: 1 | 2; hm?: 1 | 2 };

/** One section, one or two screens tall: `h` on a desktop, `ht` on a tablet, `hm` on a phone (index.css). */
function Section({ id, alt, children, labelledBy, h = 1, ht, hm, split }: { id: string; alt?: boolean; children: ReactNode; labelledBy: string; split?: boolean } & Screens) {
  const style = { "--h": h, "--ht": ht ?? h, "--hm": hm ?? h } as React.CSSProperties;
  // split: the children are two groups that sit side by side on a desktop and get one phone screen each
  return (
    <section id={id} aria-labelledby={labelledBy} style={style} className={clsx("scroll-mt-[72px]", alt && "bg-sunk", split && hm === 2 && "g2m")}>
      <div className={clsx("wrap", split && "split gap-12")}>{children}</div>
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
    <div data-visual data-ui className="app-frame frame overflow-hidden rounded-[16px] border border-line bg-elev shadow-[0_30px_60px_-40px_rgb(20_20_20/0.45)]" role="img" aria-label={title}>
      <div className="flex h-10 items-center gap-2 border-b border-line px-4" aria-hidden>
        <span className="h-3 w-3 rounded-full bg-sunk" /><span className="h-3 w-3 rounded-full bg-sunk" /><span className="h-3 w-3 rounded-full bg-sunk" />
        <span className="ml-3 text-xs text-ink-faint">BeagleDocs · Demo: Alex’s semester</span>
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
        <AppWindow title="BeagleDocs with the deadline list on the left and the scholarship guide open on the right, its deadline sentence highlighted">
          <div className="grid items-start md:grid-cols-12 md:gap-6">
            <ul className="divide-y divide-line border-line md:col-span-6 md:border-r" aria-hidden>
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
            <article className="hidden space-y-4 pb-6 pr-6 text-[15px] leading-7 text-ink-soft md:col-span-6 md:block lg:pb-8 lg:pr-8" aria-hidden>
              <div className="pt-4 text-xs text-ink-faint">scholarship_guide.md · page 1</div>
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

/* The dealt moment, word-highlight, run by the kit's own loader and module (public/assets/moments, copied
   unchanged): the statement's words turn to ink as it crosses the screen, "today." to the accent. React renders
   the plain sentence; the module splits it into words. Without script, or with reduced motion, it stays in ink. */
type Moments = { mountAll: (root?: Document) => Promise<unknown>; unmountAll: (root?: Document) => void };
type MomentsWindow = Window & { __moments?: Moments };

function loadMoments(): Promise<Moments> {
  const w = window as MomentsWindow;
  if (w.__moments) return Promise.resolve(w.__moments);
  return new Promise((resolve, reject) => {
    window.addEventListener("moments-ready", () => (w.__moments ? resolve(w.__moments) : reject(new Error("moments"))), { once: true });
    if (!document.querySelector("script[data-moments-bridge]")) {
      const s = document.createElement("script");
      s.type = "module";
      s.src = "/moments-bridge.js";
      s.dataset.momentsBridge = "";
      s.onerror = () => reject(new Error("moments"));
      document.head.appendChild(s);
    }
  });
}

function Statement() {
  useEffect(() => {
    let gone = false;
    let moments: Moments | null = null;
    loadMoments().then((m) => {
      if (gone) return;
      moments = m;
      void m.mountAll(document); // a no-op when the loader's own start already mounted this section
    }, () => { /* the statement stays in ink */ });
    return () => {
      gone = true;
      moments?.unmountAll(document); // so the next visit to the landing mounts its new section
    };
  }, []);
  return (
    <section className="statement g2m" data-moment="word-highlight" style={{ "--hm": 2 } as React.CSSProperties} aria-label="What BeagleDocs notices">
      <div className="wrap split gap-12">
        <p className="mo-wh__text lg:col-span-6">
          BeagleDocs reads a professor’s email and a scholarship guide side by side, sees that a three-week reference letter cannot meet a 16-day deadline, and tells you <strong>today.</strong>
        </p>
        <div data-visual data-ui className="frame grid gap-5 lg:col-span-6 lg:col-start-7" role="img"
          aria-label="Dr. Chen's email asks for three weeks, the scholarship guide sets the due date, and the planner reports the letter chain as 10 days short">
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
      <div className="grid flex-1 grid-rows-[auto_1fr] items-start gap-8 lg:grid-cols-12 lg:grid-rows-1 lg:gap-6">
        <div className="lg:col-span-6">
          <H2 id="conflicts-h">Finds deadlines that cannot all be met.</H2>
          <p className="mt-6 max-w-[46ch] text-lg leading-relaxed text-ink-soft">
            A requirement in one document often feeds a deadline in another. A planning engine written in C++ works out the latest day each step can start.
          </p>
        </div>
        <div className="self-stretch lg:col-span-6 lg:col-start-7">
          <DiagramFrame />
        </div>
      </div>
    </Section>
  );
}

/* The pulses loop, so the frame carries a pause button (anything moving past 5 s can be stopped). */
function DiagramFrame() {
  const [paused, setPaused] = useState(false);
  return (
    <div data-visual data-diagram className={clsx("frame card relative flex h-full items-center p-6 sm:p-8", paused && "is-paused")}>
      <Diagram />
      <button className="absolute bottom-3 right-3 grid h-11 w-11 place-items-center rounded-full border border-line bg-elev text-ink shadow-sm"
        onClick={() => setPaused((p) => !p)} aria-label={paused ? "Play the diagram" : "Pause the diagram"} aria-pressed={paused}>
        {paused ? <Play size={16} aria-hidden /> : <Pause size={16} aria-hidden />}
      </button>
    </div>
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
    { title: "Plans your next two weeks", body: "It ranks what to start first from your deadlines, their dependencies and the work each one needs.", panel: <TracePanel />,
      label: "The agent's trace: planning with the dependency graph, checking for conflicts, searching documents" },
    { title: "Drafts the email for you", body: "Ask for a reference letter request and it writes the draft for you to check and send.", panel: <DraftPanel />,
      label: "An email draft to Dr. Chen waiting for approval, with Approve and Dismiss" },
    { title: "Adds deadlines to your calendar", body: "Approve the export and every deadline lands in your calendar with a three-day reminder.", panel: <IcsPanel />,
      label: "A calendar file with four deadlines and their dates" },
  ];
  return (
    <Section id="agent" labelledBy="agent-h" ht={2} hm={2}>
      <H2 id="agent-h" muted="You approve anything that leaves BeagleDocs.">An agent that prepares the next step.</H2>
      <div className="mt-12 grid flex-1 gap-6 lg:grid-cols-3">
        {cards.map((c) => (
          <article key={c.title} className="card flex flex-col overflow-hidden">
            <div className="px-6 pt-6 sm:px-8 sm:pt-8">
              <h3 className="text-[20px] font-medium tracking-tight">{c.title}</h3>
              <p className="mt-2 text-base text-ink-soft">{c.body}</p>
            </div>
            <div data-visual data-ui className="frame mx-6 mt-6 flex-1 rounded-t-[12px] bg-sunk p-5 text-sm sm:mx-8 sm:mt-8" role="img" aria-label={c.label}>{c.panel}</div>
          </article>
        ))}
      </div>
    </Section>
  );
}

function TracePanel() {
  return (
    <>
      {[["Planning with the dependency graph", "10 items, 2 ms"], ["Checking for conflicts", "2 found, 1 ms"], ["Searching documents", "4 passages, 3 ms"]].map(([a, b]) => (
        <div key={a} className="flex items-start gap-2 py-1.5">
          <Check size={14} className="mt-1 shrink-0 text-ok" aria-hidden />
          <span><span className="font-medium">{a}</span><span className="block text-xs text-ink-faint">{b}</span></span>
        </div>
      ))}
    </>
  );
}

function DraftPanel() {
  return (
    <>
      <div className="flex items-center gap-2 font-medium"><Mail size={14} aria-hidden /> Reference letter request</div>
      <p className="mt-2 text-ink-soft">Dear Dr. Chen, I’m preparing an application due on {day(16)}, and I would be very grateful …</p>
      <div className="mt-3 flex flex-wrap gap-2">
        <span className="inline-flex items-center gap-1 rounded-[8px] bg-accent px-3 py-1.5 text-accent-ink"><Check size={13} aria-hidden /> Approve</span>
        <span className="inline-flex items-center gap-1 px-2 py-1.5 text-ink-soft">Dismiss</span>
      </div>
    </>
  );
}

function IcsPanel() {
  return (
    <>
      <div className="flex items-center gap-2 font-medium"><CalendarPlus size={14} aria-hidden /> beagledocs.ics</div>
      {[[day(3), "Send CV to Dr. Chen"], [day(5), "Sign the co-op offer"], [day(9), "Pay spring tuition"], [day(16), "Submit the application"]].map(([d, t]) => (
        <div key={t} className="mt-2 flex gap-3 pt-1"><span className="mono w-14 shrink-0 text-xs leading-5 text-ink-faint">{d}</span><span>{t}</span></div>
      ))}
    </>
  );
}

function SecuritySection() {
  const rows = [
    ["Quotes are checked against your file", "A deadline is saved only when its quote appears in the document it came from."],
    ["Workspaces are walled off", "The database itself refuses rows from another workspace, even to a faulty query."],
    ["Nothing is sent without you", "Approved emails open as drafts in your own mail app; the server sends nothing."],
    ["Export or delete at any time", "Download everything as one file, or delete your account and its stored files."],
  ];
  // On a phone the section is one screen: the four claims stand as short lines (their explanations are hidden
  // there) above the evidence check, which shows the first claim at work.
  return (
    <Section id="security" alt labelledBy="security-h" split>
        {/* the claims spread down the screen, so the section's content reaches its foot like its neighbours' */}
        <div className="flex flex-col lg:col-span-6 lg:self-stretch">
          <H2 id="security-h">Your deadlines and documents stay in your workspace.</H2>
          <dl className="mt-8 flex flex-1 flex-col justify-between gap-3 sm:mt-10 sm:gap-7">
            {rows.map(([t, b]) => (
              <div key={t}>
                <dt className="text-[17px] font-medium tracking-tight sm:text-[20px]">{t}</dt>
                <dd className="mt-1.5 max-w-[46ch] text-base text-ink-soft max-sm:hidden">{b}</dd>
              </div>
            ))}
          </dl>
        </div>
        {/* stacked on a tablet, the picture sits at the screen's foot so the section fills its screen */}
        <div className="sm:max-lg:mt-auto lg:col-span-6 lg:col-start-7">
          <EvidenceCheckCard />
        </div>
    </Section>
  );
}

function EvidenceCheckCard() {
  return (
    <div data-visual data-ui className="frame card overflow-hidden" role="img" aria-label="An extraction result for an offer letter: one deadline kept because its quote is in the file, one payment rejected because its quote is not">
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
    ["Does BeagleDocs send my documents to an AI model?", "Only when one is configured. Here, Cloudflare Workers AI reads uploads and answers questions, and Azure AI Document Intelligence reads photos and scans. The demo’s files are read by BeagleDocs’s own rules."],
    ["Can I share my deadlines with someone?", "Yes. Add someone by email as an editor, who can upload and approve, or as a viewer, who can read and ask questions."],
    ["What deadlines are in the demo?", "A sample semester for a student named Alex: seven documents, including a scholarship guide, a co-op offer and a tuition statement. It is deleted after 24 hours."],
  ];
  return (
    <Section id="questions" labelledBy="questions-h" hm={2} split>
        <div className="lg:col-span-6">
          <H2 id="questions-h">Questions</H2>
          <img className="art mt-10 w-full max-w-[300px] lg:max-w-[440px]" src="/brand/sorting.webp" srcSet="/brand/sorting-480.webp 480w, /brand/sorting.webp 960w" sizes="(min-width: 1024px) 440px, 300px" loading="lazy" decoding="async" width={960} height={720}
            alt="The BeagleDocs beagle holding a page in its mouth beside a neat stack of papers it has sorted" />
        </div>
        <div className="space-y-6 sm:space-y-8 lg:col-span-6 lg:col-start-7">
          {faq.map(([q, a]) => (
            <div key={q}>
              <h3 className="text-[20px] font-medium tracking-tight">{q}</h3>
              <p className="mt-2 max-w-[62ch] text-base text-ink-soft">{a}</p>
            </div>
          ))}
        </div>
    </Section>
  );
}

function Footer({ demo }: { demo: ReturnType<typeof useDemo> }) {
  return (
    <footer className="closing bg-sunk" aria-labelledby="close-h">
      <div className="wrap justify-between gap-10 lg:gap-16">
      <div>
        <h2 id="close-h" className="max-w-[14ch] text-[length:var(--t-h1)] leading-[1] tracking-[var(--display-tracking-xl)]">Try it on a sample semester.</h2>
        <button className="btn btn-primary btn-xl mt-10 w-full sm:w-auto" onClick={() => void demo.start()} disabled={demo.busy}>
          Try the live demo <ArrowRight size={20} aria-hidden />
        </button>
      </div>
      <div>
      <div className="grid grid-cols-2 gap-x-6 gap-y-8 pb-8 lg:grid-cols-4 lg:gap-y-10 lg:pb-10">
        <div className="col-span-2 lg:col-span-1"><Logo /><p className="mt-3 max-w-[30ch] text-sm text-ink-faint">Deadline tracking from your own documents.</p></div>
        {/* hidden on a phone: it is read top to bottom there, and without this column the footer fits one screen */}
        <div className="max-sm:hidden">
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
      <div className="text-xs text-ink-faint">BeagleDocs · {new Date().getFullYear()}</div>
      </div>
      </div>
    </footer>
  );
}
