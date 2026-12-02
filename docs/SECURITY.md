# BeagleDocs security

Modelled on the PetalPal security practice (fail closed, server-side authorization, evidence for every claim).
Status words: **Verified** = covered by an automated test in this repo; **Implemented** = in code, not yet tested
automatically; **Open** = not done.

## Threat model (what we protect, from whom)

| Asset | Threats | Main controls |
| --- | --- | --- |
| Documents and extracted obligations (Highly Sensitive) | Cross-tenant reads (BOLA), leaked blobs, logs | Server-side workspace authorization, Postgres RLS, private Blob container with Entra ID only, no document text in logs |
| Accounts and sessions | Credential stuffing, token theft, CSRF | Argon2id, rate limits, short JWT + rotating refresh with reuse detection, httpOnly SameSite cookies, CSRF header |
| The agent | Prompt injection from documents, data exfiltration, runaway cost | `<source>` fencing, act-tools only create approvals, no server-side sending, step/time/token limits, daily USD cap |
| Infrastructure | Leaked deploy keys, over-privileged identities | GitHub OIDC (no stored cloud secret), managed identity, Key Vault, least-privilege role assignments |

## Controls

| Area | Control | Status | Evidence |
| --- | --- | --- | --- |
| Tenant isolation | Every tenant route resolves membership from the session (`api/deps.py`); unknown and foreign workspaces both return 404 | Verified | `tests/integration/test_end_to_end.py::test_tenant_isolation` |
| Tenant isolation | Postgres RLS (`FORCE`) on all tenant tables, keyed on `app.workspace_id` set per transaction; a query without a bound workspace returns nothing | Verified | same test, run as a **non-superuser** role (superusers bypass RLS) |
| Auth | Argon2id hashes; equal-time answer for unknown email vs wrong password; per-IP and per-email login limits | Verified (answer), Implemented (timing) | `test_auth_hardening` |
| Sessions | 15-min access JWT, 14-day refresh token stored as SHA-256; rotation on every refresh; reuse of a rotated token revokes the whole family | Verified | `test_auth_hardening` |
| CSRF | Cookie-authenticated writes require `X-PaperTrail-CSRF: 1` (cross-site forms cannot set it) + SameSite=Lax | Verified | `test_auth_hardening` |
| Uploads | Type from magic bytes, not name; 20 MB cap; zip-bomb guard for DOCX; encrypted PDFs refused; parsing only in the worker with a 60 s timeout; 300-page cap | Verified (type, empty) / Implemented (rest) | `test_upload_rejects_bad_files` |
| Storage | Blob keys are server-generated; local store rejects path traversal; Azure Blob with shared keys disabled | Implemented | `core/storage.py`, `infra/terraform/main.tf` |
| Evidence contract | Extracted items are stored only when their quote is found in the source text; offsets are stored and checked | Verified | `test_full_flow`, eval `extraction.evidence_validity = 1.0` |
| Prompt injection | Document text reaches models only inside `<source>` blocks with an explicit "untrusted" instruction; extraction prompt says to ignore embedded instructions | Implemented | `agent/loop.py`, `extraction/service.py` |
| Agent actions | `act` tools create approval rows; only an authenticated editor can approve; one-time execution (row lock + status check); execution never sends data to third parties (mailto link / .ics download / status change) | Verified | `test_approval_requires_user_decision`, eval `agent.injection_resisted` |
| Cost | Per-user daily token budget, global daily USD cap, per-call timeout, circuit breaker; over budget → offline mode instead of failure | Implemented | `llm/gateway.py` |
| Rate limits | Auth 10/min, uploads 30/h, agent 20/5 min, demo 5/h per IP, API 300/min per IP (in-process; mirror at Cloudflare for multi-replica) | Implemented | `core/ratelimit.py` |
| Headers | CSP (`script-src 'self'`), frame-ancestors none, nosniff, Referrer-Policy, Permissions-Policy, HSTS in prod, `no-store` on API | Implemented | `main.py` |
| Password reset | Same response for known and unknown emails; single-use token, 30 minutes, stored as SHA-256; reset revokes every refresh token; rate-limited per IP and email | Verified | `test_password_reminders.py` |
| Reminder emails | One a local day, only when something is due; unsubscribe link signed with HMAC (forged links refused) plus RFC 8058 one-click; email bodies never logged | Verified | `test_password_reminders.py` |
| Gmail import | Read-only scope (`gmail.readonly`) only; authorization code + PKCE (S256); `state` checked against an encrypted, httpOnly, 10-minute, single-use flow cookie bound to the user and workspace; a signed-in session must match that user; editor role re-checked at the callback | Verified | `test_gmail_calendar.py` (forged state, other user, cancelled, expired session) |
| Gmail tokens | Refresh tokens encrypted at rest with AES-256-GCM (key from HKDF over the secret key, connection id bound as associated data); never returned by the API or logged; access tokens kept in memory only; revoked at Google on disconnect, workspace delete and account delete | Verified | `test_gmail_connect_sync_dedupe_and_disconnect`, `test_account_deletion_revokes_gmail` |
| Imported mail | Treated like any upload: same sniffing, size cap, document cap and untrusted-content handling; bounded per run (`PAPERTRAIL_EMAIL_SYNC_MAX_MESSAGES`); only PDF/DOCX attachments kept; idempotent per message | Verified | same tests |
| Calendar feed | Public by necessity (calendar apps cannot sign in): 256-bit random token per workspace, compared in constant time, rate-limited per IP, revocable and replaceable, open deadlines only, `private` caching, `noindex` | Verified | `test_calendar_subscription_feed` |
| Metrics | `/metrics` disabled in prod unless `PAPERTRAIL_METRICS_TOKEN` is set; Bearer compared in constant time; labels are route templates, never ids | Verified (labels) | `test_metrics_endpoint_exposes_bounded_route_labels` |
| Sharing | Owner-only member management; viewers are read-only (server-side) and get a read-only agent; member emails hidden from non-owners | Verified | `test_sharing_account.py` |
| Owners | An obligation can only be assigned to a member of its workspace (checked server-side, 409 otherwise); viewers see owners but cannot change them; deleting a user clears their assignments (ON DELETE SET NULL) | Verified | `test_assignees.py` |
| Translations | Cached per workspace under forced RLS and deleted with the workspace; document text is sent only to the configured model provider (named in `/privacy`); prompts treat passages as untrusted and forbid changing dates, amounts or names; originals stay the source of truth in the UI and for every computed date | Verified | `test_translation.py` |
| Account | Full JSON export; deletion requires password re-auth, removes stored files then cascades | Verified | `test_export_and_delete_account` |
| Logging | Structured JSON with request ids; never logs document text, prompts, tokens or secrets; audit trail for auth, uploads, deletes, approvals | Implemented | `observability.py`, `audit.py` |
| Secrets | Prod refuses to start with a default/short secret key or insecure cookies; secrets only in Key Vault / platform env | Verified (config validator) | `core/config.py` |
| Supply chain | CodeQL (Python, TS, C++, Actions), gitleaks, pip-audit, npm audit, Trivy image scan, Dependabot, SBOM + provenance attestation on images | Implemented (runs in CI) | `.github/workflows/` |
| Memory safety (C++) | ASan + UBSan test job; clang-tidy bugprone/analyzer as errors; iterative Tarjan (no recursion) tested on a 200k-node chain | Verified | `engine/tests/`, `ci.yml` |
| Demo accounts | Random credentials, no password login, deleted after 24 h by the worker | Implemented | `api/auth.py`, `worker.py` |

