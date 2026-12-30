import { createContext, Fragment, useCallback, useContext, useEffect, useRef, useState, type ReactNode } from 'react';
import { apiRequest, ApiError, bindSession, clearCsrf } from '@/services/api/client';
import type { CurrentUser } from './permissions';

type AuthState = {
  user: CurrentUser | null; checking: boolean; error: string;
  refresh: () => Promise<void>; login: (name: string, password: string) => Promise<void>;
  logout: () => Promise<void>; changePassword: (oldPassword: string, newPassword: string) => Promise<void>;
};
const Context = createContext<AuthState | null>(null);
export function AuthProvider({ children }: { children: ReactNode }) {
  const [user, setUser] = useState<CurrentUser | null>(null);
  const [checking, setChecking] = useState(true);
  const [verifying, setVerifying] = useState(false);
  const [error, setError] = useState('');
  const refreshSequence = useRef(0);
  const refresh = useCallback(async () => {
    const sequence = ++refreshSequence.current;
    try {
      const identity = await apiRequest<CurrentUser>('/auth/me');
      if (sequence !== refreshSequence.current) return;
      if (!identity.session_context) throw new Error('Invalid session response');
      bindSession(identity.session_context); setUser(identity); setError('');
    } catch (e) {
      if (sequence !== refreshSequence.current) return;
      bindSession(null); setUser(null);
      setError(e instanceof ApiError && e.status === 401 ? '' : (e as Error).message);
    } finally {
      if (sequence === refreshSequence.current) { setChecking(false); setVerifying(false); }
    }
  }, []);
  useEffect(() => {
    void refresh();
    const expired = () => { ++refreshSequence.current; bindSession(null); setUser(null); setChecking(false); setVerifying(false); };
    const changed = () => { void refresh(); };
    const sessionChanged = () => { setVerifying(true); void refresh(); };
    window.addEventListener('auth:unauthorized', expired);
    window.addEventListener('auth:permissions-changed', changed);
    window.addEventListener('auth:session-changed', sessionChanged);
    window.addEventListener('focus', changed);
    return () => {
      ++refreshSequence.current;
      window.removeEventListener('auth:unauthorized', expired);
      window.removeEventListener('auth:permissions-changed', changed);
      window.removeEventListener('auth:session-changed', sessionChanged);
      window.removeEventListener('focus', changed);
    };
  }, [refresh]);
  const login = async (login_name: string, password: string) => {
    const identity = await apiRequest<CurrentUser>('/auth/login', {
      method: 'POST', body: JSON.stringify({ login_name, password }),
    });
    ++refreshSequence.current; bindSession(identity.session_context); clearCsrf(); setUser(identity); setError('');
  };
  const logout = async () => {
    try { await apiRequest('/auth/logout', { method: 'POST' }); ++refreshSequence.current; bindSession(null); clearCsrf(); setUser(null); setError(''); }
    catch (e) { setError((e as Error).message); }
  };
  const changePassword = async (current_password: string, new_password: string) => {
    await apiRequest('/auth/change-password', { method: 'POST', body: JSON.stringify({ current_password, new_password }) });
    clearCsrf(); await refresh();
  };
  return <Context.Provider value={{ user, checking, error, refresh, login, logout, changePassword }}><Fragment key={user?.session_context || 'anonymous'}>
    <div inert={verifying} aria-busy={verifying}>{children}</div>
    {verifying && <div role="status" className="fixed inset-0 z-[100] grid place-items-center bg-white/80">Đang kiểm tra phiên đăng nhập…</div>}
  </Fragment></Context.Provider>;
}
export function useAuth() {
  const state = useContext(Context);
  if (!state) throw new Error('AuthProvider is required');
  return state;
}
