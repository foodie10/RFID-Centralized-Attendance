from flask import (
    Flask,
    request,
    jsonify,
    render_template,
    session,
    redirect,
    send_file
)

import os
import smtplib
import threading
import time

from datetime import datetime, timedelta
from functools import wraps
from pathlib import Path
from email.message import EmailMessage

import turso_serverless

from server.excel_export import (
    export_excel,
    export_daily_year_excel
)


# =========================================================
# FLASK APPLICATION
# =========================================================

app = Flask(
    __name__,
    template_folder="templates",
    static_folder="static"
)

app.secret_key = os.getenv(
    "FLASK_SECRET_KEY",
    "RFID_CENTRALIZED_SECRET_2026"
)


# =========================================================
# PATH CONFIGURATION
# =========================================================

BASE_DIR = Path(__file__).resolve().parent

EXPORT_FOLDER = BASE_DIR / "exports"

EXPORT_FOLDER.mkdir(
    parents=True,
    exist_ok=True
)


# =========================================================
# TURSO CONFIGURATION
# =========================================================

TURSO_DATABASE_URL = os.getenv(
    "TURSO_DATABASE_URL",
    ""
).strip()

TURSO_AUTH_TOKEN = os.getenv(
    "TURSO_AUTH_TOKEN",
    ""
).strip()


if not TURSO_DATABASE_URL:
    raise RuntimeError(
        "TURSO_DATABASE_URL environment variable is not configured."
    )

if not TURSO_AUTH_TOKEN:
    raise RuntimeError(
        "TURSO_AUTH_TOKEN environment variable is not configured."
    )


# =========================================================
# YEAR OPTIONS
# =========================================================

YEAR_OPTIONS = [
    "2nd Year",
    "3rd Year",
    "Final Year",
    "Staff"
]


# =========================================================
# ROOM OPTIONS
# =========================================================

ROOM_OPTIONS = [
    f"ROOM_{room_number:02d}"
    for room_number in range(1, 13)
]


# =========================================================
# GMAIL CONFIGURATION
# =========================================================

GMAIL_SENDER = os.getenv(
    "GMAIL_SENDER",
    ""
).strip()

GMAIL_APP_PASSWORD = os.getenv(
    "GMAIL_APP_PASSWORD",
    ""
).strip()

GMAIL_RECIPIENT = os.getenv(
    "GMAIL_RECIPIENT",
    GMAIL_SENDER
).strip()


# =========================================================
# YEAR NORMALIZATION
# =========================================================

def normalize_year_group(value):

    if value is None:
        return "2nd Year"

    text = str(value).strip()

    if not text:
        return "2nd Year"

    normalized = text.lower()

    if "2nd" in normalized or "second" in normalized:
        return "2nd Year"

    if "3rd" in normalized or "third" in normalized:
        return "3rd Year"

    if (
        "final" in normalized
        or "4th" in normalized
        or "fourth" in normalized
    ):
        return "Final Year"

    if "staff" in normalized:
        return "Staff"

    return text


# =========================================================
# DATABASE CONNECTION
# =========================================================

def get_db():

    conn = turso_serverless.connect(
        TURSO_DATABASE_URL,
        auth_token=TURSO_AUTH_TOKEN
    )

    # =====================================================
    # IMPORTANT:
    # turso_serverless returns database rows as tuples.
    # The rest of this application accesses rows by column
    # name, for example user["id"] and row["status"].
    #
    # Convert tuple rows to dictionary-like rows without
    # changing the rest of the application.
    # =====================================================

    original_execute = conn.execute

    def execute_with_dict_rows(*args, **kwargs):

        result = original_execute(
            *args,
            **kwargs
        )

        return result

    conn.execute = execute_with_dict_rows

    return conn


# =========================================================
# DATABASE ROW HELPER
# =========================================================

def row_to_dict(row, columns):

    if row is None:
        return None

    if isinstance(row, dict):
        return row

    try:
        return dict(row)
    except Exception:
        pass

    return {
        columns[index]: row[index]
        for index in range(
            min(
                len(columns),
                len(row)
            )
        )
    }


# =========================================================
# DATE HELPERS
# =========================================================

def today_string():

    return datetime.now().strftime(
        "%Y-%m-%d"
    )


# =========================================================
# DATABASE INITIALIZATION
# =========================================================

