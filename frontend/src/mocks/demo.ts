export const roles = [
  "Quản trị viên",
  "Quản lý phòng khám",
  "Nhân viên lễ tân",
  "Điều dưỡng",
  "Bác sĩ",
  "Chuyên gia dinh dưỡng",
  "Nhân viên thu ngân",
  "Khách hàng",
] as const;
export type Role = (typeof roles)[number];
export const staff = [
  ["Nguyễn Khánh Linh", roles[1]],
  ["Phạm Thu Hà", roles[0]],
  ["Nguyễn Hoàng Yến", roles[4]],
  ["Trần Anh Tuấn", roles[4]],
  ["Lê Ngọc Ánh", roles[4]],
  ["Phạm Bảo Ngọc", roles[5]],
  ["Võ Mai Chi", roles[5]],
  ["Lê Hương Giang", roles[3]],
  ["Vũ Thùy Dương", roles[3]],
  ["Ngô Hà My", roles[2]],
  ["Bùi Quỳnh Trang", roles[2]],
  ["Đặng Nhật Vy", roles[6]],
  ["Đỗ Thanh Huyền", roles[6]],
] as const;
export const names = [
  "Nguyễn Minh Anh",
  "Trần Gia Huy",
  "Lê Bảo Ngọc",
  "Phạm Đức Minh",
  "Võ Khánh An",
  "Bùi Gia Bảo",
  "Đỗ Hải Anh",
  "Ngô Nhật Minh",
  "Lý An Nhiên",
  "Hoàng Minh Khang",
  "Vũ Phương Vy",
  "Trịnh Gia Linh",
  "Nguyễn Hoàng Nam",
  "Đặng Thu An",
  "Lê Thanh Bình",
  "Nguyễn Gia An",
  "Trần Tuệ Nhi",
  "Phạm Bảo Nam",
  "Đoàn Ngọc Mai",
  "Đinh Minh Quân",
];
export const guardians = [
  "Nguyễn Thảo Vy",
  "Trần Hà Phương",
  "Lê Bảo Trâm",
  "Phạm Hoài An",
  "Võ Thanh Hà",
  "Bùi Ngọc Dung",
  "Đỗ Minh Tâm",
  "Ngô Ngọc Lan",
  "Lý Thanh Hương",
  "Hoàng Kim Anh",
  "Vũ Thu Trang",
  "Trịnh Quỳnh Hoa",
  "Nguyễn Thu Hiền",
  "Đặng Thanh Mai",
  "Lê Hương Giang",
];
export const services = [
  "Khám nhi tổng quát",
  "Tư vấn dinh dưỡng",
  "Khám và tư vấn dinh dưỡng",
];
export const prices = [350000, 450000, 750000];
export const stages = [
  "Chờ xác nhận",
  "Đã xác nhận",
  "Chờ đo chỉ số",
  "Chờ khám hoặc tư vấn",
  "Đang khám",
  "Đang tư vấn",
  "Chờ thanh toán",
  "Hoàn thành",
  "Đã hủy",
];
export type Patient = {
  id: string;
  name: string;
  age: number;
  gender: string;
  guardian: string;
  owner: boolean;
  allergy: string;
  history: string;
  archived: boolean;
};
export type Visit = {
  id: string;
  patient: string;
  day: string;
  time: string;
  service: number;
  stage: number;
  reason: string;
  diagnosis?: string;
  prescription?: string;
  care?: string;
  follow?: string;
  assessment?: string;
};
export type Measure = {
  patient: string;
  day: string;
  h: number;
  w: number;
  actor?: string;
  note?: string;
};
export type Bill = {
  id: string;
  visit: string;
  patient: string;
  amounts: number[];
  paid: boolean;
  day: string;
  method?: string;
  canceled?: boolean;
  received?: number;
  reference?: string;
  recordedAt?: string;
  confirmedAt?: string;
  cashier?: string;
};
export type Plan = {
  id: string;
  patient: string;
  title: string;
  status: number;
  ai: boolean;
  note: string;
  foods: string[];
  start?: string;
  end?: string;
  goal?: string;
  phases?: string[];
  portions?: string[];
  revision?: string;
};
export type Entry = {
  patient: string;
  day: string;
  meal: string;
  pct: number;
  note: string;
};
export type RecordItem = {
  id: string;
  title: string;
  detail: string;
  state: string;
};
export type Log = {
  who: string;
  role?: Role;
  action: string;
  target: string;
  at: string;
  result: string;
};
export const planStates = [
  "Bản nháp",
  "Chờ phê duyệt",
  "Đã phê duyệt",
  "Đã công bố",
  "Đã kết thúc",
];
export const meals = ["Bữa sáng", "Bữa phụ", "Bữa trưa", "Bữa tối"];
export const key = (d: Date) =>
  `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, "0")}-${String(d.getDate()).padStart(2, "0")}`;
