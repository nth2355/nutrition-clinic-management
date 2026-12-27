export type EntityId = string;

export type User = {
  id: EntityId;
  name: string;
  roles: string[];
};

export type PatientRef = {
  id: EntityId;
  name: string;
};

export type AppointmentRef = {
  id: EntityId;
  patientId: EntityId;
  day: string;
  time: string;
};
