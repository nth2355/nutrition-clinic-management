# RBAC Matrix

| Role | Account | Role/Permission | Staff | Schedule | Service |
|---|---|---|---|---|---|
| admin | Full user administration | Full role/permission read and protection rules | Full | Full | Full |
| manager | No account/role administration | None | Full CRUD | Full CRUD/cancel | Full CRUD/deactivate |
| receptionist | None | None | None | Read | Read |
| nurse | None | None | None | Read | Read |
| doctor | None | None | None | Read | Read |
| nutritionist | None | None | None | Read | Read |
| cashier | None | None | None | Read | Read |
| customer | None | None | None | None | None |

Catalog permissions:

`users.read`, `users.create`, `users.update`, `users.disable`, `users.reset_password`,
`users.revoke_sessions`, `roles.read`, `roles.assign`, `permissions.read`,
`permissions.manage`, `staff.read`, `staff.create`, `staff.update`, `schedules.read`,
`schedules.create`, `schedules.update`, `schedules.cancel`, `services.read`,
`services.create`, `services.update`, `services.deactivate`.

Effective permissions are the intersection of stored grants and each recognized role ceiling. Unknown roles grant no capabilities. This preserves revoked rights and prevents excessive legacy grants from authorizing operations. Phase 3 clinical patient scope is proposed separately; no clinical grants are active yet.
