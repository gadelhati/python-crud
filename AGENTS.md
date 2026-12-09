# Development instructions

These instructions apply to coding agents and contributors working in this repository.

## Scope and priorities

- Treat the current implementation, tests, migrations and configuration as the source of truth.
- Preserve existing architectural decisions unless a task provides evidence that they are incorrect.
- Prefer the smallest change that solves the stated problem.
- Do not add dependencies, abstractions or configuration options without a demonstrated need.
- Do not modify unrelated files or reformat unrelated code.

## Runtime and dependencies

- Supported Python range: `>=3.12,<3.16`, as declared in `pyproject.toml`.
- Use Python 3.12 for local development unless a task requires another supported version.
- Declare runtime dependencies in `[project].dependencies` and development tools in the `dev` extra.
- Respect dependency upper bounds and the repository lockfile.
- Install development dependencies with `python -m pip install -e ".[dev]"`.
- Configuration belongs in `app/config.py` using `pydantic-settings`.
- Environment variables use the `UVICORN_` prefix.
- Never commit `.env` files, credentials, tokens or private keys.

## Application structure

- Keep application creation, lifespan and middleware registration in `app/main.py`.
- Compose versioned routers in `app/routers/api.py`.
- Add HTTP endpoints in `app/routers/`.
- Put request and response models in `app/schemas/`.
- Put business rules in `app/services/`.
- Put persistence operations in `app/repositories/`.
- Keep SQLAlchemy mappings in `app/models/`.
- Keep shared request dependencies in `app/dependencies.py`.
- Keep centralized exception mapping in `app/handlers/`.
- Declare static routes such as `/audit` and `/audit/{id}/history` before conflicting dynamic routes such as `/{id}`.

## Database and transactions

- Use Alembic for every schema change. Include a migration with model changes.
- Do not use `Base.metadata.create_all()` as a production migration strategy.
- Preserve transaction boundaries. A failed operation must not leave partial writes.
- Do not assume SQLite reproduces PostgreSQL behavior.
- Add or update PostgreSQL integration tests for PostgreSQL-specific behavior.
- Protect destructive test operations so they can run only against explicitly authorized test databases.

## Authentication and authorization

- Enforce authorization in the backend.
- Preserve the distinction between access and refresh tokens.
- Do not log credentials, JWTs, password-reset tokens or secrets.
- Treat token revocation, refresh rotation, `auth_version`, account lockout and password reset as security-sensitive behavior.
- Keep audit endpoints restricted to administrators.
- Do not weaken bootstrap safeguards or permission delegation rules without an explicit requirement and tests.

## Auditing

- ORM-managed entity changes are audited in the same transaction.
- Direct SQL and bulk operations can bypass ORM event-based auditing; do not claim they are audited.
- Never add password hashes or secrets to new audit snapshots.
- Preserve the distinction between the audit `version_id` UUID and the entity optimistic-lock version.
- Add tests for entity changes, relationship changes, rollback behavior and permanent deletion when modifying audit behavior.

## Tests and quality

For behavior changes, add or update focused tests. Cover relevant success, failure, authorization and transaction cases.

Run:

```bash
python -m ruff check .
python -m ruff format --check .
python -m pytest -v
```

For coverage:

```bash
python -m pytest --cov=app --cov-report=term-missing
```

Reset shared rate-limiter state between tests where applicable. Do not claim tests, migrations, scans or builds passed unless they were actually executed.

## Documentation

- Update README and relevant documents when setup, configuration, API behavior, security controls or deployment changes.
- Keep documentation aligned with code and migrations.
- Clearly distinguish implemented behavior from planned work.
- Prefer concise explanations and working examples.
- Fix relative links when moving or renaming documents.

## Change discipline

Before finishing:
1. Review the diff.
2. Check for unrelated changes and accidental secrets.
3. Run the relevant tests and quality checks.
4. Verify documentation links and command examples.
5. Summarize changed files, validation performed and remaining limitations.

Do not modify production data or perform destructive operations unless the task explicitly authorizes them.
