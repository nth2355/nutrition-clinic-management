import { useState, type FormEvent, type ReactNode } from 'react';
import { Button, Empty, FormField, Icon, field, panel } from '@/shared/components/ui';
import { useHashRoute } from '@/shared/hooks/useHashRoute';
import { useAuth } from './AuthProvider';

export function AuthGate({ children }: { children: ReactNode }) {
  const auth = useAuth();
  const hash = useHashRoute();
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');
  const frame = (content: ReactNode) => <main className="grid min-h-dvh place-items-center bg-slate-50 p-4"><section className={panel + ' grid w-full max-w-md gap-4 p-6'}>
    <Icon name="cross" className="text-brand" size={28}/><h1 className="text-2xl font-bold">NurtureCare</h1>{content}
  </section></main>;
  const submit = async (event: FormEvent<HTMLFormElement>, change = false) => {
    event.preventDefault(); setBusy(true); setError('');
    const form = event.currentTarget;
    const data = new FormData(form);
    try {
      if (change) {
        if (data.get('new_password') !== data.get('confirm')) throw new Error('Mật khẩu xác nhận không khớp.');
        await auth.changePassword(String(data.get('password')), String(data.get('new_password')));
        location.hash = '#/staff/dashboard';
      } else await auth.login(String(data.get('login_name')), String(data.get('password')));
      form.reset();
    } catch (e) { setError((e as Error).message); }
    finally { setBusy(false); }
  };
  if (auth.checking) return frame(<p role="status">Đang kiểm tra phiên đăng nhập…</p>);
  if (auth.error) return frame(<><p role="alert" className="text-red-700">{auth.error}</p><Button onClick={() => void auth.refresh()}>Thử kết nối lại</Button></>);
  if (!auth.user) return frame(<>
    <p className="text-muted">Đăng nhập tài khoản nhân viên của phòng khám.</p>
    <form className="grid gap-4" onSubmit={e => void submit(e)}>
      <FormField label="Tên đăng nhập"><input name="login_name" className={field} autoComplete="username" required maxLength={100}/></FormField>
      <FormField label="Mật khẩu"><input name="password" type="password" className={field} autoComplete="current-password" required maxLength={128}/></FormField>
      {error && <p role="alert" className="text-red-700">{error}</p>}
      <Button type="submit" kind="primary" disabled={busy}>{busy ? 'Đang đăng nhập…' : 'Đăng nhập'}</Button>
    </form><p className="text-sm text-muted">Tài khoản khách hàng chưa được phát hành trong giai đoạn này.</p>
  </>);
  if (auth.user.must_change_password || hash === '#/auth/change-password') return frame(<>
    <h2 className="text-lg font-semibold">{auth.user.must_change_password ? 'Đổi mật khẩu tạm thời' : 'Đổi mật khẩu'}</h2>
    <p className="text-muted">Mật khẩu mới từ 5 đến 20 ký tự. Các phiên cũ sẽ được thu hồi.</p>
    <form className="grid gap-4" onSubmit={e => void submit(e, true)}>
      <FormField label="Mật khẩu hiện tại"><input name="password" type="password" className={field} required maxLength={128} autoComplete="current-password"/></FormField>
      <FormField label="Mật khẩu mới"><input name="new_password" type="password" className={field} required minLength={5} maxLength={20} autoComplete="new-password"/></FormField>
      <FormField label="Xác nhận mật khẩu mới"><input name="confirm" type="password" className={field} required minLength={5} maxLength={20} autoComplete="new-password"/></FormField>
      {error && <p role="alert" className="text-red-700">{error}</p>}
      <Button type="submit" kind="primary" disabled={busy}>Lưu mật khẩu</Button>
    </form>
    {!auth.user.must_change_password && <Button onClick={() => { location.hash = '#/staff/dashboard'; }}>Quay lại</Button>}
    <Button onClick={() => void auth.logout()}>Đăng xuất</Button>
  </>);
  if (!auth.user.roles.length) return frame(<><Empty title="Chưa được phân công vai trò" detail="Liên hệ quản trị viên để được cấp quyền."/><Button onClick={() => void auth.logout()}>Đăng xuất</Button></>);
  if (auth.user.roles.includes('customer')) return frame(<>
    <Empty title="Không có quyền truy cập Back Office" detail="Cổng khách hàng sẽ được triển khai theo vòng đời tài khoản ở Phase 6."/>
    <Button onClick={() => void auth.logout()}>Đăng xuất</Button>
  </>);
  return <>{children}</>;
}
