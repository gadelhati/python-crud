# Security policy

## Supported versions

Security fixes are developed against the current default branch. If a release or maintained branch is explicitly designated by the project, its support status should be documented here.

## Reporting a vulnerability

Do not report suspected vulnerabilities through public issues or discussions.

Use GitHub's private vulnerability reporting feature for this repository, when available. Include:

- A concise description of the vulnerability.
- Affected component, endpoint or configuration.
- Preconditions and impact.
- Reproduction steps or a proof of concept that does not access third-party data.
- Suggested mitigation, if known.

Do not include real credentials, personal data or production secrets in a report.

If private reporting is unavailable, contact the repository maintainer privately through a verified channel listed in the maintainer's GitHub profile. Avoid public disclosure until a coordinated response has been agreed.

## Application security controls

The implementation includes the following security-related mechanisms:

- JWT access and refresh tokens with separate signing secrets.
- Refresh-token rotation and database-backed revocation.
- Account lockout after repeated failed login attempts.
- Password-reset tokens with limited validity and one-time use.
- RBAC enforcement for protected operations.
- Configurable CORS.
- Rate limiting for sensitive endpoints.
- Centralized error responses that avoid returning internal stack traces.
- Historical audit records for ORM-managed changes to supported entities and relationships.
- Readiness checks for database connectivity and migration alignment.

The presence of a mechanism does not by itself establish that a deployment is secure. Values, proxy trust, network exposure, secrets, database permissions and operational controls must be configured for the target environment.

## Deployment requirements

- Use unique, high-entropy access-token and refresh-token secrets; they must differ.
- Store secrets outside the repository and restrict access to them.
- Use HTTPS for external traffic.
- Restrict direct access to the application and database ports.
- Use a dedicated database account with only the privileges required by the application.
- Keep database backups and periodically test restoration.
- Disable or restrict interactive API documentation where operational policy requires it.
- Use a shared rate-limit backend when multiple API instances must enforce a common limit.
- Do not trust forwarded client-IP headers unless they originate from explicitly trusted proxies.
- Do not expose passwords, hashes, tokens, reset links or credentials in logs or audit responses.

See [Production hardening](docs/PRODUCTION_HARDENING.md) for the deployment checklist.

## Audit limitations

Audit records are created for ORM-managed changes to supported entities and relationships. Raw SQL and bulk updates that bypass ORM events are not captured. The audit tables are not protected against a database administrator or direct database modification. Define independent access controls, retention, backup and tamper-detection measures where required.

Historical records created by older versions may contain fields that are no longer included in new snapshots. The API history endpoints do not return password fields; legacy data should nevertheless be assessed and remediated according to the deployment's data-handling policy.

## Disclosure and response

The maintainer should acknowledge a private report, assess severity and affected versions, prepare a fix or mitigation, and coordinate disclosure with the reporter. Do not promise a fixed response time unless the project publishes a service-level commitment.
