import {
  dateVN,
  foodSeed,
  initialRecords,
  prices,
  seedBills,
  seedDiary,
  seedMeasures,
  seedPatients,
  seedPlans,
  seedVisits,
  today,
  type Bill,
  type Entry,
  type Log,
  type Measure,
  type Patient,
  type Plan,
  type RecordItem,
  type Visit,
} from '@/mocks/demo';
import {
  emptyWorkflow,
  type Workflow,
} from '@/services/workflow';

export type AppData = {
  patients: Patient[];
  visits: Visit[];
  bills: Bill[];
  measures: Measure[];
  plans: Plan[];
  diary: Entry[];
  records: Record<string, RecordItem[]>;
  logs: Log[];
  fees: number[];
  workflow: Workflow;
};

export function createInitialAppData(): AppData {
  return {
    patients: seedPatients,
    visits: seedVisits,
    bills: seedBills.map((bill, index) =>
      index === 2
        ? {
            ...bill,
            received: bill.amounts[0],
            method: 'Chuyển khoản',
            reference: 'DEMO-013',
            recordedAt: `${dateVN(today)} 09:00`,
          }
        : bill,
    ),
    measures: seedMeasures,
    plans: seedPlans,
    diary: seedDiary,
    records: { ...initialRecords, 'Thực phẩm': foodSeed },
    logs: [
      {
        who: 'Hệ thống demo',
        action: 'Khởi tạo',
        target: 'Dữ liệu minh họa',
        at: `${dateVN(today)} 08:00`,
        result: 'Thành công',
      },
    ],
    fees: prices,
    workflow: {
      ...emptyWorkflow,
      publications: [
        {
          id: 'DD1',
          patient: 'BN0001',
          kind: 'roadmap',
          title: seedPlans[0].title,
          text: seedPlans[0].note,
          date: today,
          actor: 'CG. Phạm Bảo Ngọc',
          plan: seedPlans[0],
          version: 1,
        },
        {
          id: 'LN01',
          patient: 'BN0001',
          kind: 'reminder',
          title: 'Nhắc theo dõi lịch tái khám',
          text: 'Vui lòng liên hệ phòng khám để kiểm tra lịch tái khám. Nội dung minh họa.',
          date: today,
          actor: 'BS. Nguyễn Hoàng Yến',
          version: 1,
        },
        {
          id: 'LH0021',
          patient: 'BN0001',
          kind: 'history',
          title: 'Tóm tắt lượt khám minh họa',
          text: 'Nhân viên phòng khám đã rà soát hồ sơ mẫu. Không phải kết quả y tế thật.',
          date: today,
          actor: 'BS. Nguyễn Hoàng Yến',
          version: 1,
        },
      ],
    },
  };
}
