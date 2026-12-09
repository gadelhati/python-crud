<div align="center">

# _Python CRUD_

[![GitHub stars](https://img.shields.io/github/stars/gadelhati/python-crud?style=social)](https://github.com/gadelhati/python-crud)
[![GitHub forks](https://img.shields.io/github/forks/gadelhati/python-crud?style=social)](https://github.com/gadelhati/python-crud/fork)
[![GitHub watchers](https://img.shields.io/github/watchers/gadelhati/python-crud?style=social)](https://github.com/gadelhati/python-crud)

[![CI](https://github.com/gadelhati/python-crud/actions/workflows/ci.yml/badge.svg)](https://github.com/gadelhati/python-crud/actions/workflows/ci.yml)
[![codecov](https://codecov.io/gh/gadelhati/python-crud/branch/main/graph/badge.svg)](https://codecov.io/gh/gadelhati/python-crud)
[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](https://github.com/gadelhati/python-crud/blob/main/LICENSE.md)

</div>

Reusable backend foundation built with FastAPI, SQLAlchemy and PostgreSQL. The project provides authentication, role-based access control, user and role management, historical auditing, database migrations and a Docker-based deployment workflow.

The repository is intended to serve as a starting point for modular backend applications. Its implementation and operational constraints are documented in this repository; planned capabilities are identified separately from implemented behavior.

## Capabilities

- JWT authentication with separate access and refresh token secrets.
- Refresh-token rotation and database-backed revocation.
- Account lockout after repeated failed login attempts.
- Password recovery through time-limited tokens and optional SMTP delivery.
- Role-based access control (RBAC) with granular permissions.
- Soft deletion, restoration and permanent deletion.
- Optimistic concurrency control for versioned entities.
- Historical audit records for users, roles, permissions and their assignments.
- Configurable CORS and request rate limiting.
- PostgreSQL migrations managed by Alembic.
- Liveness and readiness health endpoints.
- Docker Compose configurations for development and production.

## Technology

| Area | Technology |
|---|---|
| Language | Python `>=3.12,<3.16` |
| API | FastAPI |
| ASGI server | Uvicorn |
| Validation and settings | Pydantic, pydantic-settings |
| Persistence | SQLAlchemy 2.x |
| Database migrations | Alembic |
| Production database | PostgreSQL |
| JWT | PyJWT |
| Rate limiting | SlowAPI |
| Tests | pytest, pytest-cov, HTTPX |
| Code quality | Ruff |
| Containers | Docker, Docker Compose |

Dependency constraints are maintained in `pyproject.toml`. The lockfile is `uv.lock`.

## Repository layout

```text
python-crud/
├── app/
│   ├── enum/              # Permission action definitions
│   ├── handlers/          # Centralized API exception handlers
│   ├── models/            # SQLAlchemy entities and audit models
│   ├── repositories/      # Persistence operations
│   ├── routers/           # HTTP endpoints and API composition
│   ├── schemas/           # Request, response and validation schemas
│   ├── services/          # Business rules and application services
│   ├── validations/       # Domain-specific validation
│   ├── config.py          # Environment-based application settings
│   ├── database.py        # Engine and session configuration
│   ├── dependencies.py    # Authentication, authorization and DB dependencies
│   └── main.py            # FastAPI application and lifespan
├── alembic/               # Database migrations
├── docs/                  # Architecture, operations and requirements
├── tests/                 # Unit, integration, security, concurrency and E2E tests
├── .env.example           # Local application configuration template
├── .env.docker.example    # Docker Compose configuration template
├── AGENTS.md              # Instructions for coding agents
├── ARCHITECTURE_OVERVIEW.md
├── CODE_OF_CONDUCT.md
├── CONTRIBUTING.md
├── SECURITY.md
└── pyproject.toml
```

## Quick start

### Requirements

- Python 3.12–3.15.
- Git.
- PostgreSQL for production-like execution and database integration tests.
- Docker Engine and Docker Compose for container-based execution.

### Local environment

Create and activate a virtual environment.

**Windows PowerShell**

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
Copy-Item .env.example .env
```

**Linux**

```bash
python3.12 -m venv .venv
source .venv/bin/activate
cp .env.example .env
```

Set the required values in `.env`, at minimum:

- `UVICORN_JWT_SECRET_KEY`
- `UVICORN_JWT_REFRESH_SECRET_KEY` (must differ from the access-token secret)
- `UVICORN_DATABASE_URL`

Install the project and development dependencies:

```bash
python -m pip install --upgrade pip
python -m pip install -e ".[dev]"
```

Apply migrations and start the API:

```bash
alembic upgrade head
python -m app.main
```

The default local address is `http://127.0.0.1:9000`.

Interactive API documentation is available at `/docs` when `UVICORN_ENABLE_DOCS=true`.

### Docker Compose

Copy `.env.docker.example` to `.env.docker`, configure the database credentials and application secrets, then use the appropriate Compose files.

Development:

```bash
docker compose --env-file .env.docker -f compose.yaml -f compose.dev.yaml up -d db
docker compose --env-file .env.docker -f compose.yaml -f compose.dev.yaml --profile tools run --rm migrate
docker compose --env-file .env.docker -f compose.yaml -f compose.dev.yaml up -d --build api
```

Production:

```bash
docker compose --env-file .env.docker -f compose.yaml -f compose.prd.yaml config
docker compose --env-file .env.docker -f compose.yaml -f compose.prd.yaml up -d db
docker compose --env-file .env.docker -f compose.yaml -f compose.prd.yaml --profile tools run --rm migrate
docker compose --env-file .env.docker -f compose.yaml -f compose.prd.yaml up -d api
```

The migration service must complete successfully before the API is started or updated. Do not use `docker compose down -v` unless deleting the database volume is intentional.

Docker images are the supported production deployment artifact. The Python wheel does not include the Alembic migration directory and is not a standalone production deployment package.

## API overview

The API prefix is configured through `UVICORN_API_VERSION`; the current default is `1`.

| Area | Base path | Purpose |
|---|---|---|
| Health and root | `/api/v{version}/` | Liveness, readiness and welcome response |
| Bootstrap | `/api/v{version}/admin` | Initial administrator creation |
| Authentication | `/api/v{version}/login` | Login, refresh, logout and password recovery |
| Users | `/api/v{version}/user` | User lifecycle, roles, security status and audit |
| Roles | `/api/v{version}/role` | Role lifecycle, permissions and audit |
| Permissions | `/api/v{version}/permission` | Permission lookup and synchronization |

See [Architecture overview](ARCHITECTURE_OVERVIEW.md) for component responsibilities and [Audit system](docs/AUDIT_SYSTEM.md) for historical records and their limitations. The generated OpenAPI schema, when enabled, is the authoritative source for the complete HTTP contract.

## Health checks

- `GET /api/v{version}/health/live` confirms that the application process is responding.
- `GET /api/v{version}/health/ready` checks database connectivity and whether the database migration heads match the application migration heads.
- `GET /api/v{version}/health` is retained as a backward-compatible alias for liveness.

Readiness returns HTTP `503` when a required dependency or migration check fails. The response intentionally avoids exposing infrastructure details.

## Quality checks

```bash
python -m ruff check .
python -m ruff format --check .
python -m pytest -v
```

Coverage:

```bash
python -m pytest --cov=app --cov-report=term-missing
```

The CI workflow runs formatting, linting and automated tests. PostgreSQL-specific behavior must be validated against PostgreSQL; SQLite is not a substitute for PostgreSQL transaction semantics.

## Configuration and operations

- Application variables and defaults: `.env.example` and `app/config.py`.
- Docker variables: `.env.docker.example`.
- Deployment security checklist: [Production hardening](docs/PRODUCTION_HARDENING.md).
- Development status and planned work: [Roadmap](docs/development/roadmap.md).
- Non-functional testing reference: [Non-functional requirements](docs/requirements/non-functional.md).

Never commit `.env` files, credentials, signing keys, password-reset tokens or production data.

## Contributing

Read [CONTRIBUTING.md](CONTRIBUTING.md) before proposing changes. Coding-agent instructions are in [AGENTS.md](AGENTS.md).

## Security

To report a vulnerability, follow [SECURITY.md](SECURITY.md). Do not disclose suspected vulnerabilities in public issue trackers before maintainers have had an opportunity to assess them.

## DEVELOPERS

> _[Gadelha TI](https://github.com/gadelhati)_ - *Research Software Engineer · Software Architect · Lead Developer*

## License

This project is distributed under the MIT License. See [LICENSE.md](LICENSE.md).
