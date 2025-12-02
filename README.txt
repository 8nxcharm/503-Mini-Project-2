# 📦 **503 Mini Project 2 — Streamlit AI SQL Assistant + Normalized Render PostgreSQL Database**

This project demonstrates a full data engineering + data science workflow:

* Normalizing a dataset
* Building a PostgreSQL database hosted on **Render**
* Creating an ETL pipeline to populate the database
* Building a **password-protected Streamlit app**
* Integrating **ChatGPT SQL generation**
* Running live SQL queries against the Render database
* Demonstrating database access in a Jupyter Notebook
* Publishing a clean and secure GitHub repository

---

# 🗂 **Project Structure**

```
503-Mini-Project-2/
│
├── app/
│   ├── streamlit_app.py        # Streamlit UI + AI SQL Assistant
│   └── utils.py                # DB URL builder (with SSL)
│
├── etl/
│   └── populate_db.py          # Normalized ETL → Render PostgreSQL
│
├── data/
│   └── data.csv                # Source dataset
│
├── notebooks/
│   └── render_connection.ipynb # Notebook demo to connect & query DB
│
├── tests/
│   └── test_render_database.py # Script to verify database connection
│
├── .streamlit/
│   └── secrets.toml            # (NOT IN GITHUB – contains real secrets)
│
├── .gitignore
├── README.md                   # You're reading it!
└── requirements.txt
```

---

# 🧪 **Features & Requirements (All Completed)**

### ✔ **1. Render PostgreSQL Database (10 pts)**

* Database hosted on Render
* Fully normalized schema
* Populated using `etl/populate_db.py`

### ✔ **2. Notebook Connection Demo (10 pts)**

* `render_connection.ipynb` connects to Render DB
* Runs queries (e.g., Region, Customers, Revenue)

### ✔ **3. Streamlit App w/ Password Protection (10 pts)**

* Login screen using bcrypt hash
* Two-column layout
* Left: ChatGPT-driven SQL assistant
* Right: Revenue snapshot + query history

### ✔ **4. ChatGPT SQL Generator (10 pts)**

* Accepts natural language
* Converts to SQL
* Executes against Render PostgreSQL
* Displays formatted results

---

# ⚙️ **Setup Instructions (Local Development)**

## 1. Create a Virtual Environment

```bash
py -m venv .venv
.venv\Scripts\activate
```

## 2. Install Requirements

```bash
pip install -r requirements.txt
```

## 3. Add your `.env` file (NOT committed to GitHub)

Example:

```
POSTGRES_USERNAME=your_username
POSTGRES_PASSWORD=your_password
POSTGRES_SERVER=your_host:5432
POSTGRES_DATABASE=your_db
OPENAI_API_KEY=your_key
```

## 4. Add your `.streamlit/secrets.toml` file

Contains:

* OpenAI API key
* Bcrypt hashed password
* Render DB credentials

(Not included in GitHub)

## 5. Populate the Render Database

```bash
python etl/populate_db.py
```

## 6. Run Streamlit

```bash
streamlit run app/streamlit_app.py
```

---

# 📝 **Notebook Demo**

Open:

```
notebooks/render_connection.ipynb
```

Select kernel:

```
Python (.venv)
```

Run:

```python
from app.utils import get_db_url
import psycopg2, pandas as pd

conn = psycopg2.connect(get_db_url())
pd.read_sql("SELECT * FROM Region LIMIT 10", conn)
```

---

# 🔐 **Security**

The following files are excluded via `.gitignore`:

```
.env
.streamlit/secrets.toml
.venv/
```

These contain sensitive credentials and must **never** be committed.

A `sample.env` and `sample_secrets.toml` are provided to show expected structure without exposing secrets.

---

# 🚀 **Deployment**

To deploy Streamlit online:

* Deploy on **Render (Web Service)**
* Or deploy on **Streamlit Cloud**

Both require copying the environment variables from `.env` and `secrets.toml`.

---

# 🙌 **Credits**

Built by **Aidan Collins**, Fall 2025
Project for **EAS 503 – Mini Project 2**

---

# 🎉 END OF README


