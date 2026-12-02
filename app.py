# app.py
# Author: Will Bundy

import streamlit as st

from agent import SupportChatbot
from database import (
    all_proposals,
    approve_request,
    create_tables,
    query_all,
    reject_request,
    restock,
    status_report,
    waiting_requests,
)
from fallback_model import FallbackModel
from keyword_model import KeywordModel
from ollama_model import OllamaModel
from settings import DB_FILE, INSTRUCTIONS, MODEL_NAME
from tools import SimplyRenewableTools

COURSE_MODEL = "Course model, keyword rules if it is down"
KEYWORDS_ONLY = "Keyword rules only (no AI)"


def make_model(choice):
    if choice == KEYWORDS_ONLY:
        return KeywordModel()
    return FallbackModel(OllamaModel(MODEL_NAME), KeywordModel())


def show(text):
    st.markdown(text.replace("$", "\\$"))


create_tables(DB_FILE)
st.title("Simply Renewable")

choice = st.sidebar.radio("Model", [COURSE_MODEL, KEYWORDS_ONLY])
st.sidebar.caption(
    "If Ollama is not running, the keyword rules answer instead. "
    "They can look things up but cannot file a change request."
)

if "bot" not in st.session_state:
    tools = SimplyRenewableTools(DB_FILE)
    st.session_state.bot = SupportChatbot("Sunny", INSTRUCTIONS, tools, KeywordModel())

bot = st.session_state.bot
bot.model = make_model(choice)

chat_tab, staff_tab = st.tabs(["Chat", "Staff"])

with chat_tab:
    for message in bot.history:
        if message["role"] != "tool":
            with st.chat_message(message["role"]):
                show(message["content"])

    user_message = st.chat_input("Ask about a proposal, equipment, or a change")
    if user_message:
        with st.spinner("Sunny is thinking..."):
            bot.respond(user_message)
        st.rerun()

with staff_tab:
    if "notice" in st.session_state:
        st.success(st.session_state.notice)
        del st.session_state.notice

    st.subheader("Waiting for approval")
    waiting = waiting_requests(DB_FILE)
    if waiting == []:
        st.write("Nothing is waiting.")
    for request in waiting:
        number = request["number"]
        col1, col2, col3 = st.columns([4, 1, 1])
        col1.text(
            f"Request {number}: {request['proposal_id']} → {request['new_value']}"
        )
        if col2.button("Approve", key=f"approve{number}"):
            st.session_state.notice = approve_request(DB_FILE, number)
            st.rerun()
        if col3.button("Reject", key=f"reject{number}"):
            st.session_state.notice = reject_request(DB_FILE, number)
            st.rerun()

    st.subheader("Proposals")
    st.dataframe(all_proposals(DB_FILE))

    st.subheader("Proposals by status")
    st.dataframe(status_report(DB_FILE))

    st.subheader("Restock equipment")
    items = [
        row["item_name"]
        for row in query_all(
            DB_FILE, "SELECT item_name FROM equipment ORDER BY item_name"
        )
    ]
    with st.form("restock"):
        name = st.selectbox("Equipment", items)
        stock = st.number_input("New stock", min_value=0, step=1)
        if st.form_submit_button("Save"):
            restock(DB_FILE, name, int(stock))
            st.session_state.notice = f"The {name} now has {int(stock)} in stock."
            st.rerun()