def init_db():

    conn = get_db()

    try:

        # =================================================
        # STUDENTS
        # =================================================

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

        # =================================================
        # STAFF
        # =================================================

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

        # =================================================
        # LIVE ATTENDANCE
        # =================================================

        conn.execute("""
            CREATE TABLE IF NOT EXISTS attendance (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                room_id TEXT NOT NULL,
                uid TEXT NOT NULL,
                person_type TEXT NOT NULL,
                roll_no TEXT,
                staff_id TEXT,
                name TEXT NOT NULL,
                status TEXT NOT NULL,
                timestamp TEXT NOT NULL
            )
        """)

        # =================================================
        # HISTORICAL ATTENDANCE
        # =================================================

        conn.execute("""
            CREATE TABLE IF NOT EXISTS attendance_history (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                original_id INTEGER,
                report_date TEXT NOT NULL,
                room_id TEXT NOT NULL,
                uid TEXT NOT NULL,
                person_type TEXT NOT NULL,
                roll_no TEXT,
                staff_id TEXT,
                name TEXT NOT NULL,
                year_group TEXT,
                status TEXT NOT NULL,
                timestamp TEXT NOT NULL,
                archived_at TEXT NOT NULL
            )
        """)

        # =================================================
        # DAILY REPORT LOG
        # =================================================

        conn.execute("""
            CREATE TABLE IF NOT EXISTS daily_report_log (
                report_date TEXT PRIMARY KEY,
                status TEXT NOT NULL,
                sent_at TEXT,
                cleared_at TEXT
            )
        """)

        conn.commit()

        print("Turso database initialized successfully.")

    finally:

        conn.close()


# =========================================================
# LOGIN DECORATORS
# =========================================================

def student_required(function):

    @wraps(function)
    def wrapper(*args, **kwargs):

        if session.get("role") != "student":
            return redirect("/")

        return function(*args, **kwargs)

    return wrapper


def staff_required(function):

    @wraps(function)
    def wrapper(*args, **kwargs):

        if session.get("role") != "staff":
            return redirect("/")

        return function(*args, **kwargs)

    return wrapper


# =========================================================
# HOME
# =========================================================

@app.route("/")
def home():

    return render_template(
        "login.html"
    )


# =========================================================
# REGISTER PAGE
# =========================================================

@app.route("/register")
def register_page():

    return render_template(
        "register.html",
        year_options=YEAR_OPTIONS
    )


# =========================================================
# REGISTER USER
# =========================================================

@app.route("/api/register", methods=["POST"])
def register_user():

    data = request.get_json(
        silent=True
    )

    if not data:

        return jsonify({
            "success": False,
            "message": "Invalid request"
        }), 400

    person_type = str(
        data.get(
            "person_type",
            "student"
        )
    ).strip().lower()

    conn = get_db()

    try:

        # =================================================
        # STUDENT
        # =================================================

        if person_type == "student":

            roll_no = str(
                data.get(
                    "roll_no",
                    ""
                )
            ).strip()

            name = str(
                data.get(
                    "name",
                    ""
                )
            ).strip()

            year_group = normalize_year_group(
                data.get("year_group")
                or data.get("class_name")
                or "2nd Year"
            )

            uid = str(
                data.get(
                    "uid",
                    ""
                )
                or f"STU-{roll_no}"
            ).strip().upper()

            username = str(
                data.get(
                    "username",
                    ""
                )
                or f"stu{roll_no}"
            ).strip()

            password = str(
                data.get(
                    "password",
                    ""
                )
                or "student@123"
            ).strip()

            if not all([
                roll_no,
                name
            ]):

                return jsonify({
                    "success": False,
                    "message":
                        "Roll number and student name are required"
                }), 400

            existing = conn.execute("""
                SELECT id
                FROM students
                WHERE uid = ?
                   OR username = ?
                   OR roll_no = ?
            """, (
                uid,
                username,
                roll_no
            )).fetchone()

            if existing:

                return jsonify({
                    "success": False,
                    "message":
                        "Student with this roll number, username or RFID card already exists"
                }), 409

            conn.execute("""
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
                year_group,
                uid,
                username,
                password,
                datetime.now().strftime(
                    "%Y-%m-%d %H:%M:%S"
                )
            ))

            conn.commit()

            return jsonify({
                "success": True,
                "message":
                    "Student registered successfully",
                "role": "student"
            })


        # =================================================
        # STAFF
        # =================================================

        if person_type == "staff":

            staff_id = str(
                data.get(
                    "staff_id",
                    ""
                )
            ).strip()

            name = str(
                data.get(
                    "name",
                    ""
                )
            ).strip()

            department = str(
                data.get(
                    "department",
                    ""
                )
            ).strip() or "General"

            designation = str(
                data.get(
                    "designation",
                    ""
                )
            ).strip() or "Staff"

            uid = str(
                data.get(
                    "uid",
                    ""
                )
            ).strip().upper()

            username = str(
                data.get(
                    "username",
                    ""
                )
            ).strip()

            password = str(
                data.get(
                    "password",
                    ""
                )
            ).strip()

            if not all([
                staff_id,
                name,
                uid,
                username,
                password
            ]):

                return jsonify({
                    "success": False,
                    "message":
                        "Staff ID, name, RFID UID, username and password are required"
                }), 400

            existing = conn.execute("""
                SELECT id
                FROM staff
                WHERE uid = ?
                   OR username = ?
                   OR staff_id = ?
            """, (
                uid,
                username,
                staff_id
            )).fetchone()

            if existing:

                return jsonify({
                    "success": False,
                    "message":
                        "Staff with this ID, username or RFID card already exists"
                }), 409

            conn.execute("""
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
                datetime.now().strftime(
                    "%Y-%m-%d %H:%M:%S"
                )
            ))

            conn.commit()

            return jsonify({
                "success": True,
                "message":
                    "Staff registered successfully",
                "role": "staff"
            })


        return jsonify({
            "success": False,
            "message":
                "Person type must be student or staff"
        }), 400

    finally:

        conn.close()


