import sqlite3
import os
from contextlib import contextmanager

DB_PATH = os.getenv("DATABASE_PATH", "./gutbud.db")

def dict_factory(cursor, row):
    d = {}
    for idx, col in enumerate(cursor.description):
        d[col[0]] = row[idx]
    return d

def get_db_connection():
    # Convert sqlite:/// string if provided in env
    db_file = DB_PATH
    if db_file.startswith("sqlite:///"):
        db_file = db_file.replace("sqlite:///", "")
    
    # Ensure parent directory exists
    os.makedirs(os.path.dirname(os.path.abspath(db_file)), exist_ok=True)
    
    conn = sqlite3.connect(db_file, check_same_thread=False)
    conn.row_factory = dict_factory
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn

@contextmanager
def get_db():
    conn = get_db_connection()
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()

def init_db():
    with get_db() as conn:
        cursor = conn.cursor()
        
        # Table 1: raw logs
        cursor.execute("""
        CREATE TABLE IF NOT EXISTS logs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            timestamp DATETIME DEFAULT (datetime('now', 'localtime')),
            raw_text TEXT NOT NULL
        );
        """)
        
        # Table 2: parsed items per log
        cursor.execute("""
        CREATE TABLE IF NOT EXISTS parsed_items (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            log_id INTEGER NOT NULL REFERENCES logs(id) ON DELETE CASCADE,
            food_name TEXT NOT NULL,
            category TEXT NOT NULL CHECK(category IN ('plant', 'probiotic', 'upf', 'other')),
            sub_category TEXT,
            is_polyphenol_rich BOOLEAN DEFAULT 0,
            polyphenol_score INTEGER DEFAULT 0,
            is_upf BOOLEAN DEFAULT 0,
            upf_reasons TEXT,
            is_protein BOOLEAN DEFAULT 0,
            protein_type TEXT,
            created_at DATETIME DEFAULT (datetime('now', 'localtime'))
        );
        """)

        # Migration helper for existing DBs
        cursor.execute("PRAGMA table_info(parsed_items);")
        columns = [row["name"] for row in cursor.fetchall()]
        if "is_protein" not in columns:
            cursor.execute("ALTER TABLE parsed_items ADD COLUMN is_protein BOOLEAN DEFAULT 0;")
        if "protein_type" not in columns:
            cursor.execute("ALTER TABLE parsed_items ADD COLUMN protein_type TEXT;")

        # Table 3: fasting logs (gut rest tracking)
        cursor.execute("""
        CREATE TABLE IF NOT EXISTS fasting_logs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            date TEXT NOT NULL UNIQUE,
            fasting_hours REAL NOT NULL,
            is_achieved BOOLEAN DEFAULT 1,
            created_at DATETIME DEFAULT (datetime('now', 'localtime'))
        );
        """)

        cursor.execute("CREATE INDEX IF NOT EXISTS idx_logs_timestamp ON logs(timestamp);")
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_parsed_items_log_id ON parsed_items(log_id);")
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_parsed_items_category ON parsed_items(category);")
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_parsed_items_is_protein ON parsed_items(is_protein);")

