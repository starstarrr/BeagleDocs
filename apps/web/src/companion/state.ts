/** Pure logic for the beagle companion and the collapsed agent trace (spec: .kiro/specs/beagle-companion). */

export type CompanionState = "idle" | "hover" | "listening" | "sniffing" | "found" | "alert" | "sleeping";

export interface Signals {
  working: boolean;
  typing: boolean;
  hovering: boolean;
  /** A high-severity conflict whose bubble the user has not dismissed this session. */
  highConflict: boolean;
  /** The last turn ended in an error less than FOUND_MS ago. */
  error: boolean;
  /** An answer arrived less than FOUND_MS ago. */
  foundRecently: boolean;
  /** Time since the last pointer, key or agent activity. */
  idleMs: number;
}

export const FOUND_MS = 4_000;
export const SLEEP_MS = 120_000;
export const DRAG_PX = 6;

/** Req 3.3: error > sniffing > found > undismissed high conflict > listening > hover > sleeping > idle. */
export function resolveState(s: Signals): CompanionState {
  if (s.error) return "alert";
  if (s.working) return "sniffing";
  if (s.foundRecently) return "found";
  if (s.highConflict) return "alert";
  if (s.typing) return "listening";
  if (s.hovering) return "hover";
  if (s.idleMs >= SLEEP_MS) return "sleeping";
  return "idle";
}

export interface TraceStep { tool: string; summary?: string; error?: boolean }
export interface TraceTurn { steps: TraceStep[]; done?: boolean; error?: string; ms?: number }
export interface TraceStatus {
  /** English key for t(); vars fill its placeholders. */
  text: string;
  vars?: Record<string, string | number>;
  tone: "working" | "done" | "warn";
}

/** Req 1.1–1.3, 1.7: the one line shown while the trace is collapsed. `label` maps a tool to its English label. */
export function traceStatus(turn: TraceTurn, label: (tool: string) => string): TraceStatus {
  const failed = !!turn.error || turn.steps.some((s) => s.error);
  if (!turn.done) {
    const last = turn.steps[turn.steps.length - 1];
    const tone = failed ? "warn" : "working";
    return last ? { text: "{step}…", vars: { step: label(last.tool) }, tone } : { text: "Thinking…", tone };
  }
  const tone = failed ? "warn" : "done";
  if (turn.steps.length === 0) return { text: "Answered directly", tone };
  return {
    text: "Worked through {n} step(s) · {s}s",
    vars: { n: turn.steps.length, s: ((turn.ms ?? 0) / 1000).toFixed(1) },
    tone,
  };
}

/** Req 3.5: movement beyond DRAG_PX makes a press a drag, never a click. */
export function isDrag(dx: number, dy: number): boolean {
  return Math.hypot(dx, dy) > DRAG_PX;
}

export type Corner = "left" | "right";

/** Req 3.5: snap to the nearer bottom corner. `x` is the companion's centre. */
export function nearestCorner(x: number, viewportWidth: number): Corner {
  return x < viewportWidth / 2 ? "left" : "right";
}

/** Req 3.6: three horizontal direction changes within the window count as petting. */
export class PetDetector {
  private lastX: number | null = null;
  private lastDir = 0;
  private changes: number[] = [];

  constructor(private readonly windowMs = 1_500, private readonly needed = 3, private readonly minStep = 4) {}

  /** Feed a pointer position; returns true when this move completes a pet. */
  move(x: number, now: number): boolean {
    if (this.lastX === null) {
      this.lastX = x;
      return false;
    }
    const dx = x - this.lastX;
    if (Math.abs(dx) < this.minStep) return false;
    this.lastX = x;
    const dir = Math.sign(dx);
    if (this.lastDir !== 0 && dir !== this.lastDir) {
      this.changes = [...this.changes.filter((t) => now - t <= this.windowMs), now];
      if (this.changes.length >= this.needed) {
        this.reset();
        return true;
      }
    }
    this.lastDir = dir;
    return false;
  }

  reset(): void {
    this.lastX = null;
    this.lastDir = 0;
    this.changes = [];
  }
}