# =========================================================
# UPDATE STUDENT
# =========================================================

@app.route(
    "/api/student/<int:student_id>/update",
    methods=["POST"]
)
@staff_required
def update_student(student_id):

    data = request.get_json(
        silent=True
    )

    if not data:

        return jsonify({
            "success": False,
            "message": "Invalid request"
        }), 400

    conn = get_db()

    try:

        name = str(
            data.get(
                "name",
                ""
            )
        ).strip()

        year_group = normalize_year_group(
            data.get("year_group")
            or data.get("class_name")
            or "2nd Year"
        )

        roll_no = str(
            data.get(
                "roll_no",
                ""
            )
        ).strip()

        uid = str(
            data.get(
                "uid",
                ""
            )
        ).strip().upper()

        if not all([
            name,
            roll_no,
            uid
        ]):

            return jsonify({
                "success": False,
                "message":
                    "Name, roll number and RFID number are required"
            }), 400

        existing = conn.execute("""
            SELECT id
            FROM students
            WHERE (uid = ? OR roll_no = ?)
              AND id != ?
        """, (
            uid,
            roll_no,
            student_id
        )).fetchone()

        if existing:

            return jsonify({
                "success": False,
                "message":
                    "Student with this roll number or RFID already exists"
            }), 409

        conn.execute("""
            UPDATE students
            SET name = ?,
                class_name = ?,
                roll_no = ?,
                uid = ?
            WHERE id = ?
        """, (
            name,
            year_group,
            roll_no,
            uid,
            student_id
        ))

        conn.commit()

        return jsonify({
            "success": True,
            "message":
                "Student updated successfully"
        })

    except Exception as e:

        return jsonify({
            "success": False,
            "message": str(e)
        }), 500

    finally:

        conn.close()


# =========================================================
# DELETE STUDENT
# =========================================================

@app.route(
    "/api/student/<int:student_id>/delete",
    methods=["POST"]
)
@staff_required
def delete_student(student_id):

    conn = get_db()

    try:

        conn.execute(
            "DELETE FROM students WHERE id = ?",
            (student_id,)
        )

        conn.commit()

        return jsonify({
            "success": True,
            "message":
                "Student deleted successfully"
        })

    except Exception as e:

        return jsonify({
            "success": False,
            "message": str(e)
        }), 500

    finally:

        conn.close()


# =========================================================
# LOGIN
# =========================================================

@app.route(
    "/login",
    methods=["POST"]
)
def login():

    data = request.get_json(
        silent=True
    )

    if not data:

        return jsonify({
            "success": False,
            "message": "Invalid request"
        }), 400

    username = str(
        data.get(
            "username",
            ""
        )
    ).strip()

    password = data.get(
        "password",
        ""
    )

    role = str(
        data.get(
            "role",
            ""
        )
    ).lower()

    conn = get_db()

    try:

        if role == "student":

            user = conn.execute("""
                SELECT
                    id,
                    roll_no,
                    name,
                    class_name,
                    uid,
                    username,
                    password,
                    created_at
                FROM students
                WHERE username = ?
                  AND password = ?
            """, (
                username,
                password
            )).fetchone()

            if not user:

                return jsonify({
                    "success": False,
                    "message":
                        "Invalid student login"
                }), 401

            # Turso returns tuples.
            # ID is the first column in this SELECT.
            user_id = user[0]

            # Username is the sixth column.
            user_username = user[5]

            session.clear()

            session["role"] = "student"
            session["user_id"] = user_id
            session["username"] = user_username

            return jsonify({
                "success": True,
                "redirect":
                    "/student/dashboard"
            })


        if role == "staff":

            user = conn.execute("""
                SELECT
                    id,
                    staff_id,
                    name,
                    department,
                    designation,
                    uid,
                    username,
                    password,
                    created_at
                FROM staff
                WHERE username = ?
                  AND password = ?
            """, (
                username,
                password
            )).fetchone()

            if not user:

                return jsonify({
                    "success": False,
                    "message":
                        "Invalid staff login"
                }), 401

            # Turso returns tuples.
            # ID is the first column.
            user_id = user[0]

            # Username is the seventh column.
            user_username = user[6]

            session.clear()

            session["role"] = "staff"
            session["user_id"] = user_id
            session["username"] = user_username

            return jsonify({
                "success": True,
                "redirect":
                    "/staff/dashboard"
            })


        return jsonify({
            "success": False,
            "message":
                "Invalid role"
        }), 400

    finally:

        conn.close()


