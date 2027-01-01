import { useState } from "react";
import { useAuth } from "@/features/auth/AuthProvider";
import { can } from "@/features/auth/permissions";
import {
  Button,
  Badge,
  SectionTitle,
  Table,
  Pager,
  panel,
  Modal,
  field,
} from "@/shared/components/ui";
import { Input, Select, Editor, State, useData, write, request, value, type Edit } from "./shared";
import type { Patient, Guardian, Page, Measurement, RecordRow } from "./types";
import { ExaminationRecord } from "./Records";
const genders = [
  { id: "male", name: "Nam" },
  { id: "female", name: "Nữ" },
  { id: "other", name: "Khác" },
  { id: "unknown", name: "Chưa xác định" },
];
export function PatientPicker({
  initial = "",
  onChange,
}: {
  initial?: string;
  onChange?: (v: string) => void;
}) {
  const [q, setQ] = useState("");
  const [revision, reload] = useState(0);
  const data = useData<Page<Patient>>("/patients?limit=25&q=" + encodeURIComponent(q), revision);
  const chosen = useData<Patient>(initial ? "/patients/" + initial : null);
  const items = [
    ...(chosen.data ? [chosen.data] : []),
    ...(data.data?.items || []).filter((x) => x.id !== initial),
  ].map((x) => ({ id: x.id, name: x.public_code + " · " + x.full_name }));
  return (
    <div className="grid gap-2">
      <label>
        Tìm bệnh nhân
        <input
          className={field}
          value={q}
          onChange={(e) => setQ(e.target.value)}
          placeholder="Họ tên hoặc mã bệnh nhân"
        />
      </label>
      <State {...data} retry={() => reload((x) => x + 1)} />
      <Select
        label="Bệnh nhân"
        name="patient_id"
        initial={initial}
        items={items}
        onChange={onChange}
      />
    </div>
  );
}
export default function Patients() {
  const auth = useAuth(),
    manage = can(auth.user, "clinic.patients.manage");
  const [q, setQ] = useState(""),
    [archived, setArchived] = useState("false"),
    [page, setPage] = useState(0),
    [revision, reload] = useState(0);
  const [selected, setSelected] = useState<Patient | null>(null),
    [edit, setEdit] = useState<Edit | null>(null);
  const data = useData<Page<Patient>>(
    "/patients?limit=25&offset=" +
      page * 25 +
      "&archived=" +
      archived +
      "&q=" +
      encodeURIComponent(q),
    revision,
  );
  const saved = () => reload((v) => v + 1);
  function patientEdit(row?: Patient) {
    setEdit({
      title: row ? "Cập nhật bệnh nhân" : "Tạo hồ sơ bệnh nhân",
      content: (
        <>
          <Input label="Họ tên trẻ" name="full_name" initial={row?.full_name} maxLength={150} />
          <Input label="Ngày sinh" name="birth_date" type="date" initial={row?.birth_date} />
          <Select label="Giới tính" name="gender" initial={row?.gender} items={genders} />
          {!row && (
            <label>
              <input name="duplicate_confirm" type="checkbox" /> Tôi đã đối chiếu và xác nhận tạo hồ
              sơ riêng nếu trùng họ tên/ngày sinh.
            </label>
          )}
        </>
      ),
      submit: async (f) => {
        const body = {
          full_name: value(f, "full_name"),
          birth_date: value(f, "birth_date"),
          gender: value(f, "gender"),
        };
        if (!row) {
          const dup = await request<Page<Patient>>(
            "/patients/duplicates?" +
              new URLSearchParams({ full_name: body.full_name, birth_date: body.birth_date }),
          );
          if (dup.total && !f.has("duplicate_confirm"))
            throw new Error(
              "Có " +
                dup.total +
                " hồ sơ cùng họ tên và ngày sinh. Hãy đối chiếu trước khi xác nhận tạo mới.",
            );
        }
        return write(
          row ? "PUT" : "POST",
          "/patients" + (row ? "/" + row.id : ""),
          row ? { ...body, version: row.version, archived: row.archived } : body,
        );
      },
    });
  }
  return (
    <>
      <SectionTitle
        title="Bệnh nhân"
        detail="Hồ sơ thuộc phạm vi được cấp quyền."
        actions={
          manage && (
            <Button kind="primary" icon="plus" onClick={() => patientEdit()}>
              Thêm bệnh nhân
            </Button>
          )
        }
      />
      <section className={panel}>
        <div className="flex flex-wrap gap-3 p-4">
          <label>
            Tìm kiếm
            <input
              className={field}
              value={q}
              onChange={(e) => {
                setQ(e.target.value);
                setPage(0);
              }}
            />
          </label>
          <label>
            Trạng thái
            <select
              className={field}
              value={archived}
              onChange={(e) => {
                setArchived(e.target.value);
                setPage(0);
              }}
            >
              <option value="false">Đang hoạt động</option>
              <option value="true">Đã lưu trữ</option>
            </select>
          </label>
          <Button onClick={saved}>Tải lại</Button>
        </div>
        <State {...data} retry={saved} />
        {data.data && (
          <>
            <Table
              head={["Mã", "Họ tên", "Ngày sinh", "Trạng thái", ""]}
              rows={data.data.items.map((x) => [
                x.public_code,
                x.full_name,
                x.birth_date,
                <Badge>{x.archived ? "Lưu trữ" : "Hoạt động"}</Badge>,
                <div className="flex gap-2">
                  <Button onClick={() => setSelected(x)}>Hồ sơ</Button>
                  {manage && (
                    <>
                      <Button onClick={() => patientEdit(x)}>Sửa</Button>
                      <Button
                        onClick={() =>
                          setEdit({
                            title: x.archived ? "Khôi phục hồ sơ" : "Lưu trữ hồ sơ",
                            content: (
                              <p>
                                Thay đổi trạng thái của {x.full_name}? Dữ liệu lịch sử được giữ
                                nguyên.
                              </p>
                            ),
                            submit: () =>
                              write("PUT", "/patients/" + x.id, {
                                full_name: x.full_name,
                                birth_date: x.birth_date,
                                gender: x.gender,
                                version: x.version,
                                archived: !x.archived,
                              }),
                          })
                        }
                      >
                        {x.archived ? "Khôi phục" : "Lưu trữ"}
                      </Button>
                    </>
                  )}
                </div>,
              ])}
            />
            <Pager size={25} page={page} onChange={setPage} count={data.data.total} />
          </>
        )}
      </section>
      {selected && (
        <Modal title={"Hồ sơ · " + selected.full_name} onClose={() => setSelected(null)}>
          <Profile patient={selected} />
        </Modal>
      )}
      {edit && <Editor edit={edit} close={() => setEdit(null)} saved={saved} />}
    </>
  );
}
function Profile({ patient }: { patient: Patient }) {
  const auth = useAuth(),
    allowed = (p: string) => can(auth.user, p);
  const [revision, reload] = useState(0),
    [edit, setEdit] = useState<Edit | null>(null),
    [recordId, setRecordId] = useState("");
  const guardians = useData<{ items: Guardian[] }>(
    "/patients/" + patient.id + "/guardians",
    revision,
  );
  const profile = useData<Patient>(
    allowed("clinic.profile.read") ? "/patients/" + patient.id + "/clinical-profile" : null,
    revision,
  );
  const measurements = useData<Page<Measurement>>(
    allowed("clinic.measurements.read") ? "/patients/" + patient.id + "/measurements" : null,
    revision,
  );
  const records = useData<Page<RecordRow>>(
    allowed("clinic.records.read") ? "/records?patient_id=" + patient.id : null,
    revision,
  );
  function guardianEdit(g?: Guardian) {
    setEdit({
      title: g ? "Cập nhật người giám hộ" : "Thêm người giám hộ",
      content: (
        <>
          <Input
            label="Họ tên người giám hộ"
            name="full_name"
            initial={g?.full_name}
            maxLength={150}
          />
          <Input
            label="Điện thoại"
            name="phone"
            initial={g?.phone || ""}
            required={false}
            maxLength={30}
          />
          <Select
            label="Quan hệ"
            name="relationship_type"
            initial={g?.relationship_type}
            items={[
              { id: "parent", name: "Cha/mẹ" },
              { id: "guardian", name: "Giám hộ" },
              { id: "grandparent", name: "Ông/bà" },
              { id: "other", name: "Khác" },
            ]}
          />
          <label>
            <input type="checkbox" name="verified" defaultChecked={g?.verified} /> Đã xác minh danh
            tính và quan hệ
          </label>
          <label>
            <input type="checkbox" name="is_primary" defaultChecked={g?.is_primary} /> Người giám hộ
            chính
          </label>
        </>
      ),
      submit: (f) =>
        write(
          g ? "PUT" : "POST",
          "/patients/" + patient.id + "/guardians" + (g ? "/" + g.guardian_id : ""),
          {
            full_name: value(f, "full_name"),
            phone: value(f, "phone") || null,
            relationship_type: value(f, "relationship_type"),
            verified: f.has("verified"),
            is_primary: f.has("is_primary"),
          },
        ),
    });
  }
  return (
    <div className="grid gap-4">
      <p>
        {patient.public_code} · {patient.birth_date}
      </p>
      <h3 className="font-bold">Người giám hộ</h3>
      <State {...guardians} retry={() => reload((v) => v + 1)} />
      {guardians.data?.items.map((g) => (
        <div className="rounded-lg border border-line p-3" key={g.guardian_id}>
          {g.full_name} · {g.phone} · {g.verified ? "Đã xác minh" : "Chưa xác minh"}{" "}
          {allowed("clinic.patients.manage") && (
            <Button onClick={() => guardianEdit(g)}>Sửa người giám hộ</Button>
          )}
        </div>
      ))}
      {allowed("clinic.patients.manage") && (
        <Button onClick={() => guardianEdit()}>Thêm người giám hộ</Button>
      )}
      {allowed("clinic.profile.read") && (
        <>
          <h3 className="font-bold">Tiền sử và dị ứng</h3>
          <State {...profile} retry={() => reload((v) => v + 1)} />
          {profile.data && (
            <>
              <p>Dị ứng: {profile.data.allergy_note || "Chưa ghi nhận"}</p>
              {"medical_history_note" in profile.data && (
                <p>Tiền sử: {profile.data.medical_history_note || "Chưa ghi nhận"}</p>
              )}
              {allowed("clinic.profile.update") && (
                <Button
                  onClick={() =>
                    setEdit({
                      title: "Cập nhật tiền sử và dị ứng",
                      content: (
                        <>
                          <Input
                            label="Dị ứng"
                            name="allergy_note"
                            area
                            required={false}
                            initial={profile.data?.allergy_note}
                          />
                          <Input
                            label="Tiền sử"
                            name="medical_history_note"
                            area
                            required={false}
                            initial={profile.data?.medical_history_note}
                          />
                        </>
                      ),
                      submit: (f) =>
                        write("PUT", "/patients/" + patient.id + "/clinical-profile", {
                          version: profile.data!.version,
                          allergy_note: value(f, "allergy_note"),
                          medical_history_note: value(f, "medical_history_note"),
                        }),
                    })
                  }
                >
                  Cập nhật lâm sàng
                </Button>
              )}
            </>
          )}
        </>
      )}
      {allowed("clinic.measurements.read") && (
        <>
          <h3 className="font-bold">Lịch sử số đo</h3>
          <State {...measurements} retry={() => reload((v) => v + 1)} />
          {measurements.data && (
            <Table
              head={["Thời điểm", "Chiều cao (cm)", "Cân nặng (kg)", "BMI"]}
              rows={measurements.data.items.map((m) => [
                new Date(m.recorded_at).toLocaleString("vi-VN"),
                m.height_cm,
                m.weight_kg,
                m.bmi,
              ])}
            />
          )}
        </>
      )}
      {records.data && (
        <>
          <h3 className="font-bold">Hồ sơ khám</h3>
          {records.data.items.map((r) => (
            <Button key={r.id} onClick={() => setRecordId(r.id)}>
              {r.finalized_at ? new Date(r.finalized_at).toLocaleString("vi-VN") : "Bản nháp"} ·{" "}
              {r.status}
            </Button>
          ))}
        </>
      )}
      {recordId && <ExaminationRecord recordId={recordId} close={() => setRecordId("")} />}
      {edit && (
        <Editor edit={edit} close={() => setEdit(null)} saved={() => reload((v) => v + 1)} />
      )}
    </div>
  );
}
