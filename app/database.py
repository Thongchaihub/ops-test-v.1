import sqlite3
from pathlib import Path

# ชี้ Path ไปที่ไฟล์ ops_test.db ที่อยู่ชั้นนอกสุดของโปรเจกต์
BASE_DIR = Path(__file__).resolve().parent.parent
DB_PATH = BASE_DIR / "ops_test.db"

def get_db():
    conn = sqlite3.connect(DB_PATH, check_same_thread=False)
    # แปลงผลลัพธ์แต่ละแถวให้เข้าถึงด้วยชื่อคอลัมน์ได้ (dict-like)
    conn.row_factory = sqlite3.Row
    # เปิดใช้งาน Foreign Key ทุกครั้งที่เชื่อมต่อ
    conn.execute("PRAGMA foreign_keys = ON;")
    try:
        yield conn
    finally:
        conn.close()