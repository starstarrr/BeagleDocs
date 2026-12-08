import { filterQuery, liveIds, setCategoryFilter, UNSORTED, visibleConflicts } from "../lib/categories";
import type { Conflict } from "../lib/types";

const conflict = (category_ids: (string | null)[]): Conflict =>
  ({ kind: "overload", message: "", obligation_ids: [], day: null, severity: "medium", category_ids });

describe("category filter", () => {
  it("shows every conflict unless cross-category only is on with two or more categories", () => {
    const all = [conflict(["study"]), conflict(["study", "billing"])];
    expect(visibleConflicts(all, { ids: ["study"], crossOnly: true })).toHaveLength(2);
    expect(visibleConflicts(all, { ids: ["study", "billing"], crossOnly: false })).toHaveLength(2);
    expect(visibleConflicts(all, { ids: ["study", "billing"], crossOnly: true })).toEqual([all[1]]);
  });

  it("drops deleted categories but keeps the unsorted token", () => {
    const cats = [{ id: "a", name: "Study", position: 0, count: 1 }];
    expect(liveIds({ ids: ["a", "gone", UNSORTED], crossOnly: false }, cats)).toEqual(["a", UNSORTED]);
    expect(liveIds({ ids: ["gone"], crossOnly: false }, undefined)).toEqual(["gone"]);
  });

  it("builds a stable query string", () => {
    expect(filterQuery([])).toBe("");
    expect(filterQuery(["b", "a"])).toBe(`?categories=${encodeURIComponent("a,b")}`);
  });

  it("remembers the choice per workspace and clears cross-only for a single category", () => {
    setCategoryFilter("ws1", { ids: ["a"], crossOnly: true });
    expect(JSON.parse(localStorage.getItem("pt-category-filter:ws1")!)).toEqual({ ids: ["a"], crossOnly: false });
    setCategoryFilter("ws1", { ids: [], crossOnly: true });
    expect(JSON.parse(localStorage.getItem("pt-category-filter:ws1")!)).toEqual({ ids: [], crossOnly: false });
  });
});
