# Owner TODO (things only you can do)

Ordered by deadline. Kiroween closes **Fri Dec 4, 2:00 PM PT**. Kiro credit requests close **Tue Dec 1, 12:00 PM PT**.

## 1. Today / tomorrow (blocking)

- [ ] **Read this honestly first: Kiro usage.** The rules say the project must be *built using Kiro* and judges
      score "how thoroughly and skillfully" Kiro was used; "insufficient use of Kiro" can disqualify. So far
      Kiro CLI implemented the temporal engine from its spec, and the `.kiro/` folder holds steering, three specs,
      two custom agents, six hooks and MCP config. Most other code was written with Claude Code. Over the next days,
      do substantial work **in Kiro** (IDE spec → tasks, hooks firing, MCP) and keep logs/screenshots.
      `docs/KIRO_USAGE.md` lists what to capture.
- [ ] **Implement `.kiro/specs/ocr-intake` in the Kiro IDE** (ready to go: requirements, design and tasks are
      written; open the spec and run the tasks). It is real IDE spec usage for the write-up and adds Azure AI
      Document Intelligence to your resume. Keep screenshots of the spec view and the hooks firing.
- [ ] **Request the 4,000 free Kiro credits** (Credit Request Form on the Devpost page) **before Dec 1, 12:00 PM PT**.
- [ ] **Register on Devpost** (kiroween.devpost.com). Category: **Frankenstein**; also tick **Best Student
      Project** (needs LinkedIn, student email, year, degree, school).
- [ ] **Push and open a PR:** `git push -u origin feat/foundation`, then a PR into `main` so CI runs for the first
      time. The Docker build and Terraform validate have never run (no Docker daemon or Terraform locally), so
      expect to fix small things there.
- [ ] **Make the repo public** and confirm GitHub shows **MIT** in the About box (the rules require a detected
      open-source license). Keep `.kiro/` committed (it is, and it is not in `.gitignore`).

## 2. Accounts and keys (for the hosted demo URL)

- [ ] **Database: Prisma Postgres** (your $10 plan). Create a database and run `CREATE EXTENSION IF NOT EXISTS vector;`.
      Copy the connection string (starts with `postgres://` or `postgresql://`; append `?sslmode=require` if not present).
- [ ] **Pick a host:**
  - **Azure (recommended for the resume):** activate **Azure for Students** ($100 credit, no card). Install the
    tools (Homebrew's own `terraform` is frozen at 1.5, too old, so use HashiCorp's tap):
    `brew install azure-cli hashicorp/tap/terraform`, then `az login`. Then, in `infra/terraform`:
    ```bash
    export TF_VAR_database_url='postgresql://...?sslmode=require'   # Prisma Postgres
    export TF_VAR_anthropic_api_key='...'       # optional: only if you use Claude
    export TF_VAR_google_client_secret='...'    # optional: Gmail import (also set google_client_id)
    terraform init && terraform plan            # read the plan, then:
    terraform apply
    ```
    Optional non-secret settings (`public_base_url`, `enable_openai`, `llm_provider`, `google_client_id`, `smtp`)
    go in `terraform.tfvars`; see `terraform.tfvars.example`. Secrets only as `TF_VAR_*`, never in files. The
    output `public_base_url` is the address to register as the Google redirect URI
    (`<public_base_url>/api/connections/google/callback`). If Azure OpenAI quota is not available on the student
    subscription, set `enable_openai = false`: the app then uses Claude when a key is set, otherwise offline.
  - **Render (fastest):** New → Blueprint → this repo (`render.yaml`). Set `PAPERTRAIL_DATABASE_URL`. Your $7
    plan covers one starter service, enough for the judges.
- [ ] **Model provider** (pick one; the app works without one in offline mode):
  - Azure OpenAI through Terraform (keyless, managed identity), or
  - an Anthropic API key → set `PAPERTRAIL_LLM_PROVIDER=anthropic` and `PAPERTRAIL_ANTHROPIC_API_KEY`. The default
    model is `claude-opus-5-5` ($4/$20 per M tokens); set `PAPERTRAIL_ANTHROPIC_MODEL=claude-haiku-5-5`
    ($0.10/$0.50) if cost matters more than quality. Server-side refusal fallbacks are enabled for Opus.
  - or **Cloudflare Workers AI** (free: 10,000 neurons a day; default model `@cf/openai/gpt-oss-120b`):
    dashboard → AI → Workers AI → Use REST API → **Create a Workers AI API Token**. Save it with
    `read -s` into `~/.config/papertrail/cloudflare_token` (never in chat or git), then deploy with
    `cloudflare_account_id` in `terraform.tfvars` and `TF_VAR_cloudflare_api_token`. Locally:
    `PAPERTRAIL_LLM_PROVIDER=cloudflare`, `PAPERTRAIL_CLOUDFLARE_ACCOUNT_ID`, `PAPERTRAIL_CLOUDFLARE_API_TOKEN`.
  - Either way the gateway enforces `PAPERTRAIL_GLOBAL_DAILY_USD_CAP` (default $5/day).
