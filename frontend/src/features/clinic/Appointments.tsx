import { statusLabel } from "./contracts";
import { useState } from "react";
import { useAuth } from "@/features/auth/AuthProvider";
import { can } from "@/features/auth/permissions";
import {
  Button,
  Table,
  Pager,
  SectionTitle,
  Calendar,
  field,
  panel,
  FormField,
} from "@/shared/components/ui";
import { PatientPicker } from "./Patients";
import { useData, State, Select, Input, Editor, write, value, localDay, type Edit } from "./shared";
import { ReceptionFields, receptionBody } from "./Reception";
import type { Appointment, Options, Page, Patient } from "./types";
export function PatientName({ id }: { id: string }) {
  const d = useData<Patient>("/patients/" + id);
  return <span>{d.data?.full_name || (d.loading ? "Đang tải…" : "Không xem được hồ sơ")}</span>;
}
export function BookingFields({
  initial,
  patientId,
  follow = false,
}: {
  initial?: Appointment;
  patientId?: string;
  follow?: boolean;
}) {
  const [provider, setProvider] = useState(initial?.provider_id || ""),
    [service, setService] = useState(initial?.service_id || ""),
    [day, setDay] = useState(initial?.appointment_date || localDay());
  const [start, setStart] = useState(initial?.time_slot?.slice(0, 5) || ""),
    [end, setEnd] = useState(initial?.end_time?.slice(0, 5) || "");
  const [revision, reload] = useState(0);
  const options = useData<Options>("/options", revision);
  const slots = useData<{ items: { start_time: string; end_time: string }[] }>(
    provider && service && day
      ? "/availability?" +
          new URLSearchParams({
            provider_id: provider,
            service_id: service,
            day,
            duration_minutes: "30",
          })
      : null,
    revision,
  );
  return (
    <>
      <State {...options} retry={() => reload((x) => x + 1)} />
      {patientId ? (
        <>
          <input type="hidden" name="patient_id" value={patientId} />
          <PatientName id={patientId} />
        </>
      ) : (
        <PatientPicker initial={initial?.patient_id} />
      )}
      <Select
        name="provider_id"
        label="Bác sĩ"
        initial={provider}
        items={options.data?.staff.filter((x) => x.role === "doctor") || []}
        onChange={setProvider}
      />
      <Select
        name="service_id"
        label="Dịch vụ"
        initial={service}
        items={options.data?.services || []}
        onChange={setService}
      />
      <FormField label="Ngày hẹn">
        <input
          type="date"
          className={field}
          name="appointment_date"
          required
          value={day}
          onChange={(e) => setDay(e.target.value)}
        />
      </FormField>
      <State {...slots} retry={() => reload((x) => x + 1)} />
      {slots.data && (
        <div className="grid gap-2">
          <p>Khung giờ trống 30 phút · giờ Việt Nam</p>
          <div className="flex max-h-40 flex-wrap gap-2 overflow-y-auto">
            {slots.data.items.map((s) => (
              <Button
                key={s.start_time}
                onClick={() => {
                  setStart(s.start_time);
                  setEnd(s.end_time);
                }}
              >
                {s.start_time}–{s.end_time}
              </Button>
            ))}
          </div>
          {!slots.data.items.length && <p>Không có khung giờ phù hợp.</p>}
        </div>
      )}
      <div className="grid grid-cols-2 gap-3">
        <FormField label="Bắt đầu">
          <input
            className={field}
            name="time_slot"
            type="time"
            required
            value={start}
            onChange={(e) => setStart(e.target.value)}
          />
        </FormField>
        <FormField label="Kết thúc">
          <input
            className={field}
            name="end_time"
            type="time"
            required
            value={end}
            onChange={(e) => setEnd(e.target.value)}
          />
        </FormField>
      </div>
      <Input label="Lý do hẹn" name="reason" maxLength={1000} />
      {follow && <Input label="Hướng dẫn tái khám" name="instructions" area />}
    </>
  );
}
export function bookingBody(f: FormData) {
  return Object.fromEntries(
    [
      "patient_id",
      "provider_id",
      "service_id",
      "appointment_date",
      "time_slot",
      "end_time",
      "reason",
    ].map((k) => [k, value(f, k)]),
  );
}
export default function Appointments() {
  const auth = useAuth(),
    manage = can(auth.user, "clinic.appointments.manage");
  const [day, setDay] = useState(localDay()),
    [page, setPage] = useState(0),
    [revision, reload] = useState(0),
    [edit, setEdit] = useState<Edit | null>(null);
  const data = useData<Page<Appointment>>(
      "/appointments?" +
        new URLSearchParams({ start: day, end: day, limit: "25", offset: String(page * 25) }),
      revision,
    ),
    options = useData<Options>("/options");
  const saved = () => reload((v) => v + 1);
  function form(row?: Appointment) {
    setEdit({
      title: row ? "Đổi lịch hẹn" : "Tạo lịch hẹn",
      content: <BookingFields initial={row} />,
      submit: (f) =>
        write(row ? "PUT" : "POST", "/appointments" + (row ? "/" + row.id : ""), {
          ...bookingBody(f),
          ...(row ? { version: row.version } : {}),
        }),
    });
  }
  return (
    <>
      <SectionTitle
        title="Lịch khám"
        detail="Lịch hẹn thực tế · giờ Việt Nam."
        actions={
          manage && (
            <Button kind="primary" onClick={() => form()}>
              Tạo lịch hẹn
            </Button>
          )
        }
      />
      <Calendar
        day={day}
        setDay={(d) => {
          setDay(d);
          setPage(0);
        }}
        mode="Ngày"
        counts={{ [day]: data.data?.total || 0 }}
      />
      <section className={panel}>
        <div className="flex flex-wrap items-end gap-3 p-4">
          <label>
            Ngày hẹn
            <input
              className={field}
              type="date"
              value={day}
              onChange={(e) => {
                if (e.target.value) {
                  setDay(e.target.value);
                  setPage(0);
                }
              }}
            />
          </label>
          <Button onClick={saved}>Tải lại</Button>
        </div>
        <State {...data} retry={saved} />
        {data.data && (
          <>
            <Table
              head={["Bệnh nhân", "Giờ", "Bác sĩ / dịch vụ", "Trạng thái", ""]}
              rows={data.data.items.map((a) => [
                <PatientName id={a.patient_id} />,
                a.time_slot.slice(0, 5) + "–" + a.end_time?.slice(0, 5),
                <>
                  {options.data?.staff.find((s) => s.id === a.provider_id)?.name}
                  <br />
                  {options.data?.services.find((s) => s.id === a.service_id)?.name}
                </>,
                statusLabel(a.status),
                <div className="flex flex-wrap gap-2">
                  {manage && ["pending", "confirmed"].includes(a.status) && (
                    <>
                      <Button onClick={() => form(a)}>Đổi lịch</Button>
                      {a.status === "pending" && (
                        <Button
                          onClick={() =>
                            setEdit({
                              title: "Xác nhận lịch hẹn",
                              content: <p>Xác nhận lịch hẹn đã được đối chiếu?</p>,
                              submit: () =>
                                write("POST", "/appointments/" + a.id + "/transition", {
                                  version: a.version,
                                  status: "confirmed",
                                }),
                            })
                          }
                        >
                          Xác nhận
                        </Button>
                      )}
                      <Button
                        onClick={() =>
                          setEdit({
                            title: "Hủy lịch hẹn",
                            content: <p>Hủy lịch hẹn này? Lịch sử vẫn được giữ.</p>,
                            submit: () =>
                              write("POST", "/appointments/" + a.id + "/transition", {
                                version: a.version,
                                status: "canceled",
                              }),
                          })
                        }
                      >
                        Hủy lịch
                      </Button>
                      {can(auth.user, "clinic.reception.manage") && (
                        <Button
                          onClick={() => {
                            const key = crypto.randomUUID();
                            setEdit({
                              title: "Tiếp nhận theo lịch hẹn",
                              content: <ReceptionFields appointment={a} />,
                              submit: (f) => write("POST", "/receptions", receptionBody(f, key, a)),
                            });
                          }}
                        >
                          Tiếp nhận
                        </Button>
                      )}
                    </>
                  )}
                </div>,
              ])}
            />
            <Pager size={25} page={page} onChange={setPage} count={data.data.total} />
          </>
        )}
      </section>
      {edit && <Editor edit={edit} close={() => setEdit(null)} saved={saved} />}
    </>
  );
}
