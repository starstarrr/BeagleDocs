.PHONY: setup dev api web worker check test eval bench engine-test fmt

setup:            ## install Python (incl. C++ engine build) and web dependencies
	uv sync
	npm --prefix apps/web ci

api:              ## API on :8000 (embedded Postgres via pgserver, offline LLM)
	cd services/api && PAPERTRAIL_DATABASE_URL="postgresql+asyncpg://postgres@/papertrail?host=$(CURDIR)/.pgdata" uv run alembic upgrade head && PAPERTRAIL_DATABASE_URL="postgresql+asyncpg://postgres@/papertrail?host=$(CURDIR)/.pgdata" PAPERTRAIL_STORAGE_DIR=$(CURDIR)/storage uv run uvicorn papertrail.main:app --reload --port 8000

web:              ## Vite dev server on :5173 (proxies /api)
	npm --prefix apps/web run dev

check:            ## everything CI runs, locally
	uv run ruff check . && uv run ruff format --check .
	uv run mypy services/api/papertrail
	uv run pytest services/api/tests -q
	npm --prefix apps/web run lint && npm --prefix apps/web run typecheck && npm --prefix apps/web test -- --run

engine-test:      ## C++ unit tests with ASan + UBSan
	cmake -S engine -B engine/build -DPTCORE_BUILD_TESTS=ON -DPTCORE_SANITIZE=ON -DCMAKE_BUILD_TYPE=Debug
	cmake --build engine/build -j 3 && ./engine/build/ptcore_tests

eval:             ## eval suite (offline provider unless PAPERTRAIL_LLM_PROVIDER is set)
	PAPERTRAIL_DATABASE_URL="postgresql+asyncpg://postgres@/papertrail?host=$(CURDIR)/.pgdata" uv run python -m evals.run

bench:            ## C++ vs Python engine benchmark
	uv run python -m evals.bench

fmt:
	uv run ruff format . && uv run ruff check --fix .
