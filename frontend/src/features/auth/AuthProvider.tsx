import { createContext, useCallback, useContext, useEffect, useState, type ReactNode } from 'react';
import { apiRequest, ApiError, clearCsrf } from '@/services/api/client';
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
  const [error, setError] = useState('');
  const refresh = useCallback(async () => {
    try { setUser(await apiRequest<CurrentUser>('/auth/me')); setError(''); }
    catch (e) { setUser(null); setError(e instanceof ApiError && e.status === 401 ? '' : (e as Error).message); }
    finally { setChecking(false); }
  }, []);
  useEffect(() => {
    void refresh();
    const expired = () => { setUser(null); setChecking(false); };
    const changed = () => { void refresh(); };
    window.addEventListener('auth:unauthorized', expired);
    window.addEventListener('auth:permissions-changed', changed);
    window.addEventListener('focus', changed);
    return () => {
      window.removeEventListener('auth:unauthorized', expired);
      window.removeEventListener('auth:permissions-changed', changed);
      window.removeEventListener('focus', changed);
    };
  }, [refresh]);
  const login = async (login_name: string, password: string) => {
    const identity = await apiRequest<CurrentUser>('/auth/login', {
      method: 'POST', body: JSON.stringify({ login_name, password }),
    });
    clearCsrf(); setUser(identity); setError('');
  };
  const logout = async () => {
    try { await apiRequest('/auth/logout', { method: 'POST' }); clearCsrf(); setUser(null); setError(''); }
    catch (e) { setError((e as Error).message); }
  };
  const changePassword = async (current_password: string, new_password: string) => {
    await apiRequest('/auth/change-password', { method: 'POST', body: JSON.stringify({ current_password, new_password }) });
    clearCsrf(); await refresh();
  };
  return <Context.Provider value={{ user, checking, error, refresh, login, logout, changePassword }}>{children}</Context.Provider>;
}
export function useAuth() {
  const state = useContext(Context);
  if (!state) throw new Error('AuthProvider is required');
  return state;
}
