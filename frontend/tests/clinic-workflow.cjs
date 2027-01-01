const test = require("node:test");
const assert = require("node:assert/strict");
const path = require("node:path");
const { clinicViews, publicationBody, prescriptionItems } = require(
  path.join(process.env.NC_TEST_BUILD, "features/clinic/contracts.js"),
);
test("clinic navigation follows server permissions rather than role titles", () => {
  assert.deepEqual(
    clinicViews({ roles: ["admin"], permissions: [], must_change_password: false }),
    [],
  );
  assert.deepEqual(
    clinicViews({
      roles: ["doctor"],
      permissions: ["clinic.records.read"],
      must_change_password: false,
    }),
    ["Khám bệnh"],
  );
  assert.deepEqual(
    clinicViews({
      roles: ["customer"],
      permissions: ["clinic.records.read"],
      must_change_password: false,
    }),
    [],
  );
});
test("publication sends explicit current versions and selected artifacts only", () => {
  const f = new FormData();
  f.append("prescription_ids", "rx1");
  f.set("reason", "Correction");
  assert.deepEqual(
    publicationBody(f, { version: 3, amendments: [{ id: "a1" }] }, [{ version: 2 }]),
    {
      expected_version: 2,
      record_version: 3,
      amendment_id: "a1",
      reason: "Correction",
      prescription_ids: ["rx1"],
      reminder_ids: [],
      measurement_ids: [],
    },
  );
});
test("prescription editor requires all clinician entered item fields", () => {
  const f = new FormData();
  for (const k of ["medicine_name", "dosage", "frequency", "duration", "instructions"])
    f.append(k, "Entered");
  assert.equal(prescriptionItems(f).length, 1);
  f.set("dosage", " ");
  assert.throws(() => prescriptionItems(f));
});

test("publication preview applies cumulative corrections and excludes internal content", () => {
  const { publicationPreview } = require(
    path.join(process.env.NC_TEST_BUILD, "features/clinic/contracts.js"),
  );
  const preview = publicationPreview(
    {
      diagnosis_note: "Original",
      care_note: "Care",
      symptoms: "Private",
      prescriptions: [
        {
          id: "r",
          version: 2,
          items: [
            { medicine_name: "A", dosage: "D", frequency: "F", duration: "T", instructions: "Old" },
          ],
          notes: "Private",
        },
      ],
      amendments: [
        {
          changes: {
            diagnosis_note: "Corrected",
            prescriptions: [
              {
                prescription_id: "r",
                items: [
                  {
                    medicine_name: "B",
                    dosage: "D",
                    frequency: "F",
                    duration: "T",
                    instructions: "New",
                  },
                ],
              },
            ],
          },
        },
      ],
    },
    [],
    [],
  );
  assert.equal(preview.diagnosis_note, "Corrected");
  assert.equal(preview.prescriptions[0].items[0].medicine_name, "B");
  assert.equal(preview.symptoms, undefined);
  assert.equal(preview.prescriptions[0].notes, undefined);
});

test('shared guardian relationship update omits unchanged identity',()=>{
 const {guardianBody,publicationBody}=require(path.join(process.env.NC_TEST_BUILD,'features/clinic/contracts.js'));
 const f=new FormData();f.set('full_name','Existing');f.set('phone','123456');f.set('relationship_type','parent');f.set('verified','on');
 assert.deepEqual(guardianBody(f,{guardian_id:'g1',full_name:'Existing',phone:'123456',id_document_masked:null}),{guardian_id:'g1',relationship_type:'parent',verified:true,is_primary:false});
 f.set('existing_guardian_id','g2');
 assert.equal(guardianBody(f).guardian_id,'g2');
 assert.equal(publicationBody(f,{version:2,amendments:[]},[{version:1}],101).expected_version,101);
});
