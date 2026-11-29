import type { ReactNode } from "react";
import { Link } from "react-router-dom";
import { Logo } from "../components/Layout";
import { LanguageToggle, t } from "../lib/i18n";

const UPDATED = "2026-11-29";

function Section({ title, children }: { title: string; children: ReactNode }) {
  return (
    <section className="space-y-2">
      <h2 className="text-[22px] font-medium tracking-tight">{title}</h2>
      <div className="space-y-2 text-base leading-relaxed text-ink-soft">{children}</div>
    </section>
  );
}

/** Plain-language privacy notice for this deployment. Keep it in step with docs/SECURITY.md and the
 * infrastructure (infra/terraform): it names the services that actually see user data. */
export function Privacy() {
  return (
    <div className="mx-auto max-w-3xl space-y-8 px-4 py-10 md:py-14">
      <div className="flex items-center justify-between"><Logo /><LanguageToggle /></div>
      <header className="space-y-2">
        <h1 className="text-[36px] leading-tight md:text-[44px]">{t("Privacy")}</h1>
        <p className="text-ink-faint">{t("Last updated {date}. PaperTrail is a student project, not a commercial service.", { date: UPDATED })}</p>
      </header>

      <Section title={t("What PaperTrail stores")}>
        <ul className="list-disc space-y-1 pl-5">
          <li>{t("Your account: email address, display name and a hashed password (Argon2id). We never see or store the password itself.")}</li>
          <li>{t("The documents you upload or import, the text extracted from them, and the deadlines, notes and plans built from that text.")}</li>
          <li>{t("Settings you choose: reminder preferences, workspace members, owners you assign, facts you ask the agent to remember.")}</li>
          <li>{t("Questions you ask the agent and its answers, so you can see past runs.")}</li>
        </ul>
        <p>{t("Please do not upload government ID numbers (for example a SIN or passport number) or card numbers. PaperTrail does not need them.")}</p>
      </Section>

      <Section title={t("Where it is stored")}>
        <ul className="list-disc space-y-1 pl-5">
          <li>{t("Uploaded files: Microsoft Azure Blob Storage, Canada Central region, private and readable only by the app.")}</li>
          <li>{t("Database (accounts, extracted text, deadlines): PostgreSQL hosted by Prisma, US East region.")}</li>
          <li>{t("The app itself runs on Microsoft Azure Container Apps, Canada Central region.")}</li>
        </ul>
      </Section>

      <Section title={t("Services that process your documents")}>
        <ul className="list-disc space-y-1 pl-5">
          <li><b>Cloudflare Workers AI</b>{t(" reads the questions you ask the agent, the document passages it looks up to answer them, the text of documents you upload when it extracts deadlines, and passages you ask it to translate. Processing is done under Cloudflare's terms. If the AI service is unavailable or its daily allowance is used up, PaperTrail falls back to its own rules on our servers and nothing is sent.")}</li>
          <li><b>Azure AI Document Intelligence</b>{t(" (Canada Central) reads scanned PDFs and photos so their text can be extracted.")}</li>
          <li><b>Gmail</b>{t(", only if you connect it: PaperTrail asks Google for read-only access, imports only emails that match your filter, stores the access token encrypted, and never sends, deletes or labels mail. Disconnecting revokes the access at Google.")}</li>
        </ul>
        <p>{t("PaperTrail does not sell data, does not show ads and does not use advertising or analytics trackers.")}</p>
      </Section>

      <Section title={t("Cookies and logs")}>
        <p>{t("PaperTrail sets only the cookies it needs to keep you signed in (httpOnly, not readable by scripts). Your light or dark theme choice is kept in your browser's local storage.")}</p>
        <p>{t("The servers keep technical logs (time, page, response code, request id) to keep the service running and secure. Logs never contain document text, prompts, passwords or tokens. PaperTrail uses IP addresses only in memory, for rate limiting, and does not store them; the hosting platform's network logs may record them for security.")}</p>
      </Section>

      <Section title={t("Who can see your data")}>
        <p>{t("Only you, and the people you add to a workspace. Workspace members see that workspace's documents and deadlines; viewers can read but not change anything. Workspaces are kept apart: data never crosses from one to another.")}</p>
        <p>{t("A calendar subscription link shows the titles and dates of open deadlines to anyone who has the link. You can replace or turn off the link in Settings at any time.")}</p>
      </Section>

      <Section title={t("How long it is kept, and how to remove it")}>
        <ul className="list-disc space-y-1 pl-5">
          <li>{t("Your data stays until you delete it. In Settings you can export everything as one JSON file, delete a workspace, or delete your account.")}</li>
          <li>{t("Deleting your account removes your workspaces, their documents and stored files, signs you out everywhere and revokes a connected Gmail account.")}</li>
          <li>{t("Demo accounts and everything in them are deleted automatically after 24 hours.")}</li>
          <li>{t("Hosting providers may keep backup copies for their own retention period before they are overwritten.")}</li>
        </ul>
      </Section>

      <Section title={t("Questions")}>
        <p>
          {t("Open an issue on the project's")}{" "}
          <a className="text-accent underline-offset-2 hover:underline" href="https://github.com/starstarrr/PaperTrail/issues">{t("GitHub page")}</a>.{" "}
          {t("Technical details of how data is protected are in the")}{" "}
          <a className="text-accent underline-offset-2 hover:underline" href="https://github.com/starstarrr/PaperTrail/blob/main/docs/SECURITY.md">{t("security notes")}</a>.
        </p>
      </Section>

      <p><Link className="text-accent underline-offset-2 hover:underline" to="/">{t("Back to PaperTrail")}</Link></p>
    </div>
  );
}
