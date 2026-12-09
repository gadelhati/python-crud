# Security Policy

## Reporting a vulnerability

Please do not disclose vulnerabilities through public issues, pull requests,
or discussions. If private vulnerability reporting is enabled, use the
repository's [security advisories page](https://github.com/gadelhati/python-crud/security/advisories)
and select **Report a vulnerability**. If that option is unavailable, contact
the [repository owner](https://github.com/gadelhati) through an available
private channel before sharing sensitive details.

Include a description of the issue, affected versions or configuration,
steps to reproduce, and potential impact. Do not include production credentials,
tokens, or personal data. Coordinate disclosure with the maintainers.

## Security controls

- Authentication uses signed JWT access and refresh tokens, with refresh
  rotation and database-backed revocation. Protected routes validate the
  account and its session version.
- Authorization uses roles and permissions; audit endpoints are restricted to
  administrators.
- Passwords are hashed with PBKDF2-HMAC-SHA256 and random salts. Login lockout
  and rate limits help mitigate abuse. Password reset requests return a generic
  response.
- Sensitive endpoints use SlowAPI rate limits. The default in-memory storage
  is process-local; configure shared storage such as Redis for deployments with
  multiple API instances.
- ORM changes to users, roles, permissions, and assignments create historical
  audit records. Direct SQL and bulk updates are not audited; see
  [audit documentation](docs/AUDIT_SYSTEM.md) for limitations.

## Deployment and configuration

- Set strong, distinct `UVICORN_JWT_SECRET_KEY` and
  `UVICORN_JWT_REFRESH_SECRET_KEY` values, each at least 32 characters.
  Store secrets in environment variables or a secrets manager; do not commit
  `.env` files or credentials.
- Use HTTPS for external traffic and password reset links. Restrict CORS origins
  and database access to what the deployment requires.
- Configure SMTP securely for password recovery. SMTP authentication requires
  SSL/TLS or STARTTLS.
- Protect or disable API documentation in production as appropriate, and
  review administrator bootstrap access.
- Avoid logging passwords, tokens, reset links, and other secrets. Review
  [PRODUCTION_HARDENING.md](PRODUCTION_HARDENING.md) for the deployment checklist.

## Dependency and quality checks

Dependencies and supported Python versions are declared in
[pyproject.toml](pyproject.toml). Install the development dependencies as
described in [CONTRIBUTING.md](CONTRIBUTING.md), then run:

```bash
python -m pip_audit
python -m ruff check .
python -m ruff format --check .
python -m pytest -v
```

The CI workflow also scans container images with Trivy. Review and update
dependencies and images regularly, and investigate reported vulnerabilities.
