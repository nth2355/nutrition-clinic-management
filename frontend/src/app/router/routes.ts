export const customerRoutes = {
  login: '#/customer/login',
  dashboard: '#/customer/dashboard',
  nutritionPlans: '#/customer/nutrition-plans',
  doctorReminders: '#/customer/doctor-reminders',
  visitHistory: '#/customer/visit-history',
  changePassword: '#/customer/change-password',
} as const;

export const staffRoutes = {
  dashboard: 'dashboard',
  patients: 'patients',
  appointments: 'appointments',
  reception: 'reception',
  examinations: 'examinations',
  medicalRecords: 'medical-records',
  nutrition: 'nutrition',
  growthTracking: 'growth-tracking',
  billing: 'billing',
  invoices: 'invoices',
  administration: 'administration',
  reports: 'reports',
  aiAgent: 'ai-agent',
} as const;

export const staffViewRoutes: Record<string, string> = {
  'Tổng quan': '#/staff/dashboard',
  'Bệnh nhân': '#/staff/patients',
  'Lịch hẹn': '#/staff/appointments',
  'Lịch khám': '#/staff/appointments',
  'Tiếp nhận': '#/staff/reception',
  'Khám bệnh': '#/staff/examinations',
  'Dinh dưỡng': '#/staff/nutrition',
  'Thanh toán': '#/staff/billing',
  'Nhân sự': '#/staff/administration',
  'Báo cáo': '#/staff/reports',
  'AI Agent': '#/staff/ai-agent',
  'Cài đặt': '#/staff/settings',
  'Tài khoản khách hàng': '#/staff/customer-accounts',
  'Thông báo': '#/staff/notifications',
};

export const staffHashViews = Object.fromEntries(
  Object.entries(staffViewRoutes).map(([view, hash]) => [hash, view]),
) as Record<string, string>;

export function staffViewFromHash(hash: string): string | null {
  return staffHashViews[hash] ?? null;
}

export function staffHashForView(view: string): string | null {
  return staffViewRoutes[view] ?? null;
}

export function isStaffHashRoute(hash: string): boolean {
  return hash.startsWith('#/staff/');
}
