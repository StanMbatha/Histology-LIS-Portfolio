"""
Factory for the active Patient Lookup Service. When IT confirms the
real integration method, add a new adapter file next to
mock_adapter.py and change ACTIVE_ADAPTER below — nothing else changes.
"""

from app.core.patient_lookup.base import PatientLookupService, PatientNotFoundError
from app.core.patient_lookup.mock_adapter import MockPatientLookupService

ACTIVE_ADAPTER = "mock"  # later: "database" | "api" | "hl7" | "csv"


def get_patient_lookup_service() -> PatientLookupService:
    if ACTIVE_ADAPTER == "mock":
        return MockPatientLookupService()
    raise ValueError(f"Unknown adapter: {ACTIVE_ADAPTER}")