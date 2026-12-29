import { useEffect, useState, type FormEvent, type ReactNode } from 'react';
import { apiRequest, ApiError } from '@/services/api/client';
import { useAuth } from '@/features/auth/AuthProvider';
import { can, roleLabels } from '@/features/auth/permissions';
import { Badge, Button, Empty, FormField, Modal, Pager, SectionTitle, Table, Tabs, field, panel } from '@/shared/components/ui';

type UserRow = { id: string; login_name: string; active: boolean; must_change_password: boolean; role_codes: string[] };
type StaffRow = { id: string; display_name: string; job_title: string; active: boolean; user_id: string | null; login_name: string | null; role_codes: string[] };
type ScheduleRow = { id: string; staff_id: string; staff_name: string; work_date: string; start_time: string; end_time: string; canceled: boolean };
type ServiceRow = { id: string; code: string; name: string; category: string; active: boolean };
type RoleRow = { id: string; code: string; name: string; permission_codes: string[]; allowed_permission_codes: string[]; protected: boolean };
type Page<T> = { items: T[]; total: number; limit: number; offset: number };
type Edit = { title: string; content: ReactNode; submit: (data: FormData) => Promise<unknown> };

function useData<T>(path: string, version = 0) {
  const [data, setData] = useState<T | null>(null);
  const [error, setError] = useState('');
  const [loading, setLoading] = useState(true);
  useEffect(() => {
    let live = true;
    setData(null); setError(''); setLoading(true);
    apiRequest<T>(path).then(result => { if (live) setData(result); })
      .catch(e => { if (live) setError(e instanceof ApiError && e.status === 403 ? 'Bạn không có quyền thực hiện thao tác này.' : e.message); })
      .finally(() => { if (live) setLoading(false); });
    return () => { live = false; };
  }, [path, version]);
  return { data, error, loading };
}
const value = (data: FormData, key: string) => String(data.get(key) || '');
const activeBadge = (active: boolean) => <Badge tone={active ? 'green' : 'slate'}>{active ? 'Hoạt động' : 'Ngừng hoạt động'}</Badge>;
function TextField({ label, name, initial = '', required = true, type = 'text', minLength, maxLength = 150 }: {
  label: string; name: string; initial?: string; required?: boolean; type?: string; minLength?: number; maxLength?: number;
}) {
  return <FormField label={label}><input className={field} name={name} defaultValue={initial} required={required}
    type={type} minLength={minLength} maxLength={maxLength} autoComplete={type === 'password' ? 'new-password' : 'off'}/></FormField>;
}
function RoleChecks({ selected = [] }: { selected?: string[] }) {
  return <fieldset className="grid gap-2"><legend className="mb-2 font-medium">Vai trò nhân viên</legend>
    {Object.entries(roleLabels).filter(([code]) => code !== 'customer').map(([code, label]) =>
      <label key={code} className="flex min-h-9 items-center gap-2"><input type="checkbox" name="role_codes" value={code} defaultChecked={selected.includes(code)}/>{label}</label>)}
  </fieldset>;
}
function EditDialog({ edit, close, saved }: { edit: Edit; close: () => void; saved: () => void }) {
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');
  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault(); setBusy(true); setError('');
    try { await edit.submit(new FormData(event.currentTarget)); saved(); close(); }
    catch (e) { setError((e as Error).message); }
    finally { setBusy(false); }
  }
  return <Modal title={edit.title} onClose={() => { if (!busy) close(); }}><form className="grid gap-4" onSubmit={e => void submit(e)}>
    {edit.content}{error && <p role="alert" className="text-red-700">{error}</p>}
    <div className="flex justify-end gap-2"><Button disabled={busy} onClick={close}>Hủy</Button>
      <Button type="submit" kind="primary" disabled={busy}>{busy ? 'Đang lưu…' : 'Xác nhận'}</Button></div>
  </form></Modal>;
}

