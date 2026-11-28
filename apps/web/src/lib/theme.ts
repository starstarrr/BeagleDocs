export type Theme = "light" | "dark";
const KEY = "pt-theme";

export function initialTheme(): Theme {
  try {
    const saved = localStorage.getItem(KEY);
    if (saved === "light" || saved === "dark") return saved;
  } catch {
    /* storage blocked */
  }
  return "light";
}

export function applyTheme(t: Theme) {
  document.documentElement.dataset.theme = t;
  document.querySelector('meta[name="theme-color"]')?.setAttribute("content", t === "dark" ? "#141414" : "#c3d7e5");
  try {
    localStorage.setItem(KEY, t);
  } catch {
    /* storage blocked */
  }
}
