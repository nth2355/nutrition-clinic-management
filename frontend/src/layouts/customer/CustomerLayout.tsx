import type { ReactNode } from 'react';

export function CustomerLayout({ children }: { children: ReactNode }) {
  return <div className="min-h-dvh bg-slate-50 text-ink">{children}</div>;
}
