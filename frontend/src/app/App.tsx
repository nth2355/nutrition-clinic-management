import { useEffect, useRef, useState, type FormEvent, type ReactNode } from 'react'
import { bmi, dateVN, foodSeed, initialRecords, key, meals, money, planStates, prices, provider, roles, seedBills, seedDiary, seedMeasures, seedPatients, seedPlans, seedVisits, services, shift, staff, stages, today, uid, type Bill, type Entry, type Log, type Measure, type Patient, type Plan, type RecordItem, type Role, type Visit } from '@/mocks/demo'
import Portal, { customerLogin } from '@/features/customer-portal/Portal'
import AccountDesk from '@/features/billing/AccountDesk'
import PaymentDetail from '@/features/billing/PaymentDetail'
import { billStatus, canIssue, confirmFunds, eligibility, emptyWorkflow, hashPassword, nowVN, publish, type Workflow } from '@/services/workflow'
import { Avatar, Badge, Button, Calendar, Chart, Empty, field, FormField, Icon, IconButton, Modal, Pager, panel, Person, SectionTitle, Sparkline, Table, Tabs } from '@/shared/components/ui'
import { StaffHeader, StaffSidebar } from '@/layouts/staff'
import { StaffWorkspace } from '@/layouts/staff/StaffWorkspace'
import { matchSearchText } from '@/shared/utils/text'

const nav = [
  ['Tổng quan','grid'],['Bệnh nhân','users'],['Lịch khám','calendar'],['Tiếp nhận','clipboard'],['Khám bệnh','steth'],['Dinh dưỡng','leaf'],['Thanh toán','wallet'],
  ['Nhân sự','user'],['Báo cáo','chart'],['AI Agent','spark'],['Cài đặt','settings'],
] as const
const allowed: Record<Role,string[]> = {
  'Quản trị viên':['Tổng quan','AI Agent','Cài đặt','Tài khoản khách hàng'],
  'Quản lý phòng khám':nav.map(n=>n[0]),
  'Nhân viên lễ tân':['Tổng quan','Bệnh nhân','Lịch khám','Tiếp nhận','Tài khoản khách hàng','AI Agent'],
  'Điều dưỡng':['Tổng quan','Bệnh nhân','Tiếp nhận','Dinh dưỡng'],
  'Bác sĩ':['Tổng quan','Bệnh nhân','Lịch khám','Tiếp nhận','Khám bệnh','AI Agent'],
  'Chuyên gia dinh dưỡng':['Tổng quan','Bệnh nhân','Lịch khám','Tiếp nhận','Dinh dưỡng','AI Agent'],
  'Nhân viên thu ngân':['Tổng quan','Tiếp nhận','Thanh toán','Tài khoản khách hàng'],
  'Khách hàng':[],
}
const stageTone = ['amber','blue','slate','blue','blue','blue','amber','green','red']
const status = (s:number) => <Badge tone={stageTone[s]}>{stages[s]}</Badge>
const match = matchSearchText
const stageRoutes:Record<number,Role[]>={0:[roles[2]],1:[roles[2]],2:[roles[3]],3:[roles[4],roles[5]],4:[roles[4]],5:[roles[5]],6:[roles[6]]}
const descriptions:Record<string,string>={
  'Bệnh nhân':'Quản lý hồ sơ trẻ và thông tin người giám hộ.', 'Lịch khám':'Theo dõi, xác nhận và điều phối lịch hẹn của phòng khám.', 'Lịch hẹn':'Đặt lịch và theo dõi lịch hẹn của trẻ.',
  'Tiếp nhận':'Theo dõi hành trình thăm khám theo từng bước.', 'Khám bệnh':'Hồ sơ thăm khám, chẩn đoán, đơn thuốc và tái khám.',
  'Dinh dưỡng':'Theo dõi tăng trưởng, đánh giá và lập kế hoạch dinh dưỡng.', 'Thanh toán':'Quản lý hóa đơn và ghi nhận thanh toán tại phòng khám.',
  'Nhân sự':'Điều phối nhân viên, ca làm việc và danh mục dịch vụ.', 'Báo cáo':'Tổng hợp hoạt động và doanh thu từ dữ liệu demo.',
  'AI Agent':'Trợ lý nghiệp vụ mô phỏng, có ngữ cảnh và xác nhận tác vụ.', 'Cài đặt':'Tài khoản, phân quyền và quản trị hệ thống demo.',
  'Tăng trưởng':'Quan sát lịch sử ghi nhận các chỉ số thể chất của trẻ.', 'Thông báo':'Nhắc nhở và cập nhật từ phòng khám.',
}
type Editor = { kind:string; id?:string; patient?:string; service?:number; title?:string }
type Message = { text:string; who:'user'|'ai'; action?:'book'|'plan'; patient?:string; done?:string; source?:boolean }
type Thread = { id:string; owner:Role; title:string; messages:Message[]; patient?:string }
type Data = { patients:Patient[]; visits:Visit[]; bills:Bill[]; measures:Measure[]; plans:Plan[]; diary:Entry[]; records:Record<string,RecordItem[]>; logs:Log[]; fees:number[]; workflow:Workflow }
const initial:Data = {patients:seedPatients,visits:seedVisits,bills:seedBills.map((b,i)=>i===2?{...b,received:b.amounts[0],method:'Chuyển khoản',reference:'DEMO-013',recordedAt:`${dateVN(today)} 09:00`}:b),measures:seedMeasures,plans:seedPlans,diary:seedDiary,records:{...initialRecords,'Thực phẩm':foodSeed},logs:[{who:'Hệ thống demo',action:'Khởi tạo',target:'Dữ liệu minh họa',at:`${dateVN(today)} 08:00`,result:'Thành công'}],fees:prices,workflow:{...emptyWorkflow,publications:[{id:'DD1',patient:'BN0001',kind:'roadmap',title:seedPlans[0].title,text:seedPlans[0].note,date:today,actor:'CG. Phạm Bảo Ngọc',plan:seedPlans[0],version:1},{id:'LN01',patient:'BN0001',kind:'reminder',title:'Nhắc theo dõi lịch tái khám',text:'Vui lòng liên hệ phòng khám để kiểm tra lịch tái khám. Nội dung minh họa.',date:today,actor:'BS. Nguyễn Hoàng Yến',version:1},{id:'LH0021',patient:'BN0001',kind:'history',title:'Tóm tắt lượt khám minh họa',text:'Nhân viên phòng khám đã rà soát hồ sơ mẫu. Không phải kết quả y tế thật.',date:today,actor:'BS. Nguyễn Hoàng Yến',version:1}]}}