# =========================================================
# LOGOUT
# =========================================================

@app.route("/logout")
def logout():

    session.clear()

    return redirect("/")


# =========================================================
# STUDENT DASHBOARD
# =========================================================

@app.route("/student/dashboard")
@student_required
def student_dashboard():

    return render_template(
        "student_dashboard.html"
    )


# =========================================================
# STAFF DASHBOARD
# =========================================================

@app.route("/staff/dashboard")
@staff_required
def staff_dashboard():

    conn = get_db()

    try:

        staff_member = conn.execute("""
            SELECT
                name,
                username
            FROM staff
            WHERE username = ?
        """, (
            session.get("username"),
        )).fetchone()

        if staff_member:
            staff_name = staff_member[0]
        else:
            staff_name = "Staff"

    finally:

        conn.close()

    return render_template(
        "staff_dashboard.html",
        staff_name=staff_name
    )


# =========================================================
# STAFF LOCATION
# =========================================================

@app.route("/api/staff/location")
@student_required
def staff_location():

    conn = get_db()

    try:

        staff_members = conn.execute("""
            SELECT
                s.staff_id,
                s.name,
                s.department,
                s.designation,
                a.room_id,
                a.status,
                a.timestamp
            FROM staff s
            LEFT JOIN attendance a
            ON a.id = (
                SELECT id
                FROM attendance
                WHERE uid = s.uid
                  AND person_type = 'STAFF'
                ORDER BY id DESC
                LIMIT 1
            )
            ORDER BY s.name
        """).fetchall()

    finally:

        conn.close()

    result = []

    for staff in staff_members:

        available = (
            staff[5] == "IN"
        )

        result.append({
            "staff_id":
                staff[0],

            "name":
                staff[1],

            "department":
                staff[2],

            "designation":
                staff[3],

            "room":
                staff[4]
                if staff[4]
                else "Not Available",

            "available":
                available,

            "status":
                "AVAILABLE"
                if available
                else "NOT AVAILABLE",

            "last_scan":
                staff[6]
                if staff[6]
                else "No scan recorded"
        })

    return jsonify(result)


# =========================================================
# STUDENT LOCATION
# =========================================================

@app.route("/api/student/location")
@staff_required
def student_location():

    conn = get_db()

    try:

        students = conn.execute("""
            SELECT
                s.id,
                s.roll_no,
                s.name,
                s.class_name,
                s.uid,
                s.username,
                a.room_id,
                a.status,
                a.timestamp
            FROM students s
            LEFT JOIN attendance a
            ON a.id = (
                SELECT id
                FROM attendance
                WHERE uid = s.uid
                  AND person_type = 'STUDENT'
                ORDER BY id DESC
                LIMIT 1
            )
            ORDER BY s.class_name, s.roll_no
        """).fetchall()

    finally:

        conn.close()

    result = []

    for student in students:

        result.append({
            "id":
                student[0],

            "roll_no":
                student[1],

            "name":
                student[2],

            "year_group":
                normalize_year_group(
                    student[3]
                ),

            "class_name":
                student[3]
                if student[3]
                else "2nd Year",

            "uid":
                student[4],

            "username":
                student[5],

            "room":
                student[6]
                if student[6]
                else "Not Available",

            "status":
                student[7]
                if student[7]
                else "OUT",

            "timestamp":
                student[8]
                if student[8]
                else "No scan"
        })

    return jsonify(result)


# =========================================================
# YEAR SUMMARY
# =========================================================

@app.route("/api/year-summary")
@staff_required
def year_summary():

    conn = get_db()

    summary = []

    try:

        for year in YEAR_OPTIONS:

            if year == "Staff":
                continue

            row = conn.execute("""
                SELECT
                    COUNT(*) AS total_scanned,
                    SUM(
                        CASE
                            WHEN status = 'IN'
                            THEN 1
                            ELSE 0
                        END
                    ) AS present_count,
                    SUM(
                        CASE
                            WHEN status = 'OUT'
                            THEN 1
                            ELSE 0
                        END
                    ) AS absent_count
                FROM attendance a
                INNER JOIN students s
                    ON s.uid = a.uid
                WHERE a.person_type = 'STUDENT'
                  AND substr(a.timestamp, 1, 10) = ?
                  AND s.class_name = ?
            """, (
                today_string(),
                year
            )).fetchone()

            total = row[0] or 0
            present = row[1] or 0
            absent = row[2] or 0

            summary.append({
                "year_group":
                    year,

                "total_students":
                    total,

                "present_students":
                    present,

                "absent_students":
                    absent,

                "total_scanned":
                    total,

                "present":
                    present,

                "absent":
                    absent
            })

    finally:

        conn.close()

    return jsonify(summary)


