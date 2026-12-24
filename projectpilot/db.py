"""Database code for ProjectPilot AI.

Every part of the app that needs to read or save data imports from this file,
so all the SQL lives in one place.
"""

import sqlite3
from pathlib import Path

import pandas as pd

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


def get_documents(kind):
    """Return the register for 'External' or 'Internal' documents, with each document's CURRENT revision.

    The current revision is the latest row in the revisions table for that document.
    """
    sql = """
        SELECT d.document_no   AS "Document No.",
               d.title         AS "Title",
               d.originator    AS "Originator",
               d.owner         AS "Owner",
               r.rev           AS "Rev",
               r.status        AS "Status",
               d.review_code   AS "Review Code",
               r.issue_date    AS "Last Issued"
        FROM documents d
        JOIN projects  p ON p.id = d.project_id
        JOIN revisions r ON r.document_id = d.id
        WHERE p.kind = ?
          AND r.id = (SELECT r2.id FROM revisions r2
                      WHERE r2.document_id = d.id
                      ORDER BY r2.issue_date DESC, r2.id DESC
                      LIMIT 1)
        ORDER BY d.document_no
    """
    conn = get_connection()
    df = pd.read_sql_query(sql, conn, params=(kind,))
    conn.close()
    return df


def get_revision_history(document_no):
    """Return every revision of one document, oldest first."""
    sql = """
        SELECT r.rev          AS "Rev",
               r.issue_date   AS "Date",
               r.status       AS "Status",
               r.description  AS "Description of Change",
               r.prepared_by  AS "Prepared By",
               r.approved_by  AS "Approved By"
        FROM revisions r
        JOIN documents d ON d.id = r.document_id
        WHERE d.document_no = ?
        ORDER BY r.issue_date, r.id
    """
    conn = get_connection()
    df = pd.read_sql_query(sql, conn, params=(document_no,))
    conn.close()
    return df


def get_projects(kind):
    """Return the project (External) or company (Internal) codes, e.g. ['090512C']."""
    conn = get_connection()
    rows = conn.execute("SELECT code FROM projects WHERE kind = ? ORDER BY code", (kind,)).fetchall()
    conn.close()
    return [row[0] for row in rows]


def get_people(column):
    """Return every name already used in one column, sorted A-Z.

    column can be "prepared_by", "approved_by" (revisions table) or "owner" (documents table).
    The list grows on its own: a new name saved once appears in the list next time.
    """
    table = "documents" if column == "owner" else "revisions"
    conn = get_connection()
    rows = conn.execute(
        f"SELECT DISTINCT {column} FROM {table} WHERE {column} IS NOT NULL AND {column} != '' ORDER BY {column}"
    ).fetchall()
    conn.close()
    return [row[0] for row in rows]


def add_document(document_no, title, project_code, originator, owner, review_code,
                 rev, issue_date, status, description, prepared_by, approved_by):
    """Save a new document AND its first revision.

    Both are saved together: if either one fails, neither is saved.
    Raises sqlite3.IntegrityError if the Document No. already exists.
    """
    conn = get_connection()
    try:
        cursor = conn.execute(
            """INSERT INTO documents (document_no, title, project_id, originator, owner, review_code)
               VALUES (?, ?, (SELECT id FROM projects WHERE code = ?), ?, ?, ?)""",
            (document_no, title, project_code, originator, owner, review_code),
        )
        conn.execute(
            """INSERT INTO revisions (document_id, rev, issue_date, status, description, prepared_by, approved_by)
               VALUES (?, ?, ?, ?, ?, ?, ?)""",
            (cursor.lastrowid, rev, issue_date, status, description, prepared_by, approved_by),
        )
        conn.commit()
    finally:
        conn.close()


def get_current_register():
    """Return EVERY document (external and internal) with its CURRENT revision details.

    Used by the assistant, which needs to search across both registers at once.
    """
    sql = """
        SELECT p.kind          AS kind,
               d.document_no   AS document_no,
               d.title         AS title,
               d.originator    AS originator,
               d.owner         AS owner,
               d.review_code   AS review_code,
               r.rev           AS rev,
               r.status        AS status,
               r.issue_date    AS issue_date,
               r.prepared_by   AS prepared_by,
               r.approved_by   AS approved_by
        FROM documents d
        JOIN projects  p ON p.id = d.project_id
        JOIN revisions r ON r.document_id = d.id
        WHERE r.id = (SELECT r2.id FROM revisions r2
                      WHERE r2.document_id = d.id
                      ORDER BY r2.issue_date DESC, r2.id DESC
                      LIMIT 1)
        ORDER BY p.kind, d.document_no
    """
    conn = get_connection()
    df = pd.read_sql_query(sql, conn)
    conn.close()
    return df


def count_rows(table):
    """Return how many rows a table has."""
    conn = get_connection()
    count = conn.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]
    conn.close()
    return count


# This block only runs when you run the file directly:
#   python -m projectpilot.db
if __name__ == "__main__":
    create_tables()
    print("Database:", DB_PATH)
    print("Tables:", list_tables())