export default function App(){
  const [data,setData]=useState(initial)
  const [portal,setPortal]=useState(()=>location.hash.startsWith('#/customer/')||location.pathname.startsWith('/customer/'))
  const [fromDemo,setFromDemo]=useState(false)
  const accountLocks=useRef(new Set<string>())
  useEffect(()=>{const read=()=>setPortal(location.hash.startsWith('#/customer/')||location.pathname.startsWith('/customer/'));window.addEventListener('hashchange',read);return()=>window.removeEventListener('hashchange',read)},[])
  useEffect(()=>{let active=true;void hashPassword('BN0001','MinhHoa2026!').then(hash=>{if(active)setData(d=>d.workflow.accounts.BN0001?d:{...d,workflow:{...d.workflow,accounts:{...d.workflow.accounts,BN0001:{patient:'BN0001',hash,first:true,active:true,version:1}}}})}).catch(()=>{});return()=>{active=false}},[])
  const [role,setRole]=useState<Role>(roles[1])
  const [signedOut,setSignedOut]=useState(false)
  const [view,setView]=useState('Tổng quan')
  const [sub,setSub]=useState('')
  const [child,setChild]=useState('BN0001')
  const [context,setContext]=useState('BN0001')
  const [editor,setEditor]=useState<Editor|null>(null)
  const [confirm,setConfirm]=useState<{title:string;detail:string;run:()=>void}|null>(null)
  const [toast,setToast]=useState('')
  const [filter,setFilter]=useState('')
  const [stage,setStage]=useState('')
  const [gender,setGender]=useState('')
  const [age,setAge]=useState('')
  const [sort,setSort]=useState(false)
  const [page,setPage]=useState(0)
  const [day,setDay]=useState(today)
  const [dashDay,setDashDay]=useState(today)
  const [mode,setMode]=useState('Danh sách')
  const [span,setSpan]=useState(7)
  const [growthSpan,setGrowthSpan]=useState(6)
  const [chartType,setChartType]=useState('Lượt khám')
  const [collapsed,setCollapsed]=useState(false)
  const [mobile,setMobile]=useState(false)
  const [global,setGlobal]=useState('')
  const [account,setAccount]=useState(false)
  const [drawer,setDrawer]=useState(false)
  const [profile,setProfile]=useState('')
  const [profileTab,setProfileTab]=useState('Thông tin')
  const [threads,setThreads]=useState<Thread[]>([{id:'demo-ai',owner:roles[1],title:'Làm quen với NurtureCare AI',messages:[{who:'ai',text:'Xin chào! Tôi có thể hỗ trợ tra cứu quy trình hoặc tổng hợp hoạt động trên dữ liệu minh họa.',source:true}]}])
  const [threadId,setThreadId]=useState('demo-ai')
  const [prompt,setPrompt]=useState('')
  const [chatSearch,setChatSearch]=useState('')
  const [pending,setPending]=useState('')
  const [slot,setSlot]=useState('09:00')
  const [offline,setOffline]=useState(false)
  const [formError,setFormError]=useState('')
  const [backup,setBackup]=useState<Data|null>(null)
  const parent=false, manager=role===roles[1], admin=role===roles[0], nutrition=role===roles[5], doctor=role===roles[4], nurse=role===roles[3], reception=role===roles[2], cashier=role===roles[6]
  const username=parent?'Nguyễn Thảo Vy':staff.find(s=>s[1]===role)?.[0]||role
  const p=(id:string)=>data.patients.find(x=>x.id===id)
  const children=data.patients.filter(x=>x.owner&&!x.archived)
  const scoped=data.patients.filter(x=>!parent||x.owner)
  const readable=(id:string)=>scoped.some(x=>x.id===id)
  const canSeeVisits=!admin&&!nurse&&!cashier
  const serviceScope=(v:Visit)=>readable(v.patient)&&(!doctor||v.service!==1)&&(!nutrition||v.service!==0)
  const visits=data.visits.filter(serviceScope)
  const notify=(text:string)=>{setToast(text);window.setTimeout(()=>setToast(x=>x===text?'':x),3600)}
  const change=(fn:(d:Data)=>Data, action:string,target:string)=>{
    const at=nowVN()
    setData(d=>{const next=fn(d);return next===d?d:{...next,logs:[{who:username,role,action,target,at,result:'Thành công'},...next.logs]}})
    notify(action)
  }
  function go(name:string,tab=''){
    setView(name);setSub(tab);setFilter('');setStage('');setGender('');setAge('');setSort(false);setPage(0);setGlobal('');setMobile(false);setAccount(false)
  }
  function switchRole(next:Role){
    if(next===roles[7]){openPortal();return}
    setSignedOut(false);setRole(next);go('Tổng quan');setDrawer(false);setEditor(null);setConfirm(null);setProfile('');setPrompt('');setChatSearch('')
    setThreadId(threads.find(t=>t.owner===next)?.id||'')
  }
  function openPortal(){setDrawer(false);setEditor(null);setConfirm(null);setProfile('');setAccount(false);setMobile(false);setFromDemo(true);location.hash=customerLogin;setPortal(true)}
  function customerOperation(action:'verify'|'issue'|'reset'|'revoke',id:string,hash?:string,proof=false){
    const patient=p(id),w=data.workflow,a=w.accounts[id]
    if(!patient||action==='verify'&&(!canIssue(role)||!proof)||action==='issue'&&(!hash||eligibility(role,w,data.bills,patient)||accountLocks.current.has(id))||action==='reset'&&(!admin||!a||!hash||!proof)||action==='revoke'&&(!admin||!a?.active||!proof))return false
    if(action==='issue')accountLocks.current.add(id)
    change(d=>{
      const old=d.workflow.accounts[id]
      if(action==='issue'&&eligibility(role,d.workflow,d.bills,patient))return d
      const next={...d.workflow,verified:[...new Set([...d.workflow.verified,id])]}
      if(action!=='verify')next.accounts={...next.accounts,[id]:action==='revoke'?{...old,active:false,version:old.version+1}:{patient:id,hash:hash!,first:true,active:true,version:(old?.version||0)+1}}
      return {...d,workflow:next}
    },{verify:'Đã xác minh người giám hộ',issue:'Đã cấp tài khoản khách hàng',reset:'Đã đặt lại mật khẩu sau xác minh',revoke:'Đã thu hồi quyền truy cập sau xác minh'}[action],id)
    return true
  }
  function open(e:Editor){setFormError('');setProfile('');setEditor(e)}
  function openProfile(id:string){if(!readable(id))return;setProfile(id);setProfileTab('Thông tin');setGlobal('')}
  function addVisit(patient:string,date:string,time:string,service:number,reason:string,ai=false,walkin=false){
    const id=uid('LH')
    change(d=>({...d,visits:[...d.visits,{id,patient,day:date,time,service,stage:walkin?2:0,reason}],records:{...d.records,'Thông báo':[{id:uid('TB'),title:walkin?'Đã tiếp nhận lượt đến trực tiếp':'Lịch hẹn mới chờ xác nhận',detail:`${p(patient)?.name} · ${dateVN(date)} ${time}`,state:'Chưa đọc'},...d.records['Thông báo']]}}),ai?'AI: Đã tạo lịch sau xác nhận':walkin?'Đã tiếp nhận lượt đến trực tiếp':'Đã gửi lịch hẹn',id)
    return id
  }
  const busy=(patient:string,date:string,time:string,id?:string)=>data.visits.some(x=>x.patient===patient&&x.day===date&&x.time===time&&x.stage!==8&&x.id!==id)
  function updateVisit(v:Visit,patch:Partial<Visit>,message:string){change(d=>({...d,visits:d.visits.map(x=>x.id===v.id?{...x,...patch}:x)}),message,v.id)}
  function advance(v:Visit){
    if(!stageRoutes[v.stage]?.includes(role))return
    if(v.stage===2){open({kind:'measure',id:v.id,patient:v.patient});return}
    if(v.stage===4){open({kind:'clinical',id:v.id,patient:v.patient});return}
    if(v.stage===5){open({kind:'assessment',id:v.id,patient:v.patient});return}
    if(v.stage===6){const b=data.bills.find(x=>x.visit===v.id&&!x.canceled);open({kind:b?'bill':'invoice',id:b?.id||v.id,patient:v.patient});return}
    if(v.stage===3&&((doctor&&v.service===1)||(nutrition&&v.service!==1&&!(v.service===2&&v.diagnosis))))return
    const next=v.stage===3?(doctor?4:5):v.stage+1
    updateVisit(v,{stage:next},next===2?'Đã tiếp nhận bệnh nhân':`Đã chuyển sang: ${stages[next]}`)
  }
  const actionFor=(v:Visit)=> stageRoutes[v.stage]?.includes(role)&&!(v.stage===3&&((doctor&&v.service===1)||(nutrition&&v.service!==1&&!(v.service===2&&v.diagnosis)))) ? ['Xác nhận','Tiếp nhận','Ghi chỉ số','Bắt đầu','Ghi kết quả','Đánh giá','Xử lý hóa đơn'][v.stage] : ''
  const tabs=(items:string[],value=sub||items[0])=><Tabs items={items} value={value} onChange={x=>{setSub(x);setFilter('');setPage(0)}}/>
  const search=(placeholder='Tìm kiếm…')=><input aria-label={placeholder} placeholder={placeholder} className={`${field} sm:max-w-xs`} value={filter} onChange={e=>{setFilter(e.target.value);setPage(0)}}/>
  const select=(label:string,value:string,onChange:(x:string)=>void,items:string[])=><select aria-label={label} value={value} onChange={e=>onChange(e.target.value)} className={`${field} sm:w-auto`}><option value="">{label}</option>{items.map(x=><option key={x}>{x}</option>)}</select>
  const section=(title:string,content:ReactNode,actions?:ReactNode)=><section className={panel}><div className="flex min-h-15 flex-wrap items-center justify-between gap-2 border-b border-line px-4 py-2 sm:px-5"><h2 className="text-base font-bold tracking-tight">{title}</h2>{actions}</div>{content}</section>
  function visitTable(items:Visit[],compact=false){
    return <Table head={['Giờ hẹn','Bệnh nhân','Dịch vụ','Phụ trách','Trạng thái','']} rows={items.map((v,i)=>[
      <div className="whitespace-nowrap font-semibold">{v.time}{!compact&&<div className="font-normal text-muted">{dateVN(v.day)}</div>}</div>,
      <button className="min-h-11 text-left hover:text-brand-hover" onClick={()=>openProfile(v.patient)}><Person p={p(v.patient)} index={i}/></button>,
      <span className="whitespace-nowrap">{services[v.service]}</span>,<span className="whitespace-nowrap text-muted">{provider(v.service)}</span>,status(v.stage),
      <div className="flex items-center gap-1">{!compact&&actionFor(v)&&<Button kind="soft" onClick={()=>advance(v)}>{actionFor(v)}</Button>}<IconButton label={`Chi tiết lịch ${v.id}`} name="dots" onClick={()=>open({kind:'visitDetail',id:v.id})}/></div>,
    ])}/>
  }
  function dashboard(){
    const daily=visits.filter(v=>v.day===dashDay&&v.stage!==8).sort((a,b)=>a.time.localeCompare(b.time))
    const active=data.patients.filter(x=>!x.archived).length
    const due=data.bills.filter(b=>!b.paid&&!b.canceled).length
    const completed=daily.filter(v=>v.stage===7).length
    const from=(offset:number)=>key(shift(offset,new Date(`${dashDay}T12:00`)))
    const week=Array.from({length:7},(_,i)=>from(i-6))
    const dailyVisits=(d:string)=>visits.filter(v=>v.day===d&&v.stage!==8)
    const totalPaid=(test:(b:Bill)=>boolean)=>data.bills.filter(b=>b.paid&&test(b)).reduce((s,b)=>s+b.amounts.reduce((a,n)=>a+n,0),0)
    const paid=totalPaid(b=>b.day>=week[0]&&b.day<=dashDay)
    const delta=(n:number)=>n===0?'Không đổi':`${n>0?'+':''}${n}`
    const prior=dailyVisits(from(-1))
    const dayLabel=dashDay===today?'hôm nay':'trong ngày'
    const spark=[week.map(d=>new Set(visits.filter(v=>v.day>=week[0]&&v.day<=d&&v.stage!==8).map(v=>v.patient)).size),week.map(d=>dailyVisits(d).length),week.map(d=>dailyVisits(d).filter(v=>v.service!==0).length),week.map(d=>totalPaid(b=>b.day===d))]
    const metrics=manager?[
      {label:'Tổng số bệnh nhân',value:active,icon:'users',meta:'có lịch trong 7 ngày',tag:`${spark[0].at(-1)||0} trẻ`,go:'Bệnh nhân'},
      {label:`Lịch hẹn ${dayLabel}`,value:daily.length,icon:'calendar',meta:'so với ngày trước',tag:delta(daily.length-prior.length),go:'Lịch khám'},
      {label:'Tư vấn dinh dưỡng',value:daily.filter(v=>v.service!==0).length,icon:'leaf',meta:'so với ngày trước',tag:delta(daily.filter(v=>v.service!==0).length-prior.filter(v=>v.service!==0).length),go:'Dinh dưỡng'},
      {label:'Doanh thu 7 ngày',value:money(paid),icon:'wallet',meta:'hóa đơn chờ thu',tag:String(due),go:'Thanh toán'},
    ]:admin?[
      {label:'Tài khoản nhân viên',value:data.records['Tài khoản'].length,icon:'users',meta:'tài khoản trong danh sách',tag:'Quản trị',go:'Cài đặt'},
      {label:'Khách hàng hoạt động',value:Object.values(data.workflow.accounts).filter(x=>x.active).length,icon:'user',meta:'chờ đổi mật khẩu',tag:String(Object.values(data.workflow.accounts).filter(x=>x.active&&x.first).length),go:'Tài khoản khách hàng'},
      {label:'Nhật ký hoạt động',value:data.logs.length,icon:'shield',meta:'sự kiện hệ thống',tag:'Demo',go:'Cài đặt'},
      {label:'Tài liệu tri thức',value:data.records['Kho tri thức'].length,icon:'file',meta:'tài liệu mô phỏng',tag:'AI Agent',go:'AI Agent'},
    ]:cashier?[
      {label:'Hóa đơn chưa thanh toán',value:due,icon:'wallet',meta:'khoản chờ đối chiếu',tag:String(data.bills.filter(x=>!x.paid&&!x.canceled&&x.received!==undefined).length),go:'Thanh toán'},
      {label:'Doanh thu xác nhận',value:money(totalPaid(x=>x.day===dashDay)),icon:'chart',meta:'trong ngày đã chọn',tag:'Đã thu',go:'Thanh toán'},
      {label:'Có thể cấp tài khoản',value:data.patients.filter(x=>!eligibility(role,data.workflow,data.bills,x)).length,icon:'shield',meta:'hồ sơ đủ điều kiện',tag:'Cấp lần đầu',go:'Tài khoản khách hàng'},
    ]:reception?[
      {label:'Lịch hẹn trong ngày',value:daily.length,icon:'calendar',meta:'lượt chờ xác nhận',tag:String(daily.filter(x=>x.stage===0).length),go:'Lịch khám'},
      {label:'Chờ tiếp nhận',value:daily.filter(x=>x.stage===1).length,icon:'clipboard',meta:'lịch đã xác nhận',tag:'Hàng đợi',go:'Tiếp nhận'},
      {label:'Có thể cấp tài khoản',value:data.patients.filter(x=>!eligibility(role,data.workflow,data.bills,x)).length,icon:'shield',meta:'hồ sơ đủ điều kiện',tag:'Cấp lần đầu',go:'Tài khoản khách hàng'},
    ]:[
      {label:nurse?'Chờ đo chỉ số':cashier?'Chờ thanh toán':doctor?'Lượt khám trong ngày':nutrition?'Lượt tư vấn trong ngày':'Lịch hẹn trong ngày',value:nurse?daily.filter(v=>v.stage===2).length:cashier?daily.filter(v=>v.stage===6).length:daily.length,icon:'calendar',meta:'lịch theo vai trò',tag:'Trong ngày',go:'Tiếp nhận'},
      {label:'Đã hoàn thành',value:completed,icon:'check',meta:'lượt đã hoàn thành',tag:'Trong ngày',go:'Tiếp nhận'},
      {label:'Đang xử lý',value:daily.filter(v=>v.stage>=2&&v.stage<=6).length,icon:'clock',meta:'lượt đang thực hiện',tag:'Hàng đợi',go:'Tiếp nhận'},
    ]
    const days=Array.from({length:span===7?7:6},(_,i)=>key(shift(span===7?i-6:(i-5)*5,new Date(`${dashDay}T12:00`))))
    const period=(d:string,x:string)=>span===7?x===d:x<=d&&x>key(shift(-5,new Date(`${d}T12:00`)))
    const chart=<Chart line barToggle title={chartType==='Lượt khám'?'Hoạt động thăm khám':'Doanh thu phòng khám'} subtitle={`${span} ngày gần nhất${span===30?' · nhóm 5 ngày':''}`} labels={days.map(d=>dateVN(d).slice(0,5))} values={days.map(d=>chartType==='Lượt khám'?visits.filter(v=>period(d,v.day)&&v.service!==1&&v.stage!==8).length:totalPaid(b=>period(d,b.day)))} alt={chartType==='Lượt khám'?days.map(d=>visits.filter(v=>period(d,v.day)&&v.service!==0&&v.stage!==8).length):undefined} revenue={chartType!=='Lượt khám'} actions={<div className="flex flex-wrap gap-1.5"><select aria-label="Chỉ số biểu đồ" className={`${field} w-auto`} value={chartType} onChange={e=>setChartType(e.target.value)}><option>Lượt khám</option><option>Doanh thu</option></select><select aria-label="Khoảng thời gian" className={`${field} w-auto`} value={span} onChange={e=>setSpan(+e.target.value)}><option value={7}>7 ngày</option><option value={30}>30 ngày</option></select></div>}/>
    const scheduleActions=<Button onClick={()=>{setDay(dashDay);setMode('Ngày');go('Lịch khám')}}>Xem lịch <Icon name="arrow" size={16}/></Button>
    const shifts=data.records['Lịch làm việc'].filter(x=>x.detail.includes(dateVN(dashDay))&&staff.some(([n,r])=>x.title===n&&(r===roles[4]||r===roles[5])))
    const availability=section('Lịch trực chuyên môn',<>{shifts.length?<ul className="divide-y divide-line px-4">{[shifts[0],shifts[3],shifts[1],shifts[4]].filter(Boolean).map((x,i)=><li key={x.id} className="flex min-h-[57px] items-center gap-2.5 py-2"><Avatar name={x.title} variant={i}/><div className="min-w-0 flex-1"><strong className="block font-semibold leading-tight">{x.title}</strong><span className="mt-0.5 block text-muted">{x.detail.split(' · ')[0]}</span></div><span className="shrink-0 rounded-md bg-brand-soft px-2 py-1 text-xs font-semibold tabular-nums text-brand-hover">{x.state}</span></li>)}</ul>:<Empty title="Chưa có ca trực" detail="Không có ca trực ghi nhận cho ngày đã chọn."/>}</>,<IconButton name="arrow" label="Xem lịch làm việc" onClick={()=>go('Nhân sự','Lịch làm việc')}/>)
    const tasks=[{title:'Lịch chờ xác nhận',n:daily.filter(v=>v.stage===0).length,ic:'calendar',to:'Lịch khám',filter:stages[0]},{title:'Chờ đo chỉ số',n:daily.filter(v=>v.stage===2).length,ic:'ruler',to:'Tiếp nhận',filter:stages[2]},{title:'Hóa đơn chưa thanh toán',n:due,ic:'wallet',to:'Thanh toán',filter:'Chưa thanh toán'}]
    const schedule=admin?section('Hoạt động gần đây',logTable(data.logs.slice(0,5)),<Button onClick={()=>go('Cài đặt','Nhật ký')}>Xem nhật ký</Button>):section(cashier?'Lượt chờ thanh toán':nurse?'Danh sách chờ đo':'Lịch hẹn trong ngày',visitTable(daily.filter(v=>!cashier||v.stage===6).filter(v=>!nurse||v.stage===2).slice(0,5),manager),manager||reception||doctor||nutrition?scheduleActions:<Button onClick={()=>{setDay(dashDay);go('Tiếp nhận')}}>Mở hàng đợi</Button>)
    return <>
      <SectionTitle title={view==='Báo cáo'?'Báo cáo & thống kê':'Tổng quan phòng khám'} detail={view==='Báo cáo'?descriptions['Báo cáo']:`Xin chào, ${username.split(' ').slice(-2).join(' ')}. Đây là tình hình hoạt động của phòng khám.`} actions={<><label className="flex items-center gap-2 rounded-lg border border-line bg-white px-3 text-muted shadow-surface"><Icon name="calendar" size={16}/><span className="sr-only">Ngày thống kê</span><input className="min-h-11 text-sm text-ink" type="date" value={dashDay} onChange={e=>setDashDay(e.target.value||today)}/></label>{(manager||reception)&&view!=='Báo cáo'&&<Button kind="primary" icon="plus" onClick={()=>open({kind:'appointment'})}>Tạo lịch hẹn</Button>}</>}/>
      <div className={`grid grid-cols-1 gap-3 min-[480px]:grid-cols-2 ${metrics.length===4?'lg:grid-cols-4':'lg:grid-cols-3'}`}>{metrics.map((m,i)=><button key={m.label} onClick={()=>{go(m.go);if(m.go==='Lịch khám'){setMode('Ngày');setDay(dashDay)}if(m.go==='Tiếp nhận')setDay(dashDay)}} className={`${panel} flex flex-col gap-2.5 p-4 text-left transition-colors hover:border-blue-300`}><div className="flex w-full items-center justify-between gap-2"><span className="grid size-9 shrink-0 place-items-center rounded-lg bg-brand-soft text-brand"><Icon name={m.icon} size={19}/></span>{manager&&<Sparkline values={spark[i]}/>}</div><span className="font-medium text-muted">{m.label}</span><strong className="text-[26px] leading-none tracking-[-.045em] tabular-nums [overflow-wrap:anywhere] xl:text-[29px]">{m.value}</strong><span className="flex flex-wrap items-center gap-1.5 text-muted"><Badge dot={false} tone="blue">{m.tag}</Badge>{m.meta}</span></button>)}</div>
      {manager&&<div className="grid min-w-0 items-start gap-4 lg:grid-cols-12"><div className="min-w-0 lg:col-span-8">{chart}</div><div className="min-w-0 lg:col-span-4">{view==='Báo cáo'?section('Sử dụng dịch vụ',<div className="grid gap-4 p-4">{services.map((s,i)=><div key={s} className="flex justify-between gap-2">{s}<strong>{daily.filter(v=>v.service===i).length}</strong></div>)}</div>):availability}</div></div>}
      {manager&&view!=='Báo cáo'?<div className="grid min-w-0 items-start gap-4 lg:grid-cols-12"><div className="min-w-0 lg:col-span-8">{schedule}</div><div className="grid min-w-0 gap-4 lg:col-span-4">{section('Việc cần xử lý',<ul className="divide-y divide-line px-4">{tasks.map(t=><li key={t.title}><button onClick={()=>{go(t.to);setDay(dashDay);if(t.to==='Lịch khám')setMode('Ngày');setStage(t.filter)}} className="flex min-h-12 w-full items-center gap-2.5 text-left hover:text-brand-hover"><span className="grid size-8 shrink-0 place-items-center rounded-md bg-slate-100 text-muted"><Icon name={t.ic} size={16}/></span><span className="flex-1">{t.title}</span><Badge tone={t.n?'amber':'slate'} dot={false}>{t.n}</Badge><Icon name="right" size={15} className="text-muted"/></button></li>)}</ul>)}<section className={`${panel} p-4`}><div className="flex items-center gap-2"><Icon name="spark" className="text-brand"/><h2 className="font-bold">NurtureCare AI</h2></div><p className="my-2 text-muted">Tóm tắt hoạt động và tra cứu quy trình từ dữ liệu demo.</p><Button kind="copilot" onClick={()=>launchAI('Tóm tắt hoạt động phòng khám hôm nay')}>Tóm tắt hôm nay <Icon name="arrow" size={15}/></Button></section></div></div>:schedule}
      {manager&&view==='Báo cáo'&&section('Lịch làm việc của nhân viên',recordTable('Lịch làm việc',false))}
    </>
  }
  function patientList(){
    const items=scoped.filter(x=>match(`${x.id} ${x.name}`,filter)&&(!age||(age==='Dưới 6 tuổi'?x.age<6:age==='6–9 tuổi'?x.age>=6&&x.age<=9:x.age>=10))&&(!gender||x.gender===gender)&&(!stage||(stage==='Đang theo dõi'?!x.archived:x.archived))).sort((a,b)=>sort?a.name.localeCompare(b.name,'vi'):a.id.localeCompare(b.id))
    return <><SectionTitle title="Hồ sơ bệnh nhân" detail={descriptions['Bệnh nhân']} actions={(reception||manager)&&<Button icon="plus" kind="primary" onClick={()=>open({kind:'patient'})}>Thêm bệnh nhân</Button>}/><section className={panel}><div className="flex flex-wrap gap-2 border-b border-line p-4">{search('Tìm theo tên hoặc mã bệnh nhân')}{select('Độ tuổi',age,x=>{setAge(x);setPage(0)},['Dưới 6 tuổi','6–9 tuổi','Từ 10 tuổi'])}{select('Giới tính',gender,x=>{setGender(x);setPage(0)},['Nữ','Nam','Khác'])}{select('Trạng thái',stage,x=>{setStage(x);setPage(0)},['Đang theo dõi','Đã lưu trữ'])}<Button onClick={()=>{setSort(!sort);setPage(0)}}>{sort?'Sắp theo mã':'Sắp theo tên'}</Button></div><Table head={['Bệnh nhân','Tuổi','Giới tính','Người giám hộ','Trạng thái','']} rows={items.slice(page*7,page*7+7).map((x,i)=>[<button className="min-h-11 text-left hover:text-brand-hover" onClick={()=>openProfile(x.id)}><Person p={x} index={i}/></button>,`${x.age} tuổi`,x.gender,x.guardian,<Badge tone={x.archived?'slate':'blue'}>{x.archived?'Đã lưu trữ':'Đang theo dõi'}</Badge>,<IconButton name="right" label={`Xem ${x.name}`} onClick={()=>openProfile(x.id)}/>])}/><Pager count={items.length} page={page} onChange={setPage}/></section></>
  }
  function appointments(){
    const counts:Record<string,number>={}
    visits.filter(v=>v.stage!==8).forEach(v=>{counts[v.day]=(counts[v.day]||0)+1})
    const items=visits.filter(v=>match(`${p(v.patient)?.name} ${v.id} ${services[v.service]}`,filter)&&(!stage||stages[v.stage]===stage)&&(mode==='Danh sách'||v.day===day)).sort((a,b)=>sort?`${b.day}${b.time}`.localeCompare(`${a.day}${a.time}`):`${a.day}${a.time}`.localeCompare(`${b.day}${b.time}`))
    return <><SectionTitle title={view} detail={descriptions[view]} actions={(parent||manager||reception||doctor||nutrition)&&<Button icon="plus" kind="primary" onClick={()=>open({kind:'appointment',patient:parent?child:undefined})}>Tạo lịch hẹn</Button>}/><div className="flex flex-wrap items-center justify-between gap-2"><Tabs items={['Danh sách','Ngày','Tuần','Tháng']} value={mode} onChange={x=>{setMode(x);setPage(0)}}/>{mode==='Danh sách'&&<Button onClick={()=>setSort(!sort)}>{sort?'Ngày mới trước':'Ngày cũ trước'}</Button>}</div>{mode!=='Danh sách'&&<Calendar day={day} setDay={d=>{setDay(d);setPage(0)}} mode={mode} counts={counts}/>}<section className={panel}><div className="flex flex-wrap gap-2 border-b border-line p-4">{search('Tìm lịch hẹn')}{select('Tất cả trạng thái',stage,x=>{setStage(x);setPage(0)},stages)}</div>{visitTable(items.slice(page*7,page*7+7))}<Pager count={items.length} page={page} onChange={setPage}/></section></>
  }
  function queue(){
    const qst=[0,1,2,3,4,5,6,7]
    const groups=qst.filter(s=>!stage||stages[s]===stage)
    const ordered=visits.filter(v=>v.day===day&&v.stage!==8).sort((a,b)=>a.time.localeCompare(b.time))
    return <><SectionTitle title="Tiếp nhận & hàng đợi" detail={descriptions['Tiếp nhận']} actions={reception&&<Button kind="primary" icon="plus" onClick={()=>open({kind:'walkin'})}>Tiếp nhận trực tiếp</Button>}/><div className="flex flex-wrap gap-2">{search('Tìm bệnh nhân trong hàng đợi')}{select('Tất cả giai đoạn',stage,setStage,stages.slice(0,8))}<input type="date" aria-label="Ngày tiếp nhận" className={`${field} sm:w-auto`} value={day} onChange={e=>setDay(e.target.value||today)}/></div><div className="grid gap-3 md:grid-cols-2 xl:grid-cols-3">{groups.map(s=>{const items=ordered.filter(v=>v.stage===s&&match(`${p(v.patient)?.name} ${v.patient}`,filter));return <section key={s} className={`${panel} self-start p-3`}><div className="mb-2 flex items-center justify-between">{status(s)}<strong>{items.length}</strong></div>{items.length?items.map(v=><div key={v.id} className="mt-2 rounded-lg border border-line p-3"><div className="mb-2"><Badge tone="blue" dot={false}>Số thứ tự {String(ordered.indexOf(v)+1).padStart(2,'0')}</Badge></div><Person p={p(v.patient)}/><p className="mt-2 text-muted">{v.time} · {services[v.service]}<br/>{provider(v.service)}</p><div className="mt-2 flex flex-wrap gap-1"><Button onClick={()=>open({kind:'visitDetail',id:v.id})}>Chi tiết</Button>{actionFor(v)&&<Button kind="soft" onClick={()=>advance(v)}>{actionFor(v)}</Button>}</div></div>):<p className="py-3 text-muted">Không có bệnh nhân.</p>}</section>})}</div></>
  }
  function growth(id:string){
    const all=data.measures.filter(m=>m.patient===id).sort((a,b)=>a.day.localeCompare(b.day))
    const last=all.at(-1), visible=all.slice(-growthSpan)
    return <div className="grid gap-4"><div className="flex flex-wrap items-center justify-between gap-2"><Badge tone="blue" dot={false}>Chỉ số minh họa</Badge><select aria-label="Khoảng theo dõi" className={`${field} w-auto`} value={growthSpan} onChange={e=>setGrowthSpan(+e.target.value)}><option value={3}>3 lần đo gần nhất</option><option value={6}>6 lần đo gần nhất</option><option value={100}>Tất cả lần đo</option></select></div>{!last?<Empty title="Chưa có chỉ số" detail="Chỉ số sẽ xuất hiện sau khi điều dưỡng ghi nhận."/>:<><div className="grid gap-2 sm:grid-cols-3">{[['Chiều cao',`${last.h} cm`],['Cân nặng',`${last.w} kg`],['BMI',`${bmi(last)} kg/m²`]].map(([t,v])=><div className={`${panel} p-4`} key={t}><p className="text-muted">{t}</p><strong className="mt-1 block text-xl tabular-nums">{v}</strong></div>)}</div><div className="grid gap-3 xl:grid-cols-3">{['Chiều cao (cm)','Cân nặng (kg)','BMI (kg/m²)'].map((t,i)=><Chart line key={t} title={t} subtitle="Lịch sử chỉ số đã ghi nhận" labels={visible.slice(-7).map(m=>dateVN(m.day).slice(0,5))} values={visible.slice(-7).map(m=>i===0?m.h:i===1?m.w:Number(bmi(m)))}/>)}</div>{section('Lịch sử đo',<Table head={['Ngày','Chiều cao','Cân nặng','BMI']} rows={[...visible].reverse().map(m=>[dateVN(m.day),`${m.h} cm`,`${m.w} kg`,bmi(m)])}/>)}<p className="rounded-lg border border-blue-200 bg-brand-soft p-3 text-blue-900">Chưa thiết lập ngưỡng cảnh báo chuyên môn cho hồ sơ demo. Các chỉ số không dùng để kết luận tình trạng sức khỏe.</p></>}</div>
  }
  function clinical(){
    const items=visits.filter(v=>v.service!==1&&match(`${p(v.patient)?.name} ${v.id}`,filter)&&(sub==='Bệnh án & đơn thuốc'?!!v.diagnosis:sub==='Tái khám'?!!v.follow:[3,4].includes(v.stage)))
    const clinicalTabs=['Đang chờ khám','Bệnh án & đơn thuốc','Tái khám',...(doctor?['Lời nhắc','Công bố lịch sử']:[])]
    return <><SectionTitle title="Khám bệnh" detail={descriptions['Khám bệnh']}/>{tabs(clinicalTabs)}{sub==='Lời nhắc'&&doctor?section('Lời nhắc của bác sĩ',<Table head={['Bệnh nhân','Lời nhắc','Trạng thái','']} rows={data.workflow.reminders.map(r=>[<Person p={p(r.patient)}/>,r.title,<Badge tone={r.published?'green':r.approved?'blue':'slate'}>{r.published?'Đã công bố':r.approved?'Đã phê duyệt':'Bản nháp'}</Badge>,<Button onClick={()=>open({kind:'reminder',id:r.id})}>Xem / xử lý</Button>])}/>,<Button kind="primary" icon="plus" onClick={()=>open({kind:'reminder'})}>Soạn lời nhắc</Button>):sub==='Công bố lịch sử'&&doctor?section('Bệnh án đủ điều kiện công bố',<Table head={['Bệnh nhân','Lượt khám','Công bố','']} rows={visits.filter(v=>v.stage>=6&&v.stage!==8&&v.diagnosis).map(v=>[<Person p={p(v.patient)}/>,`${v.id} · ${dateVN(v.day)}`,<Badge tone={data.workflow.publications.some(x=>x.kind==='history'&&x.id===v.id)?'green':'slate'}>{data.workflow.publications.some(x=>x.kind==='history'&&x.id===v.id)?'Đã công bố':'Chưa công bố'}</Badge>,<Button onClick={()=>open({kind:'historyPublish',id:v.id})}>Soạn tóm tắt</Button>])}/>):<section className={panel}><div className="border-b border-line p-4">{search('Tìm hồ sơ khám')}</div>{visitTable(items.slice(page*7,page*7+7))}<Pager page={page} onChange={setPage} count={items.length}/></section>}</>
  }
  function nutritionView(){
    const id=context
    const items=nurse?['Chỉ số & tăng trưởng']:['Lộ trình','Chỉ số & tăng trưởng','Đánh giá','Thực phẩm','Mẫu thực đơn','Lịch tư vấn','Theo dõi']
    const active=items.includes(sub)?sub:items[0]
    const plans=data.plans.filter(x=>readable(x.patient)&&(!parent||x.patient===child&&x.status>=2)&&match(`${x.title} ${p(x.patient)?.name}`,filter))
    const diary=data.diary.filter(x=>x.patient===id).sort((a,b)=>b.day.localeCompare(a.day))
    const recent=diary.filter(x=>x.day>=key(shift(-6))&&x.day<=today)
    const consult=visits.filter(v=>v.service!==0&&match(`${p(v.patient)?.name} ${v.id}`,filter)).filter(v=>active!=='Đánh giá'||!!v.assessment||v.stage===5)
    return <><SectionTitle title="Dinh dưỡng" detail={descriptions['Dinh dưỡng']} actions={<>{active==='Lộ trình'&&nutrition&&<><Button kind="copilot" icon="spark" onClick={()=>launchAI('Tạo bản nháp thực đơn',id)}>Soạn nháp với AI</Button><Button kind="primary" icon="plus" onClick={()=>open({kind:'plan',patient:id})}>Tạo lộ trình</Button></>}{active==='Theo dõi'&&nutrition&&<Button kind="primary" icon="plus" onClick={()=>open({kind:'diary',patient:id})}>Ghi nhận theo dõi</Button>}{active==='Lịch tư vấn'&&nutrition&&<Button kind="primary" icon="plus" onClick={()=>open({kind:'appointment',service:1})}>Tạo lịch tư vấn</Button>}</>}/>{tabs(items,active)}
      {['Chỉ số & tăng trưởng','Theo dõi'].includes(active)&&patientSelect(context,setContext)}
      {active==='Chỉ số & tăng trưởng'&&growth(id)}
      {active==='Lộ trình'&&<section className={panel}><div className="border-b border-line p-4">{search('Tìm lộ trình dinh dưỡng')}</div><Table head={['Lộ trình','Bệnh nhân','Trạng thái','']} rows={plans.slice(page*7,page*7+7).map(x=>[<div className="min-w-40"><strong>{x.title}</strong>{x.ai&&<div className="mt-1"><Badge tone="blue">Có hỗ trợ AI</Badge></div>}</div>,<Person p={p(x.patient)}/>,<Badge tone={x.status===3?'green':x.status===1?'amber':'blue'}>{planStates[x.status]}</Badge>,<Button onClick={()=>open({kind:'plan',id:x.id})}>{nutrition?'Xem / chỉnh sửa':'Xem lộ trình'}</Button>])}/><Pager page={page} onChange={setPage} count={plans.length}/></section>}
      {['Đánh giá','Lịch tư vấn'].includes(active)&&section(active,<>{visitTable(consult.slice(page*7,page*7+7))}<Pager page={page} onChange={setPage} count={consult.length}/></>,search('Tìm lịch tư vấn'))}
      {['Thực phẩm','Mẫu thực đơn'].includes(active)&&recordPage(active,nutrition)}
      {active==='Theo dõi'&&<>{section('Theo dõi 7 ngày gần nhất',<div className="p-4"><strong className="text-2xl">{recent.length?`${Math.round(recent.reduce((n,x)=>n+x.pct,0)/recent.length)}%`:'—'}</strong><p className="mt-1 text-muted">Mức hoàn thành khẩu phần trung bình từ {recent.length} bữa đã ghi nhận nội bộ.</p></div>,nutrition&&<Button onClick={()=>open({kind:'record',title:`Đánh giá hiệu quả · ${id}`})}>Ghi đánh giá</Button>)}{section('Thông tin thu thập khi tư vấn',<Table head={['Ngày','Bữa ăn','Hoàn thành','Ghi chú']} rows={diary.map(x=>[dateVN(x.day),x.meal,`${x.pct}%`,x.note||'—'])}/>)}{nutrition&&recordPage(`Đánh giá hiệu quả · ${id}`,false)}</>}
    </>
  }
  function billList(){
    const items=data.bills.filter(b=>match(`${b.id} ${p(b.patient)?.name} ${b.method||''} ${b.reference||''}`,filter)&&(!stage||stage===billStatus(b))).sort((a,b)=>b.day.localeCompare(a.day))
    const waiting=visits.filter(v=>v.stage===6&&!data.bills.some(b=>b.visit===v.id&&!b.canceled))
    return <><SectionTitle title="Hóa đơn & thanh toán" detail={descriptions['Thanh toán']} actions={cashier&&<Button onClick={()=>go('Tài khoản khách hàng')}>Cấp tài khoản khách hàng</Button>}/>{tabs(['Hóa đơn','Chờ lập hóa đơn','Giao dịch',...(manager?['Dịch vụ & bảng giá','Phương thức thanh toán']:[])])}{manager&&['Dịch vụ & bảng giá','Phương thức thanh toán'].includes(sub)?recordPage(sub,true):sub==='Chờ lập hóa đơn'?section('Bệnh nhân chờ lập hóa đơn',visitTable(waiting)): <section className={panel}><div className="flex flex-wrap gap-2 border-b border-line p-4">{search('Tìm hóa đơn, bệnh nhân hoặc phương thức')}{select('Trạng thái',stage,x=>{setStage(x);setPage(0)},['Đã thanh toán','Chưa thanh toán','Đã hủy'])}</div>{(()=>{const rows=sub==='Giao dịch'?items.filter(x=>x.paid||x.received!==undefined):items;return <><Table head={['Mã hóa đơn','Bệnh nhân','Ngày','Tổng tiền','Trạng thái','']} rows={rows.slice(page*7,page*7+7).map(b=>[<strong>{b.id}</strong>,<Person p={p(b.patient)}/>,dateVN(b.day),money(b.amounts.reduce((a,n)=>a+n,0)),<div><Badge tone={b.canceled?'slate':b.paid?'green':'amber'}>{billStatus(b)}</Badge>{!b.paid&&!b.canceled&&b.received!==undefined&&<p className="mt-1 text-muted">Chờ đối chiếu</p>}</div>,<Button onClick={()=>open({kind:'bill',id:b.id})}>Chi tiết</Button>])}/><Pager page={page} onChange={setPage} count={rows.length}/></>})()}</section>}</>
  }
  function recordTable(name:string,edit:boolean,filtered=false){
    const rows=(data.records[name]||[]).filter(x=>!filtered||match(`${x.title} ${x.detail} ${x.id}`,filter))
    return <><Table head={['Mã','Tên','Chi tiết','Trạng thái','']} rows={(filtered?rows.slice(page*7,page*7+7):rows).map(x=>[x.id,<span className="flex items-center gap-2 font-semibold">{name==='Thực phẩm'&&<span className="grid size-9 shrink-0 place-items-center rounded-lg bg-green-50 text-green-700"><Icon name="leaf"/></span>}{x.title}</span>,x.detail,<Badge tone={x.state==='Chưa đọc'?'blue':'slate'}>{x.state}</Badge>,<Button onClick={()=>open({kind:edit?'record':'recordRead',title:name,id:x.id})}>{edit?'Chi tiết / sửa':'Xem'}</Button>])}/>{filtered&&<Pager page={page} onChange={setPage} count={rows.length}/>}</>
  }
  function recordPage(name:string,edit:boolean){return section(name,recordTable(name,edit,true),<>{search(`Tìm ${name.toLocaleLowerCase('vi')}`)}{edit&&<Button icon="plus" onClick={()=>open({kind:'record',title:name})}>Thêm</Button>}{name==='Sao lưu'&&<Button onClick={()=>{setBackup(data);change(d=>({...d,records:{...d.records,'Sao lưu':[{id:uid('SL'),title:'Bản sao phiên demo',detail:dateVN(today),state:'Sẵn sàng khôi phục'},...d.records['Sao lưu']]}}),'Đã chụp bản sao phiên demo','Sao lưu')}}>Chụp bản sao phiên</Button>}</>)}
  function logTable(logs:Log[]){return <Table head={['Người thực hiện','Vai trò','Hành động','Đối tượng','Thời gian','Kết quả']} rows={logs.map(l=>[l.who,l.role||'Hệ thống',l.action,l.target,l.at,<Badge tone={l.result==='Thành công'?'green':'amber'}>{l.result}</Badge>])}/>}
  function settings(){
    const items=admin?['Tài khoản','Phân quyền','Kho tri thức','Hoạt động AI','Nhật ký','Sao lưu','Thông báo','Hệ thống']:['Thông báo','Hệ thống']
    const t=items.includes(sub)?sub:items[0]
    return <><SectionTitle title="Cài đặt hệ thống" detail={descriptions['Cài đặt']}/>{tabs(items,t)}{t==='Phân quyền'?section('Ma trận quyền truy cập demo',<Table head={['Vai trò','Không gian được truy cập']} rows={roles.map(r=>[<strong>{r}</strong>,<div className="flex flex-wrap gap-1.5">{allowed[r].map(a=><Badge dot={false} key={a}>{a}</Badge>)}</div>])}/>):t==='Nhật ký'||t==='Hoạt động AI'?section(t,logTable(data.logs.filter(l=>(t!=='Hoạt động AI'||l.action.includes('AI'))&&match(`${l.who} ${l.action} ${l.target}`,filter))),search('Tìm nhật ký')):t==='Hệ thống'?section('Cấu hình phiên demo',<div className="space-y-4 p-5"><p className="text-muted">Phân quyền, AI và dữ liệu chỉ được mô phỏng trong phiên này.</p><label className="flex min-h-11 items-center gap-3"><input type="checkbox" checked={offline} onChange={e=>{setOffline(e.target.checked);notify('Đã cập nhật cấu hình AI mô phỏng')}} className="size-5 accent-teal-700"/> Mô phỏng AI không khả dụng</label></div>):recordPage(t,true)}</>
  }
  function patientSelect(value:string,onChange:(id:string)=>void){
    return <label className="flex w-fit max-w-full flex-wrap items-center gap-2 font-semibold">{parent?'Hồ sơ trẻ':'Hồ sơ bệnh nhân'}<select className={`${field} max-w-full sm:w-auto`} value={value} onChange={e=>onChange(e.target.value)}>{scoped.filter(x=>!x.archived).map(x=><option key={x.id} value={x.id}>{x.name} · {x.id}</option>)}</select></label>
  }
  function profileContent(x:Patient){
    const profileVisits=data.visits.filter(v=>v.patient===x.id)
    const items=['Thông tin',...(!cashier?['Chỉ số']:[]),...(canSeeVisits?['Lịch hẹn']:[]),...((parent||doctor||manager)?['Bệnh án','Đơn thuốc']:[]),...((parent||nutrition||manager)?['Kế hoạch']:[]),...(canSeeVisits?['Diễn biến']:[])]
    return <div className="space-y-4"><div className={`${panel} flex flex-wrap items-center justify-between gap-3 p-4`}><div className="flex items-center gap-3"><Avatar name={x.name} large/><div><h2 className="text-lg font-bold">{x.name}</h2><p className="mt-0.5 text-muted">{x.id} · {x.age} tuổi · {x.gender}</p></div></div>{(reception||manager||parent)&&<Button onClick={()=>{setProfile('');open({kind:'patient',id:x.id})}}>Chỉnh sửa</Button>}{!cashier&&x.allergy&&x.allergy!=='Chưa ghi nhận'&&<div className="flex w-full items-center gap-2 rounded-md bg-amber-50 p-2 text-amber-900"><Icon name="info" size={17}/><span><strong>Dị ứng đã ghi nhận:</strong> {x.allergy}</span></div>}</div><Tabs items={items} value={profileTab} onChange={setProfileTab}/>
    {profileTab==='Thông tin'&&<dl className={`${panel} grid gap-3 p-4 sm:grid-cols-2`}>{[['Mã hồ sơ',x.id],['Tuổi',`${x.age} tuổi`],['Giới tính',x.gender],['Người giám hộ',x.guardian],...(!cashier?[['Dị ứng',x.allergy],['Tiền sử',x.history]]:[])].map(([t,val])=><div key={t}><dt className="text-muted">{t}</dt><dd className="mt-1 font-semibold">{val}</dd></div>)}</dl>}
    {profileTab==='Chỉ số'&&growth(x.id)}
    {profileTab==='Lịch hẹn'&&visitTable(profileVisits)}
    {['Bệnh án','Đơn thuốc'].includes(profileTab)&&<Table head={['Ngày','Dịch vụ',profileTab]} rows={profileVisits.filter(v=>v.stage>=6&&(profileTab==='Bệnh án'?!!v.diagnosis:!!v.prescription)).map(v=>[dateVN(v.day),services[v.service],profileTab==='Bệnh án'?v.diagnosis:v.prescription])}/>}
    {profileTab==='Diễn biến'&&<section className={`${panel} p-4`}>{profileVisits.length?<ol className="ml-2 border-l border-blue-200 pl-5">{[...profileVisits].sort((a,b)=>`${b.day}${b.time}`.localeCompare(`${a.day}${a.time}`)).map(v=><li key={v.id} className="relative flex flex-wrap items-center justify-between gap-2 py-2.5"><span aria-hidden="true" className="absolute top-4 -left-[25px] size-2.5 rounded-full border-2 border-white bg-brand ring-1 ring-blue-300"/><div><strong>{services[v.service]}</strong><p className="mt-1 text-muted">{dateVN(v.day)} · {v.time}</p></div>{status(v.stage)}</li>)}</ol>:<Empty title="Chưa có diễn biến" detail="Lịch hẹn của trẻ sẽ xuất hiện tại đây."/>}</section>}
    {profileTab==='Kế hoạch'&&<Table head={['Tên kế hoạch','Trạng thái','']} rows={data.plans.filter(y=>y.patient===x.id&&(!parent||y.status>=2)).map(y=>[y.title,<Badge tone="blue">{planStates[y.status]}</Badge>,<Button onClick={()=>{setProfile('');open({kind:'plan',id:y.id})}}>Xem</Button>])}/>}
    </div>
  }
  function editorContent(e:Editor){
    const v=data.visits.find(x=>x.id===e.id), patient=p(e.patient||v?.patient||e.id||''), plan=data.plans.find(x=>x.id===e.id), bill=data.bills.find(x=>x.id===e.id)
    const name=e.title||'', rec=data.records[name]?.find(x=>x.id===e.id)
    const close=()=>setEditor(null)
    const ask=(title:string,detail:string,run:()=>void)=>{close();setConfirm({title,detail,run})}
    const input=(name:string,value:string|number='',type='text',props:Record<string,unknown>={})=><input name={name} type={type} defaultValue={value} className={field} {...props}/>
    const text=(name:string,value='',required=false)=><textarea name={name} defaultValue={value} required={required} rows={2} className={field}/>
    const options=(name:string,values:string[],value:string,labels=values)=><select name={name} defaultValue={value} className={field}>{values.map((x,i)=><option value={x} key={x}>{labels[i]}</option>)}</select>
    const form=(children:ReactNode,save:(f:FormData)=>string|void,label='Lưu thay đổi')=><form className="space-y-3" onSubmit={event=>{event.preventDefault();const error=save(new FormData(event.currentTarget));if(error)setFormError(error);else close()}}>{children}{formError&&<p role="alert" className="rounded-lg bg-red-50 p-3 text-red-900">{formError}</p>}<div className="flex flex-wrap justify-end gap-2 border-t border-line pt-3"><Button onClick={close}>Hủy</Button><Button type="submit" kind="primary">{label}</Button></div></form>
    const s=(f:FormData,k:string)=>String(f.get(k)||'').trim()
    if((e.kind==='appointment'&&(manager||reception||doctor||nutrition))||(e.kind==='walkin'&&reception)){
      const list=scoped.filter(x=>!x.archived)
      const codes=doctor?['0','2']:nutrition?['1','2']:['0','1','2']
      return form(<><FormField label="Bệnh nhân">{options('patient',list.map(x=>x.id),patient?.id||list[0]?.id,list.map(x=>`${x.name} · ${x.id}`))}</FormField><FormField label="Dịch vụ">{options('service',codes,String(v?.service??e.service??codes[0]),codes.map(x=>services[+x]))}</FormField><div className="grid gap-3 sm:grid-cols-2"><FormField label="Ngày hẹn">{input('day',v?.day||today,'date',{required:true,min:today})}</FormField><FormField label="Giờ hẹn">{input('time',v?.time||'09:00','time',{required:true,min:'08:00',max:'17:00'})}</FormField></div><FormField label="Lý do đặt lịch">{text('reason',v?.reason||'',true)}</FormField></>,f=>{
        const id=s(f,'patient'), d=s(f,'day'), t=s(f,'time'), svc=Number(s(f,'service')), reason=s(f,'reason')
        if(!id||!readable(id)||!reason)return 'Vui lòng chọn bệnh nhân và nhập lý do đặt lịch.'
        if(busy(id,d,t,v?.id))return 'Bệnh nhân đã có lịch vào khung giờ này.'
        if(v)updateVisit(v,{patient:id,day:d,time:t,service:svc,reason,stage:0},'Đã cập nhật lịch hẹn')
        else addVisit(id,e.kind==='walkin'?today:d,t,svc,reason,false,e.kind==='walkin')
      },v?'Cập nhật lịch':'Gửi yêu cầu đặt lịch')
    }
    if(e.kind==='visitDetail'&&v){
      const canChange=(parent||reception||manager)&&v.stage<2
      return <div className="space-y-3"><Person p={p(v.patient)}/>{status(v.stage)}<p><strong>{services[v.service]}</strong> · {dateVN(v.day)} · {v.time}</p><p className="text-muted">{provider(v.service)} · {v.reason}</p>{[...(doctor||manager||parent&&v.stage>=6?[['Kết quả',v.diagnosis],['Đơn thuốc',v.prescription],['Chăm sóc',v.care],['Tái khám',v.follow&&dateVN(v.follow)]]:[]),...(nutrition||manager?[['Đánh giá dinh dưỡng',v.assessment]]:[])].filter(x=>x[1]).map(([t,txt])=><p key={t}><strong>{t}:</strong> {txt}</p>)}<div className="flex flex-wrap gap-2">{actionFor(v)&&<Button kind="primary" onClick={()=>{close();advance(v)}}>{actionFor(v)}</Button>}{canChange&&<><Button onClick={()=>open({kind:'appointment',id:v.id})}>Đổi lịch</Button><Button onClick={()=>ask('Hủy lịch hẹn?',`Lịch ${v.id} sẽ được đánh dấu đã hủy.`,()=>updateVisit(v,{stage:8},'Đã hủy lịch hẹn'))}>Hủy lịch</Button></>}{doctor&&v.follow&&<Button onClick={()=>open({kind:'appointment',patient:v.patient})}>Đặt lịch tái khám</Button>}</div></div>
    }
    if(e.kind==='patient'){
      const isEdit=!!patient
      return <>{form(<><FormField label="Họ và tên trẻ">{input('name',patient?.name,'text',{required:true})}</FormField><div className="grid grid-cols-2 gap-2"><FormField label="Tuổi">{input('age',patient?.age,'number',{required:true,min:0,max:17})}</FormField><FormField label="Giới tính">{options('gender',['Nữ','Nam','Khác'],patient?.gender||'Nữ')}</FormField></div><FormField label="Người giám hộ">{input('guardian',patient?.guardian||(parent?username:''),'text',{required:true})}</FormField><FormField label="Dị ứng">{text('allergy',patient?.allergy)}</FormField><FormField label="Tiền sử bệnh lý">{text('history',patient?.history)}</FormField></>,f=>{
        if(!s(f,'name')||!s(f,'guardian'))return 'Vui lòng nhập tên trẻ và người giám hộ.'
        const id=patient?.id||uid('BN')
        const x:Patient={id,name:s(f,'name'),age:+s(f,'age'),gender:s(f,'gender'),guardian:s(f,'guardian'),history:s(f,'history'),allergy:s(f,'allergy'),archived:patient?.archived||false,owner:patient?.owner||parent}
        change(d=>({...d,patients:isEdit?d.patients.map(a=>a.id===id?x:a):[...d.patients,x]}),isEdit?'Đã cập nhật hồ sơ':'Đã tạo hồ sơ bệnh nhân',id)
        if(parent)setChild(id)
      },isEdit?'Lưu hồ sơ':'Tạo hồ sơ')}{patient&&(manager||reception)&&<div className="mt-3"><Button onClick={()=>ask(patient.archived?'Mở lại hồ sơ?':'Lưu trữ hồ sơ?','Thao tác không xóa lịch sử của bệnh nhân.',()=>change(d=>({...d,patients:d.patients.map(x=>x.id===patient.id?{...x,archived:!x.archived}:x)}),patient.archived?'Đã mở lại hồ sơ':'Đã lưu trữ hồ sơ',patient.id))}>{patient.archived?'Mở lại hồ sơ':'Lưu trữ hồ sơ'}</Button></div>}</>
    }
    if(e.kind==='measure'&&v&&nurse&&v.stage===2)return form(<><Person p={patient}/><FormField label="Chiều cao (cm)">{input('h','','number',{required:true,min:35,max:220,step:'.1'})}</FormField><FormField label="Cân nặng (kg)">{input('w','','number',{required:true,min:1,max:200,step:'.1'})}</FormField><p className="text-muted">BMI được tính từ chỉ số đã lưu; không tự diễn giải kết quả.</p></>,f=>change(d=>({...d,measures:[...d.measures,{patient:v.patient,day:today,h:+s(f,'h'),w:+s(f,'w')}],visits:d.visits.map(x=>x.id===v.id?{...x,stage:3}:x)}),'Đã lưu chỉ số và chuyển bước',v.id),'Lưu và chuyển bước')
    if(e.kind==='clinical'&&v&&doctor&&v.stage===4)return form(<><div className="flex flex-wrap items-center justify-between gap-2 rounded-lg border border-blue-100 bg-brand-soft p-3"><Person p={patient}/><Button kind="copilot" icon="spark" onClick={()=>launchAI('Tóm tắt hồ sơ bệnh nhân',v.patient)}>Tóm tắt hồ sơ</Button></div><p className="text-muted">{v.reason} · Dị ứng: {patient?.allergy||'Chưa ghi nhận'}</p><FormField label="Triệu chứng và kết quả khám">{text('care','',true)}</FormField><FormField label="Chẩn đoán do bác sĩ nhập">{text('diagnosis','',true)}</FormField><FormField label="Chỉ định / đơn thuốc do bác sĩ nhập">{text('prescription')}</FormField><FormField label="Ngày tái khám">{input('follow','','date',{min:today})}</FormField><p className="text-muted">Chỉ nhập dữ liệu giả lập. AI không xác nhận chẩn đoán hoặc đơn thuốc.</p></>,f=>{
      if(!s(f,'diagnosis')||!s(f,'care'))return 'Vui lòng nhập kết quả khám và chẩn đoán minh họa.'
      updateVisit(v,{diagnosis:s(f,'diagnosis'),care:s(f,'care'),prescription:s(f,'prescription'),follow:s(f,'follow'),stage:v.service===2?3:6},'Bác sĩ đã xác nhận kết quả khám')
    },'Xác nhận kết quả khám')
    if(e.kind==='assessment'&&v&&nutrition&&v.stage===5)return form(<><Person p={patient}/><p className="text-muted">Dị ứng: {patient?.allergy||'Chưa ghi nhận'}</p><FormField label="Thói quen ăn uống và nhận xét chuyên gia">{text('assessment','',true)}</FormField><FormField label="Mục tiêu theo dõi">{text('goal')}</FormField></>,f=>{if(!s(f,'assessment'))return 'Vui lòng ghi đánh giá.';updateVisit(v,{assessment:[s(f,'assessment'),s(f,'goal')].filter(Boolean).join(' · '),stage:6},'Đã lưu đánh giá dinh dưỡng')},'Lưu và chuyển thanh toán')
    if(e.kind==='invoice'&&v&&cashier&&v.stage===6)return form(<><Person p={patient}/><p className="font-semibold">{services[v.service]} · {v.id}</p><p>Đơn giá áp dụng: <strong>{money(data.fees[v.service])}</strong></p><FormField label="Số lượng">{input('qty',1,'number',{min:1,max:99,required:true})}</FormField></>,f=>{const id=uid('HD');change(d=>d.bills.some(x=>x.visit===v.id&&!x.canceled)?d:({...d,bills:[{id,visit:v.id,patient:v.patient,amounts:Array.from({length:+s(f,'qty')},()=>d.fees[v.service]),paid:false,day:today},...d.bills]}),'Đã lập hóa đơn',id)},'Lập hóa đơn')
    if(e.kind==='bill'&&bill&&(cashier||manager)){
      const visit=data.visits.find(x=>x.id===bill.visit)
      const editBill=(patch:Partial<Bill>,label:string)=>{if(cashier)change(d=>({...d,bills:d.bills.map(x=>x.id===bill.id&&!x.paid&&!x.canceled?{...x,...patch}:x)}),label,bill.id)}
      return <PaymentDetail bill={bill} patient={`${p(bill.patient)?.name||''} · ${bill.patient}`} service={services[visit?.service??0]} cashier={cashier} actor={username} record={patch=>editBill(patch,'Đã ghi nhận khoản thanh toán, chờ đối chiếu')} cancel={()=>editBill({canceled:true},'Đã hủy hóa đơn')} confirm={actual=>{
        try {const next=confirmFunds(role,bill,actual,username); change(d=>{const current=d.bills.find(x=>x.id===bill.id);if(!current||current.paid||current.canceled||current.received!==actual)return d;return {...d,bills:d.bills.map(x=>x.id===bill.id?next:x),visits:d.visits.map(x=>x.id===bill.visit&&x.stage===6?{...x,stage:7}:x)}},'Đã xác nhận thanh toán',bill.id)} catch(err){return (err as Error).message}
      }}/>
    }
    if(e.kind==='plan'){
      if(!nutrition)return plan&&readable(plan.patient)&&(!parent||plan.status>=2)?<div className="space-y-3"><h3 className="text-lg font-bold">{plan.title}</h3><Badge tone="blue">{planStates[plan.status]}</Badge><div className="grid gap-2 sm:grid-cols-2">{plan.foods.map((f,i)=><div key={i} className={`${panel} p-3`}><strong>{meals[i]}</strong><p className="mt-1 text-muted">{f||'Chưa chọn'}</p></div>)}</div><p>{plan.note}</p></div>:<Empty title="Không có quyền truy cập"/>
      const list=scoped.filter(x=>!x.archived)
      const previous=data.workflow.publications.filter(x=>x.kind==='roadmap'&&x.id===plan?.id)
      return <>{form(<>{plan?.ai&&<Badge tone="blue">Bản nháp do AI mô phỏng tạo</Badge>}{plan?<Person p={p(plan.patient)}/>:<FormField label="Bệnh nhân">{options('patient',list.map(x=>x.id),patient?.id||context,list.map(x=>x.name))}</FormField>}<FormField label="Tên lộ trình">{input('title',plan?.title,'text',{required:true})}</FormField><FormField label="Mục tiêu dinh dưỡng">{text('goal',plan?.goal)}</FormField><div className="grid gap-2 sm:grid-cols-2"><FormField label="Ngày bắt đầu">{input('start',plan?.start||today,'date',{required:true})}</FormField><FormField label="Ngày kết thúc">{input('end',plan?.end||key(shift(7)),'date',{required:true})}</FormField></div><FormField label="Giai đoạn, thời lượng và hướng dẫn (mỗi dòng một giai đoạn)">{text('phases',plan?.phases?.join('\n'))}</FormField><div className="grid gap-2 sm:grid-cols-2">{meals.map((m,i)=><div key={m} className={`${panel} grid gap-2 p-3`}><FormField label={m}>{options(`f${i}`,['',...(data.records['Thực phẩm']||[]).map(x=>x.title)],plan?.foods[i]||'', ['Chọn thực phẩm',...(data.records['Thực phẩm']||[]).map(x=>x.title)])}</FormField><FormField label="Khẩu phần / giờ dùng">{input(`portion${i}`,plan?.portions?.[i])}</FormField></div>)}</div><FormField label="Hướng dẫn được chia sẻ khi công bố">{text('note',plan?.note)}</FormField>{previous.length>0&&<><FormField label="Lý do điều chỉnh (nội bộ)">{text('revision',plan?.revision,true)}</FormField><details className="rounded-lg border border-line px-3"><summary className="min-h-11 content-center font-semibold">Lịch sử phiên bản công bố</summary><ul className="space-y-2 pb-3">{previous.map(x=><li key={x.version}>Phiên bản {x.version} · {dateVN(x.date)} · {x.actor} · {x.title}</li>)}</ul></details></>}</>,f=>{
        if(!s(f,'title')||!(plan?.patient||s(f,'patient')))return 'Vui lòng nhập tên lộ trình và chọn bệnh nhân.'
        if(s(f,'end')<s(f,'start'))return 'Ngày kết thúc không được trước ngày bắt đầu.'
        const x:Plan={id:plan?.id||uid('DD'),patient:plan?.patient||s(f,'patient'),title:s(f,'title'),note:s(f,'note'),foods:meals.map((_,i)=>s(f,`f${i}`)),portions:meals.map((_,i)=>s(f,`portion${i}`)),start:s(f,'start'),end:s(f,'end'),goal:s(f,'goal'),phases:s(f,'phases').split('\n').map(v=>v.trim()).filter(Boolean),revision:s(f,'revision'),status:0,ai:plan?.ai||false}
        change(d=>({...d,plans:plan?d.plans.map(a=>a.id===x.id?x:a):[x,...d.plans]}),plan&&plan.status>=2?'Đã lưu điều chỉnh dưới dạng bản nháp':'Đã lưu bản nháp',x.id)
      },'Lưu bản nháp')}{plan&&plan.status<3&&<div className="mt-3 flex flex-wrap gap-2">{plan.status===2?<Button kind="primary" onClick={()=>open({kind:'roadmapPublish',id:plan.id})}>Xem trước và công bố</Button>:<Button kind="soft" onClick={()=>ask(`${['Gửi duyệt','Phê duyệt'][plan.status]} lộ trình?`,'Phê duyệt không tự công bố lên cổng khách hàng.',()=>change(d=>({...d,plans:d.plans.map(y=>y.id===plan.id&&y.status===plan.status?{...y,status:y.status+1}:y)}),`Lộ trình: ${planStates[plan.status+1]}`,plan.id))}>{['Gửi duyệt','Phê duyệt'][plan.status]}</Button>}{plan.status===1&&<Button onClick={()=>ask('Trả về bản nháp?','Kế hoạch chưa được công bố.',()=>change(d=>({...d,plans:d.plans.map(y=>y.id===plan.id?{...y,status:0}:y)}),'Đã trả lại bản nháp',plan.id))}>Từ chối duyệt</Button>}</div>}</>
    }
    if(e.kind==='roadmapPublish'&&plan?.status===2&&nutrition){
      return <div className="space-y-3"><Badge tone="blue">Bản xem trước dành cho khách hàng</Badge><h3 className="text-lg font-bold">{plan.title}</h3><p>{plan.goal}</p><p>{plan.note}</p>{plan.phases?.map((x,i)=><p key={i}>Giai đoạn {i+1}: {x}</p>)}{meals.map((x,i)=><p key={x}><strong>{x}:</strong> {plan.foods[i]||'—'} {plan.portions?.[i]}</p>)}<Button kind="primary" onClick={()=>ask('Công bố phiên bản này?','Khách hàng chỉ thấy ảnh chụp nội dung đã công bố; các chỉnh sửa sau không tự cập nhật.',()=>change(d=>{const current=d.plans.find(x=>x.id===plan.id);if(current?.status!==2)return d;return {...d,plans:d.plans.map(x=>x.id===current.id?{...x,status:3}:x),workflow:publish(role,d.workflow,{id:current.id,kind:'roadmap',patient:current.patient,title:current.title,text:current.note||'Nội dung minh họa.',actor:username,plan:current})}},'Đã công bố lộ trình dinh dưỡng',plan.id))}>Công bố lộ trình</Button></div>
    }
    if(e.kind==='historyPublish'&&doctor&&v?.diagnosis&&v.stage>=6&&v.stage!==8){
      return form(<><Person p={p(v.patient)}/><p className="rounded-lg bg-brand-soft p-3 text-muted">{dateVN(v.day)} · {services[v.service]}. Chỉ nội dung nhập dưới đây được chia sẻ. Ghi chú nội bộ không được sao chép.</p><FormField label="Tóm tắt công khai">{text('summary',data.workflow.publications.find(x=>x.kind==='history'&&x.id===v.id)?.text||'',true)}</FormField></>,f=>{
        const summary=s(f,'summary');if(!summary)return 'Nhập tóm tắt dành cho khách hàng.'
        ask('Công bố tóm tắt lịch sử khám?',summary,()=>change(d=>({...d,workflow:publish(role,d.workflow,{id:v.id,kind:'history',patient:v.patient,title:`${services[v.service]} · ${dateVN(v.day)}`,text:summary,actor:username,visit:v.id})}),'Đã công bố lịch sử khám',v.id))
      },'Xem trước và xác nhận')
    }
    if(e.kind==='reminder'&&doctor){
      const r=data.workflow.reminders.find(x=>x.id===e.id), choices=visits.filter(x=>x.diagnosis&&x.stage!==8)
      if(r?.published)return <div className="space-y-3"><Badge tone="green">Đã công bố</Badge><h3 className="font-bold">{r.title}</h3><p>{r.text}</p></div>
      return <>{form(<><FormField label="Lượt khám">{options('visit',choices.map(x=>x.id),r?.visit||choices[0]?.id,choices.map(x=>`${x.id} · ${p(x.patient)?.name}`))}</FormField><FormField label="Tiêu đề lời nhắc">{input('title',r?.title,'text',{required:true})}</FormField><FormField label="Hướng dẫn chăm sóc và thông tin tái khám">{text('text',r?.text,true)}</FormField></>,f=>{
        const visit=choices.find(x=>x.id===s(f,'visit')), title=s(f,'title'), body=s(f,'text');if(!visit||!title||!body)return 'Chọn lượt khám và nhập nội dung lời nhắc.'
        const id=r?.id||uid('LN'), draft={id,visit:visit.id,patient:visit.patient,title,text:body,approved:false}
        change(d=>({...d,workflow:{...d.workflow,reminders:[draft,...d.workflow.reminders.filter(x=>x.id!==id)]}}),'Đã lưu bản nháp lời nhắc',id)
      },'Lưu bản nháp')}{r&&<div className="mt-3">{r.approved?<Button kind="primary" onClick={()=>ask(`Công bố: ${r.title}?`,r.text,()=>change(d=>({...d,workflow:publish(role,d.workflow,{id:r.id,kind:'reminder',patient:r.patient,title:r.title,text:r.text,actor:username,visit:r.visit})}),'Đã công bố lời nhắc',r.id))}>Xem trước và công bố</Button>:<Button onClick={()=>ask('Phê duyệt lời nhắc?',r.text,()=>change(d=>({...d,workflow:{...d.workflow,reminders:d.workflow.reminders.map(x=>x.id===r.id?{...x,approved:true}:x)}}),'Đã phê duyệt lời nhắc',r.id))}>Phê duyệt lời nhắc</Button>}</div>}</>
    }
    if(e.kind==='diary'&&nutrition&&patient)return form(<><Person p={patient}/><FormField label="Ngày thu thập thông tin">{input('day',today,'date',{required:true,max:today})}</FormField><FormField label="Bữa ăn">{options('meal',meals,meals[0])}</FormField><FormField label="Mức độ hoàn thành được báo cáo (%)">{input('pct',100,'number',{required:true,min:0,max:100})}</FormField><FormField label="Thói quen, khó khăn và đánh giá chuyên gia">{text('note','',true)}</FormField></>,f=>{const x:Entry={patient:patient.id,day:s(f,'day'),meal:s(f,'meal'),pct:+s(f,'pct'),note:s(f,'note')};change(d=>({...d,diary:[x,...d.diary]}),'Đã lưu theo dõi nội bộ',x.patient)},'Lưu theo dõi')
    if(e.kind==='recordRead'&&rec)return <div className="space-y-3"><strong>{rec.title}</strong><p className="text-muted">{rec.detail}</p><Badge>{rec.state}</Badge>{name==='Thông báo'&&rec.state==='Chưa đọc'&&<div><Button onClick={()=>{change(d=>({...d,records:{...d.records,[name]:d.records[name].map(x=>x.id===rec.id?{...x,state:'Đã đọc'}:x)}}),'Đã đánh dấu đã đọc',rec.id);close()}}>Đánh dấu đã đọc</Button></div>}</div>
    if(e.kind==='record')return <>{form(<><FormField label="Tên">{input('title',rec?.title,'text',{required:true})}</FormField><FormField label={name==='Dịch vụ & bảng giá'?'Đơn giá (VNĐ)':'Thông tin chi tiết'}>{name==='Dịch vụ & bảng giá'?input('detail',data.fees[Number(rec?.id.slice(2))-1]||0,'number',{min:0,required:true}):text('detail',rec?.detail)}</FormField><FormField label="Trạng thái">{name==='Kho tri thức'?options('state',['Chờ kiểm duyệt','Đã duyệt · Đã lập chỉ mục','Từ chối'],rec?.state||'Chờ kiểm duyệt'):input('state',rec?.state||'Hoạt động')}</FormField></>,f=>{
      if(!s(f,'title'))return 'Vui lòng nhập tên.'
      const x:RecordItem={id:rec?.id||uid('MG'),title:s(f,'title'),detail:name==='Dịch vụ & bảng giá'?money(+s(f,'detail')):s(f,'detail'),state:s(f,'state')}
      change(d=>({...d,fees:name==='Dịch vụ & bảng giá'?d.fees.map((a,i)=>x.id===`DV${i+1}`?+s(f,'detail'):a):d.fees,records:{...d.records,[name]:rec?(d.records[name]||[]).map(y=>y.id===x.id?x:y):[x,...(d.records[name]||[])]}}),'Đã cập nhật dữ liệu demo',x.id)
    })}{rec&&<div className="mt-3 flex flex-wrap gap-2">{name==='Sao lưu'&&backup&&rec.state==='Sẵn sàng khôi phục'&&<Button onClick={()=>ask('Khôi phục dữ liệu demo?', 'Thay thế dữ liệu của phiên hiện tại bằng bản sao đã chụp.',()=>change(()=>backup,'Đã khôi phục bản sao demo',rec.id))}>Khôi phục</Button>}{name!=='Dịch vụ & bảng giá'&&<Button onClick={()=>ask('Xóa bản ghi demo?',rec.title,()=>change(d=>({...d,records:{...d.records,[name]:d.records[name].filter(x=>x.id!==rec.id)}}),'Đã xóa bản ghi demo',rec.id))}>Xóa bản ghi</Button>}</div>}</>
    return <Empty title="Không có quyền truy cập hoặc dữ liệu đã thay đổi" detail="Hãy đóng cửa sổ và tải lại danh sách trong phiên demo."/>
  }
  const currentThread=threads.find(t=>t.id===threadId&&t.owner===role)
  const aiPatient=parent?child:currentThread?.patient||context
  const manual=parent?'Lịch hẹn':admin?'Cài đặt':doctor?'Khám bệnh':nutrition?'Dinh dưỡng':'Lịch khám'
  function fresh(){
    const id=uid('AI');setThreads(t=>[{id,owner:role,title:'Cuộc hội thoại mới',messages:[]},...t]);setThreadId(id);setPrompt('')
  }
  function send(raw:string,idOverride?:string){
    const q=raw.trim()
    if(!q||pending||offline)return
    const pid=idOverride||aiPatient
    const question:Message={who:'user',text:q}
    const id=currentThread?.id||uid('AI')
    const contains=(x:string)=>match(q,x)
    const patientContext=readable(pid)&&!admin&&!!p(pid)
    let answer:Message={who:'ai',text:'Tôi chưa có đủ thông tin trong phiên mô phỏng để trả lời yêu cầu này. Vui lòng chọn một gợi ý hoặc liên hệ nhân viên phòng khám nếu cần hỗ trợ chuyên môn.'}
    if(['kê đơn','chẩn đoán','xác nhận thanh toán','cấp tài khoản','mật khẩu','công bố'].some(contains))answer.text='Không có quyền thực hiện tác vụ này. Trợ lý không chẩn đoán, kê đơn, xác nhận thanh toán, cấp tài khoản, truy xuất mật khẩu hay công bố nội dung.'
    else if(contains('đặt lịch')){const requested=q.match(/\bBN[0-9]+(?:-[A-Z0-9]+)?\b/i)?.[0]?.toUpperCase()||pid;if(reception&&readable(requested)&&!p(requested)?.archived)answer={who:'ai',text:`Đã tìm thấy ${p(requested)?.name} (${requested}). Chọn một khung giờ minh họa và xác nhận trước khi tạo lịch.`,action:'book',patient:requested,source:true};else answer.text='Không tìm thấy hồ sơ hoặc vai trò hiện tại không được tạo lịch qua trợ lý.'}
    else if(contains('thực đơn')&&nutrition&&patientContext)answer={who:'ai',text:`Tôi có thể tạo mẫu thực đơn demo cho ${p(pid)?.name}. Mẫu không được tự áp dụng; chuyên gia cần chỉnh sửa và duyệt.`,action:'plan',patient:pid,source:true}
    else if((contains('hoạt động')||contains('hôm nay'))&&manager){const d=visits.filter(v=>v.day===today&&v.stage!==8);answer={who:'ai',text:`Ngày ${dateVN(today)} có ${d.length} lịch hẹn, ${d.filter(x=>x.stage===7).length} lượt hoàn thành và ${d.filter(x=>x.service!==0).length} lịch có tư vấn dinh dưỡng. Đây là tổng hợp từ dữ liệu phiên demo.`,source:true}}
    else if((contains('hồ sơ')||contains('tăng trưởng')||contains('nhật ký'))&&patientContext&&(doctor||nutrition||parent)){const m=data.measures.filter(x=>x.patient===pid).at(-1);const n=data.diary.filter(x=>x.patient===pid).length;answer={who:'ai',text:`Hồ sơ ${p(pid)?.name} (${pid}). ${m?`Lần đo ghi nhận ngày ${dateVN(m.day)}: ${m.h} cm, ${m.w} kg.`:'Chưa có chỉ số đo.'}${nutrition||parent?` Có ${n} bữa đã ghi trong nhật ký.`:''} Tôi không diễn giải ý nghĩa lâm sàng của các chỉ số.`,source:true}}
    else if(contains('quy trình')||contains('nhắc')||contains('lịch'))answer={who:'ai',text:parent?'Bạn có thể vào Lịch hẹn để đặt lịch và kiểm tra trạng thái. Lịch mới sẽ chờ lễ tân xác nhận.':'Lịch hẹn mới cần được xác nhận trước khi lễ tân tiếp nhận. Sau khi đo chỉ số, bệnh nhân được chuyển đến khám hoặc tư vấn tùy dịch vụ đã đăng ký.',source:true}
    setThreads(t=>currentThread?t.map(x=>x.id===id?{...x,patient:pid,title:x.messages.length?x.title:q,messages:[...x.messages,question]}:x):[{id,owner:role,title:q,messages:[question],patient:pid},...t])
    setThreadId(id);setPrompt('');setPending(id)
    window.setTimeout(()=>{
      setThreads(t=>t.map(x=>x.id===id?{...x,messages:[...x.messages,answer]}:x));setPending('')
      setData(d=>({...d,logs:[{who:username,action:'AI mô phỏng trả lời',target:id,at:`${dateVN(today)} ${new Date().toLocaleTimeString('vi-VN',{hour:'2-digit',minute:'2-digit',hour12:false})}`,result:'Thành công'},...d.logs]}))
    },400)
  }
  function launchAI(q?:string,id?:string){setDrawer(true);if(q)send(q,id)}
  function resolve(i:number,m:Message,cancel=false){
    if(!currentThread||m.done||!m.patient||!readable(m.patient)||offline||p(m.patient)?.archived)return
    let done='Đã hủy tác vụ'
    if(!cancel&&m.action==='book'&&reception){
      const d=key(shift(7));if(busy(m.patient,d,slot)||data.visits.some(v=>v.day===d&&v.time===slot&&v.service!==0&&v.stage!==8)){notify('Khung giờ không còn trống. Hãy chọn khung giờ khác.');return}
      const id=addVisit(m.patient,d,slot,1,'Tái khám dinh dưỡng (qua AI mô phỏng)',true);done=`Đã tạo lịch ${id} · Chờ xác nhận`
    }else if(!cancel&&m.action==='plan'&&nutrition){
      const id=uid('DD'), patient=m.patient
      change(d=>({...d,plans:[{id,patient,title:'Mẫu thực đơn tuần · AI demo',status:0,ai:true,note:'Chỉ là mẫu giao diện. Chuyên gia cần cập nhật khẩu phần và kiểm tra dị ứng trước khi phê duyệt.',foods:['','','','']},...d.plans]}),'AI: Đã tạo bản nháp',id);done=`Đã tạo bản nháp ${id} · Chưa áp dụng`
    }else if(!cancel)return
    setThreads(t=>t.map(x=>x.id===currentThread.id?{...x,messages:x.messages.map((y,j)=>i===j?{...y,done}:y)}:x))
  }
  function aiContent(full:boolean){
    const history=threads.filter(t=>t.owner===role&&match(t.title,chatSearch))
    const suggestions=reception?['Đặt lịch tái khám dinh dưỡng cho BN0001 vào tuần tới','Tra cứu quy trình tiếp nhận']:nutrition?['Tạo bản nháp thực đơn','Tổng hợp nhật ký dinh dưỡng','Xem lịch sử tăng trưởng']:doctor?['Tóm tắt hồ sơ bệnh nhân','Tra cứu quy trình tiếp nhận']:manager?['Tóm tắt hoạt động hôm nay','Tra cứu quy trình tiếp nhận']:['Tra cứu quy trình tiếp nhận','Hướng dẫn đặt lịch']
    return <div className={`grid gap-3 ${full?'lg:grid-cols-[255px_minmax(0,1fr)]':''}`}>
      {full&&<aside className={`${panel} grid content-start gap-2 p-3`}><h2 className="px-1 text-base font-bold">Hội thoại</h2><Button kind="copilot" icon="plus" onClick={fresh}>Cuộc hội thoại mới</Button><input className={field} aria-label="Tìm lịch sử hội thoại" placeholder="Tìm hội thoại…" value={chatSearch} onChange={e=>setChatSearch(e.target.value)}/><div className="max-h-40 overflow-auto lg:max-h-[440px]">{history.length?history.map(t=><button key={t.id} className={`block min-h-11 w-full truncate rounded-lg px-3 text-left ${t.id===threadId?'bg-brand-soft font-semibold text-brand-hover':'hover:bg-slate-100'}`} onClick={()=>setThreadId(t.id)}>{t.title}</button>):<p className="px-1 py-3 text-muted">Chưa có hội thoại phù hợp.</p>}</div></aside>}
      <section className={`${full?panel:''} grid min-w-0 content-start gap-3 ${full?'p-4 sm:p-5':''}`}><div className="flex flex-wrap items-center justify-between gap-2"><Badge tone="blue">AI nội bộ · Mô phỏng</Badge>{!full&&<Button onClick={fresh} icon="plus">Hội thoại mới</Button>}{(reception||doctor||nutrition)&&patientSelect(aiPatient,id=>{setContext(id);setThreads(t=>t.map(x=>x.id===threadId?{...x,patient:id}:x))})}</div>
      {offline?<div className="space-y-2 rounded-lg border border-red-200 bg-red-50 p-4 text-red-900" role="alert"><strong>AI Agent hiện không khả dụng</strong><p>Tiếp tục thao tác trực tiếp tại chức năng nghiệp vụ.</p><Button onClick={()=>{setDrawer(false);go(allowed[role].includes(manual)?manual:allowed[role][0])}}>Mở {allowed[role].includes(manual)?manual:'Tổng quan'}</Button></div>:<>
      <div className="grid max-h-[48vh] min-h-32 content-start gap-3 overflow-auto rounded-xl bg-slate-50 p-3" aria-live="polite">
      {!currentThread?.messages.length&&<div className="grid gap-2 p-2"><Icon name="spark" className="text-brand"/><h2 className="text-lg font-bold">Tôi có thể hỗ trợ gì?</h2><p className="text-muted">Chọn tác vụ gợi ý hoặc gửi yêu cầu trên dữ liệu demo.</p></div>}
      {currentThread?.messages.map((m,i)=><article key={i} className={`max-w-full break-words rounded-xl border p-3 leading-relaxed ${m.who==='user'?'ml-5 justify-self-end border-blue-200 bg-brand-soft':'mr-3 border-line bg-white'}`}><p className="mb-1 font-bold">{m.who==='ai'?'NurtureCare AI':'Bạn'}</p><p>{m.text}</p>{m.source&&<details className="mt-2 rounded-md border border-line px-2"><summary className="min-h-11 content-center text-sm font-semibold text-brand-hover">Nguồn tham khảo · Minh họa</summary><p className="pb-2 text-muted">Dữ liệu nội bộ phiên demo. {data.records['Kho tri thức'].find(x=>x.id==='TL01'&&x.state.startsWith('Đã duyệt'))?.title||'Không có tài liệu đã duyệt'}. Không phải nguồn tư vấn y tế đã xác thực.</p></details>}{m.action&&<div className="mt-2 space-y-2 rounded-lg border border-blue-200 bg-brand-soft p-3"><strong>{m.action==='book'?'Xác nhận đặt lịch':'Xác nhận tạo bản nháp'}</strong><p>{p(m.patient||'')?.name}</p>{m.action==='book'&&<><p>Tư vấn dinh dưỡng · CG. Phạm Bảo Ngọc · {dateVN(key(shift(7)))}</p>{!m.done&&<FormField label="Khung giờ minh họa"><select className={field} value={slot} onChange={e=>setSlot(e.target.value)}>{['09:00','10:30','14:00'].map(t=><option key={t} disabled={data.visits.some(v=>v.day===key(shift(7))&&v.time===t&&v.service!==0&&v.stage!==8)}>{t}</option>)}</select></FormField>}</>}{m.done?<Badge tone={m.done.includes('hủy')?'slate':'green'}>{m.done}</Badge>:<div className="flex flex-wrap gap-2"><Button kind="primary" onClick={()=>resolve(i,m)}>{m.action==='book'?'Xác nhận đặt lịch':'Tạo bản nháp'}</Button><Button onClick={()=>resolve(i,m,true)}>Hủy</Button></div>}</div>}</article>)}
      {pending&&pending===threadId&&<div role="status" className="rounded-lg border border-line bg-white p-3 text-muted"><div className="mb-2 h-2 w-1/2 animate-pulse rounded bg-blue-200"/> Đang xử lý yêu cầu mô phỏng…</div>}</div>
      <div className="flex flex-wrap gap-1.5">{suggestions.map(q=><Button kind="copilot" key={q} disabled={!!pending} onClick={()=>send(q)}>{q}</Button>)}</div>
      <form className="flex items-end gap-2" onSubmit={(e:FormEvent)=>{e.preventDefault();send(prompt)}}><label className="min-w-0 flex-1"><span className="sr-only">Tin nhắn AI</span><input className={field} value={prompt} onChange={e=>setPrompt(e.target.value)} placeholder="Nhập yêu cầu cho AI Agent…"/></label><Button type="submit" icon="send" kind="primary" disabled={!prompt.trim()||!!pending}>Gửi</Button></form></>}
      <p className="text-muted">Chỉ dùng dữ liệu giả lập. AI không chẩn đoán, kê đơn hoặc tự áp dụng kế hoạch.</p></section></div>
  }
  function workspace(){
    if(view==='Thông báo')return <><SectionTitle title="Thông báo" detail={descriptions['Thông báo']}/>{recordPage('Thông báo',false)}</>
    switch(view){
      case 'Tổng quan':case 'Báo cáo':return dashboard()
      case 'Bệnh nhân':return patientList()
      case 'Lịch hẹn':case 'Lịch khám':return appointments()
      case 'Tiếp nhận':return queue()
      case 'Khám bệnh':return clinical()
      case 'Dinh dưỡng':return nutritionView()
      case 'Thanh toán':return billList()
      case 'Nhân sự':return <><SectionTitle title="Nhân sự & vận hành" detail={descriptions[view]}/>{tabs(['Nhân sự','Lịch làm việc','Danh mục dịch vụ'])}{recordPage(sub||'Nhân sự',true)}</>
      case 'Cài đặt':return settings()
      case 'AI Agent':return <><SectionTitle title="AI Agent" detail={descriptions[view]} actions={admin&&<Button onClick={()=>go('Cài đặt','Kho tri thức')}>Kho tri thức</Button>}/>{aiContent(true)}</>
      case 'Tài khoản khách hàng':return <><SectionTitle title={view} detail="Xác minh người giám hộ, đối chiếu thanh toán và quản lý quyền truy cập theo mã bệnh nhân."/><AccountDesk key={role} role={role} patients={data.patients} bills={data.bills} workflow={data.workflow} save={customerOperation} openPortal={openPortal}/></>
    }
  }
  const sections=[nav.slice(0,1),nav.slice(1,6),[nav[6],['Tài khoản khách hàng','shield'] as const],nav.slice(7)]
  const editorTitles:Record<string,string>={appointment:editor?.id?'Đổi lịch hẹn':'Tạo lịch hẹn',walkin:'Tiếp nhận lượt đến trực tiếp',patient:editor?.id?'Chỉnh sửa hồ sơ':'Tạo hồ sơ bệnh nhân',visitDetail:'Chi tiết lịch hẹn',measure:'Ghi nhận chỉ số thể chất',clinical:'Ghi kết quả khám',assessment:'Đánh giá dinh dưỡng',invoice:'Lập hóa đơn',bill:'Chi tiết hóa đơn',plan:'Lộ trình dinh dưỡng',diary:'Ghi nhận theo dõi nội bộ',roadmapPublish:'Xem trước lộ trình công bố',historyPublish:'Công bố lịch sử khám',reminder:'Lời nhắc của bác sĩ'}
  const searchResults=global&&allowed[role].some(x=>['Bệnh nhân','Hồ sơ của trẻ','Thanh toán'].includes(x))?scoped.filter(x=>match(`${x.name} ${x.id}`,global)).slice(0,5):[]
  if(portal)return <Portal workflow={data.workflow} patients={data.patients} back={fromDemo?()=>{history.replaceState(null,'',location.pathname);setPortal(false);setFromDemo(false)}:undefined} onPassword={(id,version,hash)=>setData(d=>{const a=d.workflow.accounts[id];if(!a?.active||a.version!==version)return d;return {...d,workflow:{...d.workflow,accounts:{...d.workflow.accounts,[id]:{...a,hash,first:false,version:version+1}}},logs:[{who:id,role:roles[7],action:'Đã đổi mật khẩu',target:id,at:nowVN(),result:'Thành công'},...d.logs]}})}/>
  if(signedOut)return <main className="grid min-h-dvh place-items-center p-4"><section className={`${panel} grid w-full max-w-md gap-4 p-6`}><Icon name="cross" className="text-brand" size={28}/><h1 className="text-2xl font-bold">NurtureCare</h1><p className="text-muted">Chăm sóc hôm nay, khỏe mạnh ngày mai.</p><FormField label="Chế độ trình diễn"><select className={field} value={role} onChange={e=>switchRole(e.target.value as Role)}>{roles.map(r=><option key={r}>{r}</option>)}</select></FormField><Button kind="primary" onClick={()=>switchRole(role)}>Vào không gian nhân viên</Button><Button onClick={openPortal}>Đăng nhập khách hàng</Button></section></main>
  return <div className="min-h-dvh print:bg-white">
    <StaffSidebar
      collapsed={collapsed}
      mobile={mobile}
      role={role}
      view={view}
      username={username}
      sections={sections}
      allowed={allowed[role]}
      onGo={go}
      onSwitchRole={switchRole}
      onToggleCollapse={()=>setCollapsed(!collapsed)}
      onCloseMobile={()=>setMobile(false)}
      onSignOut={()=>{setAccount(false);setSignedOut(true)}}
    />
    <div className={collapsed?'lg:pl-[76px]':'lg:pl-[236px]'}>
      <StaffHeader
        collapsed={collapsed}
        view={view}
        role={role}
        username={username}
        global={global}
        accountMenu={account}
        unread={data.records['Thông báo'].some((item)=>item.state==='Chưa đọc')}
        showAI={allowed[role].includes('AI Agent')}
        searchResults={searchResults}
        onToggleCollapse={()=>setCollapsed(!collapsed)}
        onToggleMobile={()=>setMobile(true)}
        onGlobalChange={setGlobal}
        onOpenProfile={openProfile}
        onGo={go}
        onLaunchAI={()=>launchAI()}
        onToggleAccount={()=>setAccount(!account)}
        onOpenPortal={openPortal}
        onSignOut={()=>{setAccount(false);setSignedOut(true)}}
      />
      <main className={`mx-auto grid max-w-[1600px] gap-4 px-3 pb-7 pt-5 sm:gap-4 sm:px-6 sm:pt-6 ${parent?'pb-24 lg:pb-7':''} print:hidden`}>
        <StaffWorkspace view={view} role={role} allowed={allowed[role]} onGo={go}>
          {workspace()}
        </StaffWorkspace>
      </main>
    </div>
    {profile&&readable(profile)&&p(profile)&&<Modal key={profile} title="Hồ sơ bệnh nhân" onClose={()=>setProfile('')}>{profileContent(p(profile)!)}</Modal>}
    {editor&&<Modal key={`${editor.kind}-${editor.id}-${editor.title}`} title={editorTitles[editor.kind]||editor.title||'Chi tiết'} onClose={()=>setEditor(null)}>{editorContent(editor)}</Modal>}
    {confirm&&<Modal title={confirm.title} onClose={()=>setConfirm(null)}><p className="mb-4 text-muted">{confirm.detail}</p><div className="flex justify-end gap-2"><Button onClick={()=>setConfirm(null)}>Hủy</Button><Button kind="primary" onClick={()=>{confirm.run();setConfirm(null)}}>Xác nhận</Button></div></Modal>}
    {drawer&&allowed[role].includes('AI Agent')&&<Modal drawer title="NurtureCare AI" onClose={()=>setDrawer(false)}>{aiContent(false)}</Modal>}
    {toast&&<div role="status" className="fixed bottom-5 right-4 z-50 flex max-w-[90vw] items-center gap-2 rounded-xl border border-blue-200 bg-white px-4 py-3 font-semibold text-blue-900 shadow-lg print:hidden"><Icon name="check"/> {toast}</div>}
  </div>
}
