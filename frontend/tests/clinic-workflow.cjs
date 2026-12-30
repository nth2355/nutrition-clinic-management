const test=require('node:test');
const assert=require('node:assert/strict');
const path=require('node:path');
const {clinicViews,publicationBody,prescriptionItems}=require(path.join(process.env.NC_TEST_BUILD,'features/clinic/contracts.js'));
test('clinic navigation follows server permissions rather than role titles',()=>{
 assert.deepEqual(clinicViews({roles:['admin'],permissions:[],must_change_password:false}),[]);
 assert.deepEqual(clinicViews({roles:['doctor'],permissions:['clinic.records.read'],must_change_password:false}),['Khám bệnh']);
 assert.deepEqual(clinicViews({roles:['customer'],permissions:['clinic.records.read'],must_change_password:false}),[]);
});
test('publication sends explicit current versions and selected artifacts only',()=>{
 const f=new FormData();f.append('prescription_ids','rx1');f.set('reason','Correction');
 assert.deepEqual(publicationBody(f,{version:3,amendments:[{id:'a1'}]},[{version:2}]),
 {expected_version:2,record_version:3,amendment_id:'a1',reason:'Correction',prescription_ids:['rx1'],reminder_ids:[],measurement_ids:[]});
});
test('prescription editor requires all clinician entered item fields',()=>{
 const f=new FormData();for(const k of ['medicine_name','dosage','frequency','duration','instructions'])f.append(k,'Entered');
 assert.equal(prescriptionItems(f).length,1);
 f.set('dosage',' ');
 assert.throws(()=>prescriptionItems(f));
});
