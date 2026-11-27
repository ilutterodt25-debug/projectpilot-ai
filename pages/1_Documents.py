import sqlite3
from datetime import date

import pandas as pd
import streamlit as st

from projectpilot.seed import ensure_database
from projectpilot.db import add_document, get_documents, get_people, get_projects, get_revision_history
from projectpilot.tools import (
    DEPARTMENTS,
    DOC_TYPES,
    ORIGINATORS,
    REVIEW_CODES,
    STATUSES,
    check_revision,
    document_state,
    validate_new_document,
)

ensure_database()
st.set_page_config(page_title="Documents | ProjectPilot AI", page_icon="📄", layout="wide")

st.title("📄 Document Register")
st.caption("Live data from the ProjectPilot database (data/projectpilot.db).")

# The codes and rules (DEPARTMENTS, DOC_TYPES, STATUSES, check_revision ...)
# now live in projectpilot/tools.py, so the form and the registers share them.

# Show a message saved before the page reloaded (e.g. "Document registered")
if "flash" in st.session_state:
    st.success(st.session_state.pop("flash"))

# ---------------------------------------------------------------
# 1. HELPER
# ---------------------------------------------------------------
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
def show_register(register, kind, key):
    """Show a document register, then the revision history of one selected document."""
    register = register.copy()

    # Build the File Reference by joining text: Document No. + "_rev" + Rev
    register.insert(1, "File Reference", register["Document No."] + "_rev" + register["Rev"])

    # Add a "Rev Check" column by checking each row's Rev against its Status
    register["Rev Check"] = [check_revision(rev, status) for rev, status in zip(register["Rev"], register["Status"])]

    # Open or Closed? (External closes at ASB, Internal closes at IFI)
    register["State"] = [document_state(kind, status) for status in register["Status"]]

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
# 4. THE PAGE LAYOUT: three tabs
# ---------------------------------------------------------------
tab_external, tab_internal, tab_new = st.tabs(
    ["🌍 External documents", "🏢 Internal documents", "➕ Register new document"]
)

with tab_external:
    st.write("Project documents exchanged with the client and vendors.")
    st.caption("Format: Project No. - Unit No. - Doc Type - Material Code - Serial No. _rev  (e.g. 090512C-000-DW-5430-0001_revA)")
    show_register(external_docs, "External", key="external")

with tab_internal:
    st.write("Company documents produced by our own departments.")
    st.caption("Format: Company - Department - Doc Type - Material Code - Serial No. _rev  (e.g. PPLT-ST-DD-5233-0001_rev0)")
    show_register(internal_docs, "Internal", key="internal")

with tab_new:
    st.write("Register a new document and its first revision. Every rule is checked before anything is saved.")

    # Outside the form, so the project list updates as soon as you switch
    kind = st.radio("Document type", ["External", "Internal"], horizontal=True)

    with st.form("new_document", clear_on_submit=False):
        col1, col2 = st.columns(2)

        with col1:
            st.markdown("**Document**")
            label = "Project No." if kind == "External" else "Company"
            project_code = st.selectbox(label, get_projects(kind))
            example = "090512C-000-DW-5430-0009" if kind == "External" else "PPLT-ST-DD-5233-0002"
            document_no = st.text_input("Document No. (without revision)", placeholder=example)
            title = st.text_input("Title")
            if kind == "External":
                originator = st.selectbox("Originator", ORIGINATORS, index=1)
                review_code = st.selectbox("Review Code", REVIEW_CODES)
                owner = None
            else:
                owner = st.selectbox(
                    "Owner", get_people("owner"), index=None,
                    placeholder="Choose, or type a new name", accept_new_options=True,
                )
                originator = None
                review_code = None

        with col2:
            st.markdown("**First revision**")
            status = st.selectbox(
                "Status",
                list(STATUSES),
                format_func=lambda code: f"{code} - {STATUSES[code][0]}",  # show "IFR - Issue for Review"
            )
            rev = st.text_input("Rev", placeholder="A for IFR/IFQ/IFIN, 0 for IFC/IFI/IFP/IFE/ASB")
            issue_date = st.date_input("Issue date", value=date.today())
            description = st.text_input("Description", value="First issue")
            # Dropdowns built from the names already in the database.
            # accept_new_options=True lets you type a name that isn't in the list yet.
            prepared_by = st.selectbox(
                "Prepared by", get_people("prepared_by"), index=None,
                placeholder="Choose, or type a new name", accept_new_options=True,
            )
            approved_by = st.selectbox(
                "Approved by", get_people("approved_by"), index=None,
                placeholder="Choose, or type a new name", accept_new_options=True,
            )

        submitted = st.form_submit_button("Register document", type="primary")

    if submitted:
        # Tidy the inputs: remove spaces, use capitals for codes
        document_no = document_no.strip().upper()
        rev = rev.strip().upper()
        title = title.strip()

        problems = validate_new_document(document_no, kind, project_code, title, rev, status)

        if problems:
            st.error("The document was NOT saved. Please fix:")
            for problem in problems:
                st.markdown(f"- {problem}")
        else:
            try:
                add_document(
                    document_no, title, project_code, originator, owner, review_code,
                    rev, issue_date.isoformat(), status, description, prepared_by, approved_by,
                )
            except sqlite3.IntegrityError:
                st.error(f"The document was NOT saved: {document_no} is already registered.")
            else:
                st.session_state["flash"] = f"✅ {document_no}_rev{rev} registered."
                st.rerun()  # reload the page so the new document appears in the register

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

**Document lifecycle:** External: IFR (A, B ...) → IFC (0, 1 ...) → ASB = 🔒 closed · Internal: IFR (A, B ...) → IFC (0, 1 ...) → IFI = 🔒 closed

**Review codes:** Code 1 = Approved · Code 2 = Approved with comments · Code 3 = Rejected, revise and resubmit · Code 4 = For information only
"""
    )