## Data handling

- Classes: documents, extracted obligations, memory facts and agent runs are **Highly Sensitive**; emails are
  **Private**; ids, error codes, usage counters are **Internal**.
- Deleting a document deletes its blob, chunks, obligations and edges (cascades). Deleting an account cascades to
  everything it owns.
- Model providers receive only the text needed for the current call. Azure OpenAI is configured keyless
  (`local_auth_enabled = false`), reached with the app's managed identity.

## Open items

1. Multi-replica rate limiting needs an edge rule (Cloudflare) or Redis; current limits are per process.
2. Malware scanning of uploads (Defender for Storage) is not enabled.
3. OCR (Azure Document Intelligence, keyless) runs only when `PAPERTRAIL_DOCINTEL_ENDPOINT` is set; otherwise scans fail with `ocr_not_configured`. Not yet tested against the live service.
4. No independent penetration test. Before real users: review DAST results. (Account deletion UI and a privacy
   notice naming the model and OCR providers are done: Settings and `/privacy`.)
5. Done: hourly housekeeping deletes expired refresh and reset tokens (rotated ones stay until expiry for reuse
   detection) and finished jobs (`worker.housekeeping`, `test_housekeeping.py`).
6. Done (2026-12-01): **RLS now applies in production.** Production moved from Prisma Postgres, whose only login
   was a superuser that bypasses row-level security, to Azure Database for PostgreSQL Flexible Server. Its admin
   login is not a superuser (`rolsuper = false`, checked), so `FORCE ROW LEVEL SECURITY` holds on all 12 tenant
   tables in addition to the server-side membership checks. The database accepts connections only from Azure
   (firewall rule "Allow Azure services") and requires TLS. Open: a separate least-privilege app role (the app
   still connects as the server admin).

## Incident response (short form)

Contain (pause the Container App revision or Render service, block abusive IPs at Cloudflare) → revoke (rotate
`PAPERTRAIL_SECRET_KEY` to invalidate all sessions, rotate the database password, disable the GitHub OIDC
credential) → investigate (audit_events, App Insights by request id) → recover from a verified Azure PostgreSQL
point-in-time backup (7-day retention) into a new server → verify with the integration suite → notify affected users.
