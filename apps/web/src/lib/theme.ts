export type Theme = "paper" | "haunted";
const KEY = "pt-theme";

export function initialTheme(): Theme {
  try {
    const saved = localStorage.getItem(KEY);
    if (saved === "paper" || saved === "haunted") return saved;
  } catch { /* storage blocked */ }
  return "haunted";
}

export function applyTheme(t: Theme) {
  document.documentElement.dataset.theme = t;
  try { localStorage.setItem(KEY, t); } catch { /* storage blocked */ }
}
