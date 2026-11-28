import { Fragment, type ReactNode } from "react";

/** Minimal, safe markdown: paragraphs, bullets, **bold**, _italic_, [S#] citation chips. No raw HTML. */
function inline(text: string): ReactNode[] {
  const parts = text.split(/(\*\*[^*]+\*\*|(?<![\w])_[^_\n]+_(?![\w])|\[S\d+\])/g);
  return parts.map((p, i) => {
    if (/^\*\*[^*]+\*\*$/.test(p)) return <strong key={i}>{p.slice(2, -2)}</strong>;
    if (/^_[^_]+_$/.test(p)) return <em key={i}>{p.slice(1, -1)}</em>;
    if (/^\[S\d+\]$/.test(p)) return <sup key={i} className="mx-0.5 rounded bg-accent-soft px-1 text-[10px] font-semibold text-accent">{p.slice(1, -1)}</sup>;
    return <Fragment key={i}>{p}</Fragment>;
  });
}

export function Markdown({ text }: { text: string }) {
  const blocks = text.split(/\n{2,}/);
  return (
    <div className="space-y-2">
      {blocks.map((b, i) => {
        const lines = b.split("\n");
        if (lines.every((l) => /^\s*[-*] /.test(l))) {
          return <ul key={i} className="list-disc space-y-1 pl-5">{lines.map((l, j) => <li key={j}>{inline(l.replace(/^\s*[-*] /, ""))}</li>)}</ul>;
        }
        if (lines[0] && /^\*\*[^*]+\*\*$/.test(lines[0].trim()) && lines.length > 1) {
          const rest = lines.slice(1);
          const isList = rest.every((l) => /^\s*[-*] /.test(l));
          return (
            <div key={i}>
              <p className="font-semibold">{lines[0].trim().slice(2, -2)}</p>
              {isList
                ? <ul className="mt-1 list-disc space-y-1 pl-5">{rest.map((l, j) => <li key={j}>{inline(l.replace(/^\s*[-*] /, ""))}</li>)}</ul>
                : <p className="whitespace-pre-wrap">{inline(rest.join("\n"))}</p>}
            </div>
          );
        }
        return <p key={i} className="whitespace-pre-wrap">{inline(b)}</p>;
      })}
    </div>
  );
}
