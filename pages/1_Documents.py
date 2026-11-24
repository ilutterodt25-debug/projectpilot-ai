import pandas as pd
import streamlit as st

st.set_page_config(page_title="Documents | ProjectPilot AI", page_icon="📄", layout="wide")

st.title("📄 Document Register")
st.caption("Sample data for learning. In Lesson 4, these records will move into the database.")

# ---------------------------------------------------------------
# 1. CODES AND RULES
# ---------------------------------------------------------------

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
}

# Build the rule lookup from the table above, e.g. {"IFR": "letter", "IFC": "number", ...}
REVISION_RULES = {code: rule for code, (name, rule) in STATUSES.items()}


def check_revision(rev, status):
    """Return a tick if the revision matches the status rule, or a warning if it doesn't."""
    rule = REVISION_RULES.get(status)
    if rule == "letter":
        ok = rev.isalpha() and rev.isupper()
    elif rule == "number":
        ok = rev.isdigit()
    else:
        return "-"  # no rule for this status
    return "✅" if ok else "⚠️ Check rev"


def add_number_parts(docs, second_part_label, second_part_lookup=None):
    """Read the parts of each Document No. and add them as columns.

    "090512C-000-DW-5430-0001".split("-")
        -> ["090512C", "000", "DW", "5430", "0001"]
             [0]        [1]    [2]   [3]     [4]
    """
    parts = docs["Document No."].str.split("-")

    second_part = parts.str[1]
    if second_part_lookup:  # e.g. turn "ST" into "Structure"
        second_part = second_part.map(second_part_lookup).fillna("⚠️ Unknown code")

    docs.insert(2, second_part_label, second_part)
    docs.insert(3, "Doc Type", parts.str[2].map(DOC_TYPES).fillna("⚠️ Unknown code"))
    docs.insert(4, "Material Code", parts.str[3])


# ---------------------------------------------------------------
# 2. SAMPLE DATA (project and company codes are fictional)
# ---------------------------------------------------------------

# EXTERNAL (project) documents, exchanged with the client and vendors.
# Format: PROJECT NO. - UNIT NO. - DOC TYPE - MATERIAL CODE - SERIAL NO. _rev
#   e.g. 090512C-000-DW-5430-0001_revA
external_docs = pd.DataFrame(
    [
        ["090512C-000-DW-5430-0001", "Rigid Pipeline Route - KP 0 to KP 12", "Contractor", "B", "IFR", "Code 2", "2026-10-14"],
        ["090512C-100-DW-5110-0007", "Pipeline Crossing Arrangement", "Contractor", "C", "IFR", "Pending", "2026-11-12"],
        ["090512C-200-DD-6200-0004", "Subsea Tie-in Spool", "Contractor", "A", "IFR", "Pending", "2026-11-05"],
        ["090512C-000-DD-5233-0002", "Module Support Frame", "Contractor", "1", "IFC", "Code 1", "2026-11-02"],
        ["090512C-300-DW-1001-0005", "Field Layout", "Client", "1", "IFI", "Code 4", "2026-06-01"],
        ["090512C-200-DW-5430-0008", "Pig Launcher - Fabrication Drawing", "Contractor", "B", "IFQ", "Pending", "2026-11-19"],
        # Deliberate mistake: IFR must use a letter, so the checker flags this one
        ["090512C-000-DW-5430-0002", "Pipeline Support Structure - General Arrangement", "Vendor", "1", "IFR", "Pending", "2026-11-18"],
    ],
    columns=["Document No.", "Title", "Originator", "Rev", "Status", "Review Code", "Last Issued"],
)
add_number_parts(external_docs, "Unit No.")

