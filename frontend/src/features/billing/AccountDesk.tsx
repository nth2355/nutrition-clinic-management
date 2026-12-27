import { useRef, useState } from 'react'
import { type Bill, type Patient, type Role } from '@/mocks/demo'
import { canIssue, eligibility, makeCredential, type Workflow } from '@/services/workflow'
import { Badge, Button, FormField, Icon, Modal, field, panel } from '@/shared/components/ui'
import { customerLogin } from '@/features/customer-portal/Portal'

export default function AccountDesk({role,patients,bills,workflow,save,openPortal}:{role:Role;patients:Patient[];bills:Bill[];workflow:Workflow;save:(action:'verify'|'issue'|'reset'|'revoke',id:string,hash?:string,proof?:boolean)=>boolean;openPortal:()=>void}){
  const [id,setId]=useState('BN0006'),[proof,setProof]=useState(false),[slip,setSlip]=useState<{id:string;password?:string}|null>(null),[busy,setBusy]=useState(false),[error,setError]=useState('')
  const lock=useRef(false)
  const patient=patients.find(x=>x.id===id)
  const admin=role==='Quản trị viên',verified=workflow.verified.includes(id),account=workflow.accounts[id],paid=bills.some(b=>b.patient===id&&b.paid&&!b.canceled)
  const reason=patient?eligibility(role,workflow,bills,patient):'Chọn bệnh nhân.'
  async function credential(action:'issue'|'reset'){
    if(lock.current)return;lock.current=true;setBusy(true);setError('')
    try{const c=await makeCredential(id);if(save(action,id,c.hash,proof)){setProof(false);setSlip({id,password:c.temporary})}else setError('Điều kiện đã thay đổi. Vui lòng kiểm tra lại hồ sơ.')}catch{setError('Không thể tạo mật khẩu tạm trong phiên này.')}finally{lock.current=false;setBusy(false)}
  }
  return <section className={`${panel} grid gap-4 p-4 sm:p-5`}><FormField label="Hồ sơ bệnh nhân"><select className={field} value={id} onChange={e=>{setId(e.target.value);setProof(false);setError('')}}>{patients.map(p=><option key={p.id} value={p.id}>{p.id} · {p.name}</option>)}</select></FormField><div className="grid gap-3 sm:grid-cols-3">{[['Người giám hộ',patient?.guardian||'—',verified?'Đã xác minh':'Chưa xác minh',verified],['Thanh toán','Điều kiện cấp lần đầu',paid?'Đã xác nhận':'Chưa xác nhận',paid],['Tài khoản',id,account?(account.active?(account.first?'Chờ đổi mật khẩu':'Đang hoạt động'):'Đã thu hồi'):'Chưa cấp',account?.active]].map(([title,subtitle,state,ok])=><div className="rounded-lg border border-line p-3" key={String(title)}><strong>{title}</strong><p className="my-1 text-muted">{subtitle}</p><Badge tone={ok?'green':'amber'}>{state}</Badge></div>)}</div>
    <label className="flex min-h-11 items-center gap-2"><input type="checkbox" checked={proof} className="size-4 accent-brand" onChange={e=>setProof(e.target.checked)}/> Đã đối chiếu giấy tờ của người giám hộ tại quầy (mô phỏng)</label>
    {canIssue(role)&&<><p className="text-muted">{reason||'Đủ điều kiện cấp tài khoản.'}</p><div className="flex flex-wrap gap-2"><Button disabled={!proof} onClick={()=>{save('verify',id,undefined,proof);setProof(false)}}>Ghi nhận xác minh</Button><Button kind="primary" disabled={!!reason||busy} onClick={()=>credential('issue')}>Cấp tài khoản</Button>{account?.active&&<Button icon="print" onClick={()=>setSlip({id})}>In lại phiếu truy cập</Button>}</div></>}
    {admin&&<div className="flex flex-wrap gap-2"><Button disabled={!proof||!account||busy} onClick={()=>credential('reset')}>Đặt lại mật khẩu sau xác minh</Button><Button kind="danger" disabled={!proof||!account?.active||busy} onClick={()=>{if(save('revoke',id,undefined,proof))setProof(false)}}>Thu hồi sau xác minh</Button></div>}
    {error&&<p role="alert" className="text-red-800">{error}</p>}
    {slip&&<Modal title="Phiếu truy cập khách hàng" onClose={()=>setSlip(null)}><div className="grid gap-3 print:fixed print:inset-0 print:z-[999] print:bg-white print:p-10"><strong className="text-lg">NurtureCare · Phòng khám nhi và dinh dưỡng</strong><div className="flex items-center gap-3 rounded-lg border border-dashed border-line p-3"><Icon name="grid" size={34} className="text-brand"/><p><strong>Vị trí QR minh họa — không quét được</strong><br/>Chưa có trang đăng nhập HTTPS triển khai.</p></div><p>Tên đăng nhập: <strong>{slip.id}</strong></p>{slip.password&&<p className="break-all">Mật khẩu tạm thời: <strong>{slip.password}</strong></p>}<p>Đổi mật khẩu tạm thời ở lần đăng nhập đầu tiên. Giữ kín thông tin đăng nhập.</p></div><div className="mt-4 flex flex-wrap gap-2 print:hidden"><Button icon="print" onClick={()=>window.print()}>In phiếu</Button><a href={customerLogin} className="inline-flex min-h-11 items-center rounded-lg bg-brand-soft px-3 font-semibold text-brand-hover" onClick={e=>{e.preventDefault();setSlip(null);openPortal()}}>Mở cổng đăng nhập mô phỏng</a></div></Modal>}
  </section>
}
