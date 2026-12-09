# Documentation structure

The documentation is intentionally divided by audience and responsibility.

| Document | Purpose |
|---|---|
| `README.md` | Project introduction, quick start and navigation |
| `ARCHITECTURE_OVERVIEW.md` | Architecture, layers, data flow and constraints |
| `AGENTS.md` | Operational instructions for coding agents |
| `CONTRIBUTING.md` | Contributor workflow and review expectations |
| `SECURITY.md` | Vulnerability reporting and application security policy |
| `CODE_OF_CONDUCT.md` | Collaboration expectations |
| `docs/AUDIT_SYSTEM.md` | Audit data model, endpoints and limitations |
| `docs/PRODUCTION_HARDENING.md` | Application-specific deployment checklist |
| `docs/development/roadmap.md` | Explicitly planned and completed work |
| `docs/requirements/non-functional.md` | Non-functional testing reference |

## Editorial rules

- Keep one authoritative location for each subject.
- Link to related documents rather than copying entire sections.
- Distinguish implemented behavior from proposals and requirements.
- Verify claims against code, tests, migrations and configuration.
- Keep examples executable and links relative to the repository root.
- Avoid creating a new document for a single small topic unless it has a distinct audience or lifecycle.

Historical audit reports and exploratory analysis files are source material, not authoritative operational documentation. Their relevant findings should be consolidated into the thematic documents above. Retain source history in Git when it is useful for traceability.
