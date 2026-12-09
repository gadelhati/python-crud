# Development roadmap

This document tracks known development work. It is not a statement that planned items are already implemented. Update status only after implementation and relevant validation.

## In development

### Security and request identity

- [ ] **SEC-02 — Validate client IP handling behind reverse proxies.**
  - Review `X-Forwarded-For` handling.
  - Configure trusted proxies explicitly.
  - Do not trust arbitrary forwarded headers.

### Code quality

- [ ] Evaluate static type checking for services, repositories and schemas.
- [ ] Consider local pre-commit hooks for checks already enforced by CI.

## Operational improvements

- [ ] **OPS-01 — Define cleanup for expired security records.**
  - Review retention and cleanup of expired revoked tokens and consumed password-reset records.
  - Define scheduling, observability and failure handling before implementation.

- [ ] Revisit rate-limit configuration if the supported deployment model changes.
  - The current in-memory backend is process-local.
  - A shared backend is required for consistent limits across multiple instances.

## In concept

- [ ] **MFA:** evaluate TOTP enrollment, verification, recovery codes and device lifecycle.
- [ ] **Audit integrity:** evaluate protections against direct database modification and define retention requirements.
- [ ] **Bootstrap lifecycle:** review operational controls for the first-administrator endpoint in each deployment model.

## Completed

- [x] PostgreSQL-backed CI validation and explicit database backend checks.
- [x] Access and refresh token revocation on logout.
- [x] N+1 query improvements in user listing.
- [x] Review of migration behavior and destructive downgrade safeguards.
- [x] Separate required refresh-token secret.
- [x] `auth_version` validation for session invalidation.
- [x] RBAC delegation checks for soft-deleted roles.
- [x] Password-reset token persistence and validation.
- [x] Liveness and readiness endpoints with database and migration checks.

## Maintenance rule

Every roadmap item should describe an observable outcome, not a vague aspiration. Remove completed items only when their implementation and validation are reflected in the code, tests and release history. Reassess items when architecture or operational requirements change.