export const shift = (n: number, base = new Date()) => {
  const d = new Date(base);
  d.setDate(d.getDate() + n);
  return d;
};
export const today = new Intl.DateTimeFormat("sv-SE", {
  timeZone: "Asia/Ho_Chi_Minh",
}).format(new Date());
export const dateVN = (d: string) =>
  d ? d.split("-").reverse().join("/") : "—";
export const money = (x: number) => `${x.toLocaleString("vi-VN")} ₫`;
export const uid = (p: string) =>
  `${p}-${crypto.randomUUID().slice(0, 6).toUpperCase()}`;
export const provider = (s: number) =>
  s === 1
    ? "CG. Phạm Bảo Ngọc"
    : s === 2
      ? "BS. Trần Anh Tuấn"
      : "BS. Nguyễn Hoàng Yến";
export const bmi = (m: Measure) => (m.w / (m.h / 100) ** 2).toFixed(1);
export const foodNames = [
  "Gạo lứt",
  "Yến mạch",
  "Ức gà",
  "Cá hồi",
  "Trứng gà",
  "Đậu hũ",
  "Khoai lang",
  "Bí đỏ",
  "Bông cải xanh",
  "Cà rốt",
  "Sữa chua",
  "Sữa tươi",
  "Chuối",
  "Táo",
  "Lê",
  "Cam",
  "Bơ",
  "Đu đủ",
  "Thanh long",
  "Thịt bò",
  "Tôm",
  "Cá thu",
  "Rau cải",
  "Đậu Hà Lan",
  "Ngô ngọt",
  "Hạt điều",
  "Dầu ô liu",
  "Bánh mì nguyên cám",
  "Bún gạo",
  "Đậu xanh",
];
export const foodSeed: RecordItem[] = foodNames.map((title, i) => ({
  id: `TP-${i + 1}`,
  title,
  detail: `${[110, 145, 165, 204, 155, 76, 86, 26, 34, 41][i % 10]} kcal · ${[2, 5, 22, 20, 13, 8, 2, 1, 3, 1][i % 10]} g đạm · ${[23, 27, 0, 0, 1, 2, 20, 7, 7, 10][i % 10]} g carbohydrate · ${[1, 3, 4, 13, 11, 5, 1, 1, 1, 1][i % 10]} g béo / 100 g`,
  state: [
    "Cá hồi",
    "Trứng gà",
    "Tôm",
    "Hạt điều",
    "Sữa tươi",
    "Sữa chua",
  ].includes(title)
    ? "Có chất gây dị ứng"
    : "Dữ liệu minh họa",
}));
export const seedPatients: Patient[] = names.map((name, i) => ({
  id: `BN${String(i + 1).padStart(4, "0")}`,
  name,
  age: [6, 8, 5, 10, 4, 7, 9][i % 7],
  gender: [0, 2, 4, 6, 8, 10, 11, 13, 16, 18].includes(i) ? "Nữ" : "Nam",
  guardian: guardians[i % 15],
  owner: i === 0 || i === 15,
  allergy:
    i === 0 ? "Chưa ghi nhận" : i === 2 ? "Trứng (minh họa)" : "Chưa ghi nhận",
  history: "Chưa ghi nhận trong hồ sơ demo.",
  archived: false,
}));
export const seedVisits: Visit[] = Array.from({ length: 30 }, (_, i) => ({
  id: `LH${String(i + 1).padStart(4, "0")}`,
  patient: seedPatients[i % 20].id,
  day: i < 12 ? today : key(shift(i < 16 ? i - 11 : -(((i - 16) % 7) + 1))),
  time:
    i < 12
      ? [
          "08:00",
          "08:30",
          "09:00",
          "09:30",
          "10:00",
          "10:30",
          "11:00",
          "13:30",
          "14:00",
          "14:30",
          "15:00",
          "15:30",
        ][i]
      : `${String(8 + (i % 8)).padStart(2, "0")}:00`,
  service: i % 3,
  stage: i < 16 ? [1, 0, 2, 7, 3, 4, 5, 6, 1, 7, 0, 1][i % 12] : 7,
  reason: "Lịch hẹn minh họa",
  ...(i >= 16
    ? {
        diagnosis: "Kết quả khám minh họa, không phải chẩn đoán thật.",
        care: "Trao đổi với nhân viên y tế khi cần.",
      }
    : {}),
}));
export const seedBills: Bill[] = seedVisits
  .slice(10)
  .map((v, i) => ({
    id: `HD${String(i + 1).padStart(4, "0")}`,
    visit: v.id,
    patient: v.patient,
    amounts: [prices[v.service]],
    paid: i > 2,
    day: v.day,
    method: i > 2 ? "Tiền mặt" : undefined,
  }));
