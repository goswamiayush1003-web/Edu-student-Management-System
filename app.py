import streamlit as st
import pandas as pd
import mysql.connector
import streamlit.components.v1 as components
from database import get_connection
from datetime import date, datetime

# ==========================================
# PAGE CONFIGURATION
# ==========================================

st.set_page_config(
    page_title="EduManage | Student Management",
    page_icon="🎓",
    layout="wide",
    initial_sidebar_state="expanded"
)

# ==========================================
# PREMIUM PURPLE CSS
# ==========================================

st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap');

html, body, [class*="css"] {
    font-family: 'Inter', sans-serif;
}

.stApp {
    background: linear-gradient(135deg, #100b20, #19112e, #100b20);
    color: #f5f3ff;
}

[data-testid="stSidebar"] {
    background: linear-gradient(180deg, #21133e, #130d25);
    border-right: 1px solid #49336c;
}

[data-testid="stSidebar"] * {
    color: #eee7ff !important;
}

.main-title {
    font-size: 34px;
    font-weight: 800;
    color: #ffffff;
}

.subtitle {
    color: #b9a9d9;
    font-size: 14px;
}

.metric-card {
    background: linear-gradient(135deg, #30204f, #211638);
    padding: 22px;
    border-radius: 18px;
    border: 1px solid #60458c;
    box-shadow: 0 5px 20px rgba(0,0,0,0.25);
    margin-bottom: 10px;
}

.metric-card h4 {
    color: #c4b5fd;
    margin: 0;
    font-size: 14px;
}

.metric-card h2 {
    color: white;
    font-size: 32px;
    margin: 8px 0;
}

.metric-card p {
    color: #c4b5fd;
    margin: 0;
    font-size: 12px;
}
/* PREMIUM 3D FLIP HOVER ANIMATION */
.metric-card {
    transition: transform 0.45s ease, box-shadow 0.45s ease;
    transform-style: preserve-3d;
    backface-visibility: hidden;
    cursor: pointer;
}

.metric-card:hover {
    transform: perspective(1000px) rotateY(5deg) translateY(-7px);
    box-shadow: 0 15px 35px rgba(128, 84, 223, 0.35);
}

.section-title {
    font-size: 23px;
    font-weight: 700;
    color: #e9ddff;
    margin-top: 20px;
}

.stButton > button {
    background: linear-gradient(90deg, #8054df, #a16bea);
    color: white;
    border: none;
    border-radius: 10px;
    font-weight: 600;
    min-height: 42px;
    transition: 0.2s;
}

.stButton > button:hover {
    background: linear-gradient(90deg, #a16bea, #8054df);
    border: 1px solid #d8b4fe;
    transform: translateY(-2px);
}

.stTextInput input, .stNumberInput input,
.stDateInput input, .stSelectbox div[data-baseweb="select"] {
    background-color: #241a38;
    color: white;
    border-radius: 9px;
}

div[data-testid="stDataFrame"] {
    border: 1px solid #49336c;
    border-radius: 12px;
}

hr {
    border-color: #49336c;
}

</style>
""", unsafe_allow_html=True)


# ==========================================
# SESSION STATE
# ==========================================

if "page" not in st.session_state:
    st.session_state.page = "Dashboard"


def navigate(page):
    st.session_state.page = page


# ==========================================
# DATABASE FUNCTIONS
# ==========================================

TABLES = ["students", "teachers", "courses", "attendance"]


def get_connection_safe():
    return get_connection()


def get_columns(table):
    conn = get_connection_safe()
    cursor = conn.cursor(dictionary=True)

    cursor.execute(f"SHOW COLUMNS FROM `{table}`")
    columns = cursor.fetchall()

    cursor.close()
    conn.close()

    return columns


def table_exists(table):
    try:
        conn = get_connection_safe()
        cursor = conn.cursor()
        cursor.execute("SHOW TABLES LIKE %s", (table,))
        result = cursor.fetchone()
        cursor.close()
        conn.close()
        return result is not None
    except Exception:
        return False


def get_primary_key(table):
    columns = get_columns(table)

    for col in columns:
        if col["Key"] == "PRI":
            return col["Field"]

    return None


def get_data(table):
    conn = get_connection_safe()
    df = pd.read_sql(f"SELECT * FROM `{table}`", conn)
    conn.close()
    return df


def get_count(table):
    try:
        conn = get_connection_safe()
        cursor = conn.cursor()
        cursor.execute(f"SELECT COUNT(*) FROM `{table}`")
        count = cursor.fetchone()[0]
        cursor.close()
        conn.close()
        return count
    except Exception:
        return 0


def convert_value(value, column):
    data_type = column["Type"].lower()

    if value == "":
        return None

    if "int" in data_type:
        return int(value)

    if any(x in data_type for x in ["decimal", "float", "double"]):
        return float(value)

    return value


def add_record(table, values):
    columns = list(values.keys())

    column_sql = ", ".join(f"`{c}`" for c in columns)
    placeholders = ", ".join(["%s"] * len(columns))

    query = f"""
        INSERT INTO `{table}` ({column_sql})
        VALUES ({placeholders})
    """

    conn = get_connection_safe()
    cursor = conn.cursor()

    cursor.execute(query, tuple(values.values()))
    conn.commit()

    cursor.close()
    conn.close()


def update_record(table, pk, pk_value, values):
    assignments = ", ".join(
        f"`{column}` = %s" for column in values
    )

    query = f"""
        UPDATE `{table}`
        SET {assignments}
        WHERE `{pk}` = %s
    """

    conn = get_connection_safe()
    cursor = conn.cursor()

    cursor.execute(
        query,
        tuple(values.values()) + (pk_value,)
    )

    conn.commit()
    cursor.close()
    conn.close()


def delete_record(table, pk, pk_value):
    conn = get_connection_safe()
    cursor = conn.cursor()

    cursor.execute(
        f"DELETE FROM `{table}` WHERE `{pk}` = %s",
        (pk_value,)
    )

    conn.commit()
    cursor.close()
    conn.close()


# ==========================================
# CRUD PAGE
# ==========================================

def crud_page(table, title, icon):

    st.markdown(
        f'<div class="main-title">{icon} {title} Management</div>',
        unsafe_allow_html=True
    )

    st.markdown(
        '<p class="subtitle">Manage your records directly '
        'from your MySQL database.</p>',
        unsafe_allow_html=True
    )

    if not table_exists(table):
        st.error(f"Table '{table}' database mein nahi mili.")
        st.info("Please check your existing MySQL table name.")
        return

    try:
        columns = get_columns(table)
        pk = get_primary_key(table)
        df = get_data(table)

    except Exception as e:
        st.error(f"Database error: {e}")
        return

    total = len(df)

    st.markdown(
        f'<div class="metric-card"><h4>Total Records</h4>'
        f'<h2>{total}</h2><p>{title} Database</p></div>',
        unsafe_allow_html=True
    )

    tab1, tab2, tab3, tab4 = st.tabs(
        ["📋 View Records", "➕ Add New", "✏️ Update", "🗑️ Delete"]
    )

    # VIEW RECORDS
    with tab1:
        st.subheader(f"All {title}")

        if not df.empty:
            search = st.text_input(
                f"🔍 Search {title}",
                key=f"search_{table}"
            )

            if search:
                mask = df.astype(str).apply(
                    lambda col: col.str.contains(
                        search, case=False, na=False
                    )
                ).any(axis=1)

                display_df = df[mask]
            else:
                display_df = df

            st.dataframe(
                display_df,
                use_container_width=True,
                hide_index=True
            )
            report_col1, report_col2 = st.columns(2)

            with report_col1:
                st.download_button(
                    label=f"⬇️ Download {title} Report",
                    data=display_df.to_csv(index=False).encode("utf-8"),
                    file_name=f"{table}_report.csv",
                    mime="text/csv",
                    key=f"download_{table}",
                    use_container_width=True
                )

            with report_col2:
                components.html(
                    """
                    <button onclick="window.parent.print()"
                    style="
                        width:100%;
                        padding:10px;
                        background:#8054df;
                        color:white;
                        border:0;
                        border-radius:10px;
                        font-size:14px;
                        font-weight:600;
                        cursor:pointer;">
                        🖨️ Print Records
                    </button>
                    """,
                    height=48
                )
    

            st.caption(f"Showing {len(display_df)} records")
        else:
            st.info("No records available yet.")

    # ADD RECORD
    with tab2:
        st.subheader(f"Add New {title}")

        with st.form(f"add_form_{table}"):

            values = {}

            for col in columns:

                name = col["Field"]
                dtype = col["Type"].lower()

                if col["Extra"] == "auto_increment":
                    continue

                if col["Default"] is not None and col["Null"] == "YES":
                    continue

                if "date" in dtype:
                    raw = st.text_input(
                        name,
                        placeholder="YYYY-MM-DD",
                        key=f"add_{table}_{name}"
                    )
                elif "int" in dtype:
                    raw = st.text_input(
                        name,
                        placeholder="Enter number",
                        key=f"add_{table}_{name}"
                    )
                elif any(x in dtype for x in ["decimal", "float", "double"]):
                    raw = st.text_input(
                        name,
                        placeholder="Enter amount",
                        key=f"add_{table}_{name}"
                    )
                else:
                    raw = st.text_input(
                        name,
                        key=f"add_{table}_{name}"
                    )

                values[name] = raw

            submitted = st.form_submit_button(
                "➕ Save Record",
                use_container_width=True
            )

            if submitted:
                try:
                    for col in columns:
                        name = col["Field"]

                        if col["Extra"] == "auto_increment":
                            continue

                        if col["Null"] == "NO" and col["Default"] is None:
                            if values.get(name) in ("", None):
                                raise ValueError(
                                    f"{name} is required."
                                )

                    cleaned = {
                        name: convert_value(value, next(
                            c for c in columns if c["Field"] == name
                        ))
                        for name, value in values.items()
                        if value != ""
                    }

                    add_record(table, cleaned)

                    st.success("Record added successfully!")
                    st.rerun()

                except Exception as e:
                    st.error(f"Could not add record: {e}")

    # UPDATE RECORD
    with tab3:
        st.subheader(f"Update {title}")

        if not pk:
            st.warning(
                "Update ke liye is table mein primary key required hai."
            )

        elif df.empty:
            st.info("No records available to update.")

        else:
            selected = st.selectbox(
                "Select Record",
                df[pk].tolist(),
                key=f"update_select_{table}"
            )

            row = df[df[pk] == selected].iloc[0]

            with st.form(f"update_form_{table}"):

                values = {}

                for col in columns:

                    name = col["Field"]

                    if name == pk:
                        st.text_input(
                            name,
                            value=str(row[name]),
                            disabled=True
                        )
                        continue

                    current = row[name]

                    raw = st.text_input(
                        name,
                        value="" if pd.isna(current) else str(current),
                        key=f"edit_{table}_{name}"
                    )

                    values[name] = raw

                submitted = st.form_submit_button(
                    "💾 Update Record",
                    use_container_width=True
                )

                if submitted:
                    try:
                        cleaned = {}

                        for name, value in values.items():
                            col = next(
                                c for c in columns
                                if c["Field"] == name
                            )

                            if value == "":
                                if col["Null"] == "YES" or col["Default"] is not None:
                                    cleaned[name] = None
                                    continue
                                raise ValueError(f"{name} is required.")

                            cleaned[name] = convert_value(value, col)

                        update_record(
                            table, pk, selected, cleaned
                        )

                        st.success("Record updated successfully!")
                        st.rerun()

                    except Exception as e:
                        st.error(f"Could not update record: {e}")

    # DELETE RECORD
    with tab4:
        st.subheader(f"Delete {title}")

        if not pk:
            st.warning(
                "Safe delete ke liye table mein primary key required hai."
            )

        elif df.empty:
            st.info("No records available to delete.")

        else:
            delete_id = st.selectbox(
                "Select Record ID",
                df[pk].tolist(),
                key=f"delete_select_{table}"
            )

            st.warning(
                f"You are about to delete record: {delete_id}"
            )

            confirm = st.checkbox(
                "I confirm that I want to delete this record.",
                key=f"confirm_{table}"
            )

            if st.button(
                "🗑️ Delete Record",
                key=f"delete_btn_{table}",
                use_container_width=True
            ):

                if confirm:
                    try:
                        delete_record(table, pk, delete_id)
                        st.success("Record deleted successfully!")
                        st.rerun()

                    except Exception as e:
                        st.error(f"Could not delete record: {e}")
                else:
                    st.error("Please confirm before deleting.")


# ==========================================
# SIDEBAR NAVIGATION
# ==========================================

with st.sidebar:

    st.markdown(
        """
        <div style="text-align:center;padding:15px 5px;">
            <div style="font-size:48px;">🎓</div>
            <h2 style="color:#c4a5ff;margin:0;">EduManage</h2>
            <p style="color:#b9a9d9;font-size:12px;">
                STUDENT MANAGEMENT SYSTEM
            </p>
        </div>
        """,
        unsafe_allow_html=True
    )

    st.divider()

    st.markdown("### MAIN MENU")

    pages = {
        "Dashboard": "🏠 Dashboard",
        "Students": "👨‍🎓 Students",
        "Teachers": "👨‍🏫 Teachers",
        "Courses": "📚 Courses",
        "Attendance": "📅 Attendance"
    }

    for page, label in pages.items():

        if st.button(
            label,
            key=f"nav_{page}",
            use_container_width=True
        ):
            navigate(page)
            st.rerun()

    st.divider()

    st.markdown("### SYSTEM")

    if st.button("🔄 Refresh Data", use_container_width=True):
        st.rerun()

    st.caption("EduManage v1.0")
    st.caption("Powered by Streamlit + MySQL")


# ==========================================
# DASHBOARD
# ==========================================

if st.session_state.page == "Dashboard":

    st.markdown(
        '<div class="main-title">Welcome to EduManage 👋</div>',
        unsafe_allow_html=True
    )

    st.markdown(
        '<p class="subtitle">Your complete academic management '
        'dashboard.</p>',
        unsafe_allow_html=True
    )

    st.divider()

    # LIVE DATABASE COUNTS

    counts = {}

    for table in TABLES:
        counts[table] = get_count(table) if table_exists(table) else 0

    st.markdown("### 📊 Overview")

    col1, col2, col3, col4 = st.columns(4)

    metrics = [
        (col1, "👨‍🎓", "Students", counts["students"], "Students"),
        (col2, "👨‍🏫", "Teachers", counts["teachers"], "Teachers"),
        (col3, "📚", "Courses", counts["courses"], "Courses"),
        (col4, "📅", "Attendance", counts["attendance"], "Attendance")
    ]

    for col, icon, label, value, page in metrics:

        with col:
            st.markdown(
                f"""
                <div class="metric-card">
                    <h4>{icon} {label}</h4>
                    <h2>{value}</h2>
                    <p>Live database records</p>
                </div>
                """,
                unsafe_allow_html=True
            )

            if st.button(
                f"Open {label} →",
                key=f"dashboard_{page}",
                use_container_width=True
            ):
                navigate(page)
                st.rerun()

    st.divider()

    st.markdown("### ⚡ Quick Actions")

    q1, q2, q3, q4 = st.columns(4)

    quick_actions = [
        (q1, "➕ Add Student", "Students"),
        (q2, "➕ Add Teacher", "Teachers"),
        (q3, "➕ Add Course", "Courses"),
        (q4, "📅 Attendance", "Attendance")
    ]

    for col, label, page in quick_actions:

        with col:
            if st.button(
                label,
                key=f"quick_{page}",
                use_container_width=True
            ):
                navigate(page)
                st.rerun()

    st.divider()
    # ==========================================
    # DOWNLOAD REPORT & PRINT DASHBOARD
    # ==========================================

    st.markdown("### 📄 Reports & Printing")

    report_col1, report_col2 = st.columns(2)

    dashboard_report = pd.DataFrame([
        {"Category": "Total Students", "Records": counts["students"]},
        {"Category": "Total Teachers", "Records": counts["teachers"]},
        {"Category": "Total Courses", "Records": counts["courses"]},
        {"Category": "Attendance Records", "Records": counts["attendance"]}
    ])

    with report_col1:
        st.download_button(
            "⬇️ Download Dashboard Report",
            data=dashboard_report.to_csv(index=False).encode("utf-8"),
            file_name="EduManage_Dashboard_Report.csv",
            mime="text/csv",
            use_container_width=True
        )

    with report_col2:
        components.html(
            """
            <button onclick="window.parent.print()"
            style="width:100%;padding:12px;background:#8054df;
            color:white;border:0;border-radius:10px;
            font-size:15px;font-weight:600;cursor:pointer;">
            🖨️ Print Dashboard
            </button>
            """,
            height=55
        )

    st.divider()

    # STUDENT DATA CHART

    st.markdown("### 📈 Student Insights")

    try:
        if table_exists("students"):

            student_df = get_data("students")

            if not student_df.empty:
                st.success(
                    f"Your system currently contains "
                    f"{len(student_df)} student records."
                )

                st.dataframe(
                    student_df.head(10),
                    use_container_width=True,
                    hide_index=True
                )

            else:
                st.info("No student records available.")

    except Exception as e:
        st.error(f"Could not load student insights: {e}")

    st.divider()

    st.markdown("### 🚀 Manage Your Institution")

    if st.button("Go to Student Management →"):
        navigate("Students")
        st.rerun()


# ==========================================
# STUDENTS PAGE
# ==========================================

elif st.session_state.page == "Students":
    crud_page("students", "Student", "👨‍🎓")


# ==========================================
# TEACHERS PAGE
# ==========================================

elif st.session_state.page == "Teachers":
    crud_page("teachers", "Teacher", "👨‍🏫")


# ==========================================
# COURSES PAGE
# ==========================================

elif st.session_state.page == "Courses":
    crud_page("courses", "Course", "📚")


# ==========================================
# ATTENDANCE PAGE
# ==========================================

elif st.session_state.page == "Attendance":
    crud_page("attendance", "Attendance", "📅")


# ==========================================
# FOOTER
# ==========================================

st.markdown(
    """
    <br><hr>
    <div style="text-align:center;color:#9c8bbd;
    font-size:12px;padding:12px;">
        © 2026 EduManage | Student Management System
        <br>Designed with Streamlit & MySQL
    </div>
    """,
    unsafe_allow_html=True
)