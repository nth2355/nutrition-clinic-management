import {useEffect,useRef,useState,type ReactNode,type FormEvent} from 'react';
import {apiRequest,ApiError} from '@/services/api/client';
import {Button,Empty,FormField,Modal,field} from '@/shared/components/ui';
export const request=<T,>(path:string)=>apiRequest<T>('/clinic'+path);
export const write=<T,>(method:string,path:string,body:unknown)=>apiRequest<T>('/clinic'+path,{method,body:JSON.stringify(body)});
export const value=(f:FormData,k:string)=>String(f.get(k)||'');
export const localDay=()=>new Intl.DateTimeFormat('en-CA',{timeZone:'Asia/Ho_Chi_Minh',year:'numeric',month:'2-digit',day:'2-digit'}).format(new Date());
export function useData<T>(path:string|null,revision=0,missing=false){
 const [state,set]=useState<{path:string|null;revision:number;data:T|null;error:string;loading:boolean}>({path:null,revision:-1,data:null,error:'',loading:true});
 useEffect(()=>{let live=true;set({path,revision,data:null,error:'',loading:!!path});
 if(path)request<T>(path).then(data=>{if(live)set({path,revision,data,error:'',loading:false})})
 .catch(e=>{if(live)set({path,revision,data:null,error:missing&&e instanceof ApiError&&e.status===404?'':e instanceof ApiError&&e.status===403?'Bạn không có quyền truy cập dữ liệu này.':e.message,loading:false})});
 return()=>{live=false}},[path,revision,missing]);
 return state.path===path&&state.revision===revision?state:{data:null,error:'',loading:!!path};
}
export function State({loading,error,retry}:{loading:boolean;error:string;retry:()=>void}){
 return loading?<p role="status">Đang tải dữ liệu…</p>:error?<div role="alert" className="grid gap-2 text-red-700"><p>{error}</p><Button onClick={retry}>Thử lại</Button></div>:null;
}
export function Input({label,name,initial='',type='text',required=true,area=false,maxLength=10000}:{label:string;name:string;initial?:string|number;type?:string;required?:boolean;area?:boolean;maxLength?:number}){
 return <FormField label={label}>{area?<textarea className={field} name={name} defaultValue={initial} required={required} maxLength={maxLength} rows={3}/>:<input className={field} name={name} defaultValue={initial} type={type} required={required} maxLength={maxLength} step={type==='number'?'0.01':undefined}/>}</FormField>;
}
export type Edit={title:string;content:ReactNode;submit:(f:FormData)=>Promise<unknown>;saveLabel?:string};
export function Editor({edit,close,saved}:{edit:Edit;close:()=>void;saved:()=>void}){
 const [busy,setBusy]=useState(false),[error,setError]=useState('');const errorRef=useRef<HTMLDivElement>(null);
 useEffect(()=>{if(error)errorRef.current?.focus()},[error]);
 async function submit(e:FormEvent<HTMLFormElement>){e.preventDefault();if(busy)return;const f=new FormData(e.currentTarget);setBusy(true);setError('');
 try{await edit.submit(f);saved();close()}catch(e){setError((e as Error).message)}finally{setBusy(false)}}
 return <Modal title={edit.title} onClose={()=>{if(!busy)close()}}><form onSubmit={e=>void submit(e)} className="grid gap-4">
 {error&&<div role="alert" tabIndex={-1} ref={errorRef} className="rounded-lg border border-red-200 p-3 text-red-700">{error}<p>Dữ liệu nhập vẫn được giữ. Nếu phiên bản đã thay đổi, đóng biểu mẫu và tải lại để đối chiếu.</p></div>}
 <fieldset disabled={busy} className="grid min-w-0 gap-4">{edit.content}</fieldset><div className="flex justify-end gap-2"><Button disabled={busy} onClick={close}>Hủy</Button><Button disabled={busy} kind="primary" type="submit">{busy?'Đang lưu…':edit.saveLabel||'Lưu'}</Button></div></form></Modal>;
}
export function Select({label,name,items,initial='',required=true,onChange}:{label:string;name:string;items:{id:string;name:string}[];initial?:string;required?:boolean;onChange?:(v:string)=>void}){
 return <FormField label={label}><select className={field} name={name} defaultValue={initial} required={required} onChange={e=>onChange?.(e.target.value)}><option value="">Chọn…</option>{items.map(x=><option key={x.id} value={x.id}>{x.name}</option>)}</select></FormField>;
}
export function DataEmpty(){return <Empty title="Chưa có dữ liệu" detail="Dữ liệu sẽ hiển thị khi có hồ sơ trong phạm vi được phân công."/>}
