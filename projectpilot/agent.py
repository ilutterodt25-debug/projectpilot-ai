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


# =====================================================================
# PART C - AI MODE (Gemini, through the OpenAI Python library)
# The AI reads the question, decides which TOOL to call (Part A),
# reads the tool's results, and writes the answer in plain English.
# =====================================================================

import json
import os

from dotenv import load_dotenv

load_dotenv()  # reads GEMINI_API_KEY (and optional GEMINI_MODEL) from the .env file

GEMINI_BASE_URL = "https://generativelanguage.googleapis.com/v1beta/openai/"
DEFAULT_MODEL = "gemini-flash-latest"  # change it with GEMINI_MODEL=... in .env
MAX_ROWS_FOR_AI = 30  # never send more than this many rows to the AI

# Speed settings
TIMEOUT_SECONDS = 30  # give up on one request after 30 seconds (the page then shows the demo answer)
MAX_RETRIES = 1       # if Google is busy, try again once, not several times
DEFAULT_THINKING = "low"  # how much the model "thinks": low is fast and enough for register lookups.
                          # Change it with GEMINI_THINKING=medium (or high) in .env if answers seem careless.


def ai_available():
    """True when a Gemini key is set. On Streamlit Cloud there is no key, so the app stays in demo mode."""
    return bool(os.getenv("GEMINI_API_KEY"))


def model_name():
    return os.getenv("GEMINI_MODEL") or DEFAULT_MODEL


def _tool_definitions():
    """Describe the 3 tools to the AI: their names, what they do, and the inputs they accept.

    The lists of valid codes and people come from the database, so the AI can only
    ask for values that really exist (no spelling mistakes).
    """
    approvers = get_people("approved_by")
    preparers = get_people("prepared_by")
    return [
        {
            "type": "function",
            "function": {
                "name": "find_documents",
                "description": "Search the document register by each document's CURRENT revision. "
                               "All filters are optional; combine them as needed.",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "kind": {"type": "string", "enum": ["External", "Internal"]},
                        "status": {"type": "string", "enum": list(STATUSES),
                                   "description": "Issue status code of the current revision"},
                        "state": {"type": "string", "enum": ["Open", "Closed"]},
                        "approved_by": {"type": "string", "enum": approvers,
                                        "description": "Who approves the current revision"},
                        "prepared_by": {"type": "string", "enum": preparers,
                                        "description": "Who prepared the current revision"},
                        "department": {"type": "string", "enum": list(DEPARTMENTS),
                                       "description": "Internal department code"},
                        "review_code": {"type": "string",
                                        "enum": ["Pending", "Code 1", "Code 2", "Code 3", "Code 4"]},
                        "rev_problems_only": {"type": "boolean",
                                              "description": "True to list only revisions that break the status rules"},
                    },
                },
            },
        },
        {
            "type": "function",
            "function": {
                "name": "document_history",
                "description": "Get every revision of ONE document, oldest first.",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "document_no": {"type": "string",
                                        "description": "Document number without revision, e.g. 090512C-000-DW-5430-0001"},
                    },
                    "required": ["document_no"],
                },
            },
        },
        {
            "type": "function",
            "function": {
                "name": "register_summary",
                "description": "Get headline counts for the whole register (totals, open/closed, pending, problems).",
                "parameters": {"type": "object", "properties": {}},
            },
        },
    ]


def _system_prompt():
    statuses = ", ".join(f"{code} = {name} (revisions use {'letters A, B, C' if rule == 'letter' else 'numbers 0, 1, 2'})"
                         for code, (name, rule) in STATUSES.items())
    departments = ", ".join(f"{code} = {name}" for code, name in DEPARTMENTS.items())
    return f"""You are the ProjectPilot assistant, helping a document controller on Oil & Gas projects.

Rules:
- Answer ONLY from the results of the tools. Never invent document numbers, revisions, dates or people.
- If the tools return nothing, say so plainly.
- Be short and clear. Mention document numbers exactly as written.
- If a question is not about the document register, politely say what you can help with.

Document control knowledge:
- Issue statuses: {statuses}.
- External documents: IFR (A, B ...) -> IFC (0, 1 ...) -> ASB, which closes the document.
- Internal documents: IFR (A, B ...) -> IFC (0, 1 ...) -> IFI, which closes the document.
- Internal department codes: {departments}.
- Review codes: Code 1 = Approved, Code 2 = Approved with comments, Code 3 = Rejected (revise and resubmit),
  Code 4 = For information only, Pending = awaiting client review.
- External numbers: Project No.-Unit No.-Doc Type-Material Code-Serial No. (e.g. 090512C-000-DW-5430-0001).
- Internal numbers: Company-Department-Doc Type-Material Code-Serial No. (e.g. PPLT-ST-DD-5233-0001)."""


