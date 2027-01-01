export type Page<T> = { items: T[]; total: number; limit: number; offset: number };
export type Patient = {
  id: string;
  public_code: string;
  full_name: string;
  birth_date: string;
  gender: string;
  archived: boolean;
  version: number;
  allergy_note?: string;
  medical_history_note?: string;
};
export type Guardian = {
  guardian_id: string;
  full_name: string;
  phone: string | null;
  id_document_masked: string | null;
  relationship_type: string;
  verified: boolean;
  is_primary: boolean;
};
export type Options = {
  staff: { id: string; name: string; role: string }[];
  services: { id: string; name: string }[];
  current_staff_id: string | null;
};
export type Appointment = {
  id: string;
  patient_id: string;
  provider_id: string;
  service_id: string;
  appointment_date: string;
  time_slot: string;
  end_time: string;
  status: string;
  version: number;
};
export type Visit = {
  id: string;
  patient_id: string;
  provider_id: string;
  nurse_id: string | null;
  status: string;
  version: number;
  arrival_time: string | null;
  legacy_incomplete:boolean;
};
export type Measurement = {
  id: string;
  height_cm: string;
  weight_kg: string;
  bmi: string;
  recorded_at: string | null;
  measured_at?:string;
  note: string;
  supersedes_id: string | null;
};
export type Item = {
  medicine_name: string;
  dosage: string;
  frequency: string;
  duration: string;
  instructions: string;
};
export type Prescription = {
  id: string;
  version: number;
  status: string;
  items: Item[];
  notes: string;
};
export type Amendment = {
  id: string;
  version: number;
  reason: string;
  created_at: string;
  changes: Record<string, unknown>;
};
export type RecordRow = {
  id: string;
  visit_id: string;
  patient_id: string;
  patient_name: string;
  status: string;
  version: number;
  finalized_at: string | null;
};
export type ClinicalRecord = {
  id: string;
  visit_id: string;
  provider_id: string;
  status: string;
  version: number;
  symptoms: string;
  findings: string;
  diagnosis_note: string;
  care_note: string;
  created_by_id: string;
  finalized_by_id: string | null;
  prescriptions: Prescription[];
  amendments: Amendment[];
};
export type Reminder = {
  id: string;
  title: string;
  content: string;
  due_date: string | null;
  status: string;
  version: number;
  created_by_id: string;
  published_at: string | null;
};
export type Publication = {
  id: string;
  version: number;
  created_at: string;
  snapshot: Record<string, unknown>;
};
export type FollowUp = {
  id: string;
  visit_id: string;
  appointment_id: string;
  instructions: string;
  reason: string;
  appointment: Appointment;
};
