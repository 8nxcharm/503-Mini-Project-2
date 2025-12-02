# =========================================================
# FORCE PYTHON TO SEE THE PROJECT ROOT DIRECTORY
# =========================================================
import sys
import os

# Absolute path to THIS FILE
CURRENT_DIR = os.path.dirname(os.path.abspath(__file__))

# Absolute path to the PROJECT ROOT (one level up)
PROJECT_ROOT = os.path.dirname(CURRENT_DIR)

# Add PROJECT ROOT to Python import path
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

# =========================================================
# NOW THE IMPORT WILL WORK
# =========================================================
from app.utils import get_db_url
import psycopg2


def test_connection():
    print("Running Render DB connection test...")

    db_url = get_db_url()
    print("Using DB URL:", db_url)

    try:
        conn = psycopg2.connect(db_url)
        cur = conn.cursor()

        cur.execute("SELECT version();")
        version = cur.fetchone()
        print("Connection successful!")
        print("PostgreSQL version:", version)

        cur.close()
        conn.close()
        print("Connection closed.")
    except Exception as e:
        print("Connection failed:")
        print(e)


if __name__ == "__main__":
    test_connection()
