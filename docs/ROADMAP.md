# Roadmap

## Hackathon window (Kiroween 2026, closes **Fri Dec 4, 2:00 PM PT**)

| Day | Date | Goal | Done when |
| --- | --- | --- | --- |
| 1 | Nov 27–28 | Foundation: docs, monorepo, CI/CD, `.kiro` specs/steering/hooks, C++ engine + bindings + tests | CI green locally; `ptcore` passes C++ and property tests |
| 2 | Nov 29 | Backend core: auth, workspaces, upload → parse → chunk → embed → hybrid search | Upload a PDF, search it, results scoped to workspace |
| 3 | Nov 30 | Extraction + evidence contract + temporal + obligation graph + conflicts | Demo docs produce verified deadlines and at least one detected conflict |
| 4 | Dec 1 | Agent: tools, loop, critic, approvals, SSE trace; MCP server; evals | Agent answers "what should I do this week" with citations; eval report in CI |
| 5 | Dec 2 | Frontend: dashboard, documents + evidence viewer, graph, agent panel, haunted skin | Full flow in browser |
| 6 | Dec 3 | Azure deploy (Terraform + OIDC), Render fallback, seed demo workspace, hardening, load test | Public URL works for a judge with no setup |
| 7 | Dec 4 AM | Kiro write-up, README, demo script, video (user records), submit before 2 PM PT | Devpost submitted |

Owner-only tasks are tracked in `docs/OWNER_TODO.md`.

## After the hackathon

1. **Phase 1 · Student MVP hardening**: Gmail/Outlook connector (read-only OAuth), recurring
   reminders (email digest), mobile-friendly PWA, real users from UBC.
2. **Phase 2 · Personal**: bills, subscriptions, leases, insurance, government letters pack.
3. **Phase 3 · Business**: teams, roles, audit export, policy/compliance pack, SSO (Entra ID).
4. **Phase 4 · Universal agent**: proactive heartbeat agent (wakes up, re-checks deadlines,
   prepares actions), cross-workspace planning with explicit consent, A2A.
