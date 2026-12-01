"""
Core domain models shared across the Histology LIS application.
"""

from dataclasses import dataclass
from datetime import date, time, datetime
from typing import Optional


@dataclass(frozen=True)
class Patient:
    """
    Patient demographic information from the external laboratory system.
    frozen=True means Python itself will raise an error if any code,
    anywhere, tries to overwrite a field on this object — the read-only
    requirement is enforced here, not just hidden behind a disabled UI box.
    """
    lp_number: str
    first_name: str
    surname: str
    gender: str
    date_of_birth: date
    id_or_passport_number: Optional[str] = None  # SA ID or passport, either is fine
    collection_date: Optional[date] = None
    collection_time: Optional[time] = None
    email: Optional[str] = None
    contact_number: Optional[str] = None


@dataclass
class HistologyRecord:
    """
    The Histology-specific fields staff create and edit. This is the
    only mutable record type in the domain.

    Field order below matches the department's existing paper form
    (Date | LP Number | Specimen Type | Number of Blocks Taken |
    Colour of Blocks | Tech & Scribe Initials | VIP Number |
    Embedding - Tech | Microtomy - Tech) as closely as the data model
    allows, so the Excel export in Phase 7 can mirror it directly.
    """
    lp_number: str
    specimen_type: str = ""
    number_of_blocks: int = 0
    cassette_colour: str = ""
    block_colour: str = ""               # "Colour of Blocks" on the paper form
    tech_scribe_initials: str = ""        # "Tech & Scribe Initials" — one combined field
    vip_number: str = ""
    initial_status: str = ""
    grossing_technician: str = ""
    embedding_technician: str = ""        # "Embedding - Tech"
    microtomy_technician: str = ""        # "Microtomy - Tech"

    created_by: Optional[str] = None
    created_at: Optional[datetime] = None
    updated_by: Optional[str] = None
    updated_at: Optional[datetime] = None