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
