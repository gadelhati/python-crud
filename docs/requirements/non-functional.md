# Non-functional requirements reference

## Purpose and applicability

This document is a testing and review reference for the backend. It is not a declaration that every target below is currently implemented or contractually guaranteed. Targets must be selected and measured against the deployment context.

## Performance and resource use

- **NFR-PERF-01 — Response time:** define response-time objectives by endpoint class and measure p95 under representative load.
- **NFR-PERF-02 — Throughput:** define expected concurrent users and request rates from actual use cases; validate with load and stress tests.
- **NFR-PERF-03 — Resource use:** monitor CPU, memory, database connections and long-running resource consumption.

## Security and privacy

- **NFR-SEC-01 — Credential storage:** use a password-specific hashing scheme with individual salts and appropriate work factors. Never store plaintext passwords.
- **NFR-SEC-02 — Transport:** protect external traffic with HTTPS and a maintained TLS configuration.
- **NFR-SEC-03 — Authentication:** enforce token signature, expiration, token purpose, revocation and session invalidation.
- **NFR-SEC-04 — Authorization:** enforce least privilege and server-side access checks for every protected operation.
- **NFR-SEC-05 — Input and output safety:** validate external input and avoid exposing internal exceptions or sensitive values.
- **NFR-SEC-06 — Abuse resistance:** apply suitable rate limits to sensitive public endpoints and use shared state when multiple instances require coordinated enforcement.
- **NFR-SEC-07 — Auditability:** capture security-relevant operations without storing credentials or unnecessary sensitive data. Define protection and retention requirements separately.
- **NFR-SEC-08 — Privacy:** minimize personal data and restrict access, retention and disclosure according to applicable policy and law.

## Availability and data integrity

- **NFR-REL-01 — Availability:** define an availability objective and measurement window for the actual service environment.
- **NFR-REL-02 — Transaction integrity:** ensure related writes are atomic and constraints prevent invalid states.
- **NFR-REL-03 — Failure handling:** fail safely on database or dependency errors and return stable, non-sensitive error responses.
- **NFR-REL-04 — Backup and recovery:** define backup frequency, retention, RPO and RTO with the service owner; test restoration rather than relying only on successful backup jobs.
- **NFR-REL-05 — Idempotency:** define retry behavior for operations where duplicate execution could cause harmful effects.
- **NFR-REL-06 — Concurrency:** preserve data integrity under simultaneous updates and detect conflicting writes.

## Scalability

- **NFR-SCALE-01 — Horizontal scaling:** avoid process-local state for capabilities that must be consistent across multiple instances.
- **NFR-SCALE-02 — Shared dependencies:** document shared database, cache, rate-limit and session dependencies before introducing multiple API instances.

## Maintainability and observability

- **NFR-MAINT-01 — Automated tests:** maintain unit, integration, security, concurrency and end-to-end tests appropriate to the behavior.
- **NFR-MAINT-02 — Reproducibility:** isolate test data and external dependencies; make test database selection explicit.
- **NFR-MAINT-03 — Static quality:** run Ruff and the repository's CI checks consistently.
- **NFR-OBS-01 — Operational visibility:** monitor liveness, readiness, latency, error rates, database health and relevant background operations.
- **NFR-OBS-02 — Logging:** provide diagnostic context while excluding secrets, tokens and sensitive request content.

## API interoperability

- **NFR-API-01 — HTTP semantics:** use appropriate methods and status codes.
- **NFR-API-02 — Contract consistency:** validate request and response schemas and maintain consistent error structures.
- **NFR-API-03 — Versioning:** expose a configured API version and document compatibility expectations.

## Validation approach

| Test type | Primary purpose |
|---|---|
| Unit | Isolated rules, validation and service behavior |
| Integration | API, ORM, database and external service interaction |
| Security | Authentication, authorization, abuse resistance and data exposure |
| Concurrency | Simultaneous operations and transaction conflicts |
| End-to-end | Complete user and administrative workflows |
| Performance | Latency, throughput, load and resource behavior |
| Operational | Deployment, health checks, backup and restoration |

## Avoiding arbitrary targets

Do not adopt generic figures such as a fixed number of concurrent users, transactions per second, availability percentage or coverage threshold without an operational basis. Define measurable acceptance criteria from the expected workload, service criticality and available infrastructure.
