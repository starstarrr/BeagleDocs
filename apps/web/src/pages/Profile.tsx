import { useQueryClient } from "@tanstack/react-query";
import { Brain, Trash2 } from "lucide-react";
import { useState, type FormEvent } from "react";
import { PageHeader } from "../components/ui";
import { del, post } from "../lib/api";
import { useFacts, useWorkspaceId } from "../lib/hooks";

export function Profile() {
  const wsId = useWorkspaceId();
  const qc = useQueryClient();
  const { data: facts } = useFacts(wsId);
  const [text, setText] = useState("");
  async function add(e: FormEvent) {
    e.preventDefault();
    if (!text.trim()) return;
    await post(`/workspaces/${wsId}/facts`, { text });
    setText("");
    qc.invalidateQueries({ queryKey: ["facts", wsId] });
  }
  return (
    <div className="max-w-2xl space-y-6">
      <PageHeader title="About me" subtitle="Facts the agent uses to personalise answers (your program, status, constraints). You can delete any of them." />
      <form onSubmit={add} className="flex gap-2">
        <input className="input" placeholder="e.g. I'm on a study permit and graduate in May 2028" value={text} maxLength={300} onChange={(e) => setText(e.target.value)} />
        <button className="btn btn-primary">Add</button>
      </form>
      <ul className="space-y-2">
        {facts?.map((f) => (
          <li key={f.id} className="card flex items-center gap-3 p-3 text-sm">
            <Brain size={16} className="shrink-0 text-accent" aria-hidden />
            <span className="flex-1">{f.text}</span>
            <span className="text-xs text-ink-faint">{f.source === "agent" ? "learned by agent" : "added by you"}</span>
            <button className="btn btn-ghost px-2" aria-label="Delete fact" onClick={async () => { await del(`/workspaces/${wsId}/facts/${f.id}`); qc.invalidateQueries({ queryKey: ["facts", wsId] }); }}><Trash2 size={14} /></button>
          </li>
        ))}
      </ul>
    </div>
  );
}
