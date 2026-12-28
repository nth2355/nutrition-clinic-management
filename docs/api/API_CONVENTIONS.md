# API Conventions

## Prefix

Versioned APIs use `/api/v1`.

## Response conventions

- `200`: successful response.
- `503`: readiness failure.
- `422`: Pydantic request validation failure.
- `401/403`: authentication/authorization in later phases.

## CORS

CORS is restricted by `CORS_ORIGINS`. Credentials are disabled in the foundation.

## Errors

Error responses must use a stable JSON shape and must not expose secrets or stack traces.

## Pagination

Future collection endpoints should use `page` and `size`, default size 20 and maximum size 100.
