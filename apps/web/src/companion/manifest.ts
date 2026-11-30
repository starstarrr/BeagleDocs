import type { CompanionState } from "./state";

/** One entry per companion state (Req 4.1). To upgrade the art, add files under public/companion/ and edit only
 * this file: a still pose needs `src`; a frame sequence also sets `frames` and `fps` and uses
 * `src` as a horizontal sprite sheet of `frames` equal squares. */
export interface Pose {
  src: string;
  frames?: number;
  fps?: number;
  /** CSS motion class suffix: `.companion-motion-<motion>` in index.css. */
  motion: "breathe" | "tilt" | "listen" | "sniff" | "hop" | "wiggle" | "doze";
  /** Decorative mark drawn near the head. */
  glyph?: "puffs" | "sparkle" | "alert" | "zzz";
}

const BEAGLE = "/companion/beagle-192.webp";

export const POSES: Record<CompanionState, Pose> = {
  idle: { src: BEAGLE, motion: "breathe" },
  hover: { src: BEAGLE, motion: "tilt" },
  listening: { src: BEAGLE, motion: "listen" },
  sniffing: { src: BEAGLE, motion: "sniff", glyph: "puffs" },
  found: { src: BEAGLE, motion: "hop", glyph: "sparkle" },
  alert: { src: BEAGLE, motion: "wiggle", glyph: "alert" },
  sleeping: { src: BEAGLE, motion: "doze", glyph: "zzz" },
};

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
