"""
The Patient Lookup Service contract. Every part of the app that needs
patient data talks to THIS interface — never directly to a database,
an API, or a file. Whatever sits behind it is invisible to everything
else, so swapping it later is a one-file change.
"""

from abc import ABC, abstractmethod
from app.core.models import Patient


class PatientNotFoundError(Exception):
    def __init__(self, lp_number: str):
        self.lp_number = lp_number
        super().__init__(f"No patient found for LP number '{lp_number}'")


class PatientLookupService(ABC):
    @abstractmethod
    def get_patient_by_lp(self, lp_number: str) -> Patient:
        """Must raise PatientNotFoundError if the LP number doesn't exist."""
        raise NotImplementedError