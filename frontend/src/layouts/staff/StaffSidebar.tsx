import { Avatar, Icon, IconButton, field } from '@/shared/components/ui';
import { roles, type Role } from '@/mocks/demo';

type NavItem = readonly [string, string];
type NavGroup = readonly NavItem[];

type StaffSidebarProps = {
  collapsed: boolean;
  mobile: boolean;
  role: Role;
  view: string;
  username: string;
  sections: readonly NavGroup[];
  allowed: readonly string[];
  onGo: (name: string) => void;
  onSwitchRole: (role: Role) => void;
  onToggleCollapse: () => void;
  onCloseMobile: () => void;
  onSignOut: () => void;
};

export function StaffSidebar({
  collapsed,
  mobile,
  role,
  view,
  username,
  sections,
  allowed,
  onGo,
  onSwitchRole,
  onToggleCollapse,
  onCloseMobile,
  onSignOut,
}: StaffSidebarProps) {
  return (
    <>
      {mobile && (
        <button
          className="fixed inset-0 z-30 bg-slate-950/35 lg:hidden"
          aria-label="Đóng menu"
          onClick={onCloseMobile}
        />
      )}
      <aside
        className={`fixed inset-y-0 left-0 z-40 flex flex-col border-r border-line bg-white print:hidden ${collapsed ? 'w-[236px] lg:w-[76px]' : 'w-[236px]'} ${mobile ? 'flex' : 'hidden lg:flex'}`}
      >
        <button onClick={() => onGo(allowed[0])} className="flex min-h-17 shrink-0 items-center gap-2.5 px-4 text-left" aria-label="NurtureCare — trang chính">
          <span className="grid size-10 shrink-0 place-items-center rounded-[11px] bg-brand text-white"><Icon name="cross" size={22} /></span>
          <span className={collapsed ? 'lg:hidden' : ''}>
            <strong className="block text-[18px] font-extrabold leading-tight tracking-[-.045em]">Nurture<span className="text-brand">Care</span></strong>
            <span className="block text-sm text-muted">Phòng khám nhi</span>
          </span>
        </button>
        <nav aria-label="Điều hướng chính" className="flex-1 space-y-2 overflow-y-auto px-3 pt-2">
          {sections.map((group, i) => {
            const links = group.filter((item) => allowed.includes(item[0]));
            return links.length > 0 && (
              <div key={i} className="grid gap-0.5">
                {i > 0 && <div className={`px-3 pb-1 pt-1.5 text-sm font-semibold text-muted ${collapsed ? 'lg:sr-only' : ''}`}>{['', 'Nghiệp vụ phòng khám', 'Tài chính & truy cập', 'Quản lý & hỗ trợ'][i]}</div>}
                {links.map(([name, icon]) => (
                  <button
                    key={name}
                    title={name}
                    aria-current={view === name ? 'page' : undefined}
                    onClick={() => onGo(name)}
                    className={`flex min-h-11 items-center gap-2.5 rounded-lg px-3 text-left font-medium transition-colors ${view === name ? 'bg-brand-soft font-semibold text-brand-hover' : 'text-muted hover:bg-slate-100 hover:text-ink'} ${collapsed ? 'lg:justify-center lg:px-1' : ''}`}
                  >
                    <Icon name={icon} size={18} />
                    <span className={collapsed ? 'lg:sr-only' : ''}>{name}</span>
                  </button>
                ))}
              </div>
            );
          })}
        </nav>
        <div className="mx-3 mb-2 mt-3 shrink-0 rounded-xl border border-line bg-slate-50 p-2.5">
          <div className={`flex items-center gap-2 font-semibold text-slate-700 ${collapsed ? 'lg:justify-center' : ''}`}>
            <Icon name="switch" size={16} />
            <span className={collapsed ? 'lg:sr-only' : ''}>Chế độ trình diễn</span>
          </div>
          <select aria-label="Chế độ trình diễn — chuyển vai trò" value={role} onChange={(event) => onSwitchRole(event.target.value as Role)} className={`${field} mt-2 px-1.5 ${collapsed ? 'lg:px-0 lg:text-[0px]' : ''}`}>
            {roles.map((item) => <option className="text-sm" key={item}>{item}</option>)}
          </select>
        </div>
        <div className={`mx-3 mb-2 flex items-center gap-2 border-t border-line pt-2 ${collapsed ? 'lg:justify-center' : ''}`}>
          <div className={`flex min-w-0 flex-1 items-center gap-2 ${collapsed ? 'lg:hidden' : ''}`}>
            <Avatar name={username} />
            <span className="truncate font-semibold">{username}</span>
          </div>
          <IconButton name="logout" label="Đăng xuất nhân viên" onClick={onSignOut} />
        </div>
      </aside>
    </>
  );
}
