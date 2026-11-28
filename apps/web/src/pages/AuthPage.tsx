import { useQueryClient } from "@tanstack/react-query";
import { Ghost } from "lucide-react";
import { useState, type FormEvent } from "react";
import { Link, useNavigate } from "react-router-dom";
import { api, post } from "../lib/api";
import type { Workspace } from "../lib/types";

export function AuthPage({ mode }: { mode: "login" | "register" }) {
  const navigate = useNavigate();
  const qc = useQueryClient();
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [name, setName] = useState("");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  async function submit(e: FormEvent) {
    e.preventDefault();
    setBusy(true);
    setError("");
    try {
      if (mode === "register") await post("/auth/register", { email, password, display_name: name });
      else await post("/auth/login", { email, password });
      await qc.invalidateQueries({ queryKey: ["me"] });
      const ws = await api<Workspace[]>("/workspaces");
      navigate(`/w/${ws[0]!.id}/today`);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Something went wrong");
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="flex min-h-full items-center justify-center px-4">
      <div className="fog" aria-hidden />
      <form onSubmit={submit} className="card relative z-[1] w-full max-w-sm space-y-4 p-6">
        <div className="flex items-center gap-2 font-display text-2xl"><Ghost className="text-accent" /> {mode === "login" ? "Welcome back" : "Create your account"}</div>
        {mode === "register" && (
          <label className="block text-sm">Name
            <input className="input mt-1" value={name} onChange={(e) => setName(e.target.value)} required maxLength={80} autoComplete="name" />
          </label>
        )}
        <label className="block text-sm">Email
          <input className="input mt-1" type="email" value={email} onChange={(e) => setEmail(e.target.value)} required autoComplete="email" />
        </label>
        <label className="block text-sm">Password
          <input className="input mt-1" type="password" value={password} onChange={(e) => setPassword(e.target.value)} required
            minLength={mode === "register" ? 10 : 1} autoComplete={mode === "login" ? "current-password" : "new-password"} />
          {mode === "register" && <span className="mt-1 block text-xs text-ink-faint">At least 10 characters.</span>}
        </label>
        {error && <p role="alert" className="text-sm text-danger">{error}</p>}
        <button className="btn btn-primary w-full justify-center" disabled={busy}>{mode === "login" ? "Sign in" : "Create account"}</button>
        <p className="text-center text-sm text-ink-soft">
          {mode === "login" ? <>New here? <Link className="text-accent" to="/register">Create an account</Link></> : <>Have an account? <Link className="text-accent" to="/login">Sign in</Link></>}
          {" · "}<Link className="text-accent" to="/">Try the demo</Link>
        </p>
      </form>
    </div>
  );
}
