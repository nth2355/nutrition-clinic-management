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

Effective permissions are the intersection of stored grants and each recognized role ceiling. Unknown roles grant no capabilities. This preserves revoked rights and prevents excessive legacy grants from authorizing operations. Phase 3 patient scope is implemented in code and verified on the isolated test database; development activation and browser acceptance are verified at revision 20261230_0003.

## Phase 3 Task 2 ? approved patient policy
| Role | Demographics/guardians | Clinical profile |
|---|---|---|
| admin, manager, receptionist | Read/manage | Denied by role alone |
| doctor | Assigned open visits; authored finalized-record patient directory scope | Read/update only when assigned as doctor on an open visit |
| nurse | Assigned open visits | Allergy read only; no history or updates |
| customer, cashier, nutritionist | No clinic permission | Denied |

Permissions: clinic.patients.read, clinic.patients.manage, clinic.profile.read, clinic.profile.update. Stored grants remain bounded by role ceilings. Assignment/role revocation is checked on subsequent requests. Mutations revalidate identity and grants under the administration security transaction lock. Clinic endpoints are implemented; effective permissions still require the resource-specific scope below.

## Phase 3 Task 6 policy
Only the doctor ceiling contains clinic.followups.manage, clinic.reminders.write/publish and clinic.publications.read/publish. These capabilities additionally require record/patient scope; they do not grant all-patient access.
Finalizer alone manages follow-up from a finalized record and creates publication versions. Reminder creation/editing requires actual assigned doctor, in-progress draft record, under current assignment; publishing/withdrawal requires the record finalizer. Original creator remains provenance after transfer. Finalizers retain these limited rights after completion. Another assigned doctor can read relevant finalized history but cannot amend or publish another clinician's record. Reception can create a linked follow-up through POST /visits/{id}/follow-up and use ordinary appointment operations, all excluding clinical follow-up instructions. Admin/manager/nurse/customer roles confer no Task 6 clinical capability. No customer endpoints are introduced.
