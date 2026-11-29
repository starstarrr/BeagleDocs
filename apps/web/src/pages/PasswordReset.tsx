import { useState, type FormEvent } from "react";
import { Link, useNavigate, useSearchParams } from "react-router-dom";
import { Logo } from "../components/Layout";
import { post } from "../lib/api";
import { t } from "../lib/i18n";

function Shell({ title, children }: { title: string; children: React.ReactNode }) {
  return (
    <div className="flex min-h-full items-center justify-center px-4">
      <div className="card w-full max-w-md space-y-5 p-8">
        <Logo />
        <h1 className="text-[28px] leading-tight">{title}</h1>
        {children}
      </div>
    </div>
  );
}

export function ForgotPassword() {
  const [email, setEmail] = useState("");
  const [done, setDone] = useState("");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  async function submit(e: FormEvent) {
    e.preventDefault();
    setBusy(true);
    setError("");
    try {
      const r = await post<{ status: string }>("/auth/password/forgot", { email });
      setDone(r.status);
    } catch (err) {
      setError(err instanceof Error ? err.message : t("Something went wrong"));
    } finally {
      setBusy(false);
    }
  }
  return (
    <Shell title={t("Reset your password")}>
      {done ? (
        <p role="status" className="text-base text-ink-soft">{t(done)} {t("The link works for 30 minutes.")}</p>
      ) : (
        <form onSubmit={submit} className="space-y-5">
          <label className="block text-sm font-medium">{t("Email")}
            <input className="input mt-1" type="email" required autoComplete="email" value={email} onChange={(e) => setEmail(e.target.value)} />
          </label>
          {error && <p role="alert" className="text-sm text-danger">{error}</p>}
          <button className="btn btn-primary w-full" disabled={busy}>{t("Send the reset link")}</button>
        </form>
      )}
      <p className="text-center text-sm text-ink-soft"><Link className="link" to="/login">{t("Back to sign in")}</Link></p>
    </Shell>
  );
}

export function ResetPassword() {
  const [params] = useSearchParams();
  const navigate = useNavigate();
  const token = params.get("token") ?? "";
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  async function submit(e: FormEvent) {
    e.preventDefault();
    setBusy(true);
    setError("");
    try {
      await post("/auth/password/reset", { token, password });
      navigate("/login?reset=1");
    } catch (err) {
      setError(err instanceof Error ? err.message : t("Something went wrong"));
      setBusy(false);
    }
  }
  return (
    <Shell title={t("Choose a new password")}>
      <form onSubmit={submit} className="space-y-5">
        <label className="block text-sm font-medium">{t("New password")}
          <input className="input mt-1" type="password" required minLength={10} autoComplete="new-password" value={password} onChange={(e) => setPassword(e.target.value)} />
          <span className="mt-1 block text-xs text-ink-faint">{t("At least 10 characters. You will be signed out on every device.")}</span>
        </label>
        {!token && <p role="alert" className="text-sm text-danger">{t("This page needs the link from your email.")}</p>}
        {error && <p role="alert" className="text-sm text-danger">{error} <Link className="link" to="/forgot-password">{t("Ask for a new link")}</Link></p>}
        <button className="btn btn-primary w-full" disabled={busy || !token}>{t("Save the new password")}</button>
      </form>
    </Shell>
  );
}
