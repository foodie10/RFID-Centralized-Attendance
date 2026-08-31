import os
import sqlite3
from pathlib import Path
import turso_serverless


# =========================================================
# PATHS
# =========================================================

BASE_DIR = Path(__file__).resolve().parent

OLD_DATABASE = BASE_DIR / "server" / "attendance.db"


# =========================================================
# TURSO CONNECTION
# =========================================================

TURSO_DATABASE_URL = os.getenv("TURSO_DATABASE_URL", "").strip()
TURSO_AUTH_TOKEN = os.getenv("TURSO_AUTH_TOKEN", "").strip()


# =========================================================
# VALIDATE CONFIGURATION
# =========================================================

if not TURSO_DATABASE_URL:
    raise RuntimeError(
        "TURSO_DATABASE_URL is not set."
    )

if not TURSO_AUTH_TOKEN:
    raise RuntimeError(
        "TURSO_AUTH_TOKEN is not set."
    )

if not OLD_DATABASE.exists():
    raise FileNotFoundError(
        f"Old SQLite database not found:\n{OLD_DATABASE}"
    )


# =========================================================
# CONNECT TO TURSO
# =========================================================

def get_turso():

    return turso_serverless.connect(
        TURSO_DATABASE_URL,
        auth_token=TURSO_AUTH_TOKEN
    )


# =========================================================
# CREATE TURSO TABLES
# =========================================================

def create_tables(conn):

    conn.execute("""
        CREATE TABLE IF NOT EXISTS students (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            roll_no TEXT UNIQUE NOT NULL,
            name TEXT NOT NULL,
            class_name TEXT,
            uid TEXT UNIQUE NOT NULL,
            username TEXT UNIQUE NOT NULL,
            password TEXT NOT NULL,
            created_at TEXT
        )
    """)

    conn.execute("""
        CREATE TABLE IF NOT EXISTS staff (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            staff_id TEXT UNIQUE NOT NULL,
            name TEXT NOT NULL,
            department TEXT,
            designation TEXT,
            uid TEXT UNIQUE NOT NULL,
            username TEXT UNIQUE NOT NULL,
            password TEXT NOT NULL,
            created_at TEXT
        )
    """)

    conn.commit()


# =========================================================
# MIGRATE STUDENTS
# =========================================================

def migrate_students(old_conn, turso_conn):

    rows = old_conn.execute("""
        SELECT
            roll_no,
            name,
            class_name,
            uid,
            username,
            password,
            created_at
        FROM students
        ORDER BY id
    """).fetchall()

    print()
    print(f"Students found: {len(rows)}")

    migrated = 0

    for row in rows:

        roll_no = row["roll_no"]
        name = row["name"]
        class_name = row["class_name"]
        uid = row["uid"]
        username = row["username"]
        password = row["password"]
        created_at = row["created_at"]

        try:

            existing = turso_conn.execute("""
                SELECT id
                FROM students
                WHERE username = ?
                   OR roll_no = ?
                   OR uid = ?
            """, (
                username,
                roll_no,
                uid
            )).fetchone()

            if existing:

                print(
                    f"Student already exists: {username} - skipped"
                )

                continue

            turso_conn.execute("""
                INSERT INTO students (
                    roll_no,
                    name,
                    class_name,
                    uid,
                    username,
                    password,
                    created_at
                )
                VALUES (?, ?, ?, ?, ?, ?, ?)
            """, (
                roll_no,
                name,
                class_name,
                uid,
                username,
                password,
                created_at
            ))

            turso_conn.commit()

            migrated += 1

            print(
                f"Student migrated: {username}"
            )

        except Exception as e:

            print(
                f"Student skipped: {username} | {e}"
            )

    return migrated


# =========================================================
# MIGRATE STAFF
# =========================================================

def migrate_staff(old_conn, turso_conn):

    rows = old_conn.execute("""
        SELECT
            staff_id,
            name,
            department,
            designation,
            uid,
            username,
            password,
            created_at
        FROM staff
        ORDER BY id
    """).fetchall()

    print()
    print(f"Staff found: {len(rows)}")

    migrated = 0

    for row in rows:

        staff_id = row["staff_id"]
        name = row["name"]
        department = row["department"]
        designation = row["designation"]
        uid = row["uid"]
        username = row["username"]
        password = row["password"]
        created_at = row["created_at"]

        try:

            existing = turso_conn.execute("""
                SELECT id
                FROM staff
                WHERE username = ?
                   OR staff_id = ?
                   OR uid = ?
            """, (
                username,
                staff_id,
                uid
            )).fetchone()

            if existing:

                print(
                    f"Staff already exists: {username} - skipped"
                )

                continue

            turso_conn.execute("""
                INSERT INTO staff (
                    staff_id,
                    name,
                    department,
                    designation,
                    uid,
                    username,
                    password,
                    created_at
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                staff_id,
                name,
                department,
                designation,
                uid,
                username,
                password,
                created_at
            ))

            turso_conn.commit()

            migrated += 1

            print(
                f"Staff migrated: {username}"
            )

        except Exception as e:

            print(
                f"Staff skipped: {username} | {e}"
            )

    return migrated


# =========================================================
# MAIN
# =========================================================

def main():

    print()
    print("========================================")
    print("RFID CAMPUS CONNECT USER MIGRATION")
    print("========================================")

    print()
    print("Old database:")
    print(OLD_DATABASE)

    print()
    print("Turso database:")
    print(TURSO_DATABASE_URL)

    # -----------------------------------------------------
    # OLD SQLITE
    # -----------------------------------------------------

    old_conn = sqlite3.connect(
        str(OLD_DATABASE)
    )

    old_conn.row_factory = sqlite3.Row

    # -----------------------------------------------------
    # TURSO
    # -----------------------------------------------------

    turso_conn = get_turso()

    try:

        # -------------------------------------------------
        # TEST TURSO
        # -------------------------------------------------

        test = turso_conn.execute(
            "SELECT 1"
        ).fetchone()

        print()
        print(
            "Turso connection: OK"
        )

        # -------------------------------------------------
        # CREATE TABLES
        # -------------------------------------------------

        create_tables(
            turso_conn
        )

        print(
            "Turso tables: OK"
        )

        # -------------------------------------------------
        # MIGRATE
        # -------------------------------------------------

        students_migrated = migrate_students(
            old_conn,
            turso_conn
        )

        staff_migrated = migrate_staff(
            old_conn,
            turso_conn
        )

        # -------------------------------------------------
        # FINAL COUNTS
        # -------------------------------------------------

        student_count = turso_conn.execute("""
            SELECT COUNT(*)
            FROM students
        """).fetchone()[0]

        staff_count = turso_conn.execute("""
            SELECT COUNT(*)
            FROM staff
        """).fetchone()[0]

        print()
        print("========================================")
        print("MIGRATION COMPLETED")
        print("========================================")
        print(
            f"Students migrated: {students_migrated}"
        )
        print(
            f"Staff migrated   : {staff_migrated}"
        )
        print()
        print(
            f"Total students in Turso: {student_count}"
        )
        print(
            f"Total staff in Turso   : {staff_count}"
        )
        print("========================================")

    finally:

        old_conn.close()
        turso_conn.close()


# =========================================================
# RUN
# =========================================================

if __name__ == "__main__":
    main()