import { Avatar, Button, Icon, IconButton, panel, Person } from '@/shared/components/ui';
import type { Patient, Role } from '@/mocks/demo';

type StaffHeaderProps = {
  collapsed: boolean;
  view: string;
  role: Role;
  username: string;
  global: string;
  accountMenu: boolean;
  unread: boolean;
  showAI: boolean;
  searchResults: Patient[];
  onToggleCollapse: () => void;
  onToggleMobile: () => void;
  onGlobalChange: (value: string) => void;
  onOpenProfile: (id: string) => void;
  onGo: (name: string) => void;
  onLaunchAI: () => void;
  onToggleAccount: () => void;
  onOpenPortal: () => void;
  onSignOut: () => void;
  onChangePassword: () => void;
};

export function StaffHeader({
  collapsed,
  view,
  role,
  username,
  global,
  accountMenu,
  unread,
  showAI,
  searchResults,
  onToggleCollapse,
  onToggleMobile,
  onGlobalChange,
  onOpenProfile,
  onGo,
  onLaunchAI,
  onToggleAccount,
  onOpenPortal,
  onSignOut,
  onChangePassword,
}: StaffHeaderProps) {
  return (
    <header className="sticky top-0 z-20 flex min-h-[65px] items-center gap-1.5 border-b border-line bg-white px-2.5 sm:gap-3 sm:px-5 print:hidden">
      <div className="lg:hidden"><IconButton name="menu" label="Mở menu" onClick={onToggleMobile} /></div>
      <div className="hidden lg:block"><IconButton name="panel" label={collapsed ? 'Mở rộng sidebar' : 'Thu gọn sidebar'} onClick={onToggleCollapse} /></div>
      <div className="hidden shrink-0 items-center gap-2 text-muted md:flex"><span>Phòng khám</span><Icon name="right" size={14} /><strong className="text-slate-800">{view}</strong></div>
      <div className="relative ml-auto min-w-0 flex-1 sm:max-w-[320px]">
        <label className="flex min-h-11 items-center gap-2 rounded-lg border border-line bg-slate-50 px-2.5 text-muted">
          <Icon name="search" size={17} />
          <input className="min-w-0 flex-1 bg-transparent text-sm text-ink placeholder:text-muted" placeholder="Tìm kiếm…" aria-label="Tìm kiếm theo quyền truy cập" value={global} onKeyDown={(event) => { if (event.key === 'Escape') onGlobalChange(''); if (event.key === 'Enter' && searchResults[0]) onOpenProfile(searchResults[0].id); }} onChange={(event) => onGlobalChange(event.target.value)} />
          <span className="hidden whitespace-nowrap rounded border border-line bg-white px-1.5 py-0.5 text-xs xl:block">Hồ sơ</span>
        </label>
        {global && (
          <div className={`${panel} absolute right-0 top-full mt-1 w-[min(82vw,320px)] p-2 shadow-lg`}>
            {searchResults.length ? searchResults.map((patient) => (
              <button key={patient.id} onClick={() => onOpenProfile(patient.id)} className="block min-h-11 w-full rounded-lg p-2 text-left hover:bg-teal-50"><Person p={patient} /></button>
            )) : <p className="p-2 text-muted">Không tìm thấy hồ sơ trong phạm vi quyền hạn.</p>}
          </div>
        )}
      </div>
      <IconButton name="bell" label="Thông báo" onClick={() => onGo('Thông báo')}>
        {unread && <span className="absolute right-[11px] top-[9px] size-2 rounded-full border border-white bg-red-600" />}
      </IconButton>
      {showAI && <>
        <div className="hidden sm:block"><Button kind="copilot" icon="spark" onClick={onLaunchAI}>AI Agent</Button></div>
        <div className="sm:hidden"><IconButton name="spark" label="Mở AI Agent" onClick={onLaunchAI} /></div>
      </>}
      <div className="relative ml-0.5 sm:border-l sm:border-line sm:pl-2.5">
        <button aria-expanded={accountMenu} aria-label="Menu tài khoản" onClick={onToggleAccount} className="flex min-h-11 items-center gap-2 rounded-lg px-1 text-left hover:bg-slate-50">
          <Avatar name={username} />
          <span className="hidden xl:block"><strong className="block font-semibold">{username}</strong><span className="text-sm text-muted">{role}</span></span>
          <Icon name="down" size={14} className="hidden text-muted sm:block" />
        </button>
        {accountMenu && (
          <div className={`${panel} absolute right-0 top-full mt-1 grid w-60 gap-2 p-3 shadow-lg`}>
            <strong>{username}</strong><span className="text-muted">{role}</span>
            <Button onClick={onChangePassword}>Đổi mật khẩu</Button>
            <Button onClick={onOpenPortal}>Thông tin cổng khách hàng</Button>
            <Button icon="logout" onClick={onSignOut}>Đăng xuất nhân viên</Button>
            <Button onClick={onToggleAccount}>Đóng menu</Button>
          </div>
        )}
      </div>
    </header>
  );
}
