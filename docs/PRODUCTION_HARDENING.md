# Production hardening

This checklist covers application-specific deployment controls. Operating-system, host firewall, reverse-proxy and Docker Engine hardening are responsibilities of the target infrastructure baseline.

## Application configuration

- [ ] Run with production settings and automatic reload disabled.
- [ ] Keep secrets outside the repository and container image.
- [ ] Use independent, high-entropy JWT access and refresh secrets.
- [ ] Restrict read permissions on environment files.
- [ ] Disable or restrict Swagger, ReDoc and OpenAPI according to operational policy.
- [ ] Ensure error responses do not expose stack traces or internal paths.

## Authentication and authorization

- [ ] Validate JWT signature, expiration, token type and required claims.
- [ ] Verify refresh-token rotation and revocation behavior.
- [ ] Verify session invalidation after password reset and account deactivation.
- [ ] Apply least privilege to users, roles and permissions.
- [ ] Verify authorization on every protected backend operation.
- [ ] Protect the initial-administrator bootstrap process.
- [ ] Keep password-reset responses generic to reduce account enumeration.
- [ ] Do not log passwords, JWTs, reset tokens or reset URLs.

## Network and proxy

- [ ] Use HTTPS for all external traffic.
- [ ] Restrict direct access to the application process.
- [ ] Configure CORS with explicit trusted origins.
- [ ] Trust forwarded headers only from explicitly configured reverse proxies.
- [ ] Restrict inbound ports to the approved network path.
- [ ] Configure request-size and timeout limits at the appropriate proxy or application boundary.

TLS termination, firewall policy and security headers should follow the infrastructure baseline. Add application-level controls only where responsibility is explicitly assigned to this service.

## Database

- [ ] Use PostgreSQL for production.
- [ ] Use a dedicated database role with least privilege.
- [ ] Restrict database connections to authorized application and operations hosts.
- [ ] Do not expose PostgreSQL publicly.
- [ ] Apply schema changes through reviewed Alembic migrations.
- [ ] Back up the database before high-risk migrations.
- [ ] Test backup restoration periodically.
- [ ] Protect audit records with appropriate database permissions and retention controls.

## Containers

- [ ] Use pinned image versions or digests as required by the release process.
- [ ] Run the application as a non-root user.
- [ ] Do not use privileged containers.
- [ ] Do not bake secrets into image layers.
- [ ] Publish only required ports.
- [ ] Keep database services on private container networks.
- [ ] Scan base images and application dependencies.
- [ ] Set resource limits according to the deployment environment.

## Health, logging and monitoring

- [ ] Use `/health/live` for process liveness.
- [ ] Use `/health/ready` for database and migration readiness.
- [ ] Configure orchestrator traffic checks against readiness.
- [ ] Monitor availability, HTTP error rates, latency, database connectivity and mail delivery failures.
- [ ] Ensure logs contain enough context for diagnosis without sensitive payloads.
- [ ] Protect logs and audit data against unauthorized access and deletion.

## Release checks

```bash
python -m ruff check .
python -m ruff format --check .
python -m pytest -v
```

Also verify the PostgreSQL migration path, container health behavior, dependency vulnerability reports and secret scanning. Record which checks were actually executed.

## Infrastructure boundary

The project assumes a hardened deployment environment. Host operating-system configuration, reverse-proxy TLS policy, firewall rules, Docker Engine configuration and backup platform should be managed through the organization's infrastructure baseline, not duplicated inconsistently in this application document.
