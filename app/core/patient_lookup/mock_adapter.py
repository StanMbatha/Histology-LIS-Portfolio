"""
Mock implementation of the Patient Lookup Service. Stands in for the
real external laboratory system until IT confirms the integration
method.
"""

from datetime import date, time
from app.core.models import Patient
from app.core.patient_lookup.base import PatientLookupService, PatientNotFoundError

_FAKE_PATIENTS = {
    "LP24001234": Patient(
        lp_number="LP24001234", first_name="Thandiwe", surname="Mokoena",
        gender="Female", date_of_birth=date(1990, 4, 12),
        id_or_passport_number="9004125800082",
        collection_date=date(2026, 6, 18), collection_time=time(8, 15),
        email="thandiwe.mokoena@example.com", contact_number="082 345 6789",
    ),
    "LP24005678": Patient(
        lp_number="LP24005678", first_name="John", surname="Smith",
        gender="Male", date_of_birth=date(1985, 11, 2),
        id_or_passport_number="A12345678",
        collection_date=date(2026, 6, 19), collection_time=time(10, 40),
        email="john.smith@example.com", contact_number="071 222 4455",
    ),
    "LP24009999": Patient(
        lp_number="LP24009999", first_name="Naledi", surname="Dube",
        gender="Female", date_of_birth=date(2001, 7, 30),
        id_or_passport_number="0107305800089",
        collection_date=date(2026, 6, 20), collection_time=time(7, 50),
        email="naledi.dube@example.com", contact_number="063 987 1122",
    ),
}


class MockPatientLookupService(PatientLookupService):
    def get_patient_by_lp(self, lp_number: str) -> Patient:
        patient = _FAKE_PATIENTS.get(lp_number.strip().upper())
        if patient is None:
            raise PatientNotFoundError(lp_number)
        return patient