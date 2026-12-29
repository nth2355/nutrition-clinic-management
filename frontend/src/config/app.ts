export const appConfig = {
  name: 'NurtureCare',
  apiBaseUrl: import.meta.env.VITE_API_BASE_URL || (import.meta.env.DEV ? 'http://127.0.0.1:8100/api/v1' : ''),
} as const;