# =========================================================
# ROOM SUMMARY
# =========================================================

@app.route("/api/room-summary")
@staff_required
def room_summary():

    conn = get_db()

    try:

        rows = conn.execute("""
            SELECT
                room_id,
                COUNT(*) AS total_scans,
                SUM(
                    CASE
                        WHEN person_type = 'STUDENT'
                        THEN 1
                        ELSE 0
                    END
                ) AS student_scans,
                SUM(
                    CASE
                        WHEN person_type = 'STAFF'
                        THEN 1
                        ELSE 0
                    END
                ) AS staff_scans
            FROM attendance
            WHERE substr(timestamp, 1, 10) = ?
            GROUP BY room_id
            ORDER BY room_id
        """, (
            today_string(),
        )).fetchall()

    finally:

        conn.close()

    summary = []

    for row in rows:

        summary.append({
            "room_id":
                row[0],

            "total_scans":
                row[1],

            "student_scans":
                row[2] or 0,

            "staff_scans":
                row[3] or 0
        })

    for room in ROOM_OPTIONS:

        if not any(
            item["room_id"] == room
            for item in summary
        ):

            summary.append({
                "room_id":
                    room,

                "total_scans":
                    0,

                "student_scans":
                    0,

                "staff_scans":
                    0
            })

    summary.sort(
        key=lambda item:
            item["room_id"]
    )

    return jsonify(summary)


# =========================================================
# ATTENDANCE DETAILS
# =========================================================

@app.route("/api/attendance/details")
@staff_required
def attendance_details():

    selected_year = request.args.get(
        "year",
        ""
    ).strip()

    conn = get_db()

    try:

        query = """
            SELECT
                a.name,
                a.roll_no,
                a.room_id,
                a.status,
                a.timestamp,
                s.class_name,
                s.uid
            FROM attendance a
            INNER JOIN students s
                ON s.uid = a.uid
            WHERE a.person_type = 'STUDENT'
              AND substr(a.timestamp, 1, 10) = ?
        """

        params = [
            today_string()
        ]

        if selected_year:

            selected_year = normalize_year_group(
                selected_year
            )

            query += """
                AND s.class_name = ?
            """

            params.append(
                selected_year
            )

        query += """
            ORDER BY a.timestamp DESC
        """

        rows = conn.execute(
            query,
            params
        ).fetchall()

    finally:

        conn.close()

    result = []

    for row in rows:

        result.append({
            "name":
                row[0],

            "year_group":
                normalize_year_group(
                    row[5]
                ),

            "roll_no":
                row[1],

            "room_id":
                row[2],

            "status":
                row[3],

            "present":
                row[3] == "IN",

            "attendance_label":
                "Present"
                if row[3] == "IN"
                else "Absent",

            "timestamp":
                row[4]
        })

    return jsonify(result)


# =========================================================
# ROOM DETAILS
# =========================================================

@app.route("/api/room/<room_id>/details")
@staff_required
def room_details(room_id):

    room_key = str(
        room_id
    ).strip().upper()

    if room_key not in ROOM_OPTIONS:

        return jsonify({
            "success": False,
            "message": "Invalid room"
        }), 400

    conn = get_db()

    try:

        rows = conn.execute("""
            SELECT
                a.name,
                a.roll_no,
                a.status,
                a.timestamp,
                s.class_name
            FROM attendance a
            LEFT JOIN students s
                ON s.uid = a.uid
            WHERE a.person_type = 'STUDENT'
              AND a.room_id = ?
              AND substr(a.timestamp, 1, 10) = ?
            ORDER BY a.timestamp DESC
        """, (
            room_key,
            today_string()
        )).fetchall()

    finally:

        conn.close()

    result = []

    for row in rows:

        result.append({
            "name":
                row[0],

            "year_group":
                normalize_year_group(
                    row[4]
                ),

            "roll_no":
                row[1],

            "status":
                row[2],

            "attendance_label":
                "Present"
                if row[2] == "IN"
                else "Absent",

            "timestamp":
                row[3]
        })

    return jsonify(result)


# =========================================================
# RFID SCAN
# =========================================================

