import streamlit as st
import sqlite3
import pandas as pd
import matplotlib.pyplot as plt
from datetime import date
from streamlit_option_menu import option_menu
from dotenv import load_dotenv
import os

# ---------------- CONFIG ----------------
st.set_page_config(page_title="Trade Tracker", layout="wide")
st.set_option("client.showErrorDetails", False)

# ---------------- ENV ----------------
load_dotenv()
APP_USER = os.getenv("APP_USER")
APP_PASSWORD = os.getenv("APP_PASSWORD")

# ---------------- SESSION ----------------
if "logged_in" not in st.session_state:
    st.session_state.logged_in = False

# ---------------- LOGIN ----------------
def login_page():
    st.markdown("<h2 style='text-align:center'>🔐 Login</h2>", unsafe_allow_html=True)
    with st.container(border=True):
        u = st.text_input("Username")
        p = st.text_input("Password", type="password")
        if st.button("Login", use_container_width=True):
            if u == APP_USER and p == APP_PASSWORD:
                st.session_state.logged_in = True
                st.session_state.user = u
                st.rerun()
            else:
                st.error("Invalid credentials")

if not st.session_state.logged_in:
    login_page()
    st.stop()

# ---------------- HIDDEN DATABASE ----------------
DB_DIR = ".streamlit/data"
DB_PATH = os.path.join(DB_DIR, "records.db")
os.makedirs(DB_DIR, exist_ok=True)

conn = sqlite3.connect(DB_PATH, check_same_thread=False)
c = conn.cursor()

c.execute("""
CREATE TABLE IF NOT EXISTS daily_records (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    record_date TEXT,
    trade_type TEXT,
    unit_type TEXT,
    quantity REAL,
    inr_value REAL
)
""")
conn.commit()

# ---------------- NAVBAR ----------------
selected = option_menu(
    None,
    ["Home", "Add Record", "View Records", "Logout"],
    icons=["house", "plus-circle", "table", "box-arrow-right"],
    orientation="horizontal",
    styles={
        "container": {"padding": "0", "background-color": "#0d6efd"},
        "icon": {"color": "white"},
        "nav-link": {"color": "white", "font-size": "16px"},
        "nav-link-selected": {"background-color": "#084298"},
    },
)

st.divider()

# ---------------- LOGOUT ----------------
if selected == "Logout":
    st.session_state.logged_in = False
    st.rerun()

# ---------------- HOME ----------------
if selected == "Home":
    st.markdown(
        f"""
        <h1 style="text-align:center">📊 Trade Tracker</h1>
        <p style="text-align:center;color:gray">
        Logged in as <b>{st.session_state.user}</b>
        </p>
        """,
        unsafe_allow_html=True
    )

# ---------------- ADD RECORD ----------------
elif selected == "Add Record":
    st.header("➕ Add Trade")
    with st.container(border=True):
        c1, c2 = st.columns(2)
        with c1:
            record_date = st.date_input("Date", date.today())
            trade_type = st.selectbox("Type", ["Buy", "Sell"])
        with c2:
            unit_type = st.selectbox("Unit", ["Token", "Dollar"])
            quantity = st.number_input("Quantity", min_value=0.0, step=0.01)

        inr_value = st.number_input("INR Value", min_value=0.0, step=1.0)

        if st.button("Save Record", use_container_width=True):
            c.execute(
                """
                INSERT INTO daily_records
                (record_date, trade_type, unit_type, quantity, inr_value)
                VALUES (?, ?, ?, ?, ?)
                """,
                (record_date, trade_type, unit_type, quantity, inr_value)
            )
            conn.commit()
            st.success("Record saved")

# ---------------- VIEW RECORDS ----------------
elif selected == "View Records":
    st.header("📄 Records")
    d1, d2 = st.columns(2)
    from_date = d1.date_input("From Date")
    to_date = d2.date_input("To Date")

    df = pd.read_sql_query(
        """
        SELECT record_date, trade_type, unit_type, quantity, inr_value
        FROM daily_records
        WHERE record_date BETWEEN ? AND ?
        ORDER BY record_date
        """,
        conn,
        params=(from_date, to_date)
    )

    st.dataframe(df, use_container_width=True)

    csv = df.to_csv(index=False).encode("utf-8")
    st.download_button("Download CSV", csv, "trade_records.csv")

    buy = df[df.trade_type == "Buy"]["inr_value"].sum()
    sell = df[df.trade_type == "Sell"]["inr_value"].sum()

    m1, m2, m3 = st.columns(3)
    m1.metric("Inflow", f"₹{buy:,.0f}")
    m2.metric("Outflow", f"₹{sell:,.0f}")
    m3.metric("Net", f"₹{sell-buy:,.0f}")

    fig, ax = plt.subplots()
    ax.bar(["Inflow", "Outflow"], [sell, buy])
    st.pyplot(fig)
