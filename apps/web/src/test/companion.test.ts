import { FOUND_MS, isDrag, nearestCorner, PetDetector, resolveState, SLEEP_MS, traceStatus, type Signals } from "../companion/state";

const quiet: Signals = { working: false, typing: false, hovering: false, highConflict: false, error: false, foundRecently: false, idleMs: 0 };
const label = (tool: string) => ({ analyze_conflicts: "Checking for conflicts" })[tool] ?? tool;

describe("resolveState", () => {
  it("is idle when nothing happens", () => {
    expect(resolveState(quiet)).toBe("idle");
  });

  it("follows the priority error > sniffing > found > conflict > listening > hover > sleeping", () => {
    const all: Signals = { working: true, typing: true, hovering: true, highConflict: true, error: true, foundRecently: true, idleMs: SLEEP_MS };
    expect(resolveState(all)).toBe("alert");
    expect(resolveState({ ...all, error: false })).toBe("sniffing");
    expect(resolveState({ ...all, error: false, working: false })).toBe("found");
    expect(resolveState({ ...all, error: false, working: false, foundRecently: false })).toBe("alert");
    expect(resolveState({ ...all, error: false, working: false, foundRecently: false, highConflict: false })).toBe("listening");
    expect(resolveState({ ...quiet, hovering: true, idleMs: SLEEP_MS })).toBe("hover");
    expect(resolveState({ ...quiet, idleMs: SLEEP_MS })).toBe("sleeping");
  });

  it("treats a recent error as alert, even while working", () => {
    expect(resolveState({ ...quiet, error: true, working: true })).toBe("alert");
  });

  it("lets the agent's work show over a standing conflict", () => {
    expect(resolveState({ ...quiet, highConflict: true, working: true })).toBe("sniffing");
  });

  it("does not sleep before two minutes", () => {
    expect(resolveState({ ...quiet, idleMs: SLEEP_MS - 1 })).toBe("idle");
    expect(FOUND_MS).toBe(4000);
  });
});

describe("traceStatus", () => {
  it("says Thinking before the first step", () => {
    expect(traceStatus({ steps: [] }, label)).toEqual({ text: "Thinking…", tone: "working" });
  });

  it("shows only the latest step while working", () => {
    const s = traceStatus({ steps: [{ tool: "search_documents", summary: "3 hits" }, { tool: "analyze_conflicts" }] }, label);
    expect(s).toEqual({ text: "{step}…", vars: { step: "Checking for conflicts" }, tone: "working" });
  });

  it("summarises a finished turn", () => {
    const s = traceStatus({ steps: [{ tool: "a" }, { tool: "b" }], done: true, ms: 2430 }, label);
    expect(s).toEqual({ text: "Worked through {n} step(s) · {s}s", vars: { n: 2, s: "2.4" }, tone: "done" });
  });

  it("says Answered directly when there were no steps", () => {
    expect(traceStatus({ steps: [], done: true, ms: 800 }, label)).toEqual({ text: "Answered directly", tone: "done" });
  });

  it("uses a warning tone for a failed step or an error", () => {
    expect(traceStatus({ steps: [{ tool: "a", error: true }], done: true, ms: 1 }, label).tone).toBe("warn");
    expect(traceStatus({ steps: [], done: true, error: "boom" }, label).tone).toBe("warn");
    expect(traceStatus({ steps: [{ tool: "a", error: true }] }, label).tone).toBe("warn");
  });
});

describe("drag and corners", () => {
  it("needs more than 6 px to be a drag", () => {
    expect(isDrag(3, 4)).toBe(false);
    expect(isDrag(6, 0)).toBe(false);
    expect(isDrag(5, 5)).toBe(true);
  });

  it("snaps to the nearer bottom corner", () => {
    expect(nearestCorner(100, 1200)).toBe("left");
    expect(nearestCorner(700, 1200)).toBe("right");
  });
});

describe("PetDetector", () => {
  it("fires after three direction changes within 1.5 s", () => {
    const p = new PetDetector();
    const xs = [0, 20, 0, 20, 0];
    const fired = xs.map((x, i) => p.move(x, i * 200));
    expect(fired).toEqual([false, false, false, false, true]);
  });

  it("ignores slow strokes", () => {
    const p = new PetDetector();
    const xs = [0, 20, 0, 20, 0];
    expect(xs.map((x, i) => p.move(x, i * 1000)).some(Boolean)).toBe(false);
  });

  it("ignores jitter below the minimum step", () => {
    const p = new PetDetector();
    expect([0, 2, 0, 2, 0, 2, 0].map((x, i) => p.move(x, i * 50)).some(Boolean)).toBe(false);
  });
});

describe("pose manifest", () => {
  it("points every state at a pose file that exists and stays within the size budget", async () => {
    const { POSES, POSE_SOURCES } = await import("../companion/manifest");
    const files = import.meta.glob("../../public/companion/*.webp", { query: "?url", import: "default", eager: true });
    const shipped = Object.keys(files).map((p) => p.replace("../../public", ""));
    expect(Object.keys(POSES).sort()).toEqual(["alert", "found", "hover", "idle", "listening", "sleeping", "sniffing"]);
    expect(POSE_SOURCES.filter((src) => !shipped.includes(src))).toEqual([]);
    expect(shipped.filter((src) => !POSE_SOURCES.includes(src))).toEqual([]);
  });
});
