import { Link } from "react-router-dom";
import { Logo } from "../components/Layout";
import { LanguageToggle, t } from "../lib/i18n";

export function NotFound() {
  return (
    <div className="mx-auto flex min-h-full max-w-3xl flex-col px-4 py-6 md:px-8">
      <div className="flex items-center justify-between"><Logo /><LanguageToggle /></div>
      <main className="flex flex-1 flex-col items-center justify-center gap-5 py-12 text-center">
        <img className="art w-full max-w-[400px]" src="/brand/sorting.webp" srcSet="/brand/sorting-480.webp 480w, /brand/sorting.webp 960w" sizes="(min-width: 640px) 400px, 100vw" width={960} height={720} alt="" aria-hidden />
        <h1 className="text-[32px] leading-tight md:text-[40px]">{t("This page is not in the pile")}</h1>
        <p className="max-w-[46ch] text-base text-ink-faint">{t("The link may be old or mistyped. Everything you uploaded is still where you left it.")}</p>
        <Link className="btn btn-primary" to="/">{t("Go to the home page")}</Link>
      </main>
    </div>
  );
}
