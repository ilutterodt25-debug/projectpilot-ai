import pandas as pd
import streamlit as st

from projectpilot.db import get_documents, get_revision_history

st.set_page_config(page_title="Documents | ProjectPilot AI", page_icon="📄", layout="wide")

st.title("📄 Document Register")
st.caption("Live data from the ProjectPilot database (data/projectpilot.db).")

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
# 2. READ THE REGISTERS FROM THE DATABASE
# ---------------------------------------------------------------

# EXTERNAL (project) documents. Internal-only columns are dropped.
# Format: PROJECT NO. - UNIT NO. - DOC TYPE - MATERIAL CODE - SERIAL NO. _rev
external_docs = get_documents("External").drop(columns=["Owner"])
add_number_parts(external_docs, "Unit No.")

# INTERNAL (company) documents. External-only columns are dropped.
# Format: COMPANY - DEPARTMENT - DOC TYPE - MATERIAL CODE - SERIAL NO. _rev
internal_docs = get_documents("Internal").drop(columns=["Originator", "Review Code"])
add_number_parts(internal_docs, "Department", DEPARTMENTS)


# ---------------------------------------------------------------
# 3. A REUSABLE FUNCTION
# ---------------------------------------------------------------
def show_register(register, key):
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

    # Ask the database for every revision of the selected document
    doc_history = get_revision_history(selected)
    doc_history["Rev Check"] = [check_revision(rev, status) for rev, status in zip(doc_history["Rev"], doc_history["Status"])]
    st.dataframe(doc_history, hide_index=True)


# ---------------------------------------------------------------
# 4. THE PAGE LAYOUT: two tabs
# ---------------------------------------------------------------
tab_external, tab_internal = st.tabs(["🌍 External documents", "🏢 Internal documents"])

with tab_external:
    st.write("Project documents exchanged with the client and vendors.")
    st.caption("Format: Project No. - Unit No. - Doc Type - Material Code - Serial No. _rev  (e.g. 090512C-000-DW-5430-0001_revA)")
    show_register(external_docs, key="external")

with tab_internal:
    st.write("Company documents produced by our own departments.")
    st.caption("Format: Company - Department - Doc Type - Material Code - Serial No. _rev  (e.g. PPLT-ST-DD-5233-0001_rev0)")
    show_register(internal_docs, key="internal")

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
