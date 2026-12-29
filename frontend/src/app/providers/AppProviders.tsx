import type { ReactNode } from 'react';
import { AuthProvider } from '@/features/auth/AuthProvider';
import { AuthGate } from '@/features/auth/AuthGate';

export function AppProviders({ children }: { children: ReactNode }) {
  return <AuthProvider><AuthGate>{children}</AuthGate></AuthProvider>;
}