@app.route(
    "/api/scan",
    methods=["POST", "OPTIONS"]
)
def scan():

    if request.method == "OPTIONS":

        response = jsonify({
            "success": True
        })

        response.headers.add(
            "Access-Control-Allow-Origin",
            "*"
        )

        response.headers.add(
            "Access-Control-Allow-Methods",
            "POST, OPTIONS"
        )

        response.headers.add(
            "Access-Control-Allow-Headers",
            "Content-Type"
        )

        return response, 200

    data = request.get_json(
        silent=True
    )

    if not data:

        return jsonify({
            "success": False,
            "message":
                "Invalid JSON request"
        }), 400

    room_id = str(
        data.get(
            "room_id",
            ""
        )
    ).strip().upper()

    uid = str(
        data.get(
            "uid",
            ""
        )
    ).strip().upper()

    print()
    print("========================================")
    print("RFID SCAN RECEIVED")
    print("Room :", room_id)
    print("UID  :", uid)
    print("========================================")

    if not room_id or not uid:

        return jsonify({
            "success": False,
            "message":
                "Invalid RFID request"
        }), 400

    conn = get_db()

    try:

        student = conn.execute("""
            SELECT *
            FROM students
            WHERE uid = ?
        """, (
            uid,
        )).fetchone()

        if student:

            person_type = "STUDENT"
            name = student[2]
            roll_no = student[1]
            staff_id = None

        else:

            staff = conn.execute("""
                SELECT *
                FROM staff
                WHERE uid = ?
            """, (
                uid,
            )).fetchone()

            if staff:

                person_type = "STAFF"
                name = staff[2]
                roll_no = None
                staff_id = staff[1]

            else:

                print(
                    "UNKNOWN RFID CARD"
                )

                return jsonify({
                    "success": False,
                    "message":
                        "UNKNOWN CARD"
                }), 404

        timestamp = datetime.now().strftime(
            "%Y-%m-%d %H:%M:%S"
        )

        current_date = timestamp[:10]

        # =================================================
        # STUDENT
        # =================================================

        if person_type == "STUDENT":

            existing = conn.execute("""
                SELECT *
                FROM attendance
                WHERE uid = ?
                  AND person_type = 'STUDENT'
                  AND substr(timestamp, 1, 10) = ?
                ORDER BY id DESC
                LIMIT 1
            """, (
                uid,
                current_date
            )).fetchone()

            if not existing:

                status = "IN"

                conn.execute("""
                    INSERT INTO attendance (
                        room_id,
                        uid,
                        person_type,
                        roll_no,
                        staff_id,
                        name,
                        status,
                        timestamp
                    )
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """, (
                    room_id,
                    uid,
                    person_type,
                    roll_no,
                    staff_id,
                    name,
                    status,
                    timestamp
                ))

            else:

                status = (
                    "OUT"
                    if existing[7] == "IN"
                    else "IN"
                )

                conn.execute("""
                    UPDATE attendance
                    SET room_id = ?,
                        name = ?,
                        status = ?,
                        timestamp = ?
                    WHERE id = ?
                """, (
                    room_id,
                    name,
                    status,
                    timestamp,
                    existing[0]
                ))

        # =================================================
        # STAFF
        # =================================================

        else:

            last = conn.execute("""
                SELECT status
                FROM attendance
                WHERE uid = ?
                  AND person_type = 'STAFF'
                ORDER BY id DESC
                LIMIT 1
            """, (
                uid,
            )).fetchone()

            if last and last[0] == "IN":

                status = "OUT"

            else:

                status = "IN"

            conn.execute("""
                INSERT INTO attendance (
                    room_id,
                    uid,
                    person_type,
                    roll_no,
                    staff_id,
                    name,
                    status,
                    timestamp
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                room_id,
                uid,
                person_type,
                roll_no,
                staff_id,
                name,
                status,
                timestamp
            ))

        conn.commit()

        print(
            f"{name} -> {status} -> {room_id}"
        )

        return jsonify({
            "success": True,

            "message":
                f"{name} {status}",

            "name":
                name,

            "type":
                person_type,

            "status":
                status,

            "room":
                room_id,

            "timestamp":
                timestamp
        })

    except Exception as e:

        try:
            conn.rollback()
        except Exception:
            pass

        print(
            "SCAN ERROR:",
            e
        )

        return jsonify({
            "success": False,
            "message":
                str(e)
        }), 500

    finally:

        conn.close()


# =========================================================
# ATTENDANCE API
# =========================================================

@app.route("/api/attendance")
def api_attendance():

    conn = get_db()

    try:

        rows = conn.execute("""
            SELECT
                room_id,
                uid,
                person_type,
                roll_no,
                staff_id,
                name,
                status,
                timestamp
            FROM attendance
            WHERE substr(timestamp, 1, 10) = ?
            ORDER BY timestamp DESC
        """, (
            today_string(),
        )).fetchall()

    finally:

        conn.close()

    return jsonify([
        {
            "room_id": row[0],
            "uid": row[1],
            "person_type": row[2],
            "roll_no": row[3],
            "staff_id": row[4],
            "name": row[5],
            "status": row[6],
            "timestamp": row[7]
        }
        for row in rows
    ])


# =========================================================
# HISTORICAL ATTENDANCE
# =========================================================

@app.route("/api/history/attendance")
@staff_required
def history_attendance():

    report_date = request.args.get(
        "date",
        ""
    ).strip()

    year = request.args.get(
        "year",
        ""
    ).strip()

    if not report_date:

        report_date = (
            datetime.now() - timedelta(days=1)
        ).strftime("%Y-%m-%d")

    conn = get_db()

    try:

        query = """
            SELECT *
            FROM attendance_history
            WHERE report_date = ?
              AND person_type = 'STUDENT'
        """

        params = [
            report_date
        ]

        if year:

            year = normalize_year_group(
                year
            )

            query += """
                AND year_group = ?
            """

            params.append(
                year
            )

        query += """
            ORDER BY timestamp DESC
        """

        rows = conn.execute(
            query,
            params
        ).fetchall()

    finally:

        conn.close()

    result = []

    for row in rows:

        result.append({
            "id": row[0],
            "original_id": row[1],
            "report_date": row[2],
            "room_id": row[3],
            "uid": row[4],
            "person_type": row[5],
            "roll_no": row[6],
            "staff_id": row[7],
            "name": row[8],
            "year_group": row[9],
            "status": row[10],
            "timestamp": row[11],
            "archived_at": row[12]
        })

    return jsonify(result)


# =========================================================
# SEND EMAIL
# =========================================================

def send_daily_email(
    report_date,
    file_paths
):

    if not GMAIL_SENDER:

        raise RuntimeError(
            "GMAIL_SENDER is not configured"
        )

    if not GMAIL_APP_PASSWORD:

        raise RuntimeError(
            "GMAIL_APP_PASSWORD is not configured"
        )

    if not GMAIL_RECIPIENT:

        raise RuntimeError(
            "GMAIL_RECIPIENT is not configured"
        )

    message = EmailMessage()

    message["Subject"] = (
        f"RFID Attendance Report - {report_date}"
    )

    message["From"] = GMAIL_SENDER

    message["To"] = GMAIL_RECIPIENT

    message.set_content(
        f"""
RFID CAMPUS CONNECT
Daily Attendance Report

Date:
{report_date}

Attached are the attendance reports for:

1. 2nd Year
2. 3rd Year
3. Final Year

This is an automatically generated email.
"""
    )

    for file_path in file_paths:

        with open(
            file_path,
            "rb"
        ) as file:

            data = file.read()

        filename = Path(
            file_path
        ).name

        message.add_attachment(
            data,
            maintype="application",
            subtype=(
                "vnd.openxmlformats-officedocument"
                ".spreadsheetml.sheet"
            ),
            filename=filename
        )

    with smtplib.SMTP_SSL(
        "smtp.gmail.com",
        465,
        timeout=30
    ) as smtp:

        smtp.login(
            GMAIL_SENDER,
            GMAIL_APP_PASSWORD
        )

        smtp.send_message(
            message
        )


# =========================================================
# ARCHIVE TODAY'S LIVE ATTENDANCE
# =========================================================

def archive_today():

    report_date = today_string()

    conn = get_db()

    try:

        rows = conn.execute("""
            SELECT *
            FROM attendance
            WHERE substr(timestamp, 1, 10) = ?
        """, (
            report_date,
        )).fetchall()

        archived_at = datetime.now().strftime(
            "%Y-%m-%d %H:%M:%S"
        )

        for row in rows:

            year_group = None

            if row[3] == "STUDENT":

                student = conn.execute("""
                    SELECT class_name
                    FROM students
                    WHERE uid = ?
                """, (
                    row[1],
                )).fetchone()

                if student:

                    year_group = normalize_year_group(
                        student[0]
                    )

            conn.execute("""
                INSERT INTO attendance_history (
                    original_id,
                    report_date,
                    room_id,
                    uid,
                    person_type,
                    roll_no,
                    staff_id,
                    name,
                    year_group,
                    status,
                    timestamp,
                    archived_at
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                row[0],
                report_date,
                row[1],
                row[2],
                row[3],
                row[4],
                row[5],
                row[6],
                year_group,
                row[7],
                row[8],
                archived_at
            ))

        conn.commit()

        return len(rows)

    except Exception:

        try:
            conn.rollback()
        except Exception:
            pass

        raise

    finally:

        conn.close()


