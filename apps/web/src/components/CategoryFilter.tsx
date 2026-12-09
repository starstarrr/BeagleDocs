import clsx from "clsx";
import { SlidersHorizontal } from "lucide-react";
import type { ReactNode } from "react";
import { Link } from "react-router-dom";
import { categoryLabel, categoryTone, liveIds, UNSORTED, useCategoryFilter } from "../lib/categories";
import { useCategories } from "../lib/hooks";
import { t } from "../lib/i18n";
import type { Category } from "../lib/types";

export function CategoryDot({ category, size = 8 }: { category?: Pick<Category, "position">; size?: number }) {
  return <span className="inline-block shrink-0 rounded-full" style={{ width: size, height: size, background: categoryTone(category) }} aria-hidden />;
}

/** Small label naming an item's category. */
export function CategoryTag({ category }: { category: Category | undefined }) {
  return (
    <span className="inline-flex items-center gap-1.5 rounded-md bg-sunk px-2 py-0.5 text-xs font-medium text-ink-soft">
      <CategoryDot category={category} size={7} />
      {category ? categoryLabel(category.name) : t("Unsorted")}
    </span>
  );
}

function Chip({ active, onClick, children, label }: { active: boolean; onClick: () => void; children: ReactNode; label?: string }) {
  return (
    <button type="button" aria-pressed={active} aria-label={label} onClick={onClick}
      className={clsx("inline-flex items-center gap-1.5 rounded-full border px-3 py-1 text-sm transition-colors",
        active ? "border-accent bg-accent-soft text-accent" : "border-line text-ink-soft hover:border-ink-faint hover:text-ink")}>
      {children}
    </button>
  );
}

/** Pick the categories to look at. One category: conflicts inside it. Several: conflicts among them
 * (optionally only the ones that cross from one category to another). */
export function CategoryFilterBar({ wsId, conflicts = false }: { wsId: string; conflicts?: boolean }) {
  const { data } = useCategories(wsId);
  const [filter, setFilter] = useCategoryFilter(wsId);
  if (!data || (data.categories.length === 0 && data.unsorted === 0)) return null;
  const ids = liveIds(filter, data.categories);
  const toggle = (id: string) =>
    setFilter({ ids: ids.includes(id) ? ids.filter((x) => x !== id) : [...ids, id], crossOnly: filter.crossOnly });
  const names = ids.map((id) => (id === UNSORTED ? t("Unsorted") : categoryLabel(data.categories.find((c) => c.id === id)?.name ?? "")));
  return (
    <section className="space-y-2" aria-label={t("Categories")}>
      <div className="flex flex-wrap items-center gap-2" role="group" aria-label={t("Show categories")}>
        <SlidersHorizontal size={14} className="text-ink-faint" aria-hidden />
        <Chip active={ids.length === 0} onClick={() => setFilter({ ids: [], crossOnly: false })}>{t("All")}</Chip>
        {data.categories.map((c) => (
          <Chip key={c.id} active={ids.includes(c.id)} onClick={() => toggle(c.id)}>
            <CategoryDot category={c} />
            {categoryLabel(c.name)}
            <span className="mono text-xs text-ink-faint">{c.count}</span>
          </Chip>
        ))}
        {data.unsorted > 0 && (
          <Chip active={ids.includes(UNSORTED)} onClick={() => toggle(UNSORTED)}>
            <CategoryDot />
            {t("Unsorted")}
            <span className="mono text-xs text-ink-faint">{data.unsorted}</span>
          </Chip>
        )}
        <Link to="../categories" className="ml-1 text-sm text-accent underline-offset-2 hover:underline">{t("Edit categories")}</Link>
      </div>
      {ids.length > 0 && (
        <div className="flex flex-wrap items-center gap-x-4 gap-y-1 text-sm text-ink-faint">
          <span>
            {ids.length === 1
              ? t("Showing only {name}. Conflicts are checked inside this category.", { name: names[0]! })
              : t("Showing {names}. Conflicts are checked across these categories.", { names: names.join(t(", ")) })}
          </span>
          {conflicts && ids.length > 1 && (
            <label className="inline-flex cursor-pointer items-center gap-2 text-ink-soft">
              <input type="checkbox" className="accent-[var(--accent)]" checked={filter.crossOnly}
                onChange={(e) => setFilter({ ids, crossOnly: e.target.checked })} />
              {t("Only conflicts between different categories")}
            </label>
          )}
        </div>
      )}
    </section>
  );
}
