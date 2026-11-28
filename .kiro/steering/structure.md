---
inclusion: always
---

# Repository structure

```
apps/web/                 React frontend
services/api/             FastAPI service + worker (Python package `papertrail`)
  papertrail/
    api/                  routers (HTTP only, no business logic)
    core/                 config, security, errors
    db/                   models, session, migrations (alembic/)
    ingestion/ retrieval/ extraction/ temporal/ graph/ planner/ agent/ memory/ packs/
    llm/                  gateway + providers (azure_openai, anthropic, offline)
    engine_py/            pure-Python reference of ptcore
  tests/                  unit/, property/, integration/
engine/                   C++ ptcore (include/, src/, bindings/, tests/)
evals/                    golden datasets + runner
infra/terraform/          Azure IaC
docs/                     architecture, ADRs, security, progress
.kiro/                    specs, steering, hooks, agents, MCP settings
```

- Routers call services; services call repositories and the engine. No SQL in routers.
- One feature = one folder under `papertrail/` with `service.py`, `schemas.py`, `models.py` if needed.
- Specs for each feature live in `.kiro/specs/<feature>/` (requirements.md, design.md, tasks.md).
