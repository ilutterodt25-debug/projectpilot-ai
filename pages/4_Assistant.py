import streamlit as st

from projectpilot.agent import HELP_TEXT, demo_answer
from projectpilot.seed import ensure_database

ensure_database()  # build the database on a fresh server (does nothing if it already has data)

st.set_page_config(page_title="Assistant | ProjectPilot AI", page_icon="🤖", layout="wide")

st.title("🤖 ProjectPilot Assistant")
st.caption("Demo mode: answers using keyword rules, no AI yet. Ask about documents, revisions and approvals.")

# The conversation is kept in session_state, so it survives each page refresh.
# Each message is a dict: {"role": "user" or "assistant", "content": text, "table": DataFrame or None}
if "messages" not in st.session_state:
    st.session_state.messages = [{"role": "assistant", "content": HELP_TEXT, "table": None}]

if st.button("🗑️ Clear conversation"):
    st.session_state.messages = [{"role": "assistant", "content": HELP_TEXT, "table": None}]

# Show the conversation so far
for message in st.session_state.messages:
    with st.chat_message(message["role"]):
        st.markdown(message["content"])
        if message["table"] is not None:
            st.dataframe(message["table"], hide_index=True)

# Wait for a new question
question = st.chat_input("Ask about your documents, e.g. What is waiting for the Draftsman Lead Engineer?")

if question:
    st.session_state.messages.append({"role": "user", "content": question, "table": None})
    with st.chat_message("user"):
        st.markdown(question)

    reply, table = demo_answer(question)
    st.session_state.messages.append({"role": "assistant", "content": reply, "table": table})
    with st.chat_message("assistant"):
        st.markdown(reply)
        if table is not None:
            st.dataframe(table, hide_index=True)