# INTERNAL (company) documents.
# Format: COMPANY - DEPARTMENT - DOC TYPE - MATERIAL CODE - SERIAL NO. _rev
#   e.g. PPLT-ST-DD-5233-0001_rev0
internal_docs = pd.DataFrame(
    [
        ["PPLT-ST-DD-5233-0001", "Module Support Frame", "1", "IFC", "Lead Structural Engineer", "2026-11-02"],
        ["PPLT-PP-DW-5430-0003", "Rigid Pipeline Spool", "B", "IFR", "Lead Pipeline Engineer", "2026-11-10"],
        ["PPLT-IN-DW-6200-0002", "Lifting Arrangement", "1", "IFC", "Installation Manager", "2026-10-20"],
        ["PPLT-DR-DD-5110-0005", "Pipeline End Termination", "A", "IFR", "Drafting Supervisor", "2026-11-16"],
        ["PPLT-HSE-DW-1001-0001", "Muster Point Layout", "0", "IFI", "HSE Manager", "2026-03-01"],
        ["PPLT-IN-DW-6200-0006", "Sea-fastening Arrangement", "0", "IFE", "Installation Manager", "2026-11-20"],
    ],
    columns=["Document No.", "Title", "Rev", "Status", "Owner", "Last Issued"],
)
add_number_parts(internal_docs, "Department", DEPARTMENTS)

# Revision history for every document, external and internal.
# One row = one revision of one document.
revision_history = pd.DataFrame(
    [
        # External
        ["090512C-000-DW-5430-0001", "A", "2026-08-20", "IFR", "First issue for client review", "Pipeline Engineer", "Lead Pipeline Engineer"],
        ["090512C-000-DW-5430-0001", "B", "2026-10-14", "IFR", "Client Code 2 comments incorporated", "Pipeline Engineer", "Lead Pipeline Engineer"],
        ["090512C-100-DW-5110-0007", "A", "2026-08-01", "IFR", "First issue for client review", "Pipeline Engineer", "Lead Pipeline Engineer"],
        ["090512C-100-DW-5110-0007", "B", "2026-09-22", "IFR", "Revised after Code 3 rejection", "Pipeline Engineer", "Lead Pipeline Engineer"],
        ["090512C-100-DW-5110-0007", "C", "2026-11-12", "IFR", "Crossing angle updated", "Pipeline Engineer", "Lead Pipeline Engineer"],
        ["090512C-200-DD-6200-0004", "A", "2026-11-05", "IFR", "First issue for client review", "Draftsperson", "Drafting Supervisor"],
        ["090512C-000-DD-5233-0002", "A", "2026-07-02", "IFR", "First issue for client review", "Structural Engineer", "Lead Structural Engineer"],
        ["090512C-000-DD-5233-0002", "B", "2026-08-18", "IFR", "Client comments incorporated", "Structural Engineer", "Lead Structural Engineer"],
        ["090512C-000-DD-5233-0002", "0", "2026-09-30", "IFC", "Approved Code 1, issued for construction", "Structural Engineer", "Engineering Manager"],
        ["090512C-000-DD-5233-0002", "1", "2026-11-02", "IFC", "Baseplate detail revised after site query", "Structural Engineer", "Engineering Manager"],
        ["090512C-300-DW-1001-0005", "0", "2025-06-01", "IFI", "First issue", "Field Engineer", "Client Project Manager"],
        ["090512C-300-DW-1001-0005", "1", "2026-06-01", "IFI", "New well locations added", "Field Engineer", "Client Project Manager"],
        ["090512C-200-DW-5430-0008", "A", "2026-10-28", "IFQ", "Issued to fabricators for quotation", "Pipeline Engineer", "Lead Pipeline Engineer"],
        ["090512C-200-DW-5430-0008", "B", "2026-11-19", "IFQ", "Updated after fabricator clarifications", "Pipeline Engineer", "Lead Pipeline Engineer"],
        ["090512C-000-DW-5430-0002", "1", "2026-11-18", "IFR", "First vendor submission (wrong revision format)", "Vendor Engineer", "Vendor Project Manager"],
        # Internal
        ["PPLT-ST-DD-5233-0001", "A", "2026-07-01", "IFR", "First issue for internal review", "Structural Engineer", "Lead Structural Engineer"],
        ["PPLT-ST-DD-5233-0001", "B", "2026-08-05", "IFR", "Internal comments incorporated", "Structural Engineer", "Lead Structural Engineer"],
        ["PPLT-ST-DD-5233-0001", "0", "2026-09-15", "IFC", "Issued for construction", "Structural Engineer", "Engineering Manager"],
        ["PPLT-ST-DD-5233-0001", "1", "2026-11-02", "IFC", "Weld detail updated", "Structural Engineer", "Engineering Manager"],
        ["PPLT-PP-DW-5430-0003", "A", "2026-10-01", "IFR", "First issue for internal review", "Pipeline Engineer", "Lead Pipeline Engineer"],
        ["PPLT-PP-DW-5430-0003", "B", "2026-11-10", "IFR", "Spool length corrected", "Pipeline Engineer", "Lead Pipeline Engineer"],
        ["PPLT-IN-DW-6200-0002", "A", "2026-08-12", "IFR", "First issue for internal review", "Installation Engineer", "Installation Manager"],
        ["PPLT-IN-DW-6200-0002", "0", "2026-09-10", "IFC", "Issued for construction", "Installation Engineer", "Installation Manager"],
        ["PPLT-IN-DW-6200-0002", "1", "2026-10-20", "IFC", "Crane capacity updated", "Installation Engineer", "Installation Manager"],
        ["PPLT-DR-DD-5110-0005", "A", "2026-11-16", "IFR", "First issue for internal review", "Draftsperson", "Drafting Supervisor"],
        ["PPLT-HSE-DW-1001-0001", "0", "2026-03-01", "IFI", "First issue", "HSE Advisor", "HSE Manager"],
        ["PPLT-IN-DW-6200-0006", "A", "2026-10-30", "IFR", "First issue for internal review", "Installation Engineer", "Installation Manager"],
        ["PPLT-IN-DW-6200-0006", "0", "2026-11-20", "IFE", "Issued for offshore execution", "Installation Engineer", "Installation Manager"],
    ],
    columns=["Document No.", "Rev", "Date", "Status", "Description of Change", "Prepared By", "Approved By"],
)


