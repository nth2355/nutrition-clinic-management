# RBAC Matrix

| Role | Account | Role/Permission | Staff | Schedule | Service |
|---|---|---|---|---|---|
| admin | Full user administration | Full role/permission read and protection rules | Full | Full | Full |
| manager | No account/role administration | Read roles only | Full CRUD | Full CRUD/cancel | Full CRUD/deactivate |
| receptionist | None | None | Read | Read | Read |
| nurse | None | None | Read | Read | Read |
| doctor | None | None | Read | Read | Read |
| nutritionist | None | None | Read | Read | Read |
| cashier | None | None | Read | Read | Read |
| customer | None | None | None | None | None |

Catalog permissions:

`users.read`, `users.create`, `users.update`, `users.disable`, `users.reset_password`,
`users.revoke_sessions`, `roles.read`, `roles.assign`, `permissions.read`,
`permissions.manage`, `staff.read`, `staff.create`, `staff.update`, `schedules.read`,
`schedules.create`, `schedules.update`, `schedules.cancel`, `services.read`,
`services.create`, `services.update`, `services.deactivate`.
