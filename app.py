import streamlit as st
from pypdf import PdfReader
from PIL import Image
import ollama
import pandas as pd
import plotly.express as px
import hashlib

from rag_engine import build_db
from ocr_engine import extract_text_from_image
from utils import build_prompt
from db import *

st.set_page_config(page_title="DocuMind AI", layout="wide")

# ---------------- SESSION ----------------
if "user_id" not in st.session_state:
    st.session_state.user_id = None

if "page" not in st.session_state:
    st.session_state.page = "home"

# ---------------- HOME ----------------
if st.session_state.page == "home":
    st.title("🧠 DocuMind AI")
    st.subheader("Intelligent Document Analysis Workspace")

    col1, col2 = st.columns(2)

    if col1.button("🔐 Login"):
        st.session_state.page = "login"

    if col2.button("📝 Register"):
        st.session_state.page = "register"

    st.stop()

# ---------------- AUTH ----------------
if st.session_state.page in ["login", "register"]:

    st.sidebar.title("🔐 Authentication")
    username = st.sidebar.text_input("Username")
    password = st.sidebar.text_input("Password", type="password")

    if st.session_state.page == "register":
        if st.sidebar.button("Create Account"):
            if user_exists(username):
                st.sidebar.error("User already exists")
            else:
                signup(username, password)
                st.sidebar.success("Account created")
                st.session_state.page = "login"

    if st.session_state.page == "login":
        if st.sidebar.button("Login"):
            uid = login(username, password)
            if uid:
                st.session_state.user_id = uid
                st.session_state.page = "app"   # ✅ FIXED
                st.rerun()
            else:
                st.sidebar.error("Invalid credentials")

    if st.sidebar.button("⬅ Back"):
        st.session_state.page = "home"

    st.stop()

# ---------------- REQUIRE LOGIN ----------------
if not st.session_state.user_id:
    st.stop()

# ---------------- ADMIN ----------------
if is_admin(st.session_state.user_id):

    st.title("🛠 Admin Dashboard")

    users = get_all_users()
    chats = get_all_chats()
    usage = get_user_usage()
    activity = get_chat_activity()

    col1, col2 = st.columns(2)
    col1.metric("Users", len(users))
    col2.metric("Queries", len(chats))

    df_usage = pd.DataFrame(usage, columns=["User", "Queries"])
    st.plotly_chart(px.bar(df_usage, x="User", y="Queries"))

    df_activity = pd.DataFrame(activity, columns=["Date", "Queries"])
    st.plotly_chart(px.line(df_activity, x="Date", y="Queries"))

    st.stop()

# ---------------- MAIN APP ----------------
st.title("🧠 DocuMind AI — Smart Document Workspace")

# LOGOUT
if st.button("🚪 Logout"):
    st.session_state.user_id = None
    st.session_state.page = "home"
    st.rerun()

# ---------------- FILE UPLOAD ----------------
files = st.file_uploader("📂 Upload Documents", accept_multiple_files=True)

full_text = ""

if files:
    for f in files:
        if f.type == "application/pdf":
            reader = PdfReader(f)
            for page in reader.pages:
                txt = page.extract_text()
                if txt:
                    full_text += txt
        else:
            img = Image.open(f)
            full_text += extract_text_from_image(img)

# ---------------- FAST DB CACHE ----------------
def get_hash(text):
    return hashlib.md5(text.encode()).hexdigest()

@st.cache_resource
def get_db(text_hash, text):
    return build_db([text])

db = None
if full_text:
    text_hash = get_hash(full_text)
    db = get_db(text_hash, full_text)

# ---------------- LAYOUT ----------------
col1, col2 = st.columns([2, 1])

with col1:
    st.subheader("📄 Document")
    st.markdown(full_text[:2000])

with col2:
    st.subheader("🤖 AI Chat")

# ---------------- CHAT ----------------
if "chat" not in st.session_state:
    st.session_state.chat = []

for role, msg in st.session_state.chat:
    if role == "user":
        st.write(f"🧑 {msg}")
    else:
        st.write(f"🤖 {msg}")

query = st.chat_input("Ask something...")

# ---------------- AI ----------------
if query and db:
    st.session_state.chat.append(("user", query))

    docs = db.similarity_search(query, k=2)  # ✅ faster
    context = "\n".join([d.page_content for d in docs])[:1500]

    prompt = build_prompt(context, query)

    with st.spinner("Thinking..."):
        res = ollama.chat(
            model="phi3",
            messages=[{"role": "user", "content": prompt}]
        )

    ans = res["message"]["content"]

    st.session_state.chat.append(("ai", ans))
    st.write(f"🤖 {ans}")

    save_chat(st.session_state.user_id, query, ans)

# ---------------- HISTORY ----------------
st.sidebar.subheader("📜 History")
for q, a in get_chats(st.session_state.user_id):
    st.sidebar.write(q[:30])