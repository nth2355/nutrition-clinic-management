import { can, type CurrentUser } from "../auth/permissions";
export const clinicNames = ["Bệnh nhân", "Lịch khám", "Tiếp nhận", "Khám bệnh"];
export function clinicViews(user: CurrentUser | null) {
  return clinicNames.filter((_, i) =>
    can(
      user,
      [
        "clinic.patients.read",
        "clinic.appointments.read",
        "clinic.visits.read",
        "clinic.records.read",
      ][i],
    ),
  );
}
export function prescriptionItems(f: FormData) {
  const keys = ["medicine_name", "dosage", "frequency", "duration", "instructions"] as const;
  const columns = keys.map((k) => f.getAll(k).map(String));
  return columns[0].map((_, i) => {
    const result = Object.fromEntries(keys.map((k, j) => [k, columns[j][i]?.trim()]));
    if (Object.values(result).some((v) => !v))
      throw new Error("Nhập đầy đủ tên thuốc, liều, tần suất, thời gian và hướng dẫn.");
    return result as {
      medicine_name: string;
      dosage: string;
      frequency: string;
      duration: string;
      instructions: string;
    };
  });
}
export function publicationBody(
  f: FormData,
  record: { version: number; amendments: { id: string }[] },
  history: { version: number }[],
  latestVersion?: number,
) {
  return {
    expected_version: latestVersion ?? Math.max(0, ...history.map((x) => x.version)),
    record_version: record.version,
    amendment_id: record.amendments.at(-1)?.id || null,
    reason: String(f.get("reason") || "") || null,
    prescription_ids: f.getAll("prescription_ids").map(String),
    reminder_ids: f.getAll("reminder_ids").map(String),
    measurement_ids: f.getAll("measurement_ids").map(String),
  };
}

import type { Item, ClinicalRecord, Reminder, Measurement } from "./types";
export function publicationPreview(
  record: Pick<ClinicalRecord, "diagnosis_note" | "care_note" | "prescriptions" | "amendments">,
  reminders: Reminder[],
  measurements: Measurement[],
) {
  let diagnosis_note = record.diagnosis_note,
    care_note = record.care_note;
  const rxChanges: Record<string, Item[]> = {},
    reminderChanges: Record<string, { title: string; content: string }> = {};
  for (const a of record.amendments) {
    if (typeof a.changes.diagnosis_note === "string") diagnosis_note = a.changes.diagnosis_note;
    if (typeof a.changes.care_note === "string") care_note = a.changes.care_note;
    if (Array.isArray(a.changes.prescriptions))
      for (const x of a.changes.prescriptions) rxChanges[x.prescription_id] = x.items;
    if (Array.isArray(a.changes.reminders))
      for (const x of a.changes.reminders)
        reminderChanges[x.reminder_id] = { title: x.title, content: x.content };
  }
  return {
    diagnosis_note,
    care_note,
    prescriptions: record.prescriptions.map((r) => ({
      id: r.id,
      version: r.version,
      items: (rxChanges[r.id] || r.items).map((x) => ({
        medicine_name: x.medicine_name,
        dosage: x.dosage,
        frequency: x.frequency,
        duration: x.duration,
        instructions: x.instructions,
      })),
    })),
    reminders: reminders
      .filter((r) => r.status === "published")
      .map((r) => ({
        id: r.id,
        title: reminderChanges[r.id]?.title ?? r.title,
        content: reminderChanges[r.id]?.content ?? r.content,
        due_date: r.due_date,
      })),
    measurements: measurements
      .filter((m) => !measurements.some((n) => n.supersedes_id === m.id))
      .map((m) => ({
        id: m.id,
        height_cm: m.height_cm,
        weight_kg: m.weight_kg,
        recorded_at: m.recorded_at,
      })),
  };
}

export const statusLabel = (status: string) =>
  ({
    pending: "Chờ xác nhận",
    confirmed: "Đã xác nhận",
    checked_in: "Đã tiếp nhận",
    registered: "Đã đăng ký",
    waiting: "Chờ khám",
    in_progress: "Đang khám",
    completed: "Hoàn tất",
    canceled: "Đã hủy",
    draft: "Bản nháp",
    finalized: "Đã chốt",
    published: "Đã công bố",
  })[status] || status;

export function guardianBody(f:FormData,g?:{guardian_id:string;full_name:string;phone:string|null;id_document_masked:string|null}){
 const read=(k:string)=>String(f.get(k)||'');
 const relationship={relationship_type:read('relationship_type'),verified:f.has('verified'),is_primary:f.has('is_primary')};
 if(read('existing_guardian_id'))return {...relationship,guardian_id:read('existing_guardian_id')};
 if(g&&read('full_name')===g.full_name&&read('phone')===(g.phone||''))return {...relationship,guardian_id:g.guardian_id};
 return {...relationship,full_name:read('full_name'),phone:read('phone')||null,id_document_masked:g?.id_document_masked||null};
}
export function measurementDate(m:{recorded_at:string|null;measured_at?:string}){
 return m.recorded_at?new Date(m.recorded_at).toLocaleString('vi-VN'):(m.measured_at||'Chưa rõ ngày')+' · Số đo cũ, chưa rõ giờ';
}
