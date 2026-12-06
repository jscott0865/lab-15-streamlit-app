# app.py
# Author: Jackson Scott

import streamlit as st

from agent import SupportChatbot
from database import (
    all_repairs,
    approve_request,
    create_tables,
    part_names,
    reject_request,
    repairs_by_status,
    set_part_stock,
    waiting_requests,
)
from fallback_model import FallbackModel
from keyword_model import KeywordModel
from ollama_model import OllamaModel
from settings import DB_FILE, INSTRUCTIONS, MODEL_NAME
from tools import SpokewellTools

COURSE_MODEL = "Course model, keyword rules if it is down"
KEYWORDS_ONLY = "Keyword rules only (no AI)"


def make_model(choice):
    """Return the model the sidebar asks for."""
    if choice == KEYWORDS_ONLY:
        return KeywordModel()
    return FallbackModel(OllamaModel(MODEL_NAME), KeywordModel())


def show(text):
    """Display text without treating dollar signs as math."""
    st.markdown(text.replace("$", "\\$"))


# Sidebar and title
create_tables(DB_FILE)

st.title("Spokewell Bike Repair")

choice = st.sidebar.radio(
    "Model",
    [COURSE_MODEL, KEYWORDS_ONLY],
)

st.sidebar.caption(
    "If Ollama is not running, the keyword rules answer instead. "
    "They can look things up but cannot file a pickup change."
)


# Create the chatbot once per session
if "bot" not in st.session_state:
    tools = SpokewellTools(DB_FILE)
    st.session_state.bot = SupportChatbot(
        "Spoke",
        INSTRUCTIONS,
        tools,
        KeywordModel(),
    )

bot = st.session_state.bot
bot.model = make_model(choice)


# Tabs
chat_tab, staff_tab = st.tabs(["Chat", "Staff"])


# Chat tab
with chat_tab:
    for message in bot.history:
        if message["role"] != "tool":
            with st.chat_message(message["role"]):
                show(message["content"])

    user_message = st.chat_input("Ask Spoke about a repair, a part, or a pickup change")

    if user_message:
        with st.spinner("Spoke is thinking..."):
            bot.respond(user_message)
        st.rerun()


# Staff tab
with staff_tab:
    if "notice" in st.session_state:
        st.success(st.session_state.notice)
        del st.session_state.notice

    # Waiting requests
    st.subheader("Waiting for approval")

    waiting = waiting_requests(DB_FILE)

    if waiting == []:
        st.write("Nothing is waiting.")

    for request in waiting:
        number = request["number"]

        text_col, approve_col, reject_col = st.columns([4, 1, 1])

        if request["new_date"]:
            request_text = (
                f"Request {number}: {request['ticket_id']} to {request['new_date']}"
            )
        else:
            request_text = f"Request {number}: {request['ticket_id']}"

        text_col.text(request_text)

        if approve_col.button("Approve", key=f"approve{number}"):
            st.session_state.notice = approve_request(DB_FILE, number)
            st.rerun()

        if reject_col.button("Reject", key=f"reject{number}"):
            st.session_state.notice = reject_request(DB_FILE, number)
            st.rerun()

    # Repair records
    st.subheader("Repair records")
    st.dataframe(all_repairs(DB_FILE))

    # Repairs by status
    st.subheader("Repairs by status")
    st.dataframe(repairs_by_status(DB_FILE))

    # Edit parts stock
    st.subheader("Update part stock")

    with st.form("part_stock"):
        name = st.selectbox("Part", part_names(DB_FILE))
        stock = st.number_input("New stock", min_value=0, step=1)

        if st.form_submit_button("Save"):
            set_part_stock(DB_FILE, name, int(stock))
            st.session_state.notice = f"The {name} now has {int(stock)} in stock."
            st.rerun()
