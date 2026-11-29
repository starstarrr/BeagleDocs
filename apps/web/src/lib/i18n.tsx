import { useQueryClient } from "@tanstack/react-query";
import { createContext, Fragment, useContext, useEffect, useState, type ReactNode } from "react";
import { api } from "./api";
import { useAuth } from "./auth";
import type { User } from "./types";
import { ZH } from "./zh";

/** Interface language. English strings are the keys; ZH maps them to Simplified Chinese, and a missing entry
 * falls back to English (a unit test makes sure none are missing). Switching language remounts the tree, so plain
 * `t()` calls anywhere (components, format helpers) pick up the new language without hooks. */
export type Lang = "en" | "zh";
const KEY = "pt-lang";
let current: Lang = "en";

export function t(text: string, vars?: Record<string, string | number>): string {
  const base = current === "zh" ? (ZH[text] ?? text) : text;
  return vars ? base.replace(/\{(\w+)\}/g, (_, k: string) => String(vars[k] ?? `{${k}}`)) : base;
}

/** Called by LanguageProvider while it renders, before its children, so every t() in the tree sees the language. */
function syncLanguage(lang: Lang): void {
  current = lang;
}

export function getLang(): Lang {
  return current;
}

export function locale(): string {
  return current === "zh" ? "zh-CN" : "en-CA";
}

function stored(): Lang | null {
  try {
    const v = localStorage.getItem(KEY);
    return v === "zh" || v === "en" ? v : null;
  } catch {
    return null;
  }
}

function browserDefault(): Lang {
  return typeof navigator !== "undefined" && navigator.language?.toLowerCase().startsWith("zh") ? "zh" : "en";
}

const Ctx = createContext<{ lang: Lang; setLang: (l: Lang) => Promise<void> } | null>(null);

export function LanguageProvider({ children }: { children: ReactNode }) {
  const { user } = useAuth();
  const qc = useQueryClient();
  const [local, setLocal] = useState<Lang>(() => stored() ?? browserDefault());
  const lang: Lang = (user?.language as Lang | undefined) ?? local;
  syncLanguage(lang);
  useEffect(() => {
    document.documentElement.lang = lang === "zh" ? "zh-CN" : "en";
  }, [lang]);

  async function setLang(next: Lang) {
    try {
      localStorage.setItem(KEY, next);
    } catch {
      /* private mode: the choice lasts for this tab only */
    }
    setLocal(next);
    if (user) {
      const updated = await api<User>("/auth/me", {
        method: "PATCH",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ language: next }),
      });
      qc.setQueryData(["me"], updated);
    }
  }

  return (
    <Ctx.Provider value={{ lang, setLang }}>
      <Fragment key={lang}>{children}</Fragment>
    </Ctx.Provider>
  );
}

export function useLanguage() {
  const v = useContext(Ctx);
  if (!v) throw new Error("useLanguage outside LanguageProvider");
  return v;
}

export function LanguageToggle({ className = "btn btn-ghost" }: { className?: string }) {
  const { lang, setLang } = useLanguage();
  const next: Lang = lang === "zh" ? "en" : "zh";
  return (
    <button className={className} onClick={() => void setLang(next)} aria-label={next === "zh" ? "切换到中文" : "Switch to English"}>
      {next === "zh" ? "中文" : "EN"}
    </button>
  );
}
