import type { ReactNode } from 'react';

export function StaffLayout({ children }: { children: ReactNode }) {
  return <div className="min-h-dvh bg-background text-ink">{children}</div>;
}
