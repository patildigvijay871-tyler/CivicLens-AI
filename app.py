
import streamlit as st
import sqlite3
import joblib
import uuid
import pandas as pd
from pathlib import Path
from datetime import datetime, timezone

# ---------------- CONFIGURATION ----------------

st.set_page_config(
    page_title="CivicLens AI",
    page_icon="ፔ‍♂️",
    layout="wide"
)

DB_PATH = "civiclens.db"
MODEL_PATH = "civiclens_model.pkl"

# ---------------- DATABASE ----------------

def get_connection():
    return sqlite3.connect(DB_PATH)

def initialize_database():
    with get_connection() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS complaints (
                complaint_id TEXT PRIMARY KEY,
                complaint TEXT NOT NULL,
                category TEXT NOT NULL,
                status TEXT NOT NULL,
                submitted_at TEXT NOT NULL
            )
        """)

initialize_database()

# ---------------- MODEL ----------------

@st.cache_resource
def load_model():
    if not Path(MODEL_PATH).exists():
        return None
    return joblib.load(MODEL_PATH)

model = load_model()

# ---------------- DATABASE FUNCTIONS ----------------

def save_complaint(text, category):
    complaint_id = "CL-" + uuid.uuid4().hex[:8].upper()
    timestamp = datetime.now(timezone.utc).isoformat()
    with get_connection() as conn:
        conn.execute("""
            INSERT INTO complaints
            (complaint_id, complaint, category, status, submitted_at)
            VALUES (?, ?, ?, ?, ?)
        """, (complaint_id, text, category, "Submitted", timestamp))
    return complaint_id

def get_all_complaints():
    with get_connection() as conn:
        return pd.read_sql_query(
            "SELECT * FROM complaints ORDER BY submitted_at DESC",
            conn
        )

def get_complaint_by_id(complaint_id):
    with get_connection() as conn:
        return pd.read_sql_query(
            "SELECT * FROM complaints WHERE complaint_id = ?",
            conn,
            params=(complaint_id,)
        )

# ---------------- CUSTOM STYLING ----------------

st.markdown("""
<style>
.main {
    background-color: #f5f7fb;
}
.block-container {
    padding-top: 2rem;
}
.hero {
    background: linear-gradient(120deg, #102a43, #176b87);
    padding: 32px;
    border-radius: 18px;
    color: white;
    margin-bottom: 25px;
}
.hero h1 {
    color: white;
    font-size: 38px;
}
.hero p {
    color: #dbeafe;
    font-size: 17px;
}
div[data-testid="stMetric"] {
    background: white;
    border: 1px solid #e5e7eb;
    padding: 18px;
    border-radius: 12px;
}
</style>
""", unsafe_allow_html=True)

# ---------------- HEADER ----------------

st.markdown("""
<div class="hero">
    <h1>ፔ‍♂️ CivicLens AI</h1>
    <p>Smarter civic complaints. Better communities.</p>
    <p>AI-powered civic issue classification and tracking.</p>
</div>
""", unsafe_allow_html=True)

# ---------------- SIDEBAR ----------------

st.sidebar.title("CivicLens Navigation")

page = st.sidebar.radio(
    "Choose a section",
    [
        "Home",
        "Submit Complaint",
        "Track Complaint",
        "Civic Dashboard"
    ]
)

st.sidebar.markdown("---")
st.sidebar.caption("CivicLens AI | Educational Prototype")

# ---------------- HOME ----------------

if page == "Home":
    st.title("Welcome to CivicLens")
    st.write(
        "Report civic problems in your locality and let "
        "AI identify the appropriate complaint category."
    )

    col1, col2, col3 = st.columns(3)
    with col1:
        st.info("Ὦ3️ Roads\n\nReport potholes and damaged roads.")
    with col2:
        st.info("🗑️ Waste\n\nReport garbage and waste issues.")
    with col3:
        st.info("💧 Water\n\nReport water supply problems.")

    col4, col5 = st.columns(2)
    with col4:
        st.info("🚰 Drainage\n\nReport blocked drains and sewage.")
    with col5:
        st.info("💡 Streetlights\n\nReport broken public lighting.")

    st.markdown("---")
    st.subheader("How it works")
    st.write("""
        1. Describe your civic problem.
        2. AI predicts its category.
        3. CivicLens creates a complaint ID.
        4. Track your complaint using that ID.
    """)

# ---------------- SUBMIT COMPLAINT ----------------

elif page == "Submit Complaint":
    st.title("📝 Submit a Complaint")
    if model is None:
        st.error("AI model file is missing. Please upload civiclens_model.pkl.")
    else:
        complaint_text = st.text_area(
            "Describe your civic problem",
            placeholder="Example: There are large potholes near my school...",
            height=150
        )
        if st.button("Analyse and Submit Complaint", type="primary"):
            if len(complaint_text.strip()) < 10:
                st.warning("Please provide a more detailed complaint.")
            else:
                category = model.predict([complaint_text])[0]
                complaint_id = save_complaint(complaint_text.strip(), category)
                st.success("Complaint registered successfully!")
                st.metric("Complaint ID", complaint_id)
                st.info("AI Predicted Category: " + str(category))
                st.caption(
                    "Keep your complaint ID to track this record. "
                    "This prototype does not automatically forward "
                    "complaints to a government department."
                )

# ---------------- TRACK COMPLAINT ----------------

elif page == "Track Complaint":
    st.title("🔍 Track Your Complaint")
    complaint_id = st.text_input(
        "Enter your complaint ID",
        placeholder="Example: CL-12345678"
    )
    if st.button("Search Complaint", type="primary"):
        if not complaint_id.strip():
            st.warning("Please enter a complaint ID.")
        else:
            result = get_complaint_by_id(complaint_id.strip().upper())
            if result.empty:
                st.error("No complaint found with this ID.")
            else:
                row = result.iloc[0]
                st.success("Complaint record found!")
                st.write("**Complaint ID:**", row["complaint_id"])
                st.write("**Description:**", row["complaint"])
                st.write("**Category:**", row["category"])
                st.write("**Status:**", row["status"])
                st.write("**Submitted at:**", row["submitted_at"])

# ---------------- DASHBOARD ----------------

elif page == "Civic Dashboard":
    st.title("📊 Civic Dashboard")
    st.caption("Statistics from the local CivicLens database.")
    data = get_all_complaints()
    if data.empty:
        st.info("No complaints registered yet.")
    else:
        total = len(data)
        submitted = int((data["status"] == "Submitted").sum())
        review = int((data["status"] == "Under Review").sum())
        resolved = int((data["status"] == "Resolved").sum())

        c1, c2, c3, c4 = st.columns(4)
        c1.metric("Total Complaints", total)
        c2.metric("Submitted", submitted)
        c3.metric("Under Review", review)
        c4.metric("Resolved", resolved)

        st.markdown("---")
        st.subheader("Complaints by Category")
        category_counts = data["category"].value_counts()
        st.bar_chart(category_counts)

        st.subheader("Complaint Status")
        status_counts = data["status"].value_counts()
        st.bar_chart(status_counts)

        st.subheader("Recent Complaints")
        st.dataframe(
            data.head(20),
            use_container_width=True,
            hide_index=True
        )
        st.markdown("---")
        st.caption(
            "CivicLens AI — A student-built civic technology prototype. "
            "AI predictions may be incorrect and require human review."
        )