export const seedMeasures: Measure[] = seedPatients.flatMap((p, i) =>
  Array.from({ length: 6 }, (_, j) => ({
    patient: p.id,
    day: key(shift((j - 5) * 30)),
    h: 97 + (i % 8) * 3 + j * 1.2,
    w: Number((15 + (i % 7) * 1.7 + j * 0.45).toFixed(1)),
  })),
);
export const seedPlans: Plan[] = seedPatients
  .slice(0, 10)
  .map((p, i) => ({
    id: `DD${i + 1}`,
    patient: p.id,
    title: i % 2 ? "Thực đơn theo dõi tuần" : "Kế hoạch dinh dưỡng tuần",
    status: [3, 0, 1, 2, 4][i % 5],
    ai: i % 2 === 1,
    note: "Kế hoạch minh họa, không dùng làm hướng dẫn y tế.",
    foods: ["Yến mạch", "Chuối", "Ức gà", "Bí đỏ"],
  }));
export const seedDiary: Entry[] = Array.from({ length: 7 }, (_, i) => ({
  patient: "BN0001",
  day: key(shift(-i)),
  meal: meals[i % 4],
  pct: [100, 75, 100, 50][i % 4],
  note: i % 2 ? "Bé ăn chậm hơn thường ngày." : "Không có ghi chú thêm.",
}));
export const initialRecords: Record<string, RecordItem[]> = {
  "Tài khoản": staff.map(([title, detail], i) => ({
    id: `NV${i + 1}`,
    title,
    detail,
    state: "Hoạt động",
  })),
  "Danh mục dịch vụ": services.map((title, i) => ({
    id: `DV${i + 1}`,
    title,
    detail: "Dịch vụ phòng khám · Minh họa",
    state: "Đang cung cấp",
  })),
  "Phương thức thanh toán": [
    {
      id: "PT01",
      title: "Tiền mặt",
      detail: "Ghi nhận tại quầy",
      state: "Đang sử dụng",
    },
    {
      id: "PT02",
      title: "Chuyển khoản",
      detail: "Tài khoản ngân hàng giả lập · Không chuyển tiền thật",
      state: "Đang sử dụng",
    },
  ],
  "Nhân sự": staff.map(([title, detail], i) => ({
    id: `NV${i + 1}`,
    title,
    detail,
    state: "Đang làm việc",
  })),
  "Lịch làm việc": staff.map(([title, detail], i) => ({
    id: `CA${i + 1}`,
    title,
    detail: `${detail} · ${dateVN(today)}`,
    state: i % 2 ? "13:00–17:00" : "08:00–12:00",
  })),
  "Dịch vụ & bảng giá": services.map((title, i) => ({
    id: `DV${i + 1}`,
    title,
    detail: money(prices[i]),
    state: "Đang cung cấp",
  })),
  "Kho tri thức": [
    {
      id: "TL01",
      title: "Quy trình tiếp nhận và đặt lịch",
      detail: "Nguồn nội bộ giả lập · Phiên bản 1.0",
      state: "Đã duyệt · Đã lập chỉ mục",
    },
    {
      id: "TL02",
      title: "Hướng dẫn sử dụng cổng phụ huynh",
      detail: "Tài liệu minh họa · Phiên bản 1.1",
      state: "Chờ kiểm duyệt",
    },
  ],
  "Sao lưu": [
    {
      id: "SL01",
      title: "Bản sao lưu minh họa",
      detail: dateVN(today),
      state: "Khả dụng",
    },
  ],
  "Mẫu thực đơn": [
    {
      id: "MT01",
      title: "Mẫu thực đơn theo tuần",
      detail: "Bữa sáng, bữa phụ, bữa trưa và bữa tối",
      state: "Bản nháp minh họa",
    },
  ],
  "Thông báo": [
    {
      id: "TB01",
      title: "Nhắc nhở lịch hẹn",
      detail: "Kiểm tra lịch hẹn sắp tới trong mục Lịch hẹn.",
      state: "Chưa đọc",
    },
    {
      id: "TB02",
      title: "Chào mừng đến với NurtureCare",
      detail: "Dữ liệu trong ứng dụng chỉ dùng để trình diễn.",
      state: "Chưa đọc",
    },
  ],
};
