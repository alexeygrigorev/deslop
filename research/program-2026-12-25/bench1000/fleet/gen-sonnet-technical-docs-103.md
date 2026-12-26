Model: claude-sonnet-5-6
Genre: technical-docs
Topic: role-based access control in an internal tool
Prompt: Write a technical documentation section about role-based access control in an internal tool

# Access Control

The admin console uses **role-based access control (RBAC)**. Permissions are assigned to roles, and users receive roles. Users are never granted permissions directly.

## Built-in roles

| Role | Can view | Can edit | Can delete | Manage users |
|------|:---:|:---:|:---:|:---:|
| Viewer | ✓ | | | |
| Editor | ✓ | ✓ | | |
| Manager | ✓ | ✓ | ✓ | |
| Admin | ✓ | ✓ | ✓ | ✓ |

## Assigning a role

Roles are synced from your identity provider's groups:

```yaml
role_mapping:
  grp-support: viewer
  grp-operations: editor
  grp-leads: manager
```

A user in several groups receives the **union** of their permissions.

## Checking permissions in code

```python
@require_permission("orders:delete")
def delete_order(order_id: int):
    ...
```

Check permissions, not role names. This lets roles change without code changes.

Server-side checks are mandatory. Hiding a button in the UI is a usability feature, not a security control.

## Defaults

New users without a mapped group have **no access**.

## Auditing

Every role change and destructive action is written to the audit log with the actor, timestamp and target. Audit records are append-only and retained for 12 months.

## Periodic review

Team leads should review membership every quarter and remove access that is no longer needed.
