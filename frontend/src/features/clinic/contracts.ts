import { can, type CurrentUser } from '../auth/permissions';
export const clinicNames=['Bệnh nhân','Lịch khám','Tiếp nhận','Khám bệnh'];
export function clinicViews(user:CurrentUser|null){
 return clinicNames.filter((_,i)=>can(user,['clinic.patients.read','clinic.appointments.read','clinic.visits.read','clinic.records.read'][i]));
}
export function prescriptionItems(f:FormData){
 const keys=['medicine_name','dosage','frequency','duration','instructions'] as const;
 const columns=keys.map(k=>f.getAll(k).map(String));
 return columns[0].map((_,i)=>{
  const result=Object.fromEntries(keys.map((k,j)=>[k,columns[j][i]?.trim()]));
  if(Object.values(result).some(v=>!v))throw new Error('Nhập đầy đủ tên thuốc, liều, tần suất, thời gian và hướng dẫn.');
  return result as {medicine_name:string;dosage:string;frequency:string;duration:string;instructions:string};
 });
}
export function publicationBody(f:FormData,record:{version:number;amendments:{id:string}[]},history:{version:number}[]){
 return {expected_version:Math.max(0,...history.map(x=>x.version)),record_version:record.version,
 amendment_id:record.amendments.at(-1)?.id||null,reason:String(f.get('reason')||'')||null,
 prescription_ids:f.getAll('prescription_ids').map(String),reminder_ids:f.getAll('reminder_ids').map(String),measurement_ids:f.getAll('measurement_ids').map(String)};
}
