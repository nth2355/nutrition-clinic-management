import { appConfig } from '@/config/app';

export class ApiError extends Error {
  constructor(public status: number, message: string, public fields: string[] = []) { super(message); }
}
let csrfToken = '';
let csrfPending: Promise<string> | null = null;
export function clearCsrf() { csrfToken = ''; }
async function getCsrf(): Promise<string> {
  if (csrfToken) return csrfToken;
  if (!csrfPending) csrfPending = apiRequest<{ csrf_token: string }>('/auth/csrf')
    .then(data => { csrfToken = data.csrf_token; return csrfToken; })
    .finally(() => { csrfPending = null; });
  return csrfPending;
}
export async function apiRequest<T>(path: string, init: RequestInit = {}, retryCsrf = true): Promise<T> {
  if (!appConfig.apiBaseUrl) throw new ApiError(0, 'Chưa cấu hình địa chỉ máy chủ.');
  const method = (init.method || 'GET').toUpperCase();
  const write = !['GET', 'HEAD', 'OPTIONS'].includes(method);
  const headers = new Headers(init.headers);
  if (init.body) headers.set('Content-Type', 'application/json');
  if (write) headers.set('X-CSRF-Token', await getCsrf());
  let response: Response;
  try {
    response = await fetch(appConfig.apiBaseUrl.replace(/\/$/, '') + (path.startsWith('/') ? path : '/' + path),
      { ...init, method, headers, credentials: 'include' });
  } catch { throw new ApiError(0, 'Không kết nối được máy chủ. Vui lòng thử lại.'); }
  const data = response.status === 204 ? null : await response.json().catch(() => null);
  if (!response.ok) {
    const message = data?.error?.message || 'Yêu cầu không thành công.';
    if (write && response.status === 403 && message === 'CSRF verification failed' && retryCsrf) {
      clearCsrf(); return apiRequest<T>(path, init, false);
    }
    if (response.status === 401) { clearCsrf(); window.dispatchEvent(new Event('auth:unauthorized')); }
    if (response.status === 403 && message !== 'CSRF verification failed')
      window.dispatchEvent(new Event('auth:permissions-changed'));
    throw new ApiError(response.status, message, data?.error?.fields || []);
  }
  return data as T;
}
