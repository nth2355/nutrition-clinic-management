import { createContext, useContext, useEffect, useState, type ReactNode } from 'react';
import { apiRequest } from '@/services/api/client';

type BackendStatus = 'checking' | 'connected' | 'mock-only';

const BackendStatusContext = createContext<BackendStatus>('mock-only');

export function AppProviders({ children }: { children: ReactNode }) {
  const [status, setStatus] = useState<BackendStatus>('checking');

  useEffect(() => {
    let active = true;
    void apiRequest<{ status: string }>('/health')
      .then(() => {
        if (active) setStatus('connected');
      })
      .catch(() => {
        if (active) setStatus('mock-only');
      });
    return () => {
      active = false;
    };
  }, []);

  return (
    <BackendStatusContext.Provider value={status}>
      {children}
    </BackendStatusContext.Provider>
  );
}

export function useBackendStatus() {
  return useContext(BackendStatusContext);
}