# =========================================================
# CLEAR TODAY'S LIVE ATTENDANCE
# =========================================================

def clear_today_attendance():

    report_date = today_string()

    conn = get_db()

    try:

        conn.execute("""
            DELETE FROM attendance
            WHERE substr(timestamp, 1, 10) = ?
        """, (
            report_date,
        ))

        conn.commit()

    finally:

        conn.close()


# =========================================================
# DAILY REPORT
# =========================================================

def process_daily_report():

    report_date = today_string()

    conn = get_db()

    try:

        already_done = conn.execute("""
            SELECT *
            FROM daily_report_log
            WHERE report_date = ?
              AND status = 'COMPLETED'
        """, (
            report_date,
        )).fetchone()

    finally:

        conn.close()

    if already_done:
        return

    print()
    print("==============================================")
    print("6 PM ATTENDANCE REPORT STARTED")
    print("DATE:", report_date)
    print("==============================================")


    # =====================================================
    # GENERATE THREE EXCEL FILES
    # =====================================================

    file_paths = []

    for year in [
        "2nd Year",
        "3rd Year",
        "Final Year"
    ]:

        file_path = export_daily_year_excel(
            year,
            report_date
        )

        file_paths.append(
            file_path
        )


    # =====================================================
    # SEND EMAIL
    # =====================================================

    try:

        send_daily_email(
            report_date,
            file_paths
        )

        print(
            "EMAIL SENT SUCCESSFULLY"
        )

    except Exception as e:

        print(
            "EMAIL FAILED:",
            e
        )

        print(
            "Attendance will NOT be cleared."
        )

        return


    # =====================================================
    # ARCHIVE
    # =====================================================

    try:

        archived_count = archive_today()

        print(
            "ARCHIVED RECORDS:",
            archived_count
        )

    except Exception as e:

        print(
            "ARCHIVE ERROR:",
            e
        )

        return


    # =====================================================
    # CLEAR
    # =====================================================

    try:

        clear_today_attendance()

        print(
            "TODAY'S LIVE ATTENDANCE CLEARED"
        )

    except Exception as e:

        print(
            "CLEAR ERROR:",
            e
        )

        return


    # =====================================================
    # REPORT LOG
    # =====================================================

    conn = get_db()

    try:

        now = datetime.now().strftime(
            "%Y-%m-%d %H:%M:%S"
        )

        conn.execute("""
            INSERT OR REPLACE INTO daily_report_log (
                report_date,
                status,
                sent_at,
                cleared_at
            )
            VALUES (?, ?, ?, ?)
        """, (
            report_date,
            "COMPLETED",
            now,
            now
        ))

        conn.commit()

    finally:

        conn.close()

    print("==============================================")
    print("6 PM REPORT COMPLETED")
    print("==============================================")


