from clinic_support import clinic,database
from test_clinic_records import start,record

def test_choices_are_minimal_and_protected(clinic):
    response=clinic.request("receptionist","GET","/options")
    assert response.status_code==200
    assert response.json()["services"]
    assert all(set(s)=={"id","name","role"} for s in response.json()["staff"])
    assert clinic.request("customer","GET","/options").status_code==403

def test_record_index_retains_finalizer_scope(clinic):
    visit=start(clinic);row=record(clinic,visit)
    assert clinic.request("doctor","POST",f"/records/{row['id']}/finalize",{"version":1}).status_code==200
    assert clinic.request("doctor","POST",f"/visits/{visit['id']}/transition",{"version":2,"status":"completed"}).status_code==200
    result=clinic.request("doctor","GET","/records")
    assert result.status_code==200 and result.json()["items"][0]["id"]==row["id"]
    assert clinic.request("doctor2","GET","/records").json()["items"]==[]
    assert clinic.request("nurse","GET","/records").status_code==403
