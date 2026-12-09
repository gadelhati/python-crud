# Contributing

Thank you for considering a contribution to Python CRUD. This guide describes the expected development and review workflow.

## Before starting

- Review [README.md](README.md) for setup and project capabilities.
- Review [ARCHITECTURE_OVERVIEW.md](ARCHITECTURE_OVERVIEW.md) before changing cross-layer behavior.
- Check the roadmap and existing issues to avoid duplicating work.
- For security concerns, follow [SECURITY.md](SECURITY.md) rather than opening a public issue.

## Development setup

Use a supported Python version (`>=3.12,<3.16`).

```bash
python -m venv .venv
```

Activate the environment, then install:

```bash
python -m pip install --upgrade pip
python -m pip install -e ".[dev]"
```

Configure `.env` using `.env.example`. PostgreSQL is required for tests that depend on PostgreSQL-specific behavior.

## Code standards

- Follow Ruff configuration in `pyproject.toml`.
- Add type annotations to new public functions and methods.
- Keep routers, services, repositories, schemas and models within their established responsibilities.
- Add or update tests for behavior changes.
- Use Alembic migrations for schema changes.
- Avoid unrelated refactoring and unnecessary dependencies.
- Update relevant documentation when externally observable behavior changes.

## Validation

Run before submitting:

```bash
python -m ruff check .
python -m ruff format --check .
python -m pytest -v
```

Run PostgreSQL-specific tests against PostgreSQL. Do not treat a successful SQLite test as evidence of PostgreSQL transaction or locking behavior.

## Branches and commits

Create a focused branch from the current default branch. Use Conventional Commit messages:

```text
<type>(<scope>): <short description>
```

Common types include `feat`, `fix`, `docs`, `test`, `refactor`, `perf`, `build`, `ci` and `chore`.

## Pull requests

A pull request should:

1. Explain the problem and the intended change.
2. Describe externally visible behavior changes.
3. Link related issues where applicable.
4. List validation commands and their actual results.
5. Identify migration, configuration or security implications.
6. Avoid unrelated changes.

Keep changes focused so they can be reviewed independently.