- [ ] **Email (password reset + morning reminders):** without this, mail is only logged. Any SMTP provider works,
      for example Resend (free tier) or Azure Communication Services. Set on the host:
      `PAPERTRAIL_EMAIL_BACKEND=smtp`, `PAPERTRAIL_SMTP_HOST`, `PAPERTRAIL_SMTP_PORT=587`, `PAPERTRAIL_SMTP_USERNAME`,
      `PAPERTRAIL_SMTP_PASSWORD`, `PAPERTRAIL_EMAIL_FROM="PaperTrail <no-reply@your-domain>"`, and
      `PAPERTRAIL_PUBLIC_BASE_URL=https://<your site>` so links in emails point at the live site.
- [ ] **Gmail import (optional, about 10 minutes, free).** Without it the "Connect Gmail" button says it is not set
      up; everything else works. In [Google Cloud Console](https://console.cloud.google.com/):
  1. Top bar → project picker → **New project** → name `PaperTrail` → Create, then select it.
  2. **APIs & Services → Library** → search **Gmail API** → **Enable**.
  3. **APIs & Services → OAuth consent screen** (now called **Google Auth Platform**) → Get started → app name
     `PaperTrail`, your email as support and developer contact → Audience **External** → Create.
  4. **Audience** → keep **Testing** → **Test users → Add users** → your own Gmail address (up to 100 testers
     while in Testing; publishing for everyone needs Google's verification of the restricted Gmail scope).
  5. **Data access → Add or remove scopes** → tick `.../auth/gmail.readonly` → Update → Save.
  6. **Clients → Create client** → type **Web application** → **Authorized redirect URIs** → add
     `http://localhost:5173/api/connections/google/callback` (local) and, once deployed,
     `https://<your site>/api/connections/google/callback` → Create. Copy the **Client ID** and **Client secret**.
  7. Put them in `.env` at the repo root (never in chat or git):
     `PAPERTRAIL_GOOGLE_CLIENT_ID=...` and `PAPERTRAIL_GOOGLE_CLIENT_SECRET=...`, and on the host the same two plus
     `PAPERTRAIL_PUBLIC_BASE_URL=https://<your site>` (it must match the redirect URI exactly).
  8. Restart the API, open Settings → **Connect Gmail**. Google warns "Google hasn't verified this app"
     while in Testing: click **Continue** (it is your own app).
  - Keep `PAPERTRAIL_SECRET_KEY` stable: Gmail tokens are encrypted with a key derived from it, so changing it
    makes every connection ask to reconnect (nothing else breaks).
- [ ] **Calendar subscription:** nothing to set up beyond `PAPERTRAIL_PUBLIC_BASE_URL`. Google Calendar can only
      subscribe to a public URL, so it works on the deployed site, not on localhost.
- [ ] **GitHub settings** (for CI/CD):
  - Settings → Environments → `production` → required reviewer = you (deploys wait for your click).
  - Variables: `AZURE_CLIENT_ID`, `AZURE_TENANT_ID`, `AZURE_SUBSCRIPTION_ID`, `AZURE_RESOURCE_GROUP`,
    `AZURE_API_APP`, `AZURE_WORKER_APP` (Terraform prints them).
  - Secret: `PAPERTRAIL_DATABASE_URL`.
  - Branch protection on `main`: require the CI checks and a PR.
  - After the first image push, set the GHCR package `papertrail-api` to **public** (or give Container Apps a pull token).
- [ ] **Cloudflare (optional):** only useful with your own domain (proxy + WAF + a rate-limit rule on `/api/auth/*`).
      The free `*.azurecontainerapps.io` / `*.onrender.com` URL is fine for judging.

## 3. Submission materials

- [ ] **Demo video under 3 minutes** on YouTube (public). Script: `docs/DEMO_SCRIPT.md`. No copyrighted music.
- [ ] **Text description + Kiro write-up**: start from `README.md` and `docs/KIRO_USAGE.md`.
- [ ] **Bonus (optional):** blog post that says it was written for Kiroween 2026; a social post starting with
      `#KiroweenHackathon26` saying what you liked about Kiro, in your own words (judged on originality).
- [ ] **Eligibility check:** you enter as a resident of British Columbia, which is eligible. Quebec residents
      are excluded, so submit before you move to Montreal, and read the rules yourself if your residency
      changes before the prize is awarded.

## 4. Decisions I made for you (change any of them)

- Category Frankenstein (C++ engine + Python agent + TypeScript UI + Azure + Postgres/pgvector + MCP), with a
  Haunted theme toggle so it also looks good for the Costume Contest crowd.
- Python FastAPI backend; C++ only where it is the right tool (search and graph engine), with a Python fallback.
- Same-origin deployment (API serves the built web app), so no CORS and no third-party cookies.
- Emails are never sent by the server: an approved email becomes a `mailto:` draft in your mail app.
