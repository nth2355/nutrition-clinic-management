import {useState} from 'react';
import {Input,Select,State,useData} from './shared';
import type {Guardian,Page} from './types';
export default function GuardianFields({guardian:g}:{guardian?:Guardian}){
 const [link,setLink]=useState(false),[q,setQ]=useState(''),[revision,reload]=useState(0);
 const existing=useData<Page<{id:string;full_name:string;phone:string|null}>>(link&&q.trim().length>=2?'/guardians?q='+encodeURIComponent(q):null,revision);
 return <>{!g&&<label><input type="checkbox" checked={link} onChange={e=>setLink(e.target.checked)}/> Liên kết người giám hộ đã có</label>}
 {link?<><label>Tìm người giám hộ<input className="min-h-11 w-full rounded-lg border border-line p-2" value={q} onChange={e=>setQ(e.target.value)} placeholder="Ít nhất 2 ký tự"/></label><State {...existing} retry={()=>reload(x=>x+1)}/><Select label="Người giám hộ đã có" name="existing_guardian_id" items={existing.data?.items.map(x=>({id:x.id,name:x.full_name+' · '+(x.phone||'Chưa có điện thoại')}))||[]}/></>:
 <><Input label="Họ tên người giám hộ" name="full_name" initial={g?.full_name} maxLength={150}/><Input label="Điện thoại" name="phone" initial={g?.phone||''} required={false} maxLength={30}/></>}
 <Select label="Quan hệ" name="relationship_type" initial={g?.relationship_type} items={[{id:'parent',name:'Cha/mẹ'},{id:'guardian',name:'Giám hộ'},{id:'grandparent',name:'Ông/bà'},{id:'other',name:'Khác'}]}/>
 <label><input type="checkbox" name="verified" defaultChecked={g?.verified}/> Đã xác minh danh tính và quan hệ</label><label><input type="checkbox" name="is_primary" defaultChecked={g?.is_primary}/> Người giám hộ chính</label></>;
}
