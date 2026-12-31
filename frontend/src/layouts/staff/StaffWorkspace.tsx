import type { ReactNode } from 'react';
import { Badge, Button, Empty, panel } from '@/shared/components/ui';
import type { Role } from '@/mocks/demo';

type StaffWorkspaceProps = {
  view: string;
  role: Role;
  allowed: readonly string[];
  onGo: (name: string) => void;
  children: ReactNode;
};

export function StaffWorkspace({ view, role, allowed, onGo, children }: StaffWorkspaceProps) {
  if (!allowed.includes(view)) {
    return (
      <section className={panel}>
        <Empty title="Không có quyền truy cập" detail="Tài khoản hiện tại không có quyền mở khu vực này." />
        <div className="pb-4 text-center">
          <Button onClick={() => onGo(allowed[0])}>Về trang chính</Button>
        </div>
      </section>
    );
  }

  return (
    <>
      {children}
      <footer className="flex flex-wrap items-center gap-x-2 gap-y-1 py-1 text-muted">
        <Badge tone={['Nhân sự', 'Cài đặt', 'Bệnh nhân', 'Lịch khám', 'Tiếp nhận', 'Khám bệnh'].includes(view) ? 'green' : 'amber'} dot={false}>{['Nhân sự', 'Cài đặt', 'Bệnh nhân', 'Lịch khám', 'Tiếp nhận', 'Khám bệnh'].includes(view) ? 'DỮ LIỆU MÁY CHỦ' : 'CHẾ ĐỘ DEMO'}</Badge>
        <span>{['Nhân sự', 'Cài đặt', 'Bệnh nhân', 'Lịch khám', 'Tiếp nhận', 'Khám bệnh'].includes(view) ? 'Thay đổi được lưu tại phòng khám.' : 'Phân hệ chưa triển khai backend; chỉ dùng dữ liệu giả lập.'}</span>
      </footer>
    </>
  );
}
