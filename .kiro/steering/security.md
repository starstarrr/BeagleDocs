---
inclusion: always
---

# Security steering (summary of docs/SECURITY.md)

- **Fail closed.** Missing config, unknown workspace, failed auth, failed budget check → deny.
- **Tenant isolation.** Authorization is decided on the server from the session, never from the request body.
  Every tenant query is scoped by `workspace_id` and protected by Postgres RLS.
- **Documents are untrusted input.** Sniff type by magic bytes, cap size (20 MB) and pages (300), parse in the
  worker with timeouts. Document text is data inside delimited blocks in prompts, never instructions.
- **Agent permissions.** Tools are classed `read` / `prepare` / `act`. `act` tools need an approval row created
  by the authenticated user through the UI; the model cannot create approvals.
- **Cost gate.** Per-user daily token budget and a global daily USD cap; over budget → offline provider.
- **Secrets** live in Key Vault / platform env only; never in code, logs, prompts or test fixtures.
- **Auth.** Argon2id password hashes, short-lived access token + rotating refresh token in httpOnly,
  Secure, SameSite=Lax cookies; constant-time comparisons; rate limits on auth endpoints.
- **Headers.** HSTS, CSP, X-Content-Type-Options, frame-ancestors 'none', Referrer-Policy, no-store on private data.
