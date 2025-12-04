import streamlit as st
import pandas as pd
import plotly.express as px
from sqlalchemy import create_engine
import google.generativeai as genai

# -----------------------------------------------------
# 👇 1. CONFIGURE GEMINI API (Insert your key here)
# -----------------------------------------------------
genai.configure(api_key="AIzaSyAvSSpu9pDYR7J1FbTeB_HG1sMEUrVmjfw")   # <<< PUT YOUR KEY HERE ONLY


# -----------------------------------------------------
# 👇 2. SQL SERVER CONNECTION
# -----------------------------------------------------
SQL_SERVER = "LAPTOP-0LP8OJ6O"
SQL_DB = "GeoBranchPerformance"

# Windows Authentication
conn_str = (
    f"mssql+pyodbc://{SQL_SERVER}/{SQL_DB}"
    "?trusted_connection=yes&driver=ODBC+Driver+17+for+SQL+Server"
)

engine = create_engine(conn_str)


# -----------------------------------------------------
# 👇 3. LLM FUNCTION — Convert English → SQL using Gemini
# -----------------------------------------------------
def convert_nl_to_sql(user_text):
    prompt = f"""
    You are an expert in SQL Server queries.
    Convert the following natural language request into a valid SQL query.

    TABLE: branch_performance
    COLUMNS: branch_code, branch_name, state, total_disbursal,
             total_overdue, overdue_percentage

    USER REQUEST: "{user_text}"

    Rules:
    - Only generate SQL SELECT queries.
    - Do not include comments.
    - Do not use backticks.
    - Return ONLY the SQL query.
    """

    # CORRECT MODEL NAME
    model = genai.GenerativeModel("gemini-1.5-flash")

    response = model.generate_content(prompt)

    sql_query = (
        response.text.strip()
        .replace("```sql", "")
        .replace("```", "")
    )

    return sql_query


# -----------------------------------------------------
# 👇 4. LOAD MAIN TABLE FROM SQL SERVER
# -----------------------------------------------------
@st.cache_data
def load_data():
    df = pd.read_sql("SELECT * FROM branch_performance", engine)
    return df


# -----------------------------------------------------
# 👇 5. STREAMLIT DASHBOARD UI
# -----------------------------------------------------
st.set_page_config(page_title="Branch Performance Dashboard", layout="wide")
st.title("📍 Geo-Aware Branch Performance Analyzer")

df = load_data()


# KPI CARDS
col1, col2, col3 = st.columns(3)
col1.metric("Total Disbursal", f"₹{df['total_disbursal'].sum():,.2f}")
col2.metric("Total Overdue", f"₹{df['total_overdue'].sum():,.2f}")
col3.metric("Avg Overdue %", f"{df['overdue_percentage'].mean():.2f}%")

st.markdown("---")


# -----------------------------------------------------
# 👇 6. NATURAL LANGUAGE → SQL INPUT BOX
# -----------------------------------------------------
st.subheader("🤖 Ask Your Question (Natural Language → SQL Query)")

user_msg = st.text_input(
    "Example: 'Show branches in Karnataka with overdue > 10%'"
)

if user_msg:
    st.write("🔄 Generating SQL using Gemini...")

    sql_query = convert_nl_to_sql(user_msg)

    st.code(sql_query, language="sql")

    try:
        df_result = pd.read_sql(sql_query, engine)
        st.success("Query Successful!")
        st.dataframe(df_result)
    except Exception as e:
        st.error(f"❌ SQL Error: {e}")


# -----------------------------------------------------
# 👇 7. SHOW MAIN TABLE
# -----------------------------------------------------
st.subheader("📋 Branch Performance Table")
st.dataframe(df)


# -----------------------------------------------------
# 👇 8. BAR CHART — OVERDUE %
# -----------------------------------------------------
st.subheader("📊 Branch Overdue % (High to Low)")

df_sorted = df.sort_values(by="overdue_percentage", ascending=False)

fig_bar = px.bar(
    df_sorted,
    x="branch_name",
    y="overdue_percentage",
    color="overdue_percentage",
    labels={"overdue_percentage": "Overdue Percentage (%)"},
)

st.plotly_chart(fig_bar, use_container_width=True)
