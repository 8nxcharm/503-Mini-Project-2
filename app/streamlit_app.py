import re
import streamlit as st
import pandas as pd
import psycopg2
from dotenv import load_dotenv
from openai import OpenAI
import os
import bcrypt

load_dotenv()

OPENAI_API_KEY = st.secrets["OPENAI_API_KEY"]
HASHED_PASSWORD = st.secrets["HASHED_PASSWORD"].encode("utf-8")

# ----- YOUR NORMALIZED DATABASE SCHEMA -----
DATABASE_SCHEMA = """
Normalized E-Commerce Schema (used for AI SQL generation):

LOOKUP TABLES:
- Region(RegionID, Region)
- Country(CountryID, Country, RegionID → Region)

CATEGORY TABLE:
- ProductCategory(ProductCategoryID, ProductCategory, ProductCategoryDescription)

ENTITY TABLES:
- Customer(CustomerID, FirstName, LastName, Address, City, CountryID → Country)
- Product(ProductID, ProductName, ProductUnitPrice, ProductCategoryID → ProductCategory)

FACT TABLE:
- OrderDetail(
      OrderID,
      CustomerID → Customer,
      ProductID → Product,
      OrderDate (DATE),
      QuantityOrdered (INT)
  )

Useful joins:
Customer → Country → Region
Product → ProductCategory
OrderDetail → Customer + Product
"""

# ---------------- LOGIN --------------------

def login_screen():
    st.title("🔐 Secure Login")
    st.markdown("---")

    password = st.text_input("Password", type="password")

    if st.button("Login", type="primary"):
        if bcrypt.checkpw(password.encode(), HASHED_PASSWORD):
            st.session_state.logged_in = True
            st.success("Login successful!")
            st.rerun()
        else:
            st.error("Incorrect password")


def require_login():
    if "logged_in" not in st.session_state or not st.session_state.logged_in:
        login_screen()
        st.stop()

# --------------- DATABASE -------------------

@st.cache_resource
def get_db_connection():
    try:
        conn = psycopg2.connect(
            dbname=st.secrets["POSTGRES_DATABASE"],
            user=st.secrets["POSTGRES_USERNAME"],
            password=st.secrets["POSTGRES_PASSWORD"],
            host=st.secrets["POSTGRES_SERVER"].split(":")[0],
            port=st.secrets["POSTGRES_SERVER"].split(":")[1]
        )
        return conn
    except Exception as e:
        st.error(f"Database connection error: {e}")
        return None


def run_query(sql):
    conn = get_db_connection()
    try:
        return pd.read_sql_query(sql, conn)
    except Exception as e:
        st.error(f"Query error: {e}")
        return None

# -------------- OPENAI CLIENT --------------

client = OpenAI(api_key=OPENAI_API_KEY)

def extract_sql(text):
    cleaned = re.sub(r"^```sql\s*|\s*```$", "", text, flags=re.MULTILINE).strip()
    return cleaned


def generate_sql(user_question):
    prompt = f"""
You are an expert PostgreSQL assistant. Based on the normalized e-commerce schema below,
generate a clean SQL query (PostgreSQL syntax).

SCHEMA:
{DATABASE_SCHEMA}

User Question:
{user_question}

Requirements:
- Output ONLY SQL. No explanations.
- Include aliases (AS ...)
- Use JOINs correctly
- Add LIMIT 100 to large queries
- Use OrderDate (DATE type) correctly
- Default to grouping where needed

SQL:
"""

    response = client.chat.completions.create(
        model="gpt-4o-mini",
        messages=[{"role": "user", "content": prompt}],
    )

    content = response.choices[0].message.content
    return extract_sql(content)

# -------------- STREAMLIT UI ----------------

def main():
    require_login()

    st.title("🛒 AI-Powered SQL Assistant (OpenAI Version)")
    st.markdown("Ask a question and ChatGPT will generate SQL using your normalized schema.")

    # Two-column layout
    left, right = st.columns([3, 2])

    with left:
        st.subheader("Ask a question")
        question = st.text_area("Your question:", height=100)

        if st.button("Generate SQL", type="primary"):
            if question.strip():
                with st.spinner("Thinking..."):
                    st.session_state.generated_sql = generate_sql(question)
            else:
                st.warning("Please enter a question.")

        if "generated_sql" in st.session_state:
            st.subheader("Generated SQL")
            sql_edit = st.text_area("Edit before running:", value=st.session_state.generated_sql, height=200)

            if st.button("Run Query"):
                df = run_query(sql_edit)
                if df is not None:
                    st.subheader("Query Results")
                    st.dataframe(df)

    with right:
        st.subheader("Quick Snapshot: Revenue by Region")

        snapshot_sql = """
        SELECT r.Region,
               SUM(od.QuantityOrdered * p.ProductUnitPrice) AS revenue
        FROM OrderDetail od
        JOIN Customer c ON od.CustomerID = c.CustomerID
        JOIN Country co ON c.CountryID = co.CountryID
        JOIN Region r ON co.RegionID = r.RegionID
        JOIN Product p ON od.ProductID = p.ProductID
        GROUP BY r.Region
        ORDER BY revenue DESC
        LIMIT 10;
        """

        df = run_query(snapshot_sql)
        if df is not None:
            st.dataframe(df)

        st.markdown("---")
        st.caption("Powered by OpenAI ChatGPT")


if __name__ == "__main__":
    main()