# =========================================================
# SCHEDULER
# =========================================================

def daily_scheduler():

    print(
        "6 PM attendance scheduler started."
    )

    while True:

        try:

            now = datetime.now()

            if now.hour >= 18:

                process_daily_report()

                time.sleep(60)

            else:

                time.sleep(30)

        except Exception as e:

            print(
                "SCHEDULER ERROR:",
                e
            )

            time.sleep(60)


# =========================================================
# MANUAL REPORT TEST
# =========================================================

@app.route(
    "/api/admin/process-report",
    methods=["POST"]
)
@staff_required
def manual_process_report():

    try:

        process_daily_report()

        return jsonify({
            "success": True,
            "message":
                "Daily report processing completed. Check server console and Gmail."
        })

    except Exception as e:

        return jsonify({
            "success": False,
            "message": str(e)
        }), 500


# =========================================================
# EXPORT CURRENT ATTENDANCE
# =========================================================

@app.route("/export")
@staff_required
def export():

    filepath = export_excel()

    return send_file(
        filepath,
        as_attachment=True
    )


# =========================================================
# EXPORT ROOM
# =========================================================

@app.route("/export/<room_id>")
@staff_required
def export_room(room_id):

    room_key = str(
        room_id
    ).strip().upper()

    if room_key not in ROOM_OPTIONS:

        return jsonify({
            "success": False,
            "message":
                "Invalid room"
        }), 400

    filepath = export_excel(
        room_id=room_key
    )

    return send_file(
        filepath,
        as_attachment=True
    )


# =========================================================
# DATABASE INITIALIZATION
# =========================================================

init_db()


# =========================================================
# START SCHEDULER
# =========================================================

scheduler_thread = threading.Thread(
    target=daily_scheduler,
    daemon=True
)

scheduler_thread.start()


# =========================================================
# START SERVER
# =========================================================

if __name__ == "__main__":

    print()
    print("============================================")
    print("     RFID CAMPUS CONNECT SERVER")
    print("============================================")
    print(
        "Turso DB :",
        TURSO_DATABASE_URL
    )
    print(
        "Server   : http://0.0.0.0:5000"
    )
    print(
        "Local    : http://127.0.0.1:5000"
    )
    print("============================================")
    print()

    app.run(
        host="0.0.0.0",
        port=5000,
        debug=True,
        use_reloader=False
    )