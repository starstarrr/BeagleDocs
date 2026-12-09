import { ZH } from "../lib/zh";

// Every literal passed to t() in the app must have a Chinese entry; a missing one would silently show English.
const sources = import.meta.glob(["../**/*.ts", "../**/*.tsx", "!../test/**"], { query: "?raw", import: "default", eager: true }) as Record<string, string>;

// Strings that reach t() through variables (navigation, labels, server-provided starter questions).
const DYNAMIC = [
  "Today", "Documents", "Categories", "Timeline", "Connections", "About me", "Settings",
  // Default category names (packs/__init__.py default_categories)
  "Study", "Billing", "Work", "Immigration", "Other", "Housing", "Insurance", "Government & ID", "Contracts",
  "Tax & compliance", "Clients & projects",
  "Deadline", "Requirement", "Payment", "Renewal", "Appointment", "Task",
  "Overdue", "At risk", "Tight", "On track", "Plenty of time",
  "Student", "Personal", "Business", "Owner", "Editor", "Viewer",
  "Document", "Obligation", "Entity",
  "Searching documents", "Planning with the dependency graph", "Listing obligations", "Checking for conflicts",
  "If that email has an account, a reset link is on its way.",
  // Companion (manifest.ts STATE_LABEL and PET_LINES, and traceStatus texts)
  "resting", "looking at you", "listening", "working", "found an answer", "found a problem", "asleep",
  "Woof! Good human.", "I'll keep sniffing your papers.", "Ears ready. Ask me anything.", "No deadline gets past this nose.",
  "{step}…", "Answered directly", "Worked through {n} step(s) · {s}s",
];

function literalKeys(): string[] {
  const keys = new Set<string>();
  for (const src of Object.values(sources)) {
    for (const m of src.matchAll(/\bt\(\s*"((?:[^"\\]|\\.)*)"/g)) keys.add(JSON.parse(`"${m[1]}"`) as string);
  }
  return [...keys];
}

describe("Chinese translations", () => {
  it("cover every interface string", () => {
    const keys = literalKeys();
    expect(keys.length).toBeGreaterThan(200);
    const missing = [...keys, ...DYNAMIC].filter((k) => !(k in ZH));
    expect(missing).toEqual([]);
  });

  it("keep every placeholder", () => {
    const ph = (s: string) => [...s.matchAll(/\{\w+\}/g)].map((m) => m[0]).sort().join(",");
    const broken = Object.entries(ZH).filter(([en, zh]) => ph(en) !== ph(zh)).map(([en]) => en);
    expect(broken).toEqual([]);
  });
});
