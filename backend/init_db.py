import psycopg2
import time
import os

DB_HOST = os.getenv("DB_HOST", "localhost")
DB_PORT = os.getenv("DB_PORT", "5432")
DB_USER = os.getenv("DB_USER", "cats_user")
DB_PASSWORD = os.getenv("DB_PASSWORD", "cats_password")
DB_NAME = os.getenv("DB_NAME", "cats_db")

SCHEMA_SQL = """
-- Enums for state management
CREATE TYPE student_program AS ENUM ('Diploma', 'Degree');
CREATE TYPE progression_status AS ENUM ('Active', 'Deferred', 'Dropped');
CREATE TYPE site_level AS ENUM ('Junior', 'Senior');
CREATE TYPE site_status AS ENUM ('Active', 'Suspended', 'Inactive');
CREATE TYPE allocation_status AS ENUM ('Allocated', 'Completed', 'Missed', 'Orphaned_Pending_Reroute');
CREATE TYPE approval_status AS ENUM ('Approved', 'Rejected', 'Pending');

-- 1. Students Master Table
CREATE TABLE students (
    student_id VARCHAR(50) PRIMARY KEY,
    name VARCHAR(100) NOT NULL,
    program student_program NOT NULL,
    current_year INT NOT NULL,
    current_trimester INT NOT NULL,
    status progression_status DEFAULT 'Active',
    last_excel_sync TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- 2. Clinical Sites Master Table
CREATE TABLE clinical_sites (
    site_id SERIAL PRIMARY KEY,
    name VARCHAR(100) NOT NULL,
    capacity INT NOT NULL,
    priority INT NOT NULL, -- 1 = Primary, 2 = Secondary
    level site_level NOT NULL,
    status site_status DEFAULT 'Active',
    CONSTRAINT chk_capacity CHECK (capacity >= 0)
);

-- 3. Site Eligibility Rules Matrix
CREATE TABLE site_eligibility (
    rule_id SERIAL PRIMARY KEY,
    site_id INT REFERENCES clinical_sites(site_id) ON DELETE CASCADE,
    program student_program NOT NULL,
    year INT NOT NULL,
    trimester INT NOT NULL
);

-- 4. Unified Ledger: Tracking & Projections
CREATE TABLE clinical_ledger (
    ledger_id SERIAL PRIMARY KEY,
    student_id VARCHAR(50) REFERENCES students(student_id),
    site_id INT REFERENCES clinical_sites(site_id),
    year INT NOT NULL,
    trimester INT NOT NULL,
    status allocation_status DEFAULT 'Allocated',
    is_projection BOOLEAN DEFAULT FALSE,
    requires_approval BOOLEAN DEFAULT FALSE,
    approval_state approval_status DEFAULT 'Approved',
    co_ordinator_reason TEXT,
    co_ordinator_action TEXT,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Indexing for speed over thousands of historic checks
CREATE INDEX idx_ledger_lookup ON clinical_ledger (student_id, site_id);
CREATE INDEX idx_ledger_term ON clinical_ledger (year, trimester);
"""

def init_db():
    print("Connecting to database...")
    conn = None
    for i in range(10):
        try:
            conn = psycopg2.connect(
                host=DB_HOST,
                port=DB_PORT,
                user=DB_USER,
                password=DB_PASSWORD,
                dbname=DB_NAME
            )
            break
        except Exception as e:
            print(f"Waiting for database... ({i+1}/10)")
            time.sleep(2)

    if not conn:
        print("Could not connect to database.")
        return

    print("Connected! Initializing schema...")
    try:
        with conn.cursor() as cur:
            cur.execute(SCHEMA_SQL)
        conn.commit()
        print("Schema initialized successfully.")
    except Exception as e:
        print(f"Error initializing schema: {e}")
    finally:
        conn.close()

if __name__ == "__main__":
    init_db()
