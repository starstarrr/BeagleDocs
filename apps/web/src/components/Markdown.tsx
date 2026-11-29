import { Fragment, type ReactNode } from "react";

/** Minimal, safe markdown: paragraphs, headings, bullet and numbered lists, tables, **bold**, _italic_ and
 * [S#] citation chips. Everything is rendered as React text: no raw HTML ever reaches the DOM. */
function inline(text: string): ReactNode[] {
  const parts = text.split(/(\*\*[^*]+\*\*|(?<![\w])_[^_\n]+_(?![\w])|\[S\d+\])/g);
  return parts.map((p, i) => {
    if (/^\*\*[^*]+\*\*$/.test(p)) return <strong key={i}>{p.slice(2, -2)}</strong>;
    if (/^_[^_]+_$/.test(p)) return <em key={i}>{p.slice(1, -1)}</em>;
    if (/^\[S\d+\]$/.test(p)) return <sup key={i} className="mono mx-0.5 rounded bg-accent-soft px-1 text-xs font-medium text-accent">{p.slice(1, -1)}</sup>;
    return <Fragment key={i}>{p}</Fragment>;
  });
}

const BULLET = /^\s*[-*•] /;
const NUMBERED = /^\s*\d+[.)] /;
const HEADING = /^#{1,4}\s+/;
const TABLE_ROW = /^\s*\|.*\|\s*$/;
const TABLE_RULE = /^\s*\|?(\s*:?-{2,}:?\s*\|)+\s*:?-{0,}:?\s*\|?\s*$/;

function cells(row: string): string[] {
  return row.trim().replace(/^\|/, "").replace(/\|$/, "").split("|").map((c) => c.trim());
}

function Table({ lines }: { lines: string[] }) {
  const hasHeader = lines.length > 1 && TABLE_RULE.test(lines[1]!);
  const header = hasHeader ? cells(lines[0]!) : null;
  const body = (hasHeader ? lines.slice(2) : lines).filter((l) => !TABLE_RULE.test(l)).map(cells);
  return (
    <div className="-mx-1 overflow-x-auto px-1">
      <table className="w-full border-collapse text-left text-sm">
        {header && (
          <thead>
            <tr>{header.map((h, i) => <th key={i} className="border-b border-line px-2 py-1.5 font-medium text-ink-soft">{inline(h)}</th>)}</tr>
          </thead>
        )}
        <tbody>
          {body.map((r, i) => (
            <tr key={i} className="align-top">
              {r.map((c, j) => <td key={j} className="border-b border-line px-2 py-1.5">{inline(c)}</td>)}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

function List({ lines, ordered }: { lines: string[]; ordered: boolean }) {
  const items = lines.map((l, j) => <li key={j}>{inline(l.replace(ordered ? NUMBERED : BULLET, ""))}</li>);
  return ordered
    ? <ol className="list-decimal space-y-1 pl-5">{items}</ol>
    : <ul className="list-disc space-y-1 pl-5">{items}</ul>;
}

/** Text lines (no table rows): a heading or bold title line, then a list or a paragraph. */
function TextBlock({ lines }: { lines: string[] }) {
  const first = lines[0]?.trim() ?? "";
  const title = HEADING.test(first) ? first.replace(HEADING, "") : /^\*\*[^*]+\*\*$/.test(first) ? first.slice(2, -2) : null;
  const rest = title === null ? lines : lines.slice(1);
  let content: ReactNode = null;
  if (rest.length && rest.every((l) => BULLET.test(l))) content = <List lines={rest} ordered={false} />;
  else if (rest.length && rest.every((l) => NUMBERED.test(l))) content = <List lines={rest} ordered />;
  else if (rest.length) content = <p className="whitespace-pre-wrap">{inline(rest.join("\n"))}</p>;
  if (title === null) return <>{content}</>;
  return (
    <div>
      <p className="font-semibold">{inline(title)}</p>
      {content && <div className="mt-1">{content}</div>}
    </div>
  );
}

/** Splits a block into runs of table rows and runs of other lines. */
function segments(lines: string[]): { table: boolean; lines: string[] }[] {
  const out: { table: boolean; lines: string[] }[] = [];
  for (const line of lines) {
    const table = TABLE_ROW.test(line);
    const last = out[out.length - 1];
    if (last && last.table === table) last.lines.push(line);
    else out.push({ table, lines: [line] });
  }
  return out;
}

export function Markdown({ text }: { text: string }) {
  const blocks = text.split(/\n{2,}/);
  return (
    <div className="space-y-2">
      {blocks.map((b, i) => (
        <Fragment key={i}>
          {segments(b.split("\n")).map((s, j) =>
            s.table && s.lines.length > 1 ? <Table key={j} lines={s.lines} /> : <TextBlock key={j} lines={s.lines} />,
          )}
        </Fragment>
      ))}
    </div>
  );
}
