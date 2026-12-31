import { Table } from "@/shared/components/ui";
const labels: Record<string, string> = {
  symptoms: "Triệu chứng",
  findings: "Kết quả khám",
  diagnosis_note: "Chẩn đoán",
  care_note: "Hướng dẫn điều trị",
  prescriptions: "Đơn thuốc",
  reminders: "Lời nhắc",
  measurements: "Số đo",
  title: "Tiêu đề",
  content: "Nội dung",
  due_date: "Ngày áp dụng",
  height_cm: "Chiều cao (cm)",
  weight_kg: "Cân nặng (kg)",
  recorded_at: "Thời điểm đo",
};
const obj = (v: unknown): Record<string, unknown> =>
  v && typeof v === "object" ? (v as Record<string, unknown>) : {};
export function ClinicalContent({ data }: { data: Record<string, unknown> }) {
  return (
    <div className="grid gap-3">
      {Object.entries(data)
        .filter(([k]) => k in labels)
        .map(([key, value]) => (
          <section key={key} className="min-w-0">
            <strong>{labels[key]}</strong>
            {Array.isArray(value) ? (
              value.map((entry, i) => {
                const row = obj(entry);
                return (
                  <div key={i} className="my-2 rounded-lg border border-line p-2">
                    {Array.isArray(row.items) ? (
                      <Table
                        head={["Thuốc", "Liều", "Tần suất", "Thời gian", "Hướng dẫn"]}
                        rows={row.items.map((item) => {
                          const r = obj(item);
                          return [
                            "medicine_name",
                            "dosage",
                            "frequency",
                            "duration",
                            "instructions",
                          ].map((k) => String(r[k] || ""));
                        })}
                      />
                    ) : (
                      <ClinicalContent data={row} />
                    )}
                  </div>
                );
              })
            ) : (
              <p className="whitespace-pre-wrap break-words">{String(value ?? "")}</p>
            )}
          </section>
        ))}
    </div>
  );
}
