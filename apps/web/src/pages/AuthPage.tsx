import { useQueryClient } from "@tanstack/react-query";
import { useState, type FormEvent } from "react";
import { Link, useNavigate, useSearchParams } from "react-router-dom";
import { Logo } from "../components/Layout";
import { api, post } from "../lib/api";
import { LanguageToggle, t } from "../lib/i18n";
import type { Workspace } from "../lib/types";

export function AuthPage({ mode }: { mode: "login" | "register" }) {
  const navigate = useNavigate();
  const [params] = useSearchParams();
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
      setError(err instanceof Error ? err.message : t("Something went wrong"));
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="flex min-h-full items-center justify-center px-4">
      <form onSubmit={submit} className="card w-full max-w-md space-y-5 p-8">
        <div className="flex items-center justify-between"><Logo /><LanguageToggle /></div>
        <h1 className="text-[28px] leading-tight">{mode === "login" ? t("Sign in to PaperTrail") : t("Create your PaperTrail account")}</h1>
        {mode === "register" && (
          <label className="block text-sm font-medium">{t("Name")}
            <input className="input mt-1" value={name} onChange={(e) => setName(e.target.value)} required maxLength={80} autoComplete="name" />
          </label>
        )}
        <label className="block text-sm font-medium">{t("Email")}
          <input className="input mt-1" type="email" value={email} onChange={(e) => setEmail(e.target.value)} required autoComplete="email" />
        </label>
        <label className="block text-sm font-medium">{t("Password")}
          <input className="input mt-1" type="password" value={password} onChange={(e) => setPassword(e.target.value)} required
            minLength={mode === "register" ? 10 : 1} autoComplete={mode === "login" ? "current-password" : "new-password"} />
          {mode === "register" && <span className="mt-1 block text-xs text-ink-faint">{t("At least 10 characters.")}</span>}
        </label>
        {mode === "login" && params.get("reset") && <p role="status" className="text-sm text-ok">{t("Password saved. Sign in with the new one.")}</p>}
        {mode === "login" && <Link className="link block text-sm" to="/forgot-password">{t("Forgot your password?")}</Link>}
        {error && <p role="alert" className="text-sm text-danger">{error}</p>}
        <button className="btn btn-primary w-full justify-center" disabled={busy}>{mode === "login" ? t("Sign in") : t("Create account")}</button>
        {mode === "register" && (
          <p className="text-center text-xs text-ink-faint">
            {t("See how your data is stored and processed in the")} <Link className="text-accent underline-offset-2 hover:underline" to="/privacy">{t("privacy notice")}</Link>.
          </p>
        )}
        <p className="text-center text-sm text-ink-soft">
          {mode === "login" ? <>{t("New here?")} <Link className="text-accent" to="/register">{t("Create an account")}</Link></> : <>{t("Have an account?")} <Link className="text-accent" to="/login">{t("Sign in")}</Link></>}
          {" · "}<Link className="text-accent" to="/">{t("Try the demo")}</Link>
        </p>
      </form>
    </div>
  );
}
