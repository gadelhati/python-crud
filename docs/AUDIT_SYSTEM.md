# Historical audit

## Purpose

The audit subsystem records historical changes to users, roles, permissions and their many-to-many assignments. It is intended to support traceability and administrative review.

## Data model

Each audit event has a central row in `entity_aud`, which identifies:

- `entity_type`: the audited entity or relationship type.
- `operation`: the operation represented by the event.
- `actor_id`: the responsible authenticated user when available.
- `revision_id`: UUID linking the central event to its concrete audit row.

The concrete historical state is stored in one of:

- `user_aud`
- `role_aud`
- `permission_aud`
- `user_roles_aud`
- `role_permissions_aud`

The concrete row's `version_id` UUID corresponds to the central `revision_id`. It is distinct from the integer `version` used for optimistic concurrency on the live entity.

## Captured operations

ORM-managed creation, update, soft deletion, restoration and permanent deletion are recorded for supported entities. Relationship assignment and removal are also recorded.

Audit events are written in the same database transaction as the originating ORM change. If that transaction rolls back, the audit event rolls back as well. A successful API response is sent only after the transaction has been committed by the request flow.

The history remains available after permanent deletion of the original entity because the historical tables do not depend on a live foreign-key reference to that entity.

## Sensitive information

New user audit snapshots do not store passwords or password hashes. Historical rows created by earlier implementations may still contain previously captured values. The history API does not return password fields. Existing deployments should assess and remediate legacy records according to their data-handling policy.

## HTTP endpoints

The current API exposes administrative history endpoints:

| Method | Endpoint |
|---|---|
| GET | `/api/v{version}/user/audit/{user_id}/history` |
| GET | `/api/v{version}/user/audit/{user_id}/roles/history` |
| GET | `/api/v{version}/role/audit/{role_id}/history` |
| GET | `/api/v{version}/role/audit/{role_id}/permissions/history` |
| GET | `/api/v{version}/permission/audit/{permission_id}/history` |

Replace `{version}` with the configured API version. These endpoints require administrator authorization, support `page` and `limit`, and return records in descending record-time order. An entity without history returns an empty list.

The existing `/audit` and `/audit/{id}` endpoints provide audit-related current-state metadata; they are not substitutes for the historical endpoints.

## Migration behavior

Run `alembic upgrade head` before deploying an application version that requires a newer schema.

The central audit migration preserves supported historical records and creates central event rows for migrated entries. Migrated records use the `snapshot` operation when the original operation and actor cannot be reconstructed.

Downgrade is intentionally refused when it would discard information that the previous schema cannot represent, including history for entities that have already been permanently deleted. The migration also rejects ambiguous duplicate identifiers or revision UUIDs rather than silently merging records.

Review migration code and take a verified backup before applying schema changes in production.

## Coverage limitations

The audit subsystem relies on ORM events. It does not capture:

- Direct SQL statements that bypass the ORM.
- Bulk update or delete operations that bypass ORM instance events.
- Changes made outside the application without a separate database-level audit mechanism.

The audit tables are not immutable against direct database modification. They do not, by themselves, provide regulatory compliance or tamper-proof evidence. Deployments requiring stronger assurance must add independent database permissions, protected log export, retention rules, backup controls and tamper detection.

## Operational guidance

- Restrict audit endpoints to authorized administrators.
- Restrict direct database access.
- Do not include credentials, tokens or secrets in audit payloads.
- Define retention and backup policies for historical data.
- Test restoration of backups containing both live and audit tables.
- Test ORM changes and rollback behavior when changing audit listeners or models.
