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
