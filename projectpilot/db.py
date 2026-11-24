"""Database code for ProjectPilot AI.

Every part of the app that needs to read or save data imports from this file,
so all the SQL lives in one place.
"""

import sqlite3
from pathlib import Path

# The database file lives in the data/ folder:
#   this file is projectpilot/db.py -> go up one folder -> data/projectpilot.db
DB_PATH = Path(__file__).resolve().parent.parent / "data" / "projectpilot.db"


def get_connection():
    """Open a connection to the database file (SQLite creates it if it doesn't exist)."""
    conn = sqlite3.connect(DB_PATH)
    conn.execute("PRAGMA foreign_keys = ON")  # make SQLite enforce links between tables
    return conn


def create_tables():
    """Create the four ProjectPilot tables, if they don't exist yet."""
    conn = get_connection()
    conn.executescript(
        """
        -- People who use ProjectPilot (just you for now; a team in Phase 2)
        CREATE TABLE IF NOT EXISTS users (
            id    INTEGER PRIMARY KEY,
            name  TEXT NOT NULL,
            role  TEXT NOT NULL            -- e.g. Document Controller, Engineer
        );

        -- Projects (external) and companies (internal) that own documents
        CREATE TABLE IF NOT EXISTS projects (
            id    INTEGER PRIMARY KEY,
            code  TEXT NOT NULL UNIQUE,     -- e.g. 090512C or PPLT
            name  TEXT NOT NULL,
            kind  TEXT NOT NULL CHECK (kind IN ('External', 'Internal'))
        );

        -- One row per document. The revision is NOT stored here.
        CREATE TABLE IF NOT EXISTS documents (
            id           INTEGER PRIMARY KEY,
            document_no  TEXT NOT NULL UNIQUE,   -- e.g. 090512C-000-DW-5430-0001
            title        TEXT NOT NULL,
            project_id   INTEGER NOT NULL REFERENCES projects(id),
            originator   TEXT,                   -- Client, Contractor, Vendor
            owner        TEXT,
            review_code  TEXT                    -- Code 1-4 or Pending
        );

        -- One row per revision of a document. The latest row is the current revision.
        CREATE TABLE IF NOT EXISTS revisions (
            id           INTEGER PRIMARY KEY,
            document_id  INTEGER NOT NULL REFERENCES documents(id),
            rev          TEXT NOT NULL,          -- A, B, C or 0, 1, 2
            issue_date   TEXT NOT NULL,          -- YYYY-MM-DD
            status       TEXT NOT NULL,          -- IFR, IFC, IFI, IFQ, IFIN, IFP, IFE
            description  TEXT,
            prepared_by  TEXT,
            approved_by  TEXT,
            UNIQUE (document_id, rev)            -- a document can't have Rev B twice
        );
        """
    )
    conn.commit()
    conn.close()


def list_tables():
    """Return the names of the tables in the database."""
    conn = get_connection()
    rows = conn.execute("SELECT name FROM sqlite_master WHERE type = 'table' ORDER BY name").fetchall()
    conn.close()
    return [row[0] for row in rows]


# This block only runs when you run the file directly:
#   python -m projectpilot.db
if __name__ == "__main__":
    create_tables()
    print("Database:", DB_PATH)
    print("Tables:", list_tables())
