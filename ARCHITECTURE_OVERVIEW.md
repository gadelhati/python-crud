# Architecture overview

## 1. Purpose

Python CRUD is a modular HTTP backend built with FastAPI. It centralizes common application capabilities—identity, authorization, persistence, auditing and operational checks—so that domain-specific services can be added without duplicating foundational mechanisms.

The architecture uses explicit layers. HTTP handling, business rules and persistence are kept separate to make responsibilities testable and changes easier to review.

## 2. Runtime composition

```mermaid
flowchart TD
    Client[HTTP client] --> API[FastAPI application]
    API --> MW[CORS middleware]
    MW --> Router[Versioned API router]
    Router --> Dependencies[Authentication and authorization dependencies]
    Router --> Services[Application services]
    Services --> Repositories[Repositories]
    Repositories --> ORM[SQLAlchemy models]
    ORM --> DB[(PostgreSQL)]
    API --> Handlers[Centralized exception handlers]
    API --> Health[Health endpoints]
    Services --> Audit[Audit event recording]
    Audit --> DB
    Migrations[Alembic] --> DB
```

The diagram describes logical responsibilities, not a strict call sequence for every endpoint. Exception handlers and middleware wrap request processing.

## 3. Application entry point

`app/main.py` creates the FastAPI application, configures its lifespan, registers middleware and exception handlers, and includes the API router.

During startup, the application synchronizes permission records with the permission-action enum and removes expired token records. Startup fails if this synchronization cannot complete, rather than silently running with incomplete authorization data.

Database schema creation and evolution are managed by Alembic. The application does not use `create_all()` as a substitute for migrations.

## 4. API composition and versioning

`app/routers/api.py` composes the routers under `/api/v{settings.api_version}`. The version is provided by application settings, whose environment prefix is `UVICORN_`.

The router modules are organized by responsibility:

| Module | Responsibility |
|---|---|
| `admin.py` | Initial administrator bootstrap |
| `auth.py` | Login, token refresh, logout and password recovery |
| `base.py` | Root response and health checks |
| `user.py` | User operations and user audit queries |
| `role.py` | Role operations and role audit queries |
| `permission.py` | Permission lookup, synchronization and audit queries |

The OpenAPI schema, when enabled, defines the detailed request and response contract.

## 5. Application layers

### Routers

Routers translate HTTP requests into application operations. They handle path and query parameters, request schemas, response schemas and HTTP-level concerns. Business rules should not be duplicated across route handlers.

### Dependencies

`app/dependencies.py` provides reusable request dependencies, including database sessions and authentication/authorization context. Protected operations must enforce authorization on the server, regardless of any client-side restrictions.

### Services

Services implement use cases and business rules. They coordinate repositories, validate domain constraints and manage application-level operations such as authentication, token lifecycle, password recovery, permissions and auditing.

### Repositories

Repositories encapsulate SQLAlchemy persistence operations. They provide a consistent place for entity retrieval, filtering, soft-delete behavior and database-specific handling.

### Models and schemas

`app/models/` contains persistence mappings. `app/schemas/` contains validated API input and output structures. Persistence models should not be exposed directly as public API contracts.

### Exception handlers

`app/handlers/exceptions.py` maps service errors, HTTP errors, request validation failures, rate-limit violations and unexpected exceptions to a consistent response structure. Unexpected failures are logged without returning stack traces to clients.

## 6. Persistence and transaction boundaries

SQLAlchemy manages database access. Alembic manages schema versions.

Operations that modify related data should use a transaction so that either all required changes commit or none do. Historical audit events for ORM-managed entity changes are recorded in the same transaction as the corresponding change. A rollback therefore also rolls back its audit records.

The supported production database is PostgreSQL. SQLite is useful for selected isolated tests, but database-specific behavior—especially locking, constraints and transaction semantics—must be tested with PostgreSQL.

## 7. Identity and authorization

Authentication uses JWT access and refresh tokens signed with separate secrets. Refresh tokens are rotated and tracked so that revoked or reused refresh tokens can be rejected. Account security state and `auth_version` support invalidation of previously issued sessions.

Authorization uses role-based access control (RBAC). Roles aggregate granular permissions; permission actions are defined by the application's enum and synchronized during startup. Administrative operations and audit endpoints require the appropriate server-side authorization.

The bootstrap endpoint exists to create the first administrator when no administrator has yet been established. Its exposure and availability must be considered explicitly during deployment.

## 8. Historical auditing

Changes to users, roles, permissions and their many-to-many assignments are captured in historical tables through ORM events. A central `entity_aud` record identifies the entity type, operation and actor where available. Entity-specific audit rows store the corresponding historical state.

Audit records are committed atomically with the originating ORM operation and remain after permanent deletion of the original entity. Direct SQL and bulk operations that bypass ORM events are not captured. The audit store is not tamper-proof against direct database modification.

See [Audit system](docs/AUDIT_SYSTEM.md) for the data model, query endpoints, migration behavior and limitations.

## 9. Health and operational behavior

The liveness endpoint reports whether the process responds. The readiness endpoint verifies database connectivity and migration alignment before the instance receives traffic. These checks answer different operational questions and should not be treated as interchangeable.

Rate limiting uses SlowAPI. The default `memory://` storage is process-local; it does not coordinate limits across multiple application instances. A shared backend such as Redis is required if distributed rate-limit state becomes an operational requirement.

## 10. Deployment model

Docker images are the supported production deployment artifact. Docker Compose defines the API, database and migration workflow. The migration service runs Alembic using the same application image before the API is started or updated.

TLS termination, host firewall, operating-system hardening and Docker Engine hardening belong to the deployment infrastructure. The application should be deployed behind the approved network boundary and should not expose its database publicly.

## 11. Architectural constraints

- Keep HTTP concerns in routers and business rules in services.
- Keep database access in repositories or explicit persistence services.
- Use Pydantic schemas for external contracts.
- Use Alembic for schema changes.
- Keep audit events in the same transaction as the ORM operation they describe.
- Do not claim complete audit coverage for raw SQL or bulk updates.
- Do not assume in-memory rate limiting is shared between instances.
- Validate PostgreSQL behavior against PostgreSQL.
- Do not introduce abstractions without a concrete maintenance or correctness benefit.
