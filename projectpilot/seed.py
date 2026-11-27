"""Load the sample documents into the ProjectPilot database.

Run it once with:
    python -m projectpilot.seed

Running it again is safe: records that already exist are skipped.
(All project and company codes here are fictional.)
"""

from projectpilot.db import count_rows, create_tables, get_connection

USERS = [
    # (name, role)
    ("Renne Lutterodt", "Document Controller"),
]

PROJECTS = [
    # (code, name, kind)
    ("090512C", "Offshore Gas Project (sample)", "External"),
    ("PPLT", "ProjectPilot Ltd (sample company)", "Internal"),
]

DOCUMENTS = [
    # (document_no, title, project_code, originator, owner, review_code)
    # External
    ("090512C-000-DW-5430-0001", "Rigid Pipeline Route - KP 0 to KP 12", "090512C", "Contractor", None, "Code 2"),
    ("090512C-100-DW-5110-0007", "Pipeline Crossing Arrangement", "090512C", "Contractor", None, "Pending"),
    ("090512C-200-DD-6200-0004", "Subsea Tie-in Spool", "090512C", "Contractor", None, "Pending"),
    ("090512C-000-DD-5233-0002", "Module Support Frame", "090512C", "Contractor", None, "Code 1"),
    ("090512C-300-DW-1001-0005", "Field Layout", "090512C", "Client", None, "Code 4"),
    ("090512C-200-DW-5430-0008", "Pig Launcher - Fabrication Drawing", "090512C", "Contractor", None, "Pending"),
    ("090512C-000-DW-5430-0002", "Pipeline Support Structure - General Arrangement", "090512C", "Vendor", None, "Pending"),
    # Internal
    ("PPLT-ST-DD-5233-0001", "Module Support Frame", "PPLT", None, "Lead Structural Engineer", None),
    ("PPLT-PP-DW-5430-0003", "Rigid Pipeline Spool", "PPLT", None, "Lead Pipeline Engineer", None),
    ("PPLT-IN-DW-6200-0002", "Lifting Arrangement", "PPLT", None, "Installation Manager", None),
    ("PPLT-DR-DD-5110-0005", "Pipeline End Termination", "PPLT", None, "Drafting Supervisor", None),
    ("PPLT-HSE-DW-1001-0001", "Muster Point Layout", "PPLT", None, "HSE Manager", None),
    ("PPLT-IN-DW-6200-0006", "Sea-fastening Arrangement", "PPLT", None, "Installation Manager", None),
]

