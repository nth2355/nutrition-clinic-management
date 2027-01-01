"""Explicit clinic role ceilings; administration is never a clinical bypass."""
OPERATIONS = {
    "clinic.patients.read", "clinic.patients.manage", "clinic.appointments.read",
    "clinic.appointments.manage", "clinic.visits.read", "clinic.visits.assign", "clinic.reception.manage",
}
DOCTOR = {
    "clinic.patients.read", "clinic.profile.read", "clinic.profile.update",
    "clinic.appointments.read", "clinic.visits.read", "clinic.measurements.read",
    "clinic.measurements.create", "clinic.records.read", "clinic.records.write",
    "clinic.records.finalize", "clinic.records.amend", "clinic.prescriptions.write",
    "clinic.followups.manage", "clinic.reminders.write", "clinic.reminders.publish",
    "clinic.publications.read", "clinic.publications.publish",
}
NURSE = {"clinic.patients.read", "clinic.profile.read", "clinic.visits.read",
         "clinic.measurements.read", "clinic.measurements.create"}
CLINIC_ROLE_PERMISSIONS = {
    "admin": OPERATIONS | {"clinic.visits.reassign"},
    "manager": OPERATIONS | {"clinic.visits.reassign"},
    "receptionist": OPERATIONS, "doctor": DOCTOR, "nurse": NURSE,
    "nutritionist": set(), "cashier": set(), "customer": set(),
}
