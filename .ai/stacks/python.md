# Stack pack — python (services, CLIs, data jobs)

Reference implementation: named in `.ai/project.md`. References inside the repository:
`.ai/references/README.md`.

## Baseline (adapt to the project, record changes as ADRs)

| Concern | Choice |
|---|---|
| Runtime / packaging | Python 3.12+, `uv` with `pyproject.toml` and `uv.lock` (the lockfile is a serialised shared element) |
| Layout | `src/<package>/`, tests in `tests/` |
| Web (if any) | FastAPI or the framework recorded in an ADR; Pydantic models at the boundary |
| Persistence (if any) | SQLAlchemy 2 + Alembic migrations, owned by the service |
| Tests | pytest; `pytest-asyncio` for async code; Testcontainers for integration tests |
| Quality | ruff (lint + format), mypy (or pyright) in strict mode on new code |

## Reminders

- Validate input at the boundary (Pydantic); never trust a client-side check.
- Configuration and secrets from the environment (`pydantic-settings` or `os.environ`), never in code.
- Public JSON field naming is set once (one convention, `flow-api-contract`).
- Mark integration tests (`@pytest.mark.integration`) so the unit-test command stays fast.

## Gotchas

- **Mutable default arguments** (`def f(x=[])`) are shared between calls — use `None`.
- **Naive datetimes**: store and compare timezone-aware UTC (`datetime.now(timezone.utc)`).
- **Async**: a blocking call (`requests`, file I/O, CPU work) inside `async def` stalls the event loop.
- **Skip markers**: `pytest.mark.skip` / `skipif` added in a PR fail `tools/ci.py guard` without review.

## Size — signal, not blocker

File ~300 lines, alert at 500, function ≤ 50 lines; ruff `PLR0915` / `C901` as warnings. Exceptions
in `.ai/project.md` "Size exceptions" with a reason.

## Commands (fill `.ai/project.md`, or `tools/stack.py apply --stack python`)

`uv sync` · `uv run ruff check .` · `uv run mypy .` · `uv run pytest -q` · `uv build`
