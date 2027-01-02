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

## Task 3 appointment rules
Appointments are pending at creation. pending -> confirmed/canceled; confirmed -> canceled. Rescheduling pending/confirmed returns pending and increments version. Canceled/checked-in entries cannot be rescheduled. Task 3 does not create a visit.
Medical providers must have an active doctor account and active staff record; medical service categories are general/pediatrics/combined. Booking must fit one uncanceled shift. Intervals are half-open, so adjacent bookings are allowed.
Staff row locks coordinate booking, rescheduling and shift modifications; PostgreSQL exclusion independently rejects overlaps. Existing clinic mutation security gate serializes permission-sensitive writes. Concurrent HTTP booking test verifies one success and one conflict.
Shift edits/cancellation cannot strand today's or future noncanceled bookings. No physical appointment deletion. Audit records operation/IDs/outcome, not appointment reason.

## Task 4 reception and measurement rules
Reception records verified guardian relationship and actor/time, requested services and assigned care team. Walk-ins do not create placeholder appointments. Identical idempotency payload returns existing visit; conflicting replay returns 409. Patient/service uniqueness and appointment/visit uniqueness prevent duplicate attendance records.
Visit transition graph: registered -> waiting/canceled; waiting -> in_progress/canceled; in_progress -> completed with finalized record. Closure releases active patient/service entries via existing DB trigger. Task 4 does not implement record finalization.
Height is cm and weight is kg. BMI is weight/(height/100)^2, rounded for output only. Measurements are append-only; corrections reference the original, keeping its values and actor. Cross-visit correction and closed-visit writing are denied.

## Task 5: examination and correction rules
An assigned doctor may save drafts only during an in-progress, reconciled visit. Finalization requires symptoms, findings, clinician-entered diagnosis and care instructions. Prescription is optional; each supplied item requires all five clinical text fields. Finalization seals all prescriptions atomically with the record. Visit completion is a separate transition requiring a finalized record.
Transferred drafts retain their creator; the receiving clinician becomes provider and finalizer. Only the finalizer retains amendment rights after completion. Current care assignment permits relevant finalized history reads but does not grant amendment rights to another doctor's record. A correction must identify existing artifacts in the same record; new care requires a new visit. No automatic prescribing or clinical interpretation is implemented.

## Task 6: follow-up, reminder and publication lifecycle
Follow-up creation requires a finalized source record and its finalizing doctor; reception can manage its ordinary appointment operationally. Reuse the scheduling service for eligibility, shifts, overlaps and cancellation. One source visit has at most one follow-up; changing or canceling it preserves the relation and clinical instructions.

Reminder draft -> published or canceled; published -> canceled. Canceled is terminal. Draft editing requires the currently assigned doctor and an active draft examination; finalization freezes content editing. Existing reminders may be published or withdrawn by the record finalizer after completion; the original reminder creator is preserved as provenance. Publication requires finalized clinical content. Withdrawal preserves original content, actor and publication timestamp; later changes use structured record amendments. No external notifications.

Publications are immutable numbered snapshots under a record lock. Only the finalizer may publish. Subsequent publication requires a reason and current expected version; latest amendment must be selected explicitly, with cumulative corrections applied through it. No draft clinical content is customer-prepared. Selected artifacts must belong to the source and be finalized/published/current; internal fields are excluded. Historical snapshots remain unchanged even if a reminder is later withdrawn. A new version can omit withdrawn content; future customer access/delivery policy belongs to Phase 6.


## Task 8 operational closure
A receptionist may book a source-linked follow-up for a finalized visit without reading or writing clinical instructions. Booking and rescheduling always reuse the appointment service.
An active assigned doctor can edit transferred draft reminders; original authorship is retained. The record finalizer controls publishing/withdrawal. A different clinician reading finalized history sees only reminders that have actually been published.
Legacy incomplete visits require explicit guardian/care-team/service/arrival verification before resuming. Reconciliation is allowed only before examination and without an existing clinical record. Linked canceled appointments are rejected; valid pending/confirmed appointments become checked_in in the same transaction. Canceling obsolete legacy attendance preserves history and permits a fresh reception.
Publication history is paginated using authoritative latest_version independently of visible pages. Neither pagination nor transferred ownership can bypass optimistic conflicts or patient scope.
