# Architecture Overview

Python CRUD is a FastAPI application providing authentication, authorization,
and user and role management. It uses a layered design to separate HTTP
handling, business rules, and persistence.

## Application structure

| Path | Responsibility |
|---|---|
| `app/main.py` | Application creation, lifespan, middleware, exception handlers, and router registration |
| `app/routers/` | Versioned HTTP routes for health, bootstrap, authentication, users, roles, permissions, and audit |
| `app/schemas/` | Pydantic request, response, and audit schemas |
| `app/services/` | Business logic, authentication, tokens, password recovery, and audit events |
| `app/repositories/` | Database access and reusable persistence operations |
| `app/models/` | SQLAlchemy models, relationships, and audit records |
| `app/dependencies.py` | Database sessions and authentication and authorization dependencies |
| `app/config.py` | Validated settings loaded from the environment or `.env` |
| `app/rate_limit.py` | Shared SlowAPI limiter configuration |
| `app/enum/`, `app/validations/` | Permission actions and domain validation |
| `alembic/` | Database migration scripts |
| `tests/` | Automated tests |

## Request and startup flow

1. `app/main.py` creates the FastAPI application and registers the API router.
   `app/routers/api.py` groups routes under `/api/v{settings.api_version}`.
2. FastAPI validates request data with schemas and resolves dependencies,
   including database sessions and, where required, authentication and permissions.
3. Routers call services, which apply business rules and use repositories and
   SQLAlchemy models for persistence. Database sessions commit on success and
   roll back on errors.
4. Responses are returned through the route's declared schemas or exception
   handlers.

At startup, the application synchronizes permissions with
`EnumPermissionAction` and purges expired tokens. Database schema changes are
managed separately with Alembic; apply migrations before starting the API.
The health endpoint is a lightweight liveness check, not a database readiness
check.

## Cross-cutting concerns

- **Security:** JWT access and refresh tokens, token revocation and rotation,
  account lockout, and role-based permissions protect applicable routes.
  Audit endpoints are restricted to administrators.
- **Rate limiting:** SlowAPI limits sensitive endpoints. The default in-memory
  store is process-local; use Redis to share rate-limit state across instances.
- **Persistence and audit:** SQLAlchemy supports SQLite and PostgreSQL. The
  application supports soft deletion and optimistic locking, and records
  historical ORM changes to users, roles, permissions, and assignments.
  Direct SQL and bulk updates are not audited.
- **Configuration:** `pydantic-settings` reads `UVICORN_`-prefixed settings.
  JWT signing secrets are required, must be distinct, and must each contain at
  least 32 characters.

## Technologies and deployment

The project supports Python `>=3.12,<3.16` and uses FastAPI, Pydantic,
SQLAlchemy, Alembic, SlowAPI, and Uvicorn. Dependencies are declared in
`pyproject.toml`; pytest and Ruff support testing and quality checks.

Docker images are the supported production deployment artifacts. The API and
the dedicated migration service use the same application image; migrations
must run before starting or updating the API.

See [README.md](README.md) for setup, configuration, endpoints, and deployment,
[docs/AUDIT_SYSTEM.md](docs/AUDIT_SYSTEM.md) for audit details, and
[SECURITY.md](SECURITY.md) for security practices and vulnerability reporting.