def _run_tool(name, arguments):
    """Run one tool the AI asked for. Returns (text_for_the_ai, table_to_show)."""
    if name == "find_documents":
        df = find_documents(**arguments)
        table = df[list(DISPLAY_COLUMNS)].rename(columns=DISPLAY_COLUMNS) if not df.empty else None
        rows = df[list(DISPLAY_COLUMNS)].head(MAX_ROWS_FOR_AI).to_dict(orient="records")
        return json.dumps({"count": len(df), "documents": rows}, default=str), table
    if name == "document_history":
        df = document_history(arguments.get("document_no", "").strip().upper())
        return json.dumps({"revisions": df.to_dict(orient="records")}, default=str), (df if not df.empty else None)
    if name == "register_summary":
        return json.dumps(register_summary()), None
    return json.dumps({"error": f"Unknown tool {name}"}), None


def ai_answer(question, history=None):
    """Answer with the AI. Returns (reply_text, table_or_None).

    history: earlier chat messages as [{"role": "user"/"assistant", "content": text}, ...]
    """
    from openai import OpenAI  # imported here, so the app still starts if the library is missing

    client = OpenAI(
        api_key=os.getenv("GEMINI_API_KEY"),
        base_url=GEMINI_BASE_URL,
        timeout=TIMEOUT_SECONDS,
        max_retries=MAX_RETRIES,
    )
    thinking = os.getenv("GEMINI_THINKING") or DEFAULT_THINKING

    messages = [{"role": "system", "content": _system_prompt()}]
    messages += (history or [])[-6:]  # the last few turns, so follow-up questions make sense
    messages.append({"role": "user", "content": question})

    tools = _tool_definitions()
    table = None

    for _ in range(5):  # at most 5 rounds of "call a tool, read the result"
        response = client.chat.completions.create(
            model=model_name(), messages=messages, tools=tools, reasoning_effort=thinking,
        )
        message = response.choices[0].message

        if not message.tool_calls:  # no more tools needed: this is the final answer
            return message.content or "(No answer.)", table

        # Keep the AI's request in the conversation (model_dump keeps every field the API sent back)
        messages.append(message.model_dump(exclude_none=True))

        for call in message.tool_calls:
            arguments = json.loads(call.function.arguments or "{}")
            result, new_table = _run_tool(call.function.name, arguments)
            if new_table is not None:
                table = new_table
            messages.append({"role": "tool", "tool_call_id": call.id, "content": result})

    return "Sorry, I couldn't finish that question. Please try asking it more simply.", table


# Quick connection test:  python -m projectpilot.agent
if __name__ == "__main__":
    if not ai_available():
        print("No GEMINI_API_KEY found in .env - the assistant will use demo mode.")
    else:
        import time

        print("Model:", model_name(), "| thinking:", os.getenv("GEMINI_THINKING") or DEFAULT_THINKING)
        try:
            start = time.time()
            reply, _ = ai_answer("Give me a short summary of the register.")
            print(f"AI reply (took {time.time() - start:.1f} seconds):\n", reply)
        except Exception as error:
            print("The AI call failed:", error)
            try:
                from openai import OpenAI
                client = OpenAI(api_key=os.getenv("GEMINI_API_KEY"), base_url=GEMINI_BASE_URL)
                names = [m.id for m in client.models.list() if "flash" in m.id]
                print("Flash models your key can use:", names)
            except Exception as list_error:
                print("Could not list models either:", list_error)
