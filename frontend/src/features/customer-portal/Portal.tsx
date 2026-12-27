import { useState } from 'react'
import { dateVN, meals, type Patient } from '@/mocks/demo'
import { hashPassword, visiblePublications, type Account, type Workflow } from '@/services/workflow'
import { Avatar, Badge, Button, Empty, FormField, Icon, Modal, field, panel } from '@/shared/components/ui'

const tabs=[['roadmap','Lộ trình dinh dưỡng','leaf'],['reminder','Lời nhắc','bell'],['history','Lịch sử khám','clipboard']] as const
export const customerLogin='#/customer/login'
export default function Portal({workflow,patients,onPassword,back}:{workflow:Workflow;patients:Patient[];onPassword:(id:string,version:number,hash:string)=>void;back?:()=>void}){
  const [session,setSession]=useState<{id:string;version:number}|null>(null)
  const [tab,setTab]=useState<(typeof tabs)[number][0]>('roadmap')
  const [show,setShow]=useState(false),[error,setError]=useState(''),[busy,setBusy]=useState(false),[changing,setChanging]=useState(false),[logout,setLogout]=useState(false)
  const account=session?workflow.accounts[session.id]:undefined
  const valid:Account|undefined=account?.active&&account.version===session?.version?account:undefined
  const patient=patients.find(p=>p.id===valid?.patient)
  const content=valid?visiblePublications(workflow,valid.patient,valid.version):[]
  const passwordMode=valid&&(valid.first||changing)
  const fieldPassword=(name:string)=> <input name={name} required className={field} type={show?'text':'password'} autoComplete={name==='new'||name==='confirm'?'new-password':'current-password'}/>
  const header=<div className="flex items-center gap-2.5"><span className="grid size-10 place-items-center rounded-xl bg-brand text-white"><Icon name="cross" size={21}/></span><div><strong className="block text-lg tracking-tight">NurtureCare</strong><span className="text-muted">Cổng khách hàng</span></div></div>
  if(!valid||passwordMode)return <main className="grid min-h-dvh place-items-center p-4"><section className={`${panel} w-full max-w-[430px] p-5 sm:p-7`}>{header}<h1 className="mt-6 text-2xl font-bold">{passwordMode?'Đổi mật khẩu':'Đăng nhập khách hàng'}</h1><p className="mt-2 text-muted">{passwordMode?(valid.first?'Đổi mật khẩu tạm thời trước khi xem thông tin chăm sóc.':'Nhập mật khẩu hiện tại và mật khẩu mới.'):'Dùng mã bệnh nhân và mật khẩu do phòng khám cấp. Nếu cần trợ giúp, vui lòng liên hệ phòng khám.'}</p><form className="mt-5 grid gap-3" key={passwordMode?'change':'login'} onSubmit={async e=>{
    e.preventDefault();if(busy)return
    const f=new FormData(e.currentTarget),s=(k:string)=>String(f.get(k)||'');setBusy(true);setError('')
    try{
      if(passwordMode){
        if(s('new').length<8||s('new')!==s('confirm')){setError('Mật khẩu mới phải có ít nhất 8 ký tự và khớp với xác nhận.');return}
        if(!valid.first&&await hashPassword(valid.patient,s('password'))!==valid.hash){setError('Mật khẩu hiện tại không đúng.');return}
        const hash=await hashPassword(valid.patient,s('new'));if(hash===valid.hash){setError('Mật khẩu mới phải khác mật khẩu cũ.');return}
        onPassword(valid.patient,valid.version,hash);setSession({id:valid.patient,version:valid.version+1});setChanging(false)
      }else{
        const id=s('id').trim().toUpperCase(),a=workflow.accounts[id]
        if(!a||await hashPassword(id,s('password'))!==a.hash){setError('Mã bệnh nhân hoặc mật khẩu không chính xác.');return}
        if(!a.active){setError('Tài khoản đã bị thu hồi. Vui lòng liên hệ phòng khám.');return}
        setSession({id,version:a.version});setTab('roadmap')
      }
      setShow(false)
    }catch{setError('Không thể xử lý trong phiên này. Vui lòng thử lại.')}finally{setBusy(false)}
  }}>{!passwordMode?<><FormField label="Mã bệnh nhân"><input name="id" className={field} required autoComplete="username" placeholder="Ví dụ: BN0005"/></FormField><FormField label="Mật khẩu">{fieldPassword('password')}</FormField></>:<>{!valid.first&&<FormField label="Mật khẩu hiện tại">{fieldPassword('password')}</FormField>}<FormField label="Mật khẩu mới">{fieldPassword('new')}</FormField><FormField label="Xác nhận mật khẩu">{fieldPassword('confirm')}</FormField></>}
  <label className="flex min-h-11 items-center gap-2"><input type="checkbox" checked={show} onChange={e=>setShow(e.target.checked)} className="size-4 accent-brand"/>Hiện mật khẩu</label>{error&&<p role="alert" className="rounded-lg bg-red-50 p-3 text-red-900">{error}</p>}<Button kind="primary" type="submit" disabled={busy}>{busy?'Đang xử lý…':passwordMode?'Lưu mật khẩu':'Đăng nhập'}</Button></form>
  <div className="mt-4 flex flex-wrap gap-2">{passwordMode?<Button onClick={()=>{setError('');if(valid.first)setSession(null);else setChanging(false)}}>{valid.first?'Đăng xuất':'Quay lại'}</Button>:back&&<Button onClick={back}>Về màn hình trình diễn</Button>}</div><p className="mt-4 border-t border-line pt-3 text-muted">Phiên minh họa, không sử dụng hồ sơ hoặc mật khẩu thật.</p></section></main>
  return <div className="min-h-dvh"><header className="border-b border-line bg-white"><div className="mx-auto flex max-w-5xl flex-wrap items-center justify-between gap-2 p-4">{header}<div className="flex flex-wrap gap-2"><Button onClick={()=>{setChanging(true);setError('')}}>Đổi mật khẩu</Button><Button icon="logout" onClick={()=>setLogout(true)}>Đăng xuất</Button></div></div></header><main className="mx-auto grid max-w-5xl gap-4 p-4 pb-24 sm:p-6"><div className={`${panel} flex items-center gap-3 p-4`}><Avatar name={patient?.name||valid.patient} large/><div><h1 className="text-xl font-bold">{patient?.name}</h1><p className="text-muted">{valid.patient} · Thông tin đã công bố</p></div></div><nav aria-label="Thông tin chăm sóc" className="fixed inset-x-0 bottom-0 z-10 grid grid-cols-3 border-t border-line bg-white p-1 pb-[max(4px,env(safe-area-inset-bottom))] sm:static sm:rounded-xl sm:border">{tabs.map(([id,label,icon])=><button key={id} aria-current={tab===id?'page':undefined} className={`flex min-h-14 items-center justify-center gap-1.5 rounded-md px-2 text-center font-semibold max-sm:flex-col ${tab===id?'bg-brand-soft text-brand-hover':'text-muted hover:bg-slate-50'}`} onClick={()=>setTab(id)}><Icon name={icon} size={17}/>{label}</button>)}</nav><section aria-label={tabs.find(x=>x[0]===tab)?.[1]} className="grid gap-3">{content.some(x=>x.kind===tab)?content.filter(x=>x.kind===tab).map(x=><article key={x.id} className={`${panel} p-4 sm:p-5`}><div className="flex flex-wrap items-center justify-between gap-2"><h2 className="text-lg font-bold">{x.title}</h2><Badge tone="blue">Đã công bố</Badge></div><p className="mt-1 text-muted">{x.actor} · {dateVN(x.date)}{x.kind==='roadmap'?` · Phiên bản ${x.version}`:''}</p><p className="mt-3 whitespace-pre-wrap leading-relaxed">{x.text}</p>{x.plan&&<div className="mt-4 grid gap-3">{x.plan.goal&&<p><strong>Mục tiêu:</strong> {x.plan.goal}</p>}{x.plan.start&&<p>{dateVN(x.plan.start)} – {dateVN(x.plan.end||'')}</p>}{!!x.plan.phases?.length&&<ol className="grid gap-2 border-l-2 border-blue-200 pl-3">{x.plan.phases.map((p,i)=><li key={i}><strong>Giai đoạn {i+1}:</strong> {p}</li>)}</ol>}<div className="grid gap-2 sm:grid-cols-2">{meals.map((m,i)=><div key={m} className="rounded-lg bg-brand-soft p-3"><strong>{m}</strong><p className="mt-1 text-muted">{x.plan?.foods[i]||'Chưa ghi nhận'} {x.plan?.portions?.[i]}</p></div>)}</div></div>}</article>):<div className={panel}><Empty title="Chưa có nội dung công bố" detail="Thông tin sẽ hiển thị sau khi chuyên viên của phòng khám công bố."/></div>}</section></main>{logout&&<Modal title="Đăng xuất khỏi cổng khách hàng?" onClose={()=>setLogout(false)}><div className="flex justify-end gap-2"><Button onClick={()=>setLogout(false)}>Hủy</Button><Button kind="primary" onClick={()=>{setSession(null);setLogout(false);setError('')}}>Đăng xuất</Button></div></Modal>}</div>
}
