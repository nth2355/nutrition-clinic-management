# Business Rules

## Implemented schema safeguards

- `patients.public_code` is unique.
- `customer_accounts.patient_id` is unique.
- `customer_accounts.user_id` is unique.
- Vital measurements enforce positive height and weight.
- Invoice item quantity is positive; unit price may be zero but not negative.
- Invoice item unit prices use `NUMERIC(15,2)`.

## Phase 1 design boundaries

- Payment confirmation is not performed by the current backend.
- QR codes do not authorize customer access and contain no credentials.
- Customer access must be restricted to published content in a later phase.
- Password hashes are never stored in plain text.
- Authentication, RBAC, publication workflows and clinical formulas remain Phase 2+.

## Transaction rules for later phases

- Payment status and invoice status history must update in one transaction.
- Account issue/reset/revoke operations require verified identity and payment conditions.
- Nutrition plan publication must retain immutable version snapshots.
- Audit events must not contain password, token or unnecessary health-detail content.