REVISIONS = [
    # (document_no, rev, issue_date, status, description, prepared_by, approved_by)
    # External
    ("090512C-000-DW-5430-0001", "A", "2026-08-20", "IFR", "First issue for client review", "Pipeline Engineer", "Lead Pipeline Engineer"),
    ("090512C-000-DW-5430-0001", "B", "2026-10-14", "IFR", "Client Code 2 comments incorporated", "Pipeline Engineer", "Lead Pipeline Engineer"),
    ("090512C-100-DW-5110-0007", "A", "2026-08-01", "IFR", "First issue for client review", "Pipeline Engineer", "Lead Pipeline Engineer"),
    ("090512C-100-DW-5110-0007", "B", "2026-09-22", "IFR", "Revised after Code 3 rejection", "Pipeline Engineer", "Lead Pipeline Engineer"),
    ("090512C-100-DW-5110-0007", "C", "2026-11-12", "IFR", "Crossing angle updated", "Pipeline Engineer", "Lead Pipeline Engineer"),
    ("090512C-200-DD-6200-0004", "A", "2026-11-05", "IFR", "First issue for client review", "Draftsperson", "Drafting Supervisor"),
    ("090512C-000-DD-5233-0002", "A", "2026-07-02", "IFR", "First issue for client review", "Structural Engineer", "Lead Structural Engineer"),
    ("090512C-000-DD-5233-0002", "B", "2026-08-18", "IFR", "Client comments incorporated", "Structural Engineer", "Lead Structural Engineer"),
    ("090512C-000-DD-5233-0002", "0", "2026-09-30", "IFC", "Approved Code 1, issued for construction", "Structural Engineer", "Engineering Manager"),
    ("090512C-000-DD-5233-0002", "1", "2026-11-02", "IFC", "Baseplate detail revised after site query", "Structural Engineer", "Engineering Manager"),
    ("090512C-000-DD-5233-0002", "2", "2026-11-25", "ASB", "As-built: site changes incorporated, document closed", "Structural Engineer", "Engineering Manager"),
    ("090512C-300-DW-1001-0005", "0", "2025-06-01", "IFI", "First issue", "Field Engineer", "Client Project Manager"),
    ("090512C-300-DW-1001-0005", "1", "2026-06-01", "IFI", "New well locations added", "Field Engineer", "Client Project Manager"),
    ("090512C-200-DW-5430-0008", "A", "2026-10-28", "IFQ", "Issued to fabricators for quotation", "Pipeline Engineer", "Lead Pipeline Engineer"),
    ("090512C-200-DW-5430-0008", "B", "2026-11-19", "IFQ", "Updated after fabricator clarifications", "Pipeline Engineer", "Lead Pipeline Engineer"),
    ("090512C-000-DW-5430-0002", "1", "2026-11-18", "IFR", "First vendor submission (wrong revision format)", "Vendor Engineer", "Vendor Project Manager"),
    # Internal
    ("PPLT-ST-DD-5233-0001", "A", "2026-07-01", "IFR", "First issue for internal review", "Structural Engineer", "Lead Structural Engineer"),
    ("PPLT-ST-DD-5233-0001", "B", "2026-08-05", "IFR", "Internal comments incorporated", "Structural Engineer", "Lead Structural Engineer"),
    ("PPLT-ST-DD-5233-0001", "0", "2026-09-15", "IFC", "Issued for construction", "Structural Engineer", "Engineering Manager"),
    ("PPLT-ST-DD-5233-0001", "1", "2026-11-02", "IFC", "Weld detail updated", "Structural Engineer", "Engineering Manager"),
    ("PPLT-ST-DD-5233-0001", "2", "2026-11-24", "IFI", "Approved and closed for use", "Structural Engineer", "Engineering Manager"),
    ("PPLT-PP-DW-5430-0003", "A", "2026-10-01", "IFR", "First issue for internal review", "Pipeline Engineer", "Lead Pipeline Engineer"),
    ("PPLT-PP-DW-5430-0003", "B", "2026-11-10", "IFR", "Spool length corrected", "Pipeline Engineer", "Lead Pipeline Engineer"),
    ("PPLT-IN-DW-6200-0002", "A", "2026-08-12", "IFR", "First issue for internal review", "Installation Engineer", "Installation Manager"),
    ("PPLT-IN-DW-6200-0002", "0", "2026-09-10", "IFC", "Issued for construction", "Installation Engineer", "Installation Manager"),
    ("PPLT-IN-DW-6200-0002", "1", "2026-10-20", "IFC", "Crane capacity updated", "Installation Engineer", "Installation Manager"),
    ("PPLT-DR-DD-5110-0005", "A", "2026-11-16", "IFR", "First issue for internal review", "Draftsperson", "Drafting Supervisor"),
    ("PPLT-HSE-DW-1001-0001", "0", "2026-03-01", "IFI", "First issue", "HSE Advisor", "HSE Manager"),
    ("PPLT-IN-DW-6200-0006", "A", "2026-10-30", "IFR", "First issue for internal review", "Installation Engineer", "Installation Manager"),
    ("PPLT-IN-DW-6200-0006", "0", "2026-11-20", "IFE", "Issued for offshore execution", "Installation Engineer", "Installation Manager"),
]


def seed():
    create_tables()
    conn = get_connection()

    # Users: only add if the table is empty (names aren't unique)
    if conn.execute("SELECT COUNT(*) FROM users").fetchone()[0] == 0:
        conn.executemany("INSERT INTO users (name, role) VALUES (?, ?)", USERS)

    # "INSERT OR IGNORE" skips a row if it would break a UNIQUE rule,
    # so running this script twice doesn't create duplicates.
    conn.executemany("INSERT OR IGNORE INTO projects (code, name, kind) VALUES (?, ?, ?)", PROJECTS)

    for document_no, title, project_code, originator, owner, review_code in DOCUMENTS:
        conn.execute(
            """INSERT OR IGNORE INTO documents (document_no, title, project_id, originator, owner, review_code)
               VALUES (?, ?, (SELECT id FROM projects WHERE code = ?), ?, ?, ?)""",
            (document_no, title, project_code, originator, owner, review_code),
        )

    for document_no, rev, issue_date, status, description, prepared_by, approved_by in REVISIONS:
        conn.execute(
            """INSERT OR IGNORE INTO revisions (document_id, rev, issue_date, status, description, prepared_by, approved_by)
               VALUES ((SELECT id FROM documents WHERE document_no = ?), ?, ?, ?, ?, ?, ?)""",
            (document_no, rev, issue_date, status, description, prepared_by, approved_by),
        )

    conn.commit()
    conn.close()
def ensure_database():
    """Create and fill the database if it is missing or empty (e.g. on a fresh cloud server)."""
    create_tables()
    if count_rows("documents") == 0:
        seed()



if __name__ == "__main__":
    seed()
    for table in ["users", "projects", "documents", "revisions"]:
        print(f"{table}: {count_rows(table)} rows")
