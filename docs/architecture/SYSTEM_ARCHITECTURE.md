# System Architecture

## Style

NurtureCare uses a modular monolith:

```text
API/Router -> Application Service -> Repository/Data Access -> PostgreSQL
```

The backend is a single deployable FastAPI application organized by domain modules. It does not use microservices.

## Layers

- API: HTTP routing, request/response validation and status codes.
- Application: future feature workflow and authorization checks.
- Data access: SQLAlchemy sessions and repositories.
- Database: PostgreSQL constraints and transaction boundaries.

Routers must not return ORM objects directly. Health endpoints expose only status and no infrastructure credentials.

## Modules

- `administration`: staff, schedules, services, audit.
- `clinic`: patient, guardian, appointment, visit, medical record, vital, reminder.
- `nutrition`: food, assessment, plan and plan version.
- `billing`: service price, invoice, item, payment and status history.
- `customer_portal`: one customer account linked to patient and shared user identity.
- `shared`: role, permission and user identity.
- `api/v1`: versioned HTTP surface.

AI entities and Gemini/Qdrant integration are not implemented in Phase 1.
