import { useCallback, useSyncExternalStore } from "react";
import { t } from "./i18n";
import type { Category, Conflict } from "./types";

/** Filter token for items without a category (matches the API's `?categories=none`). */
export const UNSORTED = "none";

/** Which categories the reader wants to see, per workspace. Empty `ids` = everything. */
export interface CategoryFilter { ids: string[]; crossOnly: boolean }

const EMPTY: CategoryFilter = { ids: [], crossOnly: false };
const listeners = new Set<() => void>();
const cache = new Map<string, CategoryFilter>();
const storageKey = (wsId: string) => `pt-category-filter:${wsId}`;

function read(wsId: string): CategoryFilter {
  const hit = cache.get(wsId);
  if (hit) return hit;
  let value = EMPTY;
  try {
    const raw = JSON.parse(localStorage.getItem(storageKey(wsId)) ?? "null") as Partial<CategoryFilter> | null;
    if (raw && Array.isArray(raw.ids) && raw.ids.every((x) => typeof x === "string")) {
      value = { ids: raw.ids, crossOnly: raw.crossOnly === true };
    }
  } catch {
    // ignore unreadable storage; show everything
  }
  cache.set(wsId, value);
  return value;
}

export function setCategoryFilter(wsId: string, next: CategoryFilter): void {
  const value = next.ids.length ? { ids: [...new Set(next.ids)], crossOnly: next.ids.length > 1 && next.crossOnly } : EMPTY;
  cache.set(wsId, value);
  try {
    localStorage.setItem(storageKey(wsId), JSON.stringify(value));
  } catch {
    // private mode: the choice lasts for this tab only
  }
  listeners.forEach((fn) => fn());
}

function subscribe(fn: () => void): () => void {
  listeners.add(fn);
  return () => listeners.delete(fn);
}

/** The reader's category filter for this workspace, shared by every page (and the beagle's alert). */
export function useCategoryFilter(wsId: string): [CategoryFilter, (next: CategoryFilter) => void] {
  const value = useSyncExternalStore(subscribe, () => read(wsId), () => EMPTY);
  const set = useCallback((next: CategoryFilter) => setCategoryFilter(wsId, next), [wsId]);
  return [value, set];
}

/** Drop ids of categories that no longer exist (deleted in another tab, say). */
export function liveIds(filter: CategoryFilter, categories: Category[] | undefined): string[] {
  if (!categories) return filter.ids;
  const known = new Set(categories.map((c) => c.id));
  return filter.ids.filter((id) => id === UNSORTED || known.has(id));
}

export function filterQuery(ids: string[]): string {
  return ids.length ? `?categories=${encodeURIComponent([...ids].sort().join(","))}` : "";
}

/** With two or more categories selected the reader can ask for conflicts that span categories only. */
export function visibleConflicts(conflicts: Conflict[], filter: CategoryFilter): Conflict[] {
  if (!filter.crossOnly || filter.ids.length < 2) return conflicts;
  return conflicts.filter((c) => new Set(c.category_ids ?? []).size > 1);
}

/** Default category names are English keys shown in the reader's language; names the user typed stay as typed. */
export function categoryLabel(name: string): string {
  return t(name);
}

// Muted marks that read on both the light and the dark grade (DESIGN.md: colour only for small state marks).
const TONES = ["#3f7f8c", "#a0692a", "#6d5fae", "#3f7d52", "#a8495b", "#5c6f86", "#8a7a2c", "#2f6f9f"];
export function categoryTone(category: Pick<Category, "position"> | undefined): string {
  if (!category) return "var(--ink-faint)";
  return TONES[((category.position % TONES.length) + TONES.length) % TONES.length]!;
}
