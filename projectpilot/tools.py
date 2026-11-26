"""Document control rules and checks for ProjectPilot AI.

These functions are shared by the dashboard pages and, later, the AI assistant,
so the rules are written once and used everywhere.
"""

# Department codes (used in INTERNAL document numbers)
DEPARTMENTS = {
    "ST": "Structure",
    "IN": "Installation",
    "DR": "Drafting",
    "HSE": "Health and Safety",
    "PP": "Rigid Pipeline",
}

# Document type codes (used in BOTH formats)
DOC_TYPES = {
    "DW": "Drawing",
    "DD": "Detailed Drawing",
}

# PTXT revision table: each issue status uses one revision format
#   "letter" -> A, B, C ...      "number" -> 0, 1, 2 ...
STATUSES = {
    "IFR": ("Issue for Review", "letter"),
    "IFC": ("Issue for Construction", "number"),
    "IFI": ("Issue for Information", "number"),
    "IFQ": ("Issue for Quotation", "letter"),
    "IFIN": ("Issue for Inquiry", "letter"),
    "IFP": ("Issue for Purchase", "number"),
    "IFE": ("Issue for Execution", "number"),
    "ASB": ("As-Built", "number"),
}

# The status that CLOSES a document (approved for use, no more revisions):
#   External: IFR (A, B ...) -> IFC (0, 1 ...) -> ASB  = closed
#   Internal: IFR (A, B ...) -> IFC (0, 1 ...) -> IFI  = closed
CLOSING_STATUS = {"External": "ASB", "Internal": "IFI"}

# Build the rule lookup from the table above, e.g. {"IFR": "letter", "IFC": "number", ...}
REVISION_RULES = {code: rule for code, (name, rule) in STATUSES.items()}

ORIGINATORS = ["Client", "Contractor", "Vendor"]
REVIEW_CODES = ["Pending", "Code 1", "Code 2", "Code 3", "Code 4"]


def revision_is_valid(rev, status):
    """True if the revision uses the right format for its status (letters or numbers)."""
    rule = REVISION_RULES.get(status)
    if rule == "letter":
        return rev.isalpha() and rev.isupper()
    if rule == "number":
        return rev.isdigit()
    return True  # no rule for this status


def check_revision(rev, status):
    """Return a tick or a warning, for showing in tables."""
    if status not in REVISION_RULES:
        return "-"
    return "✅" if revision_is_valid(rev, status) else "⚠️ Check rev"


def document_state(kind, status):
    """Return '🔒 Closed' if the document has reached its closing status, otherwise 'Open'."""
    return "🔒 Closed" if CLOSING_STATUS.get(kind) == status else "Open"


def validate_new_document(document_no, kind, project_code, title, rev, status):
    """Check a new document BEFORE it is saved. Return a list of problems (empty list = all good)."""
    problems = []

    if not title:
        problems.append("Title is required.")

    parts = document_no.split("-")
    if len(parts) != 5:
        problems.append(
            f"Document No. must have 5 parts separated by dashes (it has {len(parts)}). "
            "Example: 090512C-000-DW-5430-0001"
        )
    else:
        first, second, doc_type, material_code, serial = parts

        if first != project_code:
            problems.append(f"Document No. must start with '{project_code}', the selected project/company.")

        if kind == "External" and not second.isdigit():
            problems.append(f"Unit No. '{second}' must be a number, e.g. 000.")
        if kind == "Internal" and second not in DEPARTMENTS:
            problems.append(f"Department '{second}' is not a known code. Use one of: {', '.join(DEPARTMENTS)}.")

        if doc_type not in DOC_TYPES:
            problems.append(f"Doc Type '{doc_type}' is not a known code. Use one of: {', '.join(DOC_TYPES)}.")
        if not material_code.isdigit():
            problems.append(f"Material Code '{material_code}' must be a number, e.g. 5430.")
        if not (serial.isdigit() and len(serial) == 4):
            problems.append(f"Serial No. '{serial}' must be 4 digits, e.g. 0001.")

    if not rev:
        problems.append("Revision is required.")
    elif not revision_is_valid(rev, status):
        name, rule = STATUSES[status]
        expected = "a letter (A, B, C ...)" if rule == "letter" else "a number (0, 1, 2 ...)"
        problems.append(f"{status} ({name}) must use {expected}, not '{rev}'.")

    return problems
