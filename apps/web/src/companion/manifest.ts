import type { CompanionState } from "./state";

/** One entry per companion state (Req 4.1). To upgrade the art, add files under public/companion/ and edit only
 * this file: a still pose needs `src`; a frame sequence also sets `frames` and `fps` and uses
 * `src` as a horizontal sprite sheet of `frames` equal squares. */
export interface Pose {
  src: string;
  frames?: number;
  fps?: number;
  /** CSS motion class suffix: `.companion-motion-<motion>` in index.css. */
  motion: "breathe" | "listen" | "sniff" | "hop" | "wiggle" | "doze";
  /** Decorative mark drawn near the head. */
  glyph?: "puffs" | "sparkle" | "alert" | "zzz";
}

// One pose per expression (gpt-image-2 edits of the brand mark, cut out by brand-candidates/companion/cut_poses.py
// with a shared crop so swapping poses never moves the dog). Sniffing reuses the idle face with its own motion.
const pose = (name: string) => `/companion/beagle-${name}.webp`;

export const POSES: Record<CompanionState, Pose> = {
  idle: { src: pose("idle"), motion: "breathe" },
  hover: { src: pose("hover"), motion: "breathe" },
  listening: { src: pose("listening"), motion: "listen" },
  sniffing: { src: pose("idle"), motion: "sniff", glyph: "puffs" },
  found: { src: pose("found"), motion: "hop", glyph: "sparkle" },
  alert: { src: pose("alert"), motion: "wiggle", glyph: "alert" },
  sleeping: { src: pose("sleeping"), motion: "doze", glyph: "zzz" },
};

/** Every distinct pose file, preloaded so the first state change never flashes an empty frame. */
export const POSE_SOURCES = [...new Set(Object.values(POSES).map((p) => p.src))];

/** Spoken state for the companion's accessible name (Req 3.10); English keys for t(). */
export const STATE_LABEL: Record<CompanionState, string> = {
  idle: "resting",
  hover: "looking at you",
  listening: "listening",
  sniffing: "working",
  found: "found an answer",
  alert: "found a problem",
  sleeping: "asleep",
};

/** Fixed petting lines (Req 3.6); English keys for t(). */
export const PET_LINES = [
  "Woof! Good human.",
  "I'll keep sniffing your papers.",
  "Ears ready. Ask me anything.",
  "No deadline gets past this nose.",
];
