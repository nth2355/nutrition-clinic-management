export type CurrentUser = {
  session_context: string; id: string; login_name: string; roles: string[]; permissions: string[]; must_change_password: boolean;
};
export const roleLabels: Record<string, string> = {
  admin: 'Quản trị viên', manager: 'Quản lý phòng khám', receptionist: 'Nhân viên lễ tân',
  nurse: 'Điều dưỡng', doctor: 'Bác sĩ', nutritionist: 'Chuyên gia dinh dưỡng',
  cashier: 'Nhân viên thu ngân', customer: 'Khách hàng',
};
export function can(user: CurrentUser | null, permission: string): boolean {
  return !!user && !user.must_change_password && !user.roles.includes('customer') && user.permissions.includes(permission);
}
export function administrationViews(user: CurrentUser | null): string[] {
  const views: string[] = [];
  if (['staff.read', 'schedules.read', 'services.read'].some(p => can(user, p))) views.push('Nhân sự');
  if (['users.read', 'roles.read', 'permissions.read'].some(p => can(user, p))) views.push('Cài đặt');
  return views;
}
