# API Contract

## Implemented

| Method | Endpoint | Purpose | Request | Response | Auth |
|---|---|---|---|---|---|
| GET | `/api/v1/health` | Liveness | None | `{"status":"ok","service":"nurturecare"}` | No |
| GET | `/api/v1/health/ready` | PostgreSQL readiness | None | `{"status":"ready","database":"connected"}` or 503 | No |

## Designed, not implemented

| Method | Endpoint | Permission | Purpose |
|---|---|---|---|
| GET | `/api/v1/patients` | clinic.patient.read | Patient list |
| POST | `/api/v1/appointments` | clinic.appointment.create | Appointment creation |
| GET | `/api/v1/nutrition/plans` | nutrition.plan.read | Plan list |
| POST | `/api/v1/billing/invoices` | billing.invoice.create | Invoice creation |
| GET | `/api/v1/customer/content` | customer.content.read | Published content |

These endpoints are contracts only. They are not exposed by the Phase 1 implementation.
