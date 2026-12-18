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
- Self-registration and single-use email confirmation before authentication.
- Refresh-token rotation and database-backed revocation.
- Account lockout after repeated failed login attempts.
- Password recovery through time-limited tokens and optional SMTP delivery.
- Role-based access control (RBAC) with granular permissions.
- Custody-item CRUD with cumulative `viewer < operator < verifier < reviewer < admin` roles.
- Item workflow from `draft` to `done`, `verified` and `reviewed`, with optimistic locking.
- Soft deletion, restoration and permanent deletion.
- Optimistic concurrency control for versioned entities.
- Historical audit records for users, roles, permissions, assignments and item transitions.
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
| Registration | `/api/v{version}/registration` | Self-registration and email confirmation |
| Users | `/api/v{version}/user` | User lifecycle, roles, security status and audit |
| Roles | `/api/v{version}/role` | Role lifecycle, permissions and audit |
| Permissions | `/api/v{version}/permission` | Permission lookup and synchronization |
| Items | `/api/v{version}/item` | Custody-item CRUD, workflow transitions and audit |

### Item custody workflow

Items require a `name` and are created in `draft`. The `operator` can create and edit items and
mark them `done` with `do:item`; the `verifier` inherits those capabilities and can advance
`done` items to `verified` with `verify:item`; the `reviewer` inherits both lower roles and can
advance `verified` items to `reviewed` with `review:item`. A `reviewed` item cannot be edited.
Editing an item before review resets it to `draft`. Each transition requires the current
`version_id` and is recorded in the item audit history. The `viewer` can read items, and `admin`
retains automatic access.

The transition endpoints are `POST /item/{item_id}/done`, `POST /item/{item_id}/verify` and
`POST /item/{item_id}/review`. Item audit endpoints are restricted to administrators.

### Listing users, roles, permissions and items

The `GET` collection endpoints above retain the paginated response (`items`, `total`, `page`,
`limit`, `total_pages`, `has_next`, `has_prev`). Use `page` (default 1), `limit` (default 20,
maximum 100), `sort_by` (default `created_at`) and `sort_order` (`asc` or `desc`, default `desc`).
Equal sort values are ordered by `id` in the same direction. Deleted records are excluded.
Filters are combined with AND; text filters match substrings case-insensitively and treat
`%` and `_` literally. Case handling depends on the database and its locale; SQLite's
default case conversion is limited for non-ASCII text. Boolean, action and resource filters are
exact.

| Collection | Filters | Additional sort fields |
|---|---|---|
| Users | `username`, `email`, `name`, `is_active`, `is_verified` | `username`, `email`, `is_active`, `is_verified` |
| Roles | `name`, `description`, `is_default`, `is_system` | `name`, `is_default`, `is_system` |
| Permissions | `name`, `description`, `resource`, `action` | `name`, `resource`, `action` |
| Items | `name`, `status` | `name`, `status` |

All collections also support sorting by `id`, `created_at` and `updated_at`. Invalid
sort fields or directions return 422. Existing read permissions continue to apply. For example:

```text
GET /api/v1/user?username=ana&is_active=true&sort_by=username&sort_order=asc&page=1&limit=20
```

New entities can reuse `ListQuery` and `BaseRepository`: define an entity-specific query schema,
explicit filter and sort field mappings in its repository, and pass the options to `ServiceBase.list`.
Text filter fields must also be listed in `text_filter_fields`; never include sensitive columns.

See [Architecture overview](ARCHITECTURE_OVERVIEW.md) for component responsibilities and [Audit system](docs/AUDIT_SYSTEM.md) for historical records and their limitations. The generated OpenAPI schema, when enabled, is the authoritative source for the complete HTTP contract.

## Registration and email confirmation

Configure `UVICORN_EMAIL_CONFIRMATION_URL` as an absolute frontend URL and configure
`UVICORN_SMTP_HOST` and `UVICORN_SMTP_FROM` before enabling registration. The frontend receives
the confirmation token as the `token` query parameter and must submit it to the API; no
confirmation page is provided by this backend. Use an HTTPS frontend in production. Tokens
expire after 24 hours by default (`UVICORN_EMAIL_CONFIRMATION_TOKEN_EXPIRE_MINUTES`) and are
single-use. Registration, confirmation and resend are rate limited by
`UVICORN_RATE_LIMIT_EMAIL_CONFIRMATION`; the default in-memory limiter is per process.

1. `POST /api/v1/registration` with `username`, `email`, `name`, and
   `password`. Role fields are rejected. The response is `202`; email delivery is attempted
   after the transaction commits.
2. `POST /api/v1/registration/confirmation/confirm` with `{"token": "..."}` to verify the
   address and assign the `viewer` role. If no `viewer` role exists, it is created with
   `read:user` and `read:role`. Confirmation fails if an existing viewer is deleted or contains
   other permissions; an administrator must correct it before retrying.
3. If delivery fails or the token expires, `POST /api/v1/registration/confirmation/request`
   with `{"email": "..."}` sends a replacement, invalidating the previous token. The response
   is generic for unknown, inactive, deleted or already verified accounts. Delivery failures are
   logged; `202` does not guarantee delivery.

**Upgrade and bootstrap:** existing accounts whose `is_verified` is false, including the first
administrator and administratively created users, cannot log in, refresh or use existing access
tokens until they request and complete confirmation. Existing roles are retained. The bootstrap
does not send confirmation automatically: request it using the endpoint above. Confirming an
account invalidates previous sessions. Changing an email address also requires confirmation of
the new address and invalidates existing sessions and outstanding confirmation tokens.

Apply the Alembic migration before deploying these changes and configure SMTP before asking
existing users to confirm. Back up the database and plan the transition to avoid locking out
administrators. No existing email address is automatically marked as verified.

## Password recovery

Configure `UVICORN_PASSWORD_RESET_URL` for the frontend and the SMTP settings described above.
The backend does not provide the reset page: it must extract `token` from the link and submit it
with `new_password` to `POST /api/v1/login/password-reset/confirm`.

Users can request a link with `POST /api/v1/login/password-reset/request` and their email.
An authenticated administrator can initiate the same flow for a user with
`POST /api/v1/user/{user_id}/password-reset`, without sending or receiving a password or token.
Both requests return a generic `202` for ineligible accounts; SMTP failures are logged and the
response does not guarantee delivery. Requests use `UVICORN_RATE_LIMIT_PASSWORD_RESET`, with a
process-local limit when the in-memory backend is used.

The reset token is single-use and expires after `UVICORN_PASSWORD_RESET_TOKEN_EXPIRE_MINUTES`
(30 minutes by default). A successful reset invalidates existing sessions. Changing the account
email invalidates outstanding reset tokens.

## Health checks

- `GET /api/v{version}/health/live` confirms that the application process is responding.
- `GET /api/v{version}/health/ready` checks database connectivity and whether the database migration heads match the application migration heads.
- `GET /api/v{version}/health` is retained as a backward-compatible alias for liveness.

Readiness returns HTTP `503` when a required dependency or migration check fails. The response intentionally avoids exposing infrastructure details.

## Quality checks

```bash
python -m ruff check .
python -m ruff format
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
