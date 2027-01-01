import { useAuth } from "@/features/auth/AuthProvider";
import { clinicViews } from "./contracts";
import { Empty } from "@/shared/components/ui";
import Patients from "./Patients";
import Appointments from "./Appointments";
import Reception from "./Reception";
import Records from "./Records";
export default function Clinic({ area }: { area: string }) {
  const auth = useAuth();
  if (!clinicViews(auth.user).includes(area))
    return <Empty title="Không có quyền truy cập" detail="Quyền được kiểm tra tại máy chủ." />;
  return area === "Bệnh nhân" ? (
    <Patients />
  ) : area === "Lịch khám" ? (
    <Appointments />
  ) : area === "Tiếp nhận" ? (
    <Reception />
  ) : (
    <Records />
  );
}
