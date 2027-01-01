import { statusLabel } from "./contracts";
import { ClinicalContent } from "./Content";
import { useState } from "react";
import { useAuth } from "@/features/auth/AuthProvider";
import { can } from "@/features/auth/permissions";
import { Button, Modal, SectionTitle, Tabs, Table, Pager, panel } from "@/shared/components/ui";
import { useData, State, Input, Select, Editor, write, value, type Edit } from "./shared";
import { BookingFields, bookingBody, PatientName } from "./Appointments";
import { Measurements } from "./Reception";
import { prescriptionItems, publicationBody, publicationPreview } from "./contracts";
import type {
  Page,
  Visit,
  Options,
  RecordRow,
  ClinicalRecord,
  Prescription,
  Item,
  Reminder,
  Publication,
  Measurement,
  FollowUp,
} from "./types";
export default function Records() {
  const [tab, setTab] = useState("Đang khám"),
    [revision, reload] = useState(0),
    [page, setPage] = useState(0),
    [visitId, setVisitId] = useState(""),
    [recordId, setRecordId] = useState("");
  const visits = useData<Page<Visit>>(
    tab === "Đang khám" ? "/visits?limit=25&offset=" + page * 25 : null,
    revision,
  );
  const records = useData<Page<RecordRow>>(
    tab === "Hồ sơ khám" ? "/records?limit=25&offset=" + page * 25 : null,
    revision,
  );
  const follows = useData<Page<FollowUp>>(
    tab === "Tái khám" ? "/follow-ups?limit=25&offset=" + page * 25 : null,
    revision,
  );
  const auth = useAuth();
  const active = tab === "Đang khám" ? visits : tab === "Hồ sơ khám" ? records : follows;
  return (
    <>
      <SectionTitle
        title="Khám bệnh"
        detail="Hồ sơ, đơn thuốc và công bố do bác sĩ chịu trách nhiệm."
        actions={<Button onClick={() => reload((x) => x + 1)}>Tải lại</Button>}
      />
      <Tabs
        items={[
          "Đang khám",
          "Hồ sơ khám",
          ...(can(auth.user, "clinic.followups.manage") ? ["Tái khám"] : []),
        ]}
        value={tab}
        onChange={(t) => {
          setTab(t);
          setPage(0);
        }}
      />
      <section className={panel}>
        <State {...active} retry={() => reload((x) => x + 1)} />
        {visits.data && (
          <>
            <Table
              head={["Bệnh nhân", "Trạng thái", ""]}
              rows={visits.data.items.map((v) => [
                <PatientName id={v.patient_id} />,
                statusLabel(v.status),
                <Button onClick={() => setVisitId(v.id)}>Mở lượt khám</Button>,
              ])}
            />
            <Pager size={25} page={page} onChange={setPage} count={visits.data.total} />
          </>
        )}
        {records.data && (
          <>
            <Table
              head={["Bệnh nhân", "Trạng thái", "Hoàn tất", ""]}
              rows={records.data.items.map((r) => [
                r.patient_name,
                statusLabel(r.status),
                r.finalized_at ? new Date(r.finalized_at).toLocaleString("vi-VN") : "Chưa chốt",
                <Button onClick={() => setRecordId(r.id)}>Mở hồ sơ</Button>,
              ])}
            />
            <Pager size={25} page={page} onChange={setPage} count={records.data.total} />
          </>
        )}
        {follows.data && (
          <>
            <Table
              head={["Ngày", "Giờ", "Lý do", ""]}
              rows={follows.data.items.map((f) => [
                f.appointment.appointment_date,
                f.appointment.time_slot,
                f.reason,
                <Button onClick={() => setVisitId(f.visit_id)}>Hồ sơ nguồn</Button>,
              ])}
            />
            <Pager size={25} page={page} onChange={setPage} count={follows.data.total} />
          </>
        )}
      </section>
      {(visitId || recordId) && (
        <ExaminationRecord
          visitId={visitId}
          recordId={recordId}
          close={() => {
            setVisitId("");
            setRecordId("");
            reload((x) => x + 1);
          }}
        />
      )}
    </>
  );
}
export function RxFields({ items = [] }: { items?: Item[] }) {
  const [rows, setRows] = useState(() =>
    items.length
      ? items.map((item, i) => ({ key: String(i), item }))
      : [{ key: "initial", item: null as Item | null }],
  );
  return (
    <div className="grid gap-3">
      {rows.map((row, index) => (
        <fieldset key={row.key} className="grid gap-3 rounded-lg border border-line p-3">
          <legend>Thuốc {index + 1}</legend>
          {(
            [
              ["medicine_name", "Tên thuốc"],
              ["dosage", "Liều dùng"],
              ["frequency", "Tần suất"],
              ["duration", "Thời gian"],
              ["instructions", "Hướng dẫn"],
            ] as const
          ).map(([name, label]) => (
            <Input
              key={name}
              name={name}
              label={label}
              initial={row.item?.[name]}
              maxLength={name === "instructions" ? 10000 : 200}
            />
          ))}
          {rows.length > 1 && (
            <Button onClick={() => setRows(rows.filter((x) => x.key !== row.key))}>
              Bỏ dòng thuốc {index + 1}
            </Button>
          )}
        </fieldset>
      ))}
      <Button
        disabled={rows.length >= 50}
        onClick={() => setRows([...rows, { key: crypto.randomUUID(), item: null }])}
      >
        Thêm dòng thuốc
      </Button>
      <p>Nhập đúng chỉ định của bác sĩ; hệ thống không đề xuất thuốc hoặc liều dùng.</p>
    </div>
  );
}
function AmendmentFields({ record, reminders }: { record: ClinicalRecord; reminders: Reminder[] }) {
  const [rx, setRx] = useState(""),
    [reminder, setReminder] = useState("");
  return (
    <>
      <Input label="Lý do đính chính" name="reason" area />
      {(["symptoms", "findings", "diagnosis_note", "care_note"] as const).map((k, i) => (
        <Input
          key={k}
          label={
            [
              "Triệu chứng đính chính",
              "Kết quả khám đính chính",
              "Chẩn đoán đính chính",
              "Hướng dẫn đính chính",
            ][i]
          }
          name={k}
          area
          required={false}
        />
      ))}
      <Select
        name="prescription_id"
        label="Đính chính đơn thuốc (nếu có)"
        required={false}
        items={record.prescriptions.map((r, i) => ({ id: r.id, name: "Đơn thuốc " + (i + 1) }))}
        onChange={setRx}
      />
      {rx && <RxFields key={rx} items={record.prescriptions.find((r) => r.id === rx)?.items} />}
      <Select
        name="reminder_id"
        label="Đính chính lời nhắc (nếu có)"
        required={false}
        items={reminders
          .filter((r) => r.status === "published")
          .map((r) => ({ id: r.id, name: r.title }))}
        onChange={setReminder}
      />
      {reminder && (
        <>
          <Input label="Tiêu đề đính chính" name="reminder_title" />
          <Input label="Nội dung đính chính" name="reminder_content" area />
        </>
      )}
      <p>Để trống trường không thay đổi. Nội dung gốc được giữ nguyên.</p>
    </>
  );
}
function PublishFields({
  record,
  reminders,
  measurements,
}: {
  record: ClinicalRecord;
  reminders: Reminder[];
  measurements: Measurement[];
}) {
  const preview = publicationPreview(record, reminders, measurements);
  const [selected, setSelected] = useState<Record<string, string[]>>({
    prescriptions: [],
    reminders: [],
    measurements: [],
  });
  function select(kind: string, id: string, checked: boolean) {
    setSelected((s) => ({
      ...s,
      [kind]: checked ? [...s[kind], id] : s[kind].filter((x) => x !== id),
    }));
  }
  const snapshot = {
    diagnosis_note: preview.diagnosis_note,
    care_note: preview.care_note,
    prescriptions: preview.prescriptions.filter((x) => selected.prescriptions.includes(x.id)),
    reminders: preview.reminders.filter((x) => selected.reminders.includes(x.id)),
    measurements: preview.measurements.filter((x) => selected.measurements.includes(x.id)),
  };
  return (
    <>
      <h3 className="font-bold">Chọn nội dung công bố</h3>
      <p>Không bao gồm triệu chứng, kết quả khám nội bộ hoặc thông tin người giám hộ.</p>
      <fieldset>
        <legend>Đơn thuốc đã chốt</legend>
        {preview.prescriptions.map((r, i) => (
          <label className="flex min-h-11 gap-2 items-center" key={r.id}>
            <input
              type="checkbox"
              name="prescription_ids"
              value={r.id}
              onChange={(e) => select("prescriptions", r.id, e.target.checked)}
            />
            Đơn {i + 1}: {r.items.map((x) => x.medicine_name).join(", ")}
          </label>
        ))}
      </fieldset>
      <fieldset>
        <legend>Lời nhắc đã công bố</legend>
        {preview.reminders.map((r) => (
          <label className="flex min-h-11 gap-2 items-center" key={r.id}>
            <input
              type="checkbox"
              name="reminder_ids"
              value={r.id}
              onChange={(e) => select("reminders", r.id, e.target.checked)}
            />
            {r.title}
          </label>
        ))}
      </fieldset>
      <fieldset>
        <legend>Số đo</legend>
        {preview.measurements.map((m) => (
          <label className="flex min-h-11 gap-2 items-center" key={m.id}>
            <input
              type="checkbox"
              name="measurement_ids"
              value={m.id}
              onChange={(e) => select("measurements", m.id, e.target.checked)}
            />
            {m.height_cm} cm / {m.weight_kg} kg
          </label>
        ))}
      </fieldset>
      <h3 className="font-bold">Xem trước nội dung được chọn</h3>
      <ClinicalContent data={snapshot} />
      <Input label="Lý do công bố / cập nhật" name="reason" area />
      <label>
        <input type="checkbox" required /> Tôi đã rà soát nội dung và toàn bộ bản đính chính, xác
        nhận công bố phiên bản này.
      </label>
      <p>
        {record.amendments.length
          ? "Áp dụng đính chính đến phiên bản " + record.amendments.at(-1)!.version
          : "Sử dụng hồ sơ đã chốt."}{" "}
        Đây là công bố nội bộ; chưa gửi đến khách hàng.
      </p>
    </>
  );
}
export function ExaminationRecord({
  visitId = "",
  recordId = "",
  close,
}: {
  visitId?: string;
  recordId?: string;
  close: () => void;
}) {
  const auth = useAuth(),
    allowed = (p: string) => can(auth.user, p);
  const [revision, reload] = useState(0),
    [edit, setEdit] = useState<Edit | null>(null);
  const record = useData<ClinicalRecord>(
    recordId ? "/records/" + recordId : visitId ? "/visits/" + visitId + "/record" : null,
    revision,
    !recordId,
  );
  const vid = visitId || record.data?.visit_id || "";
  const visit = useData<Visit>(vid ? "/visits/" + vid : null, revision),
    options = useData<Options>("/options");
  const rid = record.data?.id || "";
  const reminders = useData<{ items: Reminder[] }>(
    rid ? "/records/" + rid + "/reminders?limit=100" : null,
    revision,
  );
  const [publicationPage,setPublicationPage]=useState(0);
  const publications = useData<{ items: Publication[]; latest_version: number; total:number }>(
    rid && allowed("clinic.publications.read")
      ? "/records/" + rid + "/publications?limit=25&offset="+publicationPage*25
      : null,
    revision,
  );
  const measures = useData<{ items: Measurement[] }>(
    vid && allowed("clinic.measurements.read") ? "/visits/" + vid + "/measurements" : null,
    revision,
  );
  const follow = useData<FollowUp>(
    rid && allowed("clinic.followups.manage") ? "/records/" + rid + "/follow-up" : null,
    revision,
    true,
  );
  const assigned = visit.data?.provider_id === options.data?.current_staff_id;
  const writable =
    assigned &&
    visit.data?.status === "in_progress" &&
    record.data?.status !== "finalized" &&
    allowed("clinic.records.write");
  const owner = !!record.data && record.data.finalized_by_id === auth.user?.id;
  const saved = () => reload((x) => x + 1);
  function recordEdit() {
    const r = record.data;
    setEdit({
      title: "Ghi kết quả khám",
      content: (
        <>
          {(["symptoms", "findings", "diagnosis_note", "care_note"] as const).map((k, i) => (
            <Input
              key={k}
              name={k}
              label={
                ["Triệu chứng", "Kết quả khám", "Chẩn đoán do bác sĩ nhập", "Hướng dẫn điều trị"][i]
              }
              area
              initial={r?.[k]}
              required={false}
            />
          ))}
        </>
      ),
      submit: (f) =>
        write("PUT", "/visits/" + vid + "/record", {
          version: r?.version || 0,
          ...Object.fromEntries(
            ["symptoms", "findings", "diagnosis_note", "care_note"].map((k) => [k, value(f, k)]),
          ),
        }),
    });
  }
  function rxEdit(rx?: Prescription) {
    setEdit({
      title: rx ? "Sửa đơn thuốc nháp" : "Tạo đơn thuốc",
      content: (
        <>
          <RxFields items={rx?.items} />
          <Input label="Ghi chú nội bộ" name="notes" area required={false} initial={rx?.notes} />
        </>
      ),
      submit: (f) =>
        write(
          rx ? "PUT" : "POST",
          rx ? "/prescriptions/" + rx.id : "/records/" + rid + "/prescriptions",
          {
            items: prescriptionItems(f),
            notes: value(f, "notes"),
            ...(rx ? { version: rx.version } : {}),
          },
        ),
    });
  }
  function reminderEdit(r?: Reminder) {
    setEdit({
      title: r ? "Sửa lời nhắc nháp" : "Soạn lời nhắc",
      content: (
        <>
          <Input label="Tiêu đề" name="title" initial={r?.title} maxLength={150} />
          <Input label="Nội dung lời nhắc" name="content" area initial={r?.content} />
          <Input
            label="Ngày áp dụng"
            name="due_date"
            type="date"
            required={false}
            initial={r?.due_date || ""}
          />
        </>
      ),
      submit: (f) =>
        write(r ? "PUT" : "POST", r ? "/reminders/" + r.id : "/records/" + rid + "/reminders", {
          title: value(f, "title"),
          content: value(f, "content"),
          due_date: value(f, "due_date") || null,
          ...(r ? { version: r.version } : {}),
        }),
    });
  }
  function followEdit() {
    const f = follow.data;
    setEdit({
      title: f ? "Đổi lịch tái khám" : "Hẹn tái khám",
      content: <BookingFields initial={f?.appointment} patientId={visit.data?.patient_id} follow />,
      submit: (form) =>
        write(f ? "PUT" : "POST", "/records/" + rid + "/follow-up", {
          ...bookingBody(form),
          instructions: value(form, "instructions"),
          ...(f ? { version: f.appointment.version } : {}),
        }),
    });
  }
  return (
    <Modal title="Hồ sơ khám bệnh" onClose={close}>
      <div className="grid gap-4">
        <Button onClick={saved}>Tải lại hồ sơ</Button>
        <State {...visit} retry={saved} />
        <State {...record} retry={saved} />
        <State {...options} retry={saved} />
        {visit.data && (
          <>
            <h3 className="font-bold">
              <PatientName id={visit.data.patient_id} />
            </h3>
            <p>Trạng thái lượt khám: {statusLabel(visit.data.status)}</p>
            {assigned && visit.data.status === "waiting" && allowed("clinic.records.write") && (
              <Button
                kind="primary"
                onClick={() =>
                  setEdit({
                    title: "Bắt đầu khám",
                    content: <p>Xác nhận bắt đầu khám bệnh nhân này?</p>,
                    submit: () =>
                      write("POST", "/visits/" + vid + "/transition", {
                        version: visit.data!.version,
                        status: "in_progress",
                      }),
                  })
                }
              >
                Bắt đầu khám
              </Button>
            )}
            {allowed("clinic.measurements.read") && (
              <details>
                <summary className="min-h-11 cursor-pointer font-semibold">Số đo thể chất</summary>
                <Measurements visit={visit.data} />
              </details>
            )}
          </>
        )}
        {!record.error && !record.loading && writable && (
          <Button kind="primary" onClick={recordEdit}>
            {record.data ? "Sửa hồ sơ nháp" : "Ghi kết quả khám"}
          </Button>
        )}
        {record.data && (
          <>
            <h3 className="font-bold">
              {record.data.status === "finalized" ? "Hồ sơ đã chốt" : "Hồ sơ nháp"}
            </h3>
            {(["symptoms", "findings", "diagnosis_note", "care_note"] as const).map((k, i) => (
              <div key={k}>
                <strong>{["Triệu chứng", "Kết quả khám", "Chẩn đoán", "Hướng dẫn"][i]}</strong>
                <p className="whitespace-pre-wrap break-words">
                  {record.data![k] || "Chưa ghi nhận"}
                </p>
              </div>
            ))}
            <h3 className="font-bold">Đơn thuốc</h3>
            {record.data.prescriptions.map((rx, i) => (
              <section key={rx.id} className="grid gap-2 rounded-lg border border-line p-3">
                <h4>
                  Đơn {i + 1} · {statusLabel(rx.status)}
                </h4>
                <Table
                  head={["Thuốc", "Liều", "Tần suất", "Thời gian", "Hướng dẫn"]}
                  rows={rx.items.map((x) => [
                    x.medicine_name,
                    x.dosage,
                    x.frequency,
                    x.duration,
                    x.instructions,
                  ])}
                />
                {writable && allowed("clinic.prescriptions.write") && (
                  <Button onClick={() => rxEdit(rx)}>Sửa đơn</Button>
                )}
              </section>
            ))}
            {writable && allowed("clinic.prescriptions.write") && (
              <Button onClick={() => rxEdit()}>Tạo đơn thuốc</Button>
            )}
            <h3 className="font-bold">Lời nhắc</h3>
            <State {...reminders} retry={saved} />
            {reminders.data?.items.map((r) => (
              <section className="grid gap-2 rounded-lg border border-line p-3" key={r.id}>
                <strong>
                  {r.title} · {statusLabel(r.status)}
                </strong>
                <p className="whitespace-pre-wrap">{r.content}</p>
                <p>{r.due_date}</p>
                {writable &&
                  r.status === "draft" &&
                  
                  allowed("clinic.reminders.write") && (
                    <Button onClick={() => reminderEdit(r)}>Sửa lời nhắc</Button>
                  )}
                {
                  allowed("clinic.reminders.publish") &&
                  (owner || writable) &&
                  r.status !== "canceled" && (
                    <div className="flex gap-2">
                      {owner && r.status === "draft" && (
                        <Button
                          onClick={() =>
                            setEdit({
                              title: "Công bố lời nhắc",
                              content: <p>{r.content}</p>,
                              submit: () =>
                                write("POST", "/reminders/" + r.id + "/publish", {
                                  version: r.version,
                                }),
                            })
                          }
                        >
                          Công bố lời nhắc
                        </Button>
                      )}
                      <Button
                        onClick={() =>
                          setEdit({
                            title: "Thu hồi lời nhắc",
                            content: <p>Nội dung và lịch sử công bố vẫn được giữ.</p>,
                            submit: () =>
                              write("POST", "/reminders/" + r.id + "/cancel", {
                                version: r.version,
                              }),
                          })
                        }
                      >
                        Thu hồi
                      </Button>
                    </div>
                  )}
              </section>
            ))}
            {writable && allowed("clinic.reminders.write") && (
              <Button onClick={() => reminderEdit()}>Soạn lời nhắc</Button>
            )}
            {writable && allowed("clinic.records.finalize") && (
              <Button
                kind="primary"
                onClick={() =>
                  setEdit({
                    title: "Chốt hồ sơ và đơn thuốc",
                    content: (
                      <p>
                        Sau khi chốt, nội dung gốc không thể sửa. Mọi thay đổi phải tạo bản đính
                        chính có lưu vết. Hãy kiểm tra đủ triệu chứng, kết quả khám, chẩn đoán và
                        hướng dẫn.
                      </p>
                    ),
                    submit: () =>
                      write("POST", "/records/" + rid + "/finalize", {
                        version: record.data!.version,
                      }),
                  })
                }
              >
                Chốt hồ sơ
              </Button>
            )}
            {owner && allowed("clinic.records.write") && visit.data?.status === "in_progress" && (
              <Button
                kind="primary"
                onClick={() =>
                  setEdit({
                    title: "Hoàn tất lượt khám",
                    content: (
                      <p>
                        Kết thúc phạm vi chăm sóc của lượt khám. Bác sĩ chốt hồ sơ vẫn được đọc và
                        đính chính hồ sơ này.
                      </p>
                    ),
                    submit: () =>
                      write("POST", "/visits/" + vid + "/transition", {
                        version: visit.data!.version,
                        status: "completed",
                      }),
                  })
                }
              >
                Hoàn tất lượt khám
              </Button>
            )}
            <h3 className="font-bold">Đính chính có lưu vết</h3>
            {record.data.amendments.map((a) => (
              <details key={a.id}>
                <summary className="min-h-11 cursor-pointer">
                  Phiên bản {a.version} · {a.reason}
                </summary>
                <ClinicalContent data={a.changes} />
              </details>
            ))}
            {owner && allowed("clinic.records.amend") && (
              <Button
                onClick={() =>
                  setEdit({
                    title: "Đính chính hồ sơ đã chốt",
                    content: (
                      <AmendmentFields
                        record={record.data!}
                        reminders={reminders.data?.items || []}
                      />
                    ),
                    submit: (f) => {
                      const changes = Object.fromEntries(
                        ["symptoms", "findings", "diagnosis_note", "care_note"]
                          .filter((k) => value(f, k).trim())
                          .map((k) => [k, value(f, k)]),
                      );
                      return write("POST", "/records/" + rid + "/amendments", {
                        expected_version: record.data!.amendments.at(-1)?.version || 0,
                        reason: value(f, "reason"),
                        ...changes,
                        prescriptions: value(f, "prescription_id")
                          ? [
                              {
                                prescription_id: value(f, "prescription_id"),
                                items: prescriptionItems(f),
                              },
                            ]
                          : [],
                        reminders: value(f, "reminder_id")
                          ? [
                              {
                                reminder_id: value(f, "reminder_id"),
                                title: value(f, "reminder_title"),
                                content: value(f, "reminder_content"),
                              },
                            ]
                          : [],
                      });
                    },
                  })
                }
              >
                Tạo bản đính chính
              </Button>
            )}
            {allowed("clinic.followups.manage") && (
              <>
                <h3 className="font-bold">Tái khám</h3>
                <State {...follow} retry={saved} />
                {follow.data && (
                  <p>
                    {follow.data.appointment.appointment_date} · {follow.data.appointment.time_slot}{" "}
                    · {statusLabel(follow.data.appointment.status)}
                    <br />
                    {follow.data.instructions}
                  </p>
                )}
                {owner &&
                  !follow.loading &&
                  !follow.error &&
                  (!follow.data ||
                    ["pending", "confirmed"].includes(follow.data.appointment.status)) && (
                    <>
                      <Button onClick={followEdit}>
                        {follow.data ? "Đổi lịch tái khám" : "Hẹn tái khám"}
                      </Button>
                      {follow.data && (
                        <Button
                          onClick={() =>
                            setEdit({
                              title: "Hủy tái khám",
                              content: <p>Xác nhận hủy lịch tái khám này?</p>,
                              submit: () =>
                                write("POST", "/records/" + rid + "/follow-up/cancel", {
                                  version: follow.data!.appointment.version,
                                }),
                            })
                          }
                        >
                          Hủy tái khám
                        </Button>
                      )}
                    </>
                  )}
              </>
            )}
            {allowed("clinic.publications.read") && (
              <>
                <h3 className="font-bold">Lịch sử công bố nội bộ</h3>
                <State {...publications} retry={saved} />
{publications.data&&<Pager size={25} page={publicationPage} onChange={setPublicationPage} count={publications.data.total}/>}
                {publications.data?.items.map((p) => (
                  <details key={p.id}>
                    <summary className="min-h-11 cursor-pointer">
                      Bản công bố {p.version} · {new Date(p.created_at).toLocaleString("vi-VN")}
                    </summary>
                    <ClinicalContent data={p.snapshot} />
                  </details>
                ))}
              </>
            )}
            {owner &&
              allowed("clinic.publications.publish") &&
              publications.data &&
              reminders.data &&
              measures.data && (
                <Button
                  onClick={() =>
                    setEdit({
                      title: "Rà soát và công bố hồ sơ",
                      saveLabel: "Xác nhận công bố",
                      content: (
                        <PublishFields
                          record={record.data!}
                          reminders={reminders.data!.items}
                          measurements={measures.data!.items}
                        />
                      ),
                      submit: (f) =>
                        write(
                          "POST",
                          "/records/" + rid + "/publications",
                          publicationBody(f, record.data!, publications.data!.items, publications.data!.latest_version),
                        ),
                    })
                  }
                >
                  Tạo phiên bản công bố
                </Button>
              )}
          </>
        )}
        {edit && <Editor edit={edit} close={() => setEdit(null)} saved={saved} />}
      </div>
    </Modal>
  );
}
