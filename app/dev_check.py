"""
Phase 2 dev check — confirms database init, create, update,
and audit trail all work before any UI exists.
"""

from app.db.schema import initialise_schema
from app.db.repositories.histology_repo import HistologyRepository
from app.db.repositories.audit_repo import AuditRepository
from app.core.models import HistologyRecord


def main():
    print("Initialising schema...")
    initialise_schema()
    print("Done.\n")

    repo = HistologyRepository()
    audit = AuditRepository()

    lp = "LP24001234"

    # --- CREATE ---
    print(f"Creating histology record for {lp}...")
    record = HistologyRecord(
        lp_number=lp,
        specimen_type="Skin biopsy",
        number_of_blocks=3,
        cassette_colour="White",
        vip_number="VIP-001",
        initial_status="Received",
        grossing_technician="T. Mokoena",
    )
    repo.create(record, username="staff_user_1")
    print("Created.\n")

    # --- READ BACK ---
    fetched = repo.get_by_lp(lp)
    print(f"Fetched:  {fetched.specimen_type}, {fetched.number_of_blocks} blocks, "
          f"created by {fetched.created_by} at {fetched.created_at}\n")

    # --- UPDATE (two fields change) ---
    print("Updating number_of_blocks and cassette_colour...")
    updated = HistologyRecord(
        lp_number=lp,
        specimen_type=fetched.specimen_type,
        number_of_blocks=5,                       # changed
        cassette_colour="Yellow",                 # changed
        vip_number=fetched.vip_number,
        initial_status=fetched.initial_status,
        grossing_technician=fetched.grossing_technician,
    )
    repo.update(fetched, updated, username="staff_user_1")
    print("Updated.\n")

    # --- AUDIT TRAIL ---
    print("Audit log for this LP:")
    for entry in audit.get_by_lp(lp):
        if entry["action"] == "CREATE":
            print(f"  [CREATE]  by {entry['changed_by']} at {entry['changed_at']}")
        else:
            print(f"  [UPDATE]  {entry['field_name']}: "
                  f"'{entry['old_value']}' → '{entry['new_value']}' "
                  f"by {entry['changed_by']} at {entry['changed_at']}")


if __name__ == "__main__":
    main()