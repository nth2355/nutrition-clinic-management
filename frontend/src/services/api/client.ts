import { appConfig } from '@/config/app';

export class ApiError extends Error {
  constructor(public status: number, message: string, public fields: string[] = []) { super(message); }
}
let csrfToken = '';
let csrfPending: Promise<string> | null = null;
let sessionContext: string | null = null;
let generation = 0;
export function clearCsrf() { csrfToken = ''; csrfPending = null; }
export function bindSession(context: string | null) {
  if (context !== sessionContext) {
    sessionContext = context; generation++; clearCsrf();
  }
}
function sessionChanged(): never {
  clearCsrf();
  window.dispatchEvent(new Event('auth:session-changed'));
  throw new ApiError(409, 'Phiên đăng nhập đã thay đổi. Vui lòng kiểm tra lại trước khi thao tác.');
}
async function getCsrf(): Promise<string> {
  if (csrfToken) return csrfToken;
  if (!csrfPending) {
    const started = generation;
    const pending = apiRequest<{ csrf_token: string; session_context: string }>('/auth/csrf')
      .then(data => {
        if (started !== generation || (sessionContext && data.session_context !== sessionContext))
          return sessionChanged();
        csrfToken = data.csrf_token;
        return csrfToken;
      })
      .finally(() => { if (csrfPending === pending) csrfPending = null; });
    csrfPending = pending;
  }
  return csrfPending;
}
export async function apiRequest<T>(path: string, init: RequestInit = {}): Promise<T> {
  if (!appConfig.apiBaseUrl) throw new ApiError(0, 'Chưa cấu hình địa chỉ máy chủ.');
  const started = generation;
  const method = (init.method || 'GET').toUpperCase();
  const write = !['GET', 'HEAD', 'OPTIONS'].includes(method);
  const headers = new Headers(init.headers);
  if (init.body) headers.set('Content-Type', 'application/json');
  if (write) headers.set('X-CSRF-Token', await getCsrf());
  if (started !== generation) return sessionChanged();
  let response: Response;
  try {
    response = await fetch(appConfig.apiBaseUrl.replace(/\/$/, '') + (path.startsWith('/') ? path : '/' + path),
      { ...init, method, headers, credentials: 'include' });
  } catch { throw new ApiError(0, 'Không kết nối được máy chủ. Vui lòng thử lại.'); }
  const data = response.status === 204 ? null : await response.json().catch(() => null);
  if (started !== generation) throw new ApiError(409, 'Phiên đăng nhập đã thay đổi. Vui lòng tải lại dữ liệu.');
  if (!response.ok) {
    let message = data?.error?.message || 'Yêu cầu không thành công.';
    if (write && response.status === 403 && message === 'CSRF verification failed') {
      clearCsrf(); window.dispatchEvent(new Event('auth:session-changed'));
      message = 'Phiên bảo vệ biểu mẫu đã thay đổi. Dữ liệu chưa được lưu; vui lòng kiểm tra và gửi lại.';
    }
    if (response.status === 401) { clearCsrf(); window.dispatchEvent(new Event('auth:unauthorized')); }
    if (response.status === 403 && data?.error?.message !== 'CSRF verification failed')
      window.dispatchEvent(new Event('auth:permissions-changed'));
    throw new ApiError(response.status, message, data?.error?.fields || []);
  }
  return data as T;
}
