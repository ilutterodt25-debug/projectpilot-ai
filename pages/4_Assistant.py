import streamlit as st

from projectpilot.agent import HELP_TEXT, ai_answer, ai_available, demo_answer, model_name
from projectpilot.seed import ensure_database

ensure_database()  # build the database on a fresh server (does nothing if it already has data)

st.set_page_config(page_title="Assistant | ProjectPilot AI", page_icon="🤖", layout="wide")

st.title("🤖 ProjectPilot Assistant")

# AI mode needs a GEMINI_API_KEY in .env. Without one (e.g. on Streamlit Cloud) the page uses demo mode.
if ai_available():
    use_ai = st.toggle("Use AI (Gemini)", value=True)
else:
    use_ai = False

if use_ai:
    st.caption(f"AI mode: {model_name()} understands your question and searches the register with ProjectPilot's tools.")
else:
    st.caption("Demo mode: answers using keyword rules, no AI. Ask about documents, revisions and approvals.")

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
    # The earlier conversation (text only) lets the AI understand follow-up questions
    history = [{"role": m["role"], "content": m["content"]} for m in st.session_state.messages[1:]]

    st.session_state.messages.append({"role": "user", "content": question, "table": None})
    with st.chat_message("user"):
        st.markdown(question)

    with st.chat_message("assistant"):
        if use_ai:
            try:
                with st.spinner("Thinking..."):
                    reply, table = ai_answer(question, history)
            except Exception as error:
                # If the AI fails (no internet, daily limit reached...), fall back to demo mode
                st.warning(f"The AI couldn't answer ({type(error).__name__}), so here is the demo-mode answer.")
                reply, table = demo_answer(question)
        else:
            reply, table = demo_answer(question)

        st.markdown(reply)
        if table is not None:
            st.dataframe(table, hide_index=True)

    st.session_state.messages.append({"role": "assistant", "content": reply, "table": table})
