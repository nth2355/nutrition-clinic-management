import {BookingFields,bookingBody} from './Appointments';
import {measurementDate} from './contracts';
import { statusLabel } from "./contracts";
import { useState } from "react";
import { useAuth } from "@/features/auth/AuthProvider";
import { can } from "@/features/auth/permissions";
import { Button, SectionTitle, Table, Pager, panel, Modal, field } from "@/shared/components/ui";
import { useData, State, Select, Input, Editor, write, value, localDay, type Edit } from "./shared";
import { PatientPicker } from "./Patients";
import { PatientName } from "./Appointments";
import type { Appointment, Guardian, Options, Page, Visit, Measurement } from "./types";
export function ReceptionFields({ appointment,patientId }: { appointment?: Appointment;patientId?:string }) {
  const [patient, setPatient] = useState(appointment?.patient_id || patientId || ""),
    [revision, reload] = useState(0);
  const options = useData<Options>("/options", revision),
    guardians = useData<{ items: Guardian[] }>(
      patient ? "/patients/" + patient + "/guardians" : null,
      revision,
    );
  return (
    <>
      <State {...options} retry={() => reload((x) => x + 1)} />
      {appointment ? (
        <>
          <input type="hidden" name="patient_id" value={patient} />
          <PatientName id={patient} />
          <input type="hidden" name="provider_id" value={appointment.provider_id} />
          <input type="hidden" name="service_ids" value={appointment.service_id} />
        </>
      ) : (
        <>
          {patientId?<><input type="hidden" name="patient_id" value={patientId}/><PatientName id={patientId}/></>:<PatientPicker onChange={setPatient} />}
          <Select
            label="Bác sĩ phụ trách"
            name="provider_id"
            items={options.data?.staff.filter((x) => x.role === "doctor") || []}
          />
          <fieldset>
            <legend>Dịch vụ yêu cầu</legend>
            {options.data?.services.map((s) => (
              <label className="flex min-h-11 items-center gap-2" key={s.id}>
                <input type="checkbox" name="service_ids" value={s.id} />
                {s.name}
              </label>
            ))}
          </fieldset>
        </>
      )}
      <State {...guardians} retry={() => reload((x) => x + 1)} />
      <Select
        key={patient}
        label="Người giám hộ đã xác minh"
        name="guardian_id"
        items={
          guardians.data?.items
            .filter((g) => g.verified)
            .map((g) => ({ id: g.guardian_id, name: g.full_name })) || []
        }
      />
      {patient && guardians.data && !guardians.data.items.some((g) => g.verified) && (
        <p role="status">Cần xác minh người giám hộ trong hồ sơ bệnh nhân trước khi tiếp nhận.</p>
      )}
      <Select
        label="Điều dưỡng"
        name="nurse_id"
        required={false}
        items={options.data?.staff.filter((x) => x.role === "nurse") || []}
      />
      <label>
        <input name="identity_verified" type="checkbox" required /> Đã đối chiếu danh tính trẻ và
        người giám hộ tại quầy.
      </label>
    </>
  );
}
export function receptionBody(f: FormData, key: string, a?: Appointment) {
  const services = f.getAll("service_ids").map(String);
  if (!services.length) throw new Error("Chọn ít nhất một dịch vụ.");
  return {
    patient_id: value(f, "patient_id"),
    guardian_id: value(f, "guardian_id"),
    provider_id: value(f, "provider_id"),
    nurse_id: value(f, "nurse_id") || null,
    service_ids: services,
    appointment_id: a?.id || null,
    idempotency_key: key,
    identity_verified: f.has("identity_verified"),
  };
}
export function Measurements({ visit }: { visit: Visit }) {
  const auth = useAuth();
  const [revision, reload] = useState(0),
    [edit, setEdit] = useState<Edit | null>(null);
  const data = useData<{ items: Measurement[] }>("/visits/" + visit.id + "/measurements", revision);
  function form(old?: Measurement) {
    setEdit({
      title: old ? "Đính chính số đo" : "Ghi số đo",
      content: (
        <>
          <Input label="Chiều cao (cm)" name="height_cm" type="number" initial={old?.height_cm} />
          <Input label="Cân nặng (kg)" name="weight_kg" type="number" initial={old?.weight_kg} />
          <Input
            label="Thời điểm đo"
            name="recorded_at"
            type="datetime-local"
            initial={new Date(Date.now() - new Date().getTimezoneOffset() * 60000)
              .toISOString()
              .slice(0, 16)}
          />
          <Input label="Ghi chú" name="note" area required={false} />
          {old && <Input label="Lý do đính chính" name="correction_reason" area />}
          <p>BMI chỉ là giá trị số đo; không áp dụng ngưỡng phân loại người lớn cho trẻ.</p>
        </>
      ),
      submit: (f) =>
        write("POST", "/visits/" + visit.id + "/measurements", {
          height_cm: value(f, "height_cm"),
          weight_kg: value(f, "weight_kg"),
          recorded_at: new Date(value(f, "recorded_at")).toISOString(),
          note: value(f, "note"),
          supersedes_id: old?.id || null,
          correction_reason: old ? value(f, "correction_reason") : null,
        }),
    });
  }
  return (
    <div className="grid gap-3">
      <State {...data} retry={() => reload((x) => x + 1)} />
      {data.data && (
        <Table
          head={["Thời điểm", "cm / kg", "BMI", ""]}
          rows={data.data.items.map((m) => [
            measurementDate(m),
            m.height_cm + " / " + m.weight_kg,
            m.bmi,
            can(auth.user, "clinic.measurements.create") &&
              !["completed", "canceled"].includes(visit.status) &&
              !data.data!.items.some((n) => n.supersedes_id === m.id) && (
                <Button onClick={() => form(m)}>Đính chính</Button>
              ),
          ])}
        />
      )}
      {can(auth.user, "clinic.measurements.create") &&
        !["completed", "canceled"].includes(visit.status) && (
          <Button onClick={() => form()}>Ghi số đo</Button>
        )}
      {edit && (
        <Editor edit={edit} close={() => setEdit(null)} saved={() => reload((v) => v + 1)} />
      )}
    </div>
  );
}
export default function Reception() {
  const auth = useAuth();
  const [day, setDay] = useState(localDay()),
    [status, setStatus] = useState(""),
    [page, setPage] = useState(0),
    [revision, reload] = useState(0),
    [edit, setEdit] = useState<Edit | null>(null),
    [measuring, setMeasuring] = useState<Visit | null>(null);
  const data = useData<Page<Visit>>(
      "/visits?" + new URLSearchParams({ ...(day?{day}:{}), status, limit: "25", offset: String(page * 25) }),
      revision,
    ),
    options = useData<Options>("/options");
  const saved = () => reload((x) => x + 1),
    allowed = (p: string) => can(auth.user, p);
  return (
    <>
      <SectionTitle
        title="Tiếp nhận"
        detail="Hàng đợi và số đo theo phân công."
        actions={
          allowed("clinic.reception.manage") && (
            <Button
              kind="primary"
              onClick={() => {
                const key = crypto.randomUUID();
                setEdit({
                  title: "Tiếp nhận khách đến trực tiếp",
                  content: <ReceptionFields />,
                  submit: (f) => write("POST", "/receptions", receptionBody(f, key)),
                });
              }}
            >
              Tiếp nhận trực tiếp
            </Button>
          )
        }
      />
      <section className={panel}>
        <div className="flex flex-wrap gap-3 p-4">
          <label>
            Ngày tiếp nhận
            <input
              type="date"
              className={field}
              value={day}
              onChange={(e) => {
                setDay(e.target.value);
                setPage(0);
              }}
            />
          </label>
          <label>
            Trạng thái
            <select
              className={field}
              value={status}
              onChange={(e) => {
                setStatus(e.target.value);
                setPage(0);
              }}
            >
              <option value="">Tất cả</option>
              {["waiting", "in_progress", "completed", "canceled"].map((s) => (
                <option key={s} value={s}>
                  {statusLabel(s)}
                </option>
              ))}
            </select>
          </label>
          <Button onClick={saved}>Tải lại</Button><Button onClick={()=>{setDay("");setPage(0)}}>Xem cả lượt cũ chưa rõ ngày</Button>
        </div>
        <State {...data} retry={saved} />
        {data.data && (
          <>
            <Table
              head={["Bệnh nhân", "Giờ đến", "Bác sĩ", "Trạng thái", ""]}
              rows={data.data.items.map((v) => [
                <PatientName id={v.patient_id} />,
                v.arrival_time?new Date(v.arrival_time).toLocaleTimeString("vi-VN"):"Chưa rõ giờ (legacy)",
                options.data?.staff.find((s) => s.id === v.provider_id)?.name,
                statusLabel(v.status),
                <div className="flex flex-wrap gap-2">
 {v.legacy_incomplete&&allowed('clinic.reception.manage')&&['registered','waiting'].includes(v.status)&&<Button onClick={()=>setEdit({title:'Đối chiếu lượt khám cũ',content:<><p>Chỉ nhập thông tin đã kiểm chứng. Không suy đoán lịch sử lâm sàng; lượt cũ có hồ sơ khám cần giữ nguyên, hủy lượt chờ và tạo lượt chăm sóc mới.</p><ReceptionFields patientId={v.patient_id}/><Input label="Thời điểm đến đã xác minh" name="arrival_time" type="datetime-local"/></>,submit:f=>write('POST','/visits/'+v.id+'/reconcile',{version:v.version,provider_id:value(f,'provider_id'),nurse_id:value(f,'nurse_id')||null,guardian_id:value(f,'guardian_id'),service_ids:f.getAll('service_ids').map(String),identity_verified:f.has('identity_verified'),arrival_time:new Date(value(f,'arrival_time')).toISOString()})})}>Đối chiếu dữ liệu cũ</Button>}
 {allowed('clinic.appointments.manage')&&['in_progress','completed'].includes(v.status)&&<Button onClick={()=>setEdit({title:'Hẹn tái khám tại quầy',content:<><BookingFields patientId={v.patient_id}/><p>Chỉ lập lịch từ lượt khám đã chốt. Hướng dẫn lâm sàng do bác sĩ quản lý.</p></>,submit:f=>write('POST','/visits/'+v.id+'/follow-up',bookingBody(f))})}>Hẹn tái khám</Button>}
                  {allowed("clinic.measurements.read") && (
                    <Button onClick={() => setMeasuring(v)}>Số đo</Button>
                  )}
                  {allowed("clinic.visits.assign") &&
                    ["registered", "waiting", "in_progress"].includes(v.status) &&
                    (v.status !== "in_progress" || allowed("clinic.visits.reassign")) && (
                      <Button
                        onClick={() =>
                          setEdit({
                            title: "Phân công chăm sóc",
                            content: (
                              <>
                                <Select
                                  label="Bác sĩ"
                                  name="provider_id"
                                  initial={v.provider_id}
                                  items={
                                    options.data?.staff.filter((s) => s.role === "doctor") || []
                                  }
                                />
                                <Select
                                  label="Điều dưỡng"
                                  name="nurse_id"
                                  initial={v.nurse_id || ""}
                                  required={false}
                                  items={
                                    options.data?.staff.filter((s) => s.role === "nurse") || []
                                  }
                                />
                              </>
                            ),
                            submit: (f) =>
                              write("PUT", "/visits/" + v.id + "/assignment", {
                                version: v.version,
                                provider_id: value(f, "provider_id"),
                                nurse_id: value(f, "nurse_id") || null,
                              }),
                          })
                        }
                      >
                        Phân công
                      </Button>
                    )}
                  {allowed("clinic.reception.manage") &&
                    ["waiting", "registered"].includes(v.status) && (
                      <Button
                        onClick={() =>
                          setEdit({
                            title: "Hủy lượt tiếp nhận",
                            content: <p>Xác nhận hủy lượt chưa khám này?</p>,
                            submit: () =>
                              write("POST", "/visits/" + v.id + "/transition", {
                                version: v.version,
                                status: "canceled",
                              }),
                          })
                        }
                      >
                        Hủy lượt
                      </Button>
                    )}
                </div>,
              ])}
            />
            <Pager size={25} page={page} onChange={setPage} count={data.data.total} />
          </>
        )}
      </section>
      {measuring && (
        <Modal title="Số đo thể chất" onClose={() => setMeasuring(null)}>
          <Measurements visit={measuring} />
        </Modal>
      )}
      {edit && <Editor edit={edit} close={() => setEdit(null)} saved={saved} />}
    </>
  );
}
