import { appConfig } from '@/config/app';

export async function apiRequest<T>(path: string, init?: RequestInit): Promise<T> {
  if (!appConfig.apiBaseUrl) {
    throw new Error('Backend API has not been configured.');
  }

  const response = await fetch(`${appConfig.apiBaseUrl}${path}`, {
    ...init,
    headers: {
      'Content-Type': 'application/json',
      ...init?.headers,
    },
  });

  if (!response.ok) {
    throw new Error(`API request failed: ${response.status}`);
  }

  return response.json() as Promise<T>;
}
