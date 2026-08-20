import sqlite3
from pathlib import Path

DB_PATH = Path(__file__).resolve().parent / 'attendance.db'


def get_connection():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    conn = get_connection()
    conn.execute('''
        CREATE TABLE IF NOT EXISTS students (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            student_id TEXT UNIQUE NOT NULL,
            name TEXT NOT NULL
        )
    ''')
    conn.execute('''
        CREATE TABLE IF NOT EXISTS attendance (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            student_id TEXT NOT NULL,
            room TEXT NOT NULL,
            timestamp DATETIME DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    conn.commit()
    conn.close()


def add_student(student_id, name):
    conn = get_connection()
    conn.execute('INSERT OR IGNORE INTO students (student_id, name) VALUES (?, ?)', (student_id, name))
    conn.commit()
    conn.close()


def get_students():
    conn = get_connection()
    students = conn.execute('SELECT * FROM students ORDER BY name').fetchall()
    conn.close()
    return students


def record_attendance(student_id, room):
    conn = get_connection()
    conn.execute('INSERT INTO attendance (student_id, room) VALUES (?, ?)', (student_id, room))
    conn.commit()
    conn.close()
