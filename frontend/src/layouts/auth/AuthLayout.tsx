import type { ReactNode } from 'react';

export function AuthLayout({ children }: { children: ReactNode }) {
  return <main className="min-h-dvh bg-slate-50">{children}</main>;
}
