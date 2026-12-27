import { roles, today, type Bill, type Patient, type Plan, type Role } from '../mocks/demo';

export type Account = { patient:string; hash:string; first:boolean; active:boolean; version:number }
export type Publication = { id:string; patient:string; kind:'roadmap'|'history'|'reminder'; title:string; text:string; date:string; actor:string; visit?:string; plan?:Plan; version:number }
export type Reminder = { id:string; patient:string; visit:string; title:string; text:string; approved:boolean; published?:boolean }
export type Workflow = { accounts:Record<string,Account>; verified:string[]; publications:Publication[]; reminders:Reminder[] }
export const nowVN = () => new Date().toLocaleString('vi-VN',{timeZone:'Asia/Ho_Chi_Minh',hour12:false})
export const emptyWorkflow:Workflow={accounts:{},verified:['BN0004','BN0005','BN0006'],publications:[],reminders:[]}
export const canIssue=(r:Role)=>r===roles[2]||r===roles[6]
export const totalBill=(b:Bill)=>b.amounts.reduce((n,v)=>n+v,0)
export const billStatus=(b:Bill)=>b.canceled?'Đã hủy':b.paid?'Đã thanh toán':'Chưa thanh toán'
export async function hashPassword(id:string,password:string){
  const bytes=await crypto.subtle.digest('SHA-256',new TextEncoder().encode(`nurturecare-demo:${id}:${password}`))
  return Array.from(new Uint8Array(bytes),b=>b.toString(16).padStart(2,'0')).join('')
}
export async function makeCredential(id:string){
  const bytes=crypto.getRandomValues(new Uint8Array(9))
  const temporary=`NC-${Array.from(bytes,n=>n.toString(16).padStart(2,'0')).join('')}`
  return {temporary,hash:await hashPassword(id,temporary)}
}
export function eligibility(r:Role,w:Workflow,bills:Bill[],p:Patient){
  if(!canIssue(r))return 'Vai trò không được cấp tài khoản.'
  if(w.accounts[p.id])return 'Đã có tài khoản. Tái khám sử dụng lại tài khoản này.'
  if(p.archived)return 'Hồ sơ đã lưu trữ.'
  if(!w.verified.includes(p.id))return 'Chưa xác minh người giám hộ.'
  if(!bills.some(b=>b.patient===p.id&&b.paid&&!b.canceled))return 'Chưa có khoản thanh toán được xác nhận.'
  return ''
}
export function confirmFunds(role:Role,b:Bill,actual:number,actor:string):Bill{
  if(role!==roles[6]||b.canceled||b.paid||b.received===undefined||!Number.isFinite(actual)||actual<totalBill(b)||actual!==b.received)throw Error('Không thể xác nhận. Số tiền đối chiếu phải khớp khoản đã ghi nhận và đủ tổng hóa đơn.')
  return {...b,paid:true,day:today,confirmedAt:nowVN(),cashier:actor}
}
export function publish(role:Role,w:Workflow,entry:Omit<Publication,'version'|'date'>):Workflow{
  if(entry.kind==='roadmap'?(role!==roles[5]||entry.plan?.status!==2||entry.plan.patient!==entry.patient):(role!==roles[4]))throw Error('Không có quyền công bố hoặc nội dung chưa được phê duyệt.')
  if(entry.kind==='reminder'&&!w.reminders.some(r=>r.id===entry.id&&r.patient===entry.patient&&r.approved&&!r.published))throw Error('Lời nhắc chưa được duyệt hoặc đã công bố.')
  if(!entry.title.trim()||!entry.text.trim())throw Error('Nội dung công bố không được để trống.')
  const previous=w.publications.filter(x=>x.id===entry.id&&x.kind===entry.kind&&x.patient===entry.patient)
  const copy=structuredClone(entry)
  if(copy.plan)delete copy.plan.revision
  return {...w,publications:[{...copy,date:today,version:previous.length+1},...w.publications],reminders:entry.kind==='reminder'?w.reminders.map(r=>r.id===entry.id?{...r,published:true}:r):w.reminders}
}
export function visiblePublications(w:Workflow,id:string,version:number){
  const a=w.accounts[id]
  if(!a?.active||a.first||a.version!==version)return []
  const seen=new Set<string>()
  return w.publications.filter(p=>{const k=`${p.kind}:${p.id}`;if(p.patient!==id||seen.has(k))return false;seen.add(k);return true})
}
