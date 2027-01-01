from clinic_support import clinic,database
from scripts.clinic_browser_flows import (
    walkin_record_publication, scheduled_reception_measurement_and_denials,
    error_retention_and_no_fallback)

def test_browser_walkin_record_publication(clinic,monkeypatch):
    walkin_record_publication(clinic,monkeypatch)

def test_browser_scheduled_reception_measurement_and_denials(clinic,monkeypatch):
    scheduled_reception_measurement_and_denials(clinic,monkeypatch)

def test_browser_error_retention_and_no_fallback(clinic,monkeypatch):
    error_retention_and_no_fallback(clinic,monkeypatch)
