"""The ProjectPilot assistant.

Part A - TOOLS: plain Python functions that search the database.
Part B - DEMO MODE: simple keyword rules that pick a tool (no AI, no API key).
Part C (coming next) - an AI model will read the question and pick the tool instead.
"""

import re

from projectpilot.db import get_current_register, get_people, get_revision_history
from projectpilot.tools import DEPARTMENTS, STATUSES, check_revision, document_state

# =====================================================================
# PART A - TOOLS
# Each tool does ONE job and returns data. Later, the AI will call these.
# =====================================================================


def find_documents(kind=None, status=None, state=None, approved_by=None, prepared_by=None,
                   department=None, review_code=None, rev_problems_only=False):
    """Search all documents by their CURRENT revision. Every filter is optional.

    kind: "External" or "Internal"
    status: an issue status code, e.g. "IFR", "IFC", "ASB"
    state: "Open" or "Closed"
    approved_by / prepared_by: a person or role, e.g. "Draftsman Lead Engineer"
    department: an internal department code, e.g. "ST", "PP"
    review_code: e.g. "Pending", "Code 1"
    rev_problems_only: True to list only revisions that break the status rules
    """
    df = get_current_register()

    # Add the two checks from tools.py, so we can filter on them
    df["state"] = ["Closed" if "Closed" in document_state(k, s) else "Open" for k, s in zip(df["kind"], df["status"])]
    df["rev_check"] = [check_revision(r, s) for r, s in zip(df["rev"], df["status"])]

    if kind:
        df = df[df["kind"] == kind]
    if status:
        df = df[df["status"] == status]
    if state:
        df = df[df["state"] == state]
    if approved_by:
        df = df[df["approved_by"] == approved_by]
    if prepared_by:
        df = df[df["prepared_by"] == prepared_by]
    if department:
        # The department is the 2nd part of an INTERNAL document number, e.g. PPLT-ST-...
        df = df[(df["kind"] == "Internal") & (df["document_no"].str.split("-").str[1] == department)]
    if review_code:
        df = df[df["review_code"] == review_code]
    if rev_problems_only:
        df = df[df["rev_check"] != "✅"]

    return df


def document_history(document_no):
    """Return every revision of one document, oldest first."""
    return get_revision_history(document_no)


def register_summary():
    """Return headline counts for the whole register."""
    df = find_documents()
    return {
        "Total documents": len(df),
        "External": int((df["kind"] == "External").sum()),
        "Internal": int((df["kind"] == "Internal").sum()),
        "Open": int((df["state"] == "Open").sum()),
        "Closed": int((df["state"] == "Closed").sum()),
        "Awaiting client review (Pending)": int((df["review_code"] == "Pending").sum()),
        "Revision rule problems": int((df["rev_check"] != "✅").sum()),
    }


# =====================================================================
# PART B - DEMO MODE (keyword rules, no AI)
# Reads the question, picks filters, calls a tool, and writes a reply.
# =====================================================================

DOC_NO_PATTERN = re.compile(r"[A-Z0-9]+-[A-Z0-9]+-[A-Z]{2}-\d+-\d{4}")

# Words that mean an issue status, besides the codes themselves
STATUS_WORDS = {
    "as-built": "ASB", "as built": "ASB", "for construction": "IFC", "for review": "IFR",
    "for information": "IFI", "for quotation": "IFQ", "for inquiry": "IFIN",
    "for purchase": "IFP", "for execution": "IFE",
}

DISPLAY_COLUMNS = {
    "kind": "Type", "document_no": "Document No.", "title": "Title", "rev": "Rev", "status": "Status",
    "state": "State", "review_code": "Review Code", "prepared_by": "Prepared By", "approved_by": "Approved By",
}

HELP_TEXT = """I'm in **demo mode**, so I understand questions that use these words:

- **A person or role**: *"What is waiting for the Draftsman Lead Engineer?"*
- **A status**: *"Show all IFC documents"*, *"Which documents are as-built?"*
- **Open / closed**: *"List the closed internal documents"*
- **Pending review**: *"Which documents are pending client review?"*
- **A department**: *"Show the Installation documents"*
- **Problems**: *"Are there any revision errors?"*
- **A document number**: *"History of 090512C-000-DD-5233-0002"*
- **A summary**: *"Give me a summary"*"""


def _find_person(question, names):
    """Return the longest name from the list that appears in the question (so
    'Draftsman Lead Engineer' wins over 'Draftsman Engineer')."""
    q = question.lower()
    for name in sorted(names, key=len, reverse=True):
        if name.lower() in q:
            return name
    return None


def demo_answer(question):
    """Answer a question with keyword rules. Returns (reply_text, table_or_None)."""
    q = question.lower()
    words = set(re.findall(r"[A-Za-z]+", question.upper()))

    # 1. A document number -> revision history
    match = DOC_NO_PATTERN.search(question.upper())
    if match:
        doc_no = match.group()
        history = document_history(doc_no)
        if history.empty:
            return f"I couldn't find **{doc_no}** in the register.", None
        return f"Here is the revision history of **{doc_no}** ({len(history)} revision(s)):", history

    # 2. A summary
    if any(w in q for w in ["summary", "overview", "how many", "dashboard"]):
        summary = register_summary()
        lines = "\n".join(f"- **{label}:** {value}" for label, value in summary.items())
        return f"Here's the register at a glance:\n\n{lines}", None

    # 3. Otherwise, collect filters from the question
    filters = {}
    described = []

    if "external" in q:
        filters["kind"] = "External"
        described.append("external")
    elif "internal" in q:
        filters["kind"] = "Internal"
        described.append("internal")

    status = next((code for code in STATUSES if code in words), None)
    if not status:
        status = next((code for phrase, code in STATUS_WORDS.items() if phrase in q), None)
    if status:
        filters["status"] = status
        described.append(f"{status} ({STATUSES[status][0]})")

    if "closed" in q:
        filters["state"] = "Closed"
        described.append("closed")
    elif "open" in q:
        filters["state"] = "Open"
        described.append("open")

    department = next((code for code, name in DEPARTMENTS.items() if name.lower() in q), None)
    if department:
        filters["department"] = department
        described.append(f"{DEPARTMENTS[department]} department")

    approver = _find_person(question, get_people("approved_by"))
    preparer = _find_person(question, get_people("prepared_by"))
    waiting = any(w in q for w in ["waiting", "awaiting", "approve", "approval", "pending"])
    if approver and (waiting or not preparer):
        filters["approved_by"] = approver
        filters.setdefault("state", "Open")
        described.append(f"open and waiting for the {approver}")
    elif preparer:
        filters["prepared_by"] = preparer
        described.append(f"prepared by the {preparer}")
    elif "pending" in q or "awaiting" in q:
        filters["review_code"] = "Pending"
        described.append("pending client review")

    if any(w in q for w in ["error", "wrong", "problem", "mismatch", "rev check", "issue with"]):
        filters["rev_problems_only"] = True
        described.append("with revision rule problems")

    if not filters:
        return HELP_TEXT, None

    results = find_documents(**filters)
    label = ", ".join(described)
    if results.empty:
        return f"I found **no** documents matching: {label}.", None

    table = results[list(DISPLAY_COLUMNS)].rename(columns=DISPLAY_COLUMNS)
    return f"I found **{len(results)}** document(s) matching: {label}.", table