# ---------------------------------------------------------------
# 3. A REUSABLE FUNCTION
# ---------------------------------------------------------------
def show_register(register, history, key):
    """Show a document register, then the revision history of one selected document."""
    register = register.copy()

    # Build the File Reference by joining text: Document No. + "_rev" + Rev
    register.insert(1, "File Reference", register["Document No."] + "_rev" + register["Rev"])

    # Add a "Rev Check" column by checking each row's Rev against its Status
    register["Rev Check"] = [check_revision(rev, status) for rev, status in zip(register["Rev"], register["Status"])]

    problems = (register["Rev Check"] == "⚠️ Check rev").sum()
    if problems > 0:
        st.warning(f"{problems} document(s) have a revision that doesn't match the status rules.")

    st.dataframe(register, hide_index=True)

    st.subheader("Revision history")
    selected = st.selectbox("Select a document", register["Document No."], key=key)

    # Keep only the rows whose Document No. matches the selected document
    doc_history = history[history["Document No."] == selected].copy()
    doc_history["Rev Check"] = [check_revision(rev, status) for rev, status in zip(doc_history["Rev"], doc_history["Status"])]
    st.dataframe(doc_history.drop(columns="Document No."), hide_index=True)


# ---------------------------------------------------------------
# 4. THE PAGE LAYOUT: two tabs
# ---------------------------------------------------------------
tab_external, tab_internal = st.tabs(["🌍 External documents", "🏢 Internal documents"])

with tab_external:
    st.write("Project documents exchanged with the client and vendors.")
    st.caption("Format: Project No. - Unit No. - Doc Type - Material Code - Serial No. _rev  (e.g. 090512C-000-DW-5430-0001_revA)")
    show_register(external_docs, revision_history, key="external")

with tab_internal:
    st.write("Company documents produced by our own departments.")
    st.caption("Format: Company - Department - Doc Type - Material Code - Serial No. _rev  (e.g. PPLT-ST-DD-5233-0001_rev0)")
    show_register(internal_docs, revision_history, key="internal")

with st.expander("Status, revision and code key"):
    # Build the status table straight from STATUSES, so it always matches the rules
    status_key = pd.DataFrame(
        [[code, name, "A, B, C ..." if rule == "letter" else "0, 1, 2 ..."] for code, (name, rule) in STATUSES.items()],
        columns=["Code", "Issue Status", "Revision"],
    )
    st.dataframe(status_key, hide_index=True)

    st.markdown(
        """
**Departments:** ST = Structure · IN = Installation · DR = Drafting · HSE = Health and Safety · PP = Rigid Pipeline

**Document types:** DW = Drawing · DD = Detailed Drawing

**Review codes:** Code 1 = Approved · Code 2 = Approved with comments · Code 3 = Rejected, revise and resubmit · Code 4 = For information only
"""
    )
