<div align="center">

# _Python CRUD_

[![GitHub stars](https://img.shields.io/github/stars/gadelhati/python-crud?style=social)](https://github.com/gadelhati/python-crud)
[![GitHub forks](https://img.shields.io/github/forks/gadelhati/python-crud?style=social)](https://github.com/gadelhati/python-crud/fork)
[![GitHub watchers](https://img.shields.io/github/watchers/gadelhati/python-crud?style=social)](https://github.com/gadelhati/python-crud)

[![CI](https://github.com/gadelhati/python-crud/actions/workflows/ci.yml/badge.svg)](https://github.com/gadelhati/python-crud/actions/workflows/ci.yml)
[![codecov](https://codecov.io/gh/gadelhati/python-crud/branch/main/graph/badge.svg)](https://codecov.io/gh/gadelhati/python-crud)
[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](https://github.com/gadelhati/python-crud/blob/main/LICENSE.md)

</div>

Production-ready FastAPI core boilerplate featuring **JWT Authentication**, **Refresh Token Rotation & Blacklist**, **Granular RBAC (Roles & Permissions)**, **Brute-Force Lockout**, **Distributed Rate Limiting**, **Audit Trails**, **Soft Delete**, and **Optimistic Concurrency Control**.

Designed as a foundational platform to plug in modular Python services and microservices under a unified authentication and authorization layer.

## Project Structure

```text
python-crud/
├── alembic/                  # Database migrations
├── app/
│   ├── enums/                # Permission and domain enums
│   ├── models/               # SQLAlchemy ORM models
│   ├── repositories/         # Data access layer with soft-delete support
│   ├── routers/              # FastAPI route handlers (admin, auth, base, user, role, permission)
│   │   ├── admin.py          # Initial administrator bootstrap endpoints
│   │   ├── auth.py           # Authentication and password recovery
│   │   ├── base.py           # Root and health endpoints
│   │   ├── permission.py     # Permission endpoints
│   │   ├── role.py           # Role management endpoints
│   │   ├── user.py           # User management endpoints
│   │   └── api.py             # API router aggregation
│   ├── schemas/              # Pydantic request/response and audit schemas
│   ├── services/             # Business logic, password hashing, JWT, and audit services
│   ├── config.py             # Pydantic Settings configuration (UVICORN_ prefix)
│   ├── database.py           # Engine and SessionLocal setup
│   ├── dependencies.py       # Auth, RBAC, and DB session dependencies
│   ├── main.py               # FastAPI app initialization, lifespan, and exception handlers
│   └── rate_limit.py         # SlowAPI Limiter instance
├── tests/                    # Pytest test suite
├── .env.example              # Environment variable template
├── AGENTS.md                 # AI and contributor coding guidelines
├── CONTRIBUTING.md           # Contribution workflow and standards
└── pyproject.toml            # Dependencies and Ruff configuration
```

## Distribution & Deployment

The project uses **Docker images as its official distribution and deployment artifacts**.

The production Docker image includes:
- The Python application and its runtime dependencies.
- Alembic migration scripts (`alembic/`).
- Alembic configuration (`alembic.ini`).

Database migrations are executed using the dedicated Docker Compose migration service before starting or updating the API.

The Python wheel is not an independent deployment artifact. It packages the application code and its configured package data, but does not include the Alembic migration directory or its root configuration file.

Direct wheel-based deployment is therefore not a supported production deployment method.

## Tech Stack

![Python](https://img.shields.io/badge/Python-3.12–3.15-suportado-blue.svg)
![FastAPI](https://img.shields.io/badge/FastAPI-0.115-009688?logo=fastapi)
![SQLite](https://img.shields.io/badge/SQLite-3.54.1-blue?logo=sqlite&logoColor=white)
![PostgreSQL](https://img.shields.io/badge/PostgreSQL-17.12-blue?logo=postgresql)

---

## Key Features

- **Authentication & Token Security:**
  - PBKDF2-HMAC-SHA256 password hashing with random salts.
  - Access and refresh JWT tokens with `jti` tracking, database-backed token blacklisting, automatic token rotation on refresh, and immediate rejection of deactivated accounts.
  - Account lockout after consecutive failed login attempts, with a 60-minute lockout period and administrative unlock support. Invalid credentials, including attempts on locked accounts, return a generic `401 Unauthorized` response.
- **Rate Limiting (`SlowAPI`):**
  - Configurable storage backend: in-memory (`memory://`) by default or Redis (`redis://...`).
  - The in-memory backend is process-local and is not shared across multiple API instances.
  - Configurable limits on login, token refresh, initial administrator creation, and password reset endpoints.
  - Rate-limited requests return `429 Too Many Requests`.
- **RBAC & Unified Audit Trails:**
  - Granular permission synchronization (`EnumPermissionAction`) across users, roles, and permissions.
  - Standardized audit endpoints (`GET /api/v{settings.api_version}/user/audit`, `GET /api/v{settings.api_version}/user/audit/{id}`, `GET /api/v{settings.api_version}/role/audit`, `GET /api/v{settings.api_version}/role/audit/{id}`, `GET /api/v{settings.api_version}/permission/audit`, `GET /api/v{settings.api_version}/permission/audit/{id}`) restricted to administrators (`AdminUser`), exposing `created_by`, `updated_by`, `deleted_by`, `deleted_at`, and `version_id` (including soft-deleted records).
  - ORM changes to users, roles, permissions, and their assignments create transactional historical records, retained after hard deletion. Direct SQL and bulk updates are not audited.
- **Data Layer & Concurrency:**
  - Generic repository and service patterns (`ServiceBase` with `get_audit` and `list_audit`) built on SQLAlchemy 2.0.
  - Alembic database migrations supporting SQLite and PostgreSQL.
  - Soft delete, restore, hard delete, and optimistic locking (`version_id`).

## Endpoints

### Public & Bootstrap
- `GET /api/v{settings.api_version}/` — Root welcome response
- `GET /api/v{settings.api_version}/health` — Lightweight health check
- `POST /api/v{settings.api_version}/admin/init/create-first-user` — Bootstrap initial administrator account (rate-limited)

### Authentication
- `POST /api/v{settings.api_version}/login` — Authenticate and issue access and refresh tokens (rate-limited)
- `POST /api/v{settings.api_version}/login/refresh` — Rotate refresh token and issue a new token pair (rate-limited)
- `POST /api/v{settings.api_version}/login/logout` — Revoke refresh token (requires access token)
- `POST /api/v{settings.api_version}/login/password-reset/request` — Request a password reset link (rate-limited, returns a generic response)
- `POST /api/v{settings.api_version}/login/password-reset/confirm` — Confirm password reset using the reset token (rate-limited)

### Users
- `GET /api/v{settings.api_version}/user` — List users
- `POST /api/v{settings.api_version}/user` — Create user
- `GET /api/v{settings.api_version}/user/{user_id}` — Get user
- `PUT /api/v{settings.api_version}/user/{user_id}` — Update user
- `DELETE /api/v{settings.api_version}/user/{user_id}` — Soft delete user
- `DELETE /api/v{settings.api_version}/user/{user_id}/hard` — Permanently delete user
- `PATCH /api/v{settings.api_version}/user/{user_id}/restore` — Restore soft-deleted user
- `GET /api/v{settings.api_version}/user/{user_id}/security` — Get account security status (administrators only)
- `PATCH /api/v{settings.api_version}/user/{user_id}/unlock` — Unlock user account (administrators only)
- `PUT /api/v{settings.api_version}/user/{user_id}/roles` — Update user roles

### Roles
- `GET /api/v{settings.api_version}/role` — List roles
- `POST /api/v{settings.api_version}/role` — Create role
- `GET /api/v{settings.api_version}/role/defaults` — List default roles
- `GET /api/v{settings.api_version}/role/{role_id}` — Get role
- `PUT /api/v{settings.api_version}/role/{role_id}` — Update role
- `PATCH /api/v{settings.api_version}/role/{role_id}/permissions` — Update role permissions
- `DELETE /api/v{settings.api_version}/role/{role_id}` — Soft delete role
- `DELETE /api/v{settings.api_version}/role/{role_id}/hard` — Permanently delete role
- `PATCH /api/v{settings.api_version}/role/{role_id}/restore` — Restore soft-deleted role

### Permissions
Permissions are managed through the application's permission enum and synchronization mechanism. The API exposes read-only operations and synchronization; it does not provide general permission CRUD endpoints.

- `GET /api/v{settings.api_version}/permission` — List permissions
- `GET /api/v{settings.api_version}/permission/by-action/{action}` — Get permissions by action
- `GET /api/v{settings.api_version}/permission/{permission_id}` — Get permission
- `POST /api/v{settings.api_version}/permission/sync` — Synchronize permissions with `EnumPermissionAction` (administrators only)

### Audit Endpoints (Administrators only)
- `GET /api/v{settings.api_version}/user/audit` and `GET /user/audit/{user_id}`
- `GET /api/v{settings.api_version}/role/audit` and `GET /role/audit/{role_id}`
- `GET /api/v{settings.api_version}/permission/audit` and `GET /permission/audit/{permission_id}`
Audit list endpoints support pagination through `page` and `limit` query parameters.

The endpoints above expose current-state metadata. Historical versions are available at:

- `GET /api/v{settings.api_version}/user/audit/{user_id}/history`
- `GET /api/v{settings.api_version}/user/audit/{user_id}/roles/history`
- `GET /api/v{settings.api_version}/role/audit/{role_id}/history`
- `GET /api/v{settings.api_version}/role/audit/{role_id}/permissions/history`
- `GET /api/v{settings.api_version}/permission/audit/{permission_id}/history`

History endpoints support `page` and `limit`. New snapshots do not contain password hashes.
See [audit documentation](docs/AUDIT_SYSTEM.md) for retention and migration limitations.

## Configuration

Copy `.env.example` to `.env` and configure the environment variables:

### _Windows PowerShell_
```powershell
Copy-Item .env.example .env
```

### _Linux / macOS_
```bash
cp .env.example .env
```

| Variable | Default | Description |
| :--- | :--- | :--- |
| `UVICORN_HOST` | `127.0.0.1` | Server bind host |
| `UVICORN_PORT` | `9000` | Server bind port |
| `UVICORN_ROOT_PATH` | `""` | ASGI root path |
| `UVICORN_RELOAD` | `false` | Enable auto-reload |
| `UVICORN_JWT_SECRET_KEY` | *(required)* | Secret key for signing access tokens (minimum 32 characters) |
| `UVICORN_JWT_ACCESS_TOKEN_EXPIRE_MINUTES` | `30` | Access token lifetime in minutes |
| `UVICORN_JWT_REFRESH_SECRET_KEY` | *(required)* | Separate secret key for signing refresh tokens (minimum 32 characters; must differ from the access token secret) |
| `UVICORN_JWT_REFRESH_TOKEN_EXPIRE_MINUTES` | `10080` | Refresh token lifetime in minutes |
| `UVICORN_DATABASE_URL` | *(required)* | SQLAlchemy database connection URL |
| `UVICORN_RATE_LIMIT_STORAGE_URI` | `memory://` | SlowAPI storage backend (`memory://` or `redis://...`) |
| `UVICORN_RATE_LIMIT_LOGIN` | `10/minute` | Rate limit for `POST /api/v{settings.api_version}/login` |
| `UVICORN_RATE_LIMIT_REFRESH` | `10/minute` | Rate limit for `POST /api/v{settings.api_version}/login/refresh` |
| `UVICORN_RATE_LIMIT_BOOTSTRAP` | `3/minute` | Rate limit for `POST /api/v{settings.api_version}/admin/init/create-first-user` |
| `UVICORN_RATE_LIMIT_PASSWORD_RESET` | `3/minute` | Rate limit for password reset request and confirmation |
| `UVICORN_PASSWORD_RESET_TOKEN_EXPIRE_MINUTES` | `30` | Password reset token lifetime in minutes |
| `UVICORN_PASSWORD_RESET_URL` | `null` | Frontend URL used to construct password reset links |
| `UVICORN_SMTP_HOST` | `null` | SMTP server hostname |
| `UVICORN_SMTP_PORT` | `587` | SMTP server port |
| `UVICORN_SMTP_USERNAME` | `null` | SMTP authentication username |
| `UVICORN_SMTP_PASSWORD` | `null` | SMTP authentication password |
| `UVICORN_SMTP_FROM` | `null` | Sender email address |
| `UVICORN_SMTP_USE_SSL` | `false` | Enable implicit SMTP SSL/TLS |
| `UVICORN_SMTP_STARTTLS` | `true` | Enable SMTP STARTTLS |
| `UVICORN_CORS_ALLOW_ORIGINS` | `[]` | Allowed CORS origins |
| `UVICORN_CORS_ALLOW_METHODS` | `GET,POST,PUT,PATCH,DELETE,OPTIONS` | Allowed CORS methods |
| `UVICORN_CORS_ALLOW_HEADERS` | `Authorization,Content-Type` | Allowed CORS headers |
| `UVICORN_CORS_ALLOW_CREDENTIALS` | `false` | Allow credentials in CORS requests |

**Password Reset:** Password recovery requires a configured SMTP host and sender address. SMTP authentication credentials, when configured, must use an encrypted transport (SSL/TLS or STARTTLS).

**Rate Limiting:** The default in-memory backend is suitable for single-process deployments. Use Redis when rate-limit state must be shared across multiple API instances.

## Local Setup & Running

This project requires **Python `>=3.12,<3.16`**.

```bash
# create virtual environment
# Windows PowerShell
py -3.12 -m venv .venv
# Linux / macOS
python3.12 -m venv .venv

# activate virtual environment (*)
# Windows PowerShell
.venv\Scripts\Activate.ps1
# Linux / macOS
source .venv/bin/activate

# update pip and install dependencies
python -m pip install --upgrade pip

# install dependencies
python -m pip install -e ".[dev]"

# apply database migrations from the project root
alembic upgrade head

# run application (*)
python -m app.main
```

Interactive API documentation is available at `http://127.0.0.1:9000/docs`.

## Code Quality (Ruff)

```bash
# automatically formats the code to follow the standard
python -m ruff format .

# auto-fix lint issues
python -m ruff check --fix .

# verify formatting and linting (CI checks)
python -m ruff format --check .

# identifies linting issues and potential code errors
python -m ruff check .
```

## Running Tests

```bash
# run tests with verbose output
python -m pytest -v

# run tests with terminal coverage report
python -m pytest --cov=app --cov-report=term-missing

# generate HTML coverage report in /htmlcov/index.html
python -m pytest --cov=app --cov-report=html
```

## Docker

Docker Compose supports separate configurations for development and production.

**Deployment model:** Docker is the official deployment method for this project. The API and migration service use the same application image, ensuring that the migration scripts and Alembic configuration are available during deployment.
Database migrations must be executed through the dedicated `migrate` service before starting or updating the API.

Copy the Docker environment template:

```bash
cp .env.docker.example .env.docker
```

Configure the PostgreSQL credentials and application secrets in `.env.docker`.

**Important:** Always use `--env-file .env.docker` because the file provides variables for Compose interpolation as well as container configuration.

### Development

```bash
# Start database
docker compose --env-file .env.docker -f compose.yaml -f compose.dev.yaml up -d db

# Apply database migrations
docker compose --env-file .env.docker -f compose.yaml -f compose.dev.yaml --profile tools run --rm migrate

# Start API
docker compose --env-file .env.docker -f compose.yaml -f compose.dev.yaml up -d --build api

# View logs
docker compose --env-file .env.docker -f compose.yaml -f compose.dev.yaml logs -f api
```

### Production

```bash
# Validate configuration
docker compose --env-file .env.docker -f compose.yaml -f compose.prd.yaml config

# Start database
docker compose --env-file .env.docker -f compose.yaml -f compose.prd.yaml up -d db

# Apply database migrations
docker compose --env-file .env.docker -f compose.yaml -f compose.prd.yaml --profile tools run --rm migrate

# Start API
docker compose --env-file .env.docker -f compose.yaml -f compose.prd.yaml up -d api
```

### Stop services

```bash
docker compose --env-file .env.docker -f compose.yaml -f compose.dev.yaml down
```

Use `compose.prd.yaml` instead of `compose.dev.yaml` when stopping production services.

**Note:** Database data is persisted in the `postgres_data` Docker volume. Do not use `down -v` unless database deletion is intentional.

## DEVELOPERS

### Contributors
> _[Gadelha TI](https://github.com/gadelhati)_ - *Research Software Engineer · Software Architect · Lead Developer*

## LICENSE

This project is licensed under the __MIT License__ — see the [LICENSE.md](LICENSE.md) file for details.

<div align="center">

__⭐ Did you like the project? Leave a star! ⭐__

[![GitHub stars](https://img.shields.io/github/stars/gadelhati/python-crud?style=social)](https://github.com/gadelhati/python-crud)
[![GitHub forks](https://img.shields.io/github/forks/gadelhati/python-crud?style=social)](https://github.com/gadelhati/python-crud/fork)
[![GitHub watchers](https://img.shields.io/github/watchers/gadelhati/python-crud?style=social)](https://github.com/gadelhati/python-crud)

__Made by [gadelhati](https://github.com/gadelhati)__

</div>
