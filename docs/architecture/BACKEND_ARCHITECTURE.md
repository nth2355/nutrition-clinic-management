# Backend Architecture

## Runtime

- Python 3.12 verified in the workspace.
- FastAPI 0.169.0.
- Uvicorn 0.58.0.
- SQLAlchemy 2.1.6.
- Alembic 1.20.1.
- Pydantic 2.14.4.
- psycopg 3.3.11.
- pytest 8.4.2.

The project manifest is [pyproject.toml](/nutrition-clinic-management/backend/pyproject.toml).

## Package boundaries

```text
backend/app/
├── api/v1/
├── core/
├── db/
├── modules/
│   ├── administration/
│   ├── billing/
│   ├── clinic/
│   ├── customer_portal/
│   └── nutrition/
└── shared/
```

Models are Declarative SQLAlchemy entities. Pydantic schemas, services and repositories will be added as their endpoints are implemented in later phases.

## Configuration

`DATABASE_URL` is required for real database operations. CORS origins come from `CORS_ORIGINS`. Secrets remain in environment files excluded from Git.