export default function Administration({ area }: { area: 'accounts' | 'operations' }) {
  const auth = useAuth();
  const definitions = area === 'accounts'
    ? [{ name: 'Tài khoản', permission: 'users.read' }, { name: 'Phân quyền', permission: 'roles.read' }]
    : [{ name: 'Nhân sự', permission: 'staff.read' }, { name: 'Lịch làm việc', permission: 'schedules.read' }, { name: 'Danh mục dịch vụ', permission: 'services.read' }];
  const available = definitions.filter(item => can(auth.user, item.permission)).map(item => item.name);
  const [chosen, setChosen] = useState('');
  const tab = available.includes(chosen) ? chosen : available[0];
  if (!tab) return <Empty title="Không có quyền truy cập" detail="Quyền được kiểm tra tại máy chủ."/>;
  return <>
    <SectionTitle title={area === 'accounts' ? 'Cài đặt hệ thống' : 'Nhân sự & vận hành'} detail="Quản lý thông tin phòng khám."/>
    <Tabs items={available} value={tab} onChange={setChosen}/>
    <AdministrationTable key={tab} tab={tab}/>
  </>;
}

function AdministrationTable({ tab }: { tab: string }) {
  const auth = useAuth();
  const allowed = (permission: string) => can(auth.user, permission);
  const [version, setVersion] = useState(0);
  const [query, setQuery] = useState('');
  const [status, setStatus] = useState('');
  const [role, setRole] = useState('');
  const [job, setJob] = useState('');
  const [category, setCategory] = useState('');
  const [staffFilter, setStaffFilter] = useState('');
  const [start, setStart] = useState('');
  const [end, setEnd] = useState('');
  const [page, setPage] = useState(0);
  const [edit, setEdit] = useState<Edit | null>(null);
  const [notice, setNotice] = useState('');
  const resource = tab === 'Tài khoản' ? 'users' : tab === 'Phân quyền' ? 'roles' : tab === 'Nhân sự' ? 'staff' : tab === 'Lịch làm việc' ? 'schedules' : 'services';
  const params = new URLSearchParams({ limit: '25', offset: String(page * 25) });
  if (query) params.set('q', query);
  if (status) params.set(resource === 'schedules' ? 'canceled' : 'active', status);
  if (role) params.set('role', role);
  if (job) params.set('job_title', job);
  if (category) params.set('category', category);
  if (staffFilter) params.set('staff_id', staffFilter);
  if (start) params.set('start', start);
  if (end) params.set('end', end);
  const path = '/admin/' + resource + (resource === 'roles' ? '' : '?' + params);
  const { data, loading, error } = useData<Page<UserRow | StaffRow | ScheduleRow | ServiceRow | RoleRow>>(path, version);
  const saved = () => { setVersion(v => v + 1); setNotice('Đã lưu thay đổi.'); void auth.refresh(); };
  const write = (method: string, path: string, body?: unknown) => apiRequest(path, { method, body: body === undefined ? undefined : JSON.stringify(body) });
  const confirm = (title: string, message: string, method: string, path: string, body?: unknown) => setEdit({
    title, content: <p>{message}</p>, submit: () => write(method, path, body),
  });
  const createUser = () => setEdit({ title: 'Tạo tài khoản nhân viên',
    content: <><TextField label="Tên đăng nhập" name="login_name" minLength={3} maxLength={100}/><TextField label="Mật khẩu tạm thời" name="temporary_password" type="password" minLength={5} maxLength={20}/><p className="text-muted">Người dùng phải đổi mật khẩu khi đăng nhập. Giao mật khẩu qua kênh riêng an toàn.</p><RoleChecks/></>,
    submit: d => write('POST', '/admin/users', { login_name: value(d, 'login_name'), temporary_password: value(d, 'temporary_password'), role_codes: d.getAll('role_codes') }),
  });
  const staffEdit = (row?: StaffRow) => setEdit({ title: row ? 'Cập nhật nhân viên' : 'Thêm nhân viên',
    content: <><TextField label="Họ tên nhân viên" name="display_name" initial={row?.display_name}/><TextField label="Chức vụ" name="job_title" initial={row?.job_title} required={false} maxLength={100}/>
      <AccountSelect initial={row?.user_id || ''}/><label className="flex items-center gap-2"><input name="active" type="checkbox" defaultChecked={row?.active ?? true}/>Đang làm việc</label></>,
    submit: d => write(row ? 'PUT' : 'POST', '/admin/staff' + (row ? '/' + row.id : ''),
      { display_name: value(d, 'display_name'), job_title: value(d, 'job_title'), user_id: value(d, 'user_id') || null, active: d.has('active') }),
  });
  const scheduleEdit = (row?: ScheduleRow) => setEdit({ title: row ? 'Cập nhật lịch làm việc' : 'Thiết lập lịch làm việc',
    content: <><StaffSelect initial={row?.staff_id || ''} fixed={!!row}/><TextField label="Ngày làm việc" name="work_date" type="date" initial={row?.work_date}/>
      <TextField label="Giờ bắt đầu" name="start_time" type="time" initial={row?.start_time}/><TextField label="Giờ kết thúc" name="end_time" type="time" initial={row?.end_time}/>
      <p className="text-muted">Ca trong cùng ngày. Các ca liền nhau được phép; ca chồng lấn bị từ chối.</p></>,
    submit: d => write(row ? 'PUT' : 'POST', '/admin/schedules' + (row ? '/' + row.id : ''),
      { staff_id: value(d, 'staff_id'), work_date: value(d, 'work_date'), start_time: value(d, 'start_time'), end_time: value(d, 'end_time') }),
  });
  const serviceEdit = (row?: ServiceRow) => setEdit({ title: row ? 'Chỉnh sửa dịch vụ' : 'Tạo dịch vụ',
    content: <><TextField label="Mã dịch vụ" name="code" initial={row?.code} maxLength={30}/><TextField label="Tên dịch vụ" name="name" initial={row?.name}/>
      <FormField label="Phân loại"><select className={field} name="category" defaultValue={row?.category || 'general'}>{Object.entries(categories).map(([code, label]) => <option key={code} value={code}>{label}</option>)}</select></FormField></>,
    submit: d => write(row ? 'PUT' : 'POST', '/admin/services' + (row ? '/' + row.id : ''),
      { code: value(d, 'code').trim().toUpperCase(), name: value(d, 'name'), category: value(d, 'category') }),
  });
  let head: string[] = [], rows: ReactNode[][] = [];
  const actions = (children: ReactNode) => <div className="flex flex-wrap gap-1">{children}</div>;
  if (resource === 'users') {
    head = ['Tên đăng nhập', 'Vai trò', 'Trạng thái', 'Thao tác'];
    rows = ((data?.items || []) as UserRow[]).map(row => [
      <strong>{row.login_name}</strong>, row.role_codes.map(code => roleLabels[code] || code).join(', '),
      <>{activeBadge(row.active)}{row.must_change_password && <Badge tone="amber">Cần đổi mật khẩu</Badge>}</>,
      actions(<>
        {allowed('users.update') && <Button onClick={() => setEdit({ title: 'Cập nhật tài khoản', content: <TextField label="Tên đăng nhập" name="login_name" initial={row.login_name} minLength={3} maxLength={100}/>, submit: d => write('PATCH', '/admin/users/' + row.id, { login_name: value(d, 'login_name') }) })}>Sửa</Button>}
        {allowed('roles.assign') && row.id !== auth.user?.id && <Button onClick={() => setEdit({ title: 'Gán vai trò', content: <RoleChecks selected={row.role_codes}/>, submit: d => write('PUT', '/admin/users/' + row.id + '/roles', { role_codes: d.getAll('role_codes') }) })}>Vai trò</Button>}
        {allowed('users.disable') && <Button onClick={() => confirm('Thay đổi trạng thái', row.active ? 'Vô hiệu hóa tài khoản và thu hồi các phiên đăng nhập?' : 'Kích hoạt lại tài khoản?', 'PATCH', '/admin/users/' + row.id + '/status', { active: !row.active })}>{row.active ? 'Vô hiệu hóa' : 'Kích hoạt'}</Button>}
        {allowed('users.reset_password') && row.id !== auth.user?.id && <Button onClick={() => setEdit({ title: 'Đặt lại mật khẩu', content: <TextField label="Mật khẩu tạm thời mới" name="temporary_password" type="password" minLength={5} maxLength={20}/>, submit: d => write('POST', '/admin/users/' + row.id + '/reset-password', { temporary_password: value(d, 'temporary_password') }) })}>Đặt lại mật khẩu</Button>}
        {allowed('users.revoke_sessions') && <Button onClick={() => confirm('Thu hồi phiên', 'Đăng xuất tất cả phiên của tài khoản này?', 'POST', '/admin/users/' + row.id + '/revoke-sessions')}>Thu hồi phiên</Button>}
      </>),
    ]);
  } else if (resource === 'roles') {
    head = ['Vai trò', 'Quyền được cấp', 'Thao tác'];
    rows = ((data?.items || []) as RoleRow[]).map(row => [<strong>{row.name}</strong>,
      <div className="flex max-w-3xl flex-wrap gap-1">{row.permission_codes.length ? row.permission_codes.map(code => <Badge key={code} dot={false}>{code}</Badge>) : 'Không có quyền back office'}</div>,
      row.protected ? <Badge>Vai trò hệ thống</Badge> : allowed('permissions.manage') && <Button onClick={() => setEdit({
        title: 'Điều chỉnh quyền: ' + row.name,
        content: <fieldset className="grid gap-2"><legend className="mb-2 text-muted">Chỉ được cấp các quyền trong chính sách của vai trò.</legend>{row.allowed_permission_codes.map(code => <label key={code} className="flex min-h-9 items-center gap-2"><input name="permission_codes" value={code} type="checkbox" defaultChecked={row.permission_codes.includes(code)}/>{code}</label>)}</fieldset>,
        submit: d => write('PUT', '/admin/roles/' + row.code + '/permissions', { permission_codes: d.getAll('permission_codes') }),
      })}>Điều chỉnh</Button>,
    ]);
  } else if (resource === 'staff') {
    head = ['Nhân viên', 'Chức vụ / vai trò', 'Tài khoản', 'Trạng thái', 'Thao tác'];
    rows = ((data?.items || []) as StaffRow[]).map(row => [<strong>{row.display_name}</strong>,
      <>{row.job_title}<p className="text-muted">{row.role_codes.map(code => roleLabels[code]).join(', ')}</p></>,
      row.login_name || 'Chưa liên kết', activeBadge(row.active), actions(<>
        <Button onClick={() => setEdit({ title: 'Chi tiết nhân viên', content: <StaffDetail id={row.id}/>, submit: async () => undefined })}>Chi tiết</Button>
        {allowed('staff.update') && <Button onClick={() => staffEdit(row)}>Sửa</Button>}</>),
    ]);
  } else if (resource === 'schedules') {
    head = ['Nhân viên', 'Ngày làm việc', 'Giờ làm việc', 'Trạng thái', 'Thao tác'];
    rows = ((data?.items || []) as ScheduleRow[]).map(row => [row.staff_name, row.work_date, row.start_time + ' – ' + row.end_time,
      <Badge tone={row.canceled ? 'slate' : 'green'}>{row.canceled ? 'Đã hủy' : 'Đã xếp lịch'}</Badge>,
      actions(!row.canceled && <>{allowed('schedules.update') && <Button onClick={() => scheduleEdit(row)}>Sửa</Button>}
        {allowed('schedules.cancel') && <Button onClick={() => confirm('Hủy lịch làm việc', 'Hủy ca làm việc này?', 'POST', '/admin/schedules/' + row.id + '/cancel')}>Hủy lịch</Button>}</>),
    ]);
  } else {
    head = ['Mã dịch vụ', 'Tên dịch vụ', 'Phân loại', 'Trạng thái', 'Thao tác'];
    rows = ((data?.items || []) as ServiceRow[]).map(row => [row.code, <strong>{row.name}</strong>, categories[row.category] || row.category, activeBadge(row.active),
      actions(<>{allowed('services.update') && <Button onClick={() => serviceEdit(row)}>Sửa</Button>}
        {allowed('services.deactivate') && <Button onClick={() => confirm('Trạng thái dịch vụ', row.active ? 'Ngừng cung cấp dịch vụ này?' : 'Kích hoạt dịch vụ này?', 'PATCH', '/admin/services/' + row.id + '/status', { active: !row.active })}>{row.active ? 'Ngừng cung cấp' : 'Kích hoạt'}</Button>}</>),
    ]);
  }
  const filterChange = (set: (value: string) => void, value: string) => { set(value); setPage(0); };
  return <>
    <div className="flex flex-wrap items-end gap-3">
      {!['roles', 'schedules'].includes(resource) && <FormField label="Tìm kiếm"><input className={field} value={query} onChange={e => filterChange(setQuery, e.target.value)} placeholder="Tên hoặc mã…"/></FormField>}
      {resource !== 'roles' && <FormField label="Trạng thái"><select className={field} value={status} onChange={e => filterChange(setStatus, e.target.value)}>
        {resource === 'schedules' ? <><option value="">Ca đang hoạt động</option><option value="true">Đã hủy</option></> : <><option value="">Tất cả</option><option value="true">Hoạt động</option><option value="false">Ngừng hoạt động</option></>}
      </select></FormField>}
      {['users', 'staff'].includes(resource) && <FormField label="Lọc vai trò"><select className={field} value={role} onChange={e => filterChange(setRole, e.target.value)}><option value="">Tất cả</option>{Object.entries(roleLabels).filter(([code]) => code !== 'customer').map(([code, label]) => <option key={code} value={code}>{label}</option>)}</select></FormField>}
      {resource === 'staff' && <FormField label="Lọc chức vụ"><input className={field} value={job} onChange={e => filterChange(setJob, e.target.value)}/></FormField>}
      {resource === 'services' && <FormField label="Phân loại"><select className={field} value={category} onChange={e => filterChange(setCategory, e.target.value)}><option value="">Tất cả</option>{Object.entries(categories).map(([code, label]) => <option key={code} value={code}>{label}</option>)}</select></FormField>}
      {resource === 'schedules' && <><ScheduleStaffFilter value={staffFilter} onChange={next => filterChange(setStaffFilter, next)}/><FormField label="Từ ngày"><input className={field} type="date" value={start} onChange={e => filterChange(setStart, e.target.value)}/></FormField><FormField label="Đến ngày"><input className={field} type="date" value={end} onChange={e => filterChange(setEnd, e.target.value)}/></FormField></>}
      <div className="ml-auto flex gap-2"><Button onClick={() => setVersion(v => v + 1)}>Tải lại</Button>
        {resource === 'users' && allowed('users.create') && <Button kind="primary" icon="plus" onClick={createUser}>Tạo tài khoản</Button>}
        {resource === 'staff' && allowed('staff.create') && <Button kind="primary" icon="plus" onClick={() => staffEdit()}>Thêm nhân viên</Button>}
        {resource === 'schedules' && allowed('schedules.create') && <Button kind="primary" icon="plus" onClick={() => scheduleEdit()}>Thêm lịch</Button>}
        {resource === 'services' && allowed('services.create') && <Button kind="primary" icon="plus" onClick={() => serviceEdit()}>Tạo dịch vụ</Button>}
      </div>
    </div>
    {notice && <p role="status" className="text-brand">{notice}</p>}
    {resource === 'roles' && allowed('permissions.read') && <PermissionCatalog/>}
    <section className={panel}>
      {loading ? <p role="status" className="p-6">Đang tải dữ liệu…</p> : error ? <p role="alert" className="p-6 text-red-700">{error}</p> : <Table head={head} rows={rows}/>}
      {data && resource !== 'roles' && <Pager count={data.total} page={page} size={25} onChange={setPage}/>}
    </section>
    {edit && <EditDialog edit={edit} close={() => setEdit(null)} saved={saved}/>}
  </>;
}
const categories: Record<string, string> = { general: 'Tổng quát', pediatrics: 'Khám nhi', nutrition: 'Dinh dưỡng', combined: 'Kết hợp' };
function AccountSelect({ initial }: { initial: string }) {
  const [selected, setSelected] = useState(initial);
  const { data, error, loading } = useData<{ items: { id: string; login_name: string }[] }>('/admin/staff/account-options');
  return <FormField label="Liên kết tài khoản"><input type="hidden" name="user_id" value={selected}/><select className={field} value={selected} onChange={e => setSelected(e.target.value)} disabled={loading || !!error}>
    <option value="">Chưa liên kết</option>{data?.items.map(item => <option key={item.id} value={item.id}>{item.login_name}</option>)}
  </select>{error && <span role="alert" className="text-red-700">{error}</span>}</FormField>;
}
function StaffSelect({ initial, fixed }: { initial: string; fixed: boolean }) {
  const [selected, setSelected] = useState(initial);
  const { data, error } = useData<{ items: { id: string; display_name: string; active: boolean }[] }>('/admin/schedules/staff-options');
  return <FormField label="Nhân viên"><select className={field} name="staff_id" required value={selected} onChange={e => setSelected(e.target.value)}>
    <option value="">Chọn nhân viên</option>{data?.items.filter(row => fixed ? row.id === initial : row.active).map(row => <option key={row.id} value={row.id}>{row.display_name}</option>)}
  </select>{error && <span role="alert" className="text-red-700">{error}</span>}</FormField>;
}
function StaffDetail({ id }: { id: string }) {
  const { data, error, loading } = useData<StaffRow>('/admin/staff/' + id);
  if (loading) return <p>Đang tải…</p>;
  if (error || !data) return <p role="alert">{error}</p>;
  return <dl className="grid gap-2"><dt>Họ tên</dt><dd className="font-semibold">{data.display_name}</dd><dt>Chức vụ</dt><dd>{data.job_title || 'Chưa cập nhật'}</dd><dt>Tài khoản</dt><dd>{data.login_name || 'Chưa liên kết'}</dd><dt>Mã nhân viên</dt><dd className="break-all">{data.id}</dd><dt>Trạng thái</dt><dd>{activeBadge(data.active)}</dd></dl>;
}
function PermissionCatalog() {
  const { data, error } = useData<{ items: string[] }>('/admin/permissions');
  return <details className={panel + ' p-3'}><summary className="cursor-pointer font-semibold">Danh mục quyền hệ thống</summary>
    {error ? <p role="alert">{error}</p> : <div className="mt-3 flex flex-wrap gap-1">{data?.items.map(code => <Badge key={code} dot={false}>{code}</Badge>)}</div>}
  </details>;
}

function ScheduleStaffFilter({ value, onChange }: { value: string; onChange: (value: string) => void }) {
  const { data, error } = useData<{ items: { id: string; display_name: string }[] }>('/admin/schedules/staff-options');
  return <FormField label="Lọc nhân viên"><select className={field} value={value} onChange={e => onChange(e.target.value)}>
    <option value="">Tất cả nhân viên</option>{data?.items.map(row => <option key={row.id} value={row.id}>{row.display_name}</option>)}
  </select>{error && <span role="alert" className="text-red-700">{error}</span>}</FormField>;
}
