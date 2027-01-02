# Entity Relationship Diagram

## Overall foundation

```mermaid
erDiagram
  USER ||--o{ USER_ROLE : has
  ROLE ||--o{ USER_ROLE : assigned
  ROLE ||--o{ ROLE_PERMISSION : grants
  PERMISSION ||--o{ ROLE_PERMISSION : included
  USER ||--o| STAFF : maps
  STAFF ||--o{ STAFF_SCHEDULE : has

  PATIENT ||--o{ PATIENT_GUARDIAN : represented_by
  GUARDIAN ||--o{ PATIENT_GUARDIAN : represents
  PATIENT ||--o{ APPOINTMENT : schedules
  PATIENT ||--o{ VISIT : has
  APPOINTMENT o|--|| VISIT : creates
  PATIENT ||--o{ VITAL_MEASUREMENT : measured
  VISIT ||--o| MEDICAL_RECORD : contains
  MEDICAL_RECORD ||--o{ PRESCRIPTION : can_have
  VISIT ||--o| FOLLOW_UP : can_have
  PATIENT ||--o{ MEDICAL_REMINDER : receives

  PATIENT ||--o{ NUTRITION_ASSESSMENT : assessed
  PATIENT ||--o{ NUTRITION_PLAN : plans
  NUTRITION_PLAN ||--o{ NUTRITION_PLAN_VERSION : versions

  SERVICE ||--o{ SERVICE_PRICE : priced
  PATIENT ||--o{ INVOICE : billed
  INVOICE ||--o{ INVOICE_ITEM : contains
  INVOICE_ITEM }o--|| SERVICE : snapshots
  PAYMENT_METHOD ||--o{ PAYMENT : used_for
  INVOICE ||--o{ PAYMENT : receives
  INVOICE ||--o{ INVOICE_STATUS_HISTORY : tracks

  PATIENT ||--o| CUSTOMER_ACCOUNT : linked
  USER ||--o| CUSTOMER_ACCOUNT : authenticates

  USER ||--o{ AUDIT_LOG : performs
```

## Core rules

- Appointment and Visit are separate entities.
- Walk-in visits may exist without appointments.
- A patient may have many visits and measurements.
- A visit can have at most one medical record and follow-up.
- A nutrition plan uses versioned snapshots.
- Invoice items snapshot unit prices.
- A patient has at most one customer account.


## Phase 3 extensions — revision 20261230_0003
The original diagram describes the foundation; these additional relationships are now implemented.

```mermaid
erDiagram
  VISIT ||--o{ VISIT_SERVICE : requests
  SERVICE ||--o{ VISIT_SERVICE : identifies
  PRESCRIPTION ||--|{ PRESCRIPTION_ITEM : contains
  MEDICAL_RECORD ||--o{ MEDICAL_AMENDMENT : corrects
  MEDICAL_RECORD ||--o{ MEDICAL_PUBLICATION : versions
  MEDICAL_RECORD ||--o{ MEDICAL_REMINDER : originates
  APPOINTMENT ||--o| FOLLOW_UP : schedules
  USER ||--o{ MEDICAL_AMENDMENT : authors
  USER ||--o{ MEDICAL_PUBLICATION : publishes
```

Patient/visit composite constraints prevent mismatched clinical links. Publications retain selected source versions and immutable JSONB snapshots. Detailed fields and lifecycle enforcement are in the data dictionary and business rules.
