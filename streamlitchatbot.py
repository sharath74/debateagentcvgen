import streamlit as st
from openai import OpenAI
import os
from dotenv import load_dotenv, find_dotenv

# Load .env
load_dotenv(find_dotenv())
client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))

st.set_page_config(page_title="Multi-Agent Debate", layout="centered")
st.title("🎭 Multi-Agent Debate Bot")

# --- Session state ---
if "messages" not in st.session_state:
    st.session_state.messages = []

# --- Agent prompt templates ---
AGENT_A = "You are Agent A. Always argue in FAVOR of the user’s question or statement."
AGENT_B = "You are Agent B. Always argue AGAINST the user’s question or statement."

def ask_agent(role_prompt, user_question):
    response = client.chat.completions.create(
        model="gpt-4o-mini",
        messages=[
            {"role": "system", "content": role_prompt},
            {"role": "user", "content": user_question},
        ],
    )
    return response.choices[0].message.content

# --- UI ---
user_input = st.chat_input("Ask a question for debate...")

if user_input:
    st.session_state.messages.append({"role": "user", "content": user_input})

    # Get responses from both agents
    pro_reply = ask_agent(AGENT_A, user_input)
    con_reply = ask_agent(AGENT_B, user_input)

    st.session_state.messages.append({"role": "agent_a", "content": pro_reply})
    st.session_state.messages.append({"role": "agent_b", "content": con_reply})

# --- Display messages ---
for msg in st.session_state.messages:
    if msg["role"] == "user":
        with st.chat_message("user"):
            st.markdown(msg["content"])
    elif msg["role"] == "agent_a":
        with st.chat_message("assistant"):
            st.markdown(f"🟢 **Agent A (Pro):** {msg['content']}")
    elif msg["role"] == "agent_b":
        with st.chat_message("assistant"):
            st.markdown(f"🔴 **Agent B (Con):** {msg['content']}")
