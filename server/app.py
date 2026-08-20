from flask import (
    Flask,
    request,
    jsonify,
    render_template,
    session,
    redirect,
    send_file
)

import sqlite3
from datetime import datetime
from functools import wraps
from pathlib import Path

from server.excel_export import export_excel


# =========================================================
# FLASK APPLICATION
# =========================================================

app = Flask(
    __name__,
    template_folder="templates",
    static_folder="static"
)

app.secret_key = "RFID_CENTRALIZED_SECRET_2026"

# =========================================================
# PATH CONFIGURATION
# =========================================================

BASE_DIR = Path(__file__).resolve().parent

DATABASE = BASE_DIR / "attendance.db"

YEAR_OPTIONS = [
    "2nd Year",
    "3rd Year",
    "Final Year",
    "Staff"
]

ROOM_OPTIONS = [
    f"ROOM_{room_number:02d}"
    for room_number in range(1, 13)
]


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

    if "final" in normalized or "4th" in normalized or "fourth" in normalized:
        return "Final Year"

    if "staff" in normalized:
        return "Staff"

    return text


# =========================================================
# DATABASE CONNECTION
# =========================================================

def get_db():

    conn = sqlite3.connect(
        str(DATABASE),
        timeout=10
    )

    conn.row_factory = sqlite3.Row

    return conn


# =========================================================
# DATABASE INITIALIZATION
# =========================================================

def init_db():

    conn = get_db()

    cursor = conn.cursor()

    # =====================================================
    # STUDENTS TABLE
    # =====================================================

    cursor.execute("""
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

    # =====================================================
    # STAFF TABLE
    # =====================================================

    cursor.execute("""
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

    # =====================================================
    # ATTENDANCE TABLE
    # =====================================================

    cursor.execute("""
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

    try:
        cursor.execute("SELECT class_name FROM students LIMIT 1")
    except sqlite3.OperationalError:
        pass

    conn.commit()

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
# HOME / LOGIN PAGE
# =========================================================

@app.route("/")
def home():

    return render_template(
        "login.html"
    )


# =========================================================
# STUDENT / STAFF REGISTRATION PAGE
# =========================================================

@app.route("/register")
def register_page():

    return render_template(
        "register.html",
        year_options=YEAR_OPTIONS
    )


# =========================================================
# REGISTER CARD TO DATABASE
# =========================================================

@app.route("/api/register", methods=["POST"])
def register_user():

    data = request.get_json(silent=True)

    if not data:

        return jsonify({
            "success": False,
            "message": "Invalid request"
        }), 400

    person_type = str(
        data.get("person_type", "student")
    ).strip().lower()

    conn = get_db()

    try:

        if person_type == "student":

            roll_no = str(data.get("roll_no", "")).strip()
            name = str(data.get("name", "")).strip()
            year_group = normalize_year_group(
                data.get("year_group") or data.get("class_name") or "2nd Year"
            )
            uid = str(data.get("uid", "") or f"STU-{roll_no}").strip().upper()
            username = str(data.get("username", "") or f"stu{roll_no}").strip()
            password = str(data.get("password", "") or "student@123").strip()

            if not all([roll_no, name]):
                return jsonify({
                    "success": False,
                    "message": "Roll number and student name are required"
                }), 400

            existing = conn.execute("SELECT id FROM students WHERE uid = ? OR username = ? OR roll_no = ?",
                                   (uid, username, roll_no)).fetchone()
            if existing:
                return jsonify({
                    "success": False,
                    "message": "Student with this roll number, username or RFID card already exists"
                }), 409

            conn.execute("""
                INSERT INTO students (roll_no, name, class_name, uid, username, password, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?)
            """, (roll_no, name, year_group, uid, username, password, datetime.now().strftime("%Y-%m-%d %H:%M:%S")))
            conn.commit()

            return jsonify({
                "success": True,
                "message": "Student registered successfully",
                "role": "student"
            })

        if person_type == "staff":

            staff_id = str(data.get("staff_id", "")).strip()
            name = str(data.get("name", "")).strip()
            department = str(data.get("department", "")).strip() or "General"
            designation = str(data.get("designation", "")).strip() or "Staff"
            uid = str(data.get("uid", "")).strip().upper()
            username = str(data.get("username", "")).strip()
            password = str(data.get("password", "")).strip()

            if not all([staff_id, name, uid, username, password]):
                return jsonify({
                    "success": False,
                    "message": "Staff ID, name, RFID UID, username and password are required"
                }), 400

            existing = conn.execute("SELECT id FROM staff WHERE uid = ? OR username = ? OR staff_id = ?",
                                   (uid, username, staff_id)).fetchone()
            if existing:
                return jsonify({
                    "success": False,
                    "message": "Staff with this ID, username or RFID card already exists"
                }), 409

            conn.execute("""
                INSERT INTO staff (staff_id, name, department, designation, uid, username, password, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """, (staff_id, name, department, designation, uid, username, password, datetime.now().strftime("%Y-%m-%d %H:%M:%S")))
            conn.commit()

            return jsonify({
                "success": True,
                "message": "Staff registered successfully",
                "role": "staff"
            })

        return jsonify({
            "success": False,
            "message": "Person type must be student or staff"
        }), 400

    finally:
        conn.close()


# =========================================================
# UPDATE STUDENT
# =========================================================

@app.route("/api/student/<int:student_id>/update", methods=["POST"])
@staff_required
def update_student(student_id):

    data = request.get_json(silent=True)

    if not data:
        return jsonify({
            "success": False,
            "message": "Invalid request"
        }), 400

    try:
        name = str(data.get("name", "")).strip()
        year_group = normalize_year_group(
            data.get("year_group") or data.get("class_name") or "2nd Year"
        )
        roll_no = str(data.get("roll_no", "")).strip()
        uid = str(data.get("uid", "")).strip().upper()

        if not all([name, roll_no, uid]):
            return jsonify({
                "success": False,
                "message": "Name, roll number and RFID number are required"
            }), 400

        conn = get_db()

        existing = conn.execute(
            "SELECT id FROM students WHERE (uid = ? OR roll_no = ?) AND id != ?",
            (uid, roll_no, student_id)
        ).fetchone()

        if existing:
            return jsonify({
                "success": False,
                "message": "Student with this roll number or RFID already exists"
            }), 409

        conn.execute("""
            UPDATE students
            SET name = ?, class_name = ?, roll_no = ?, uid = ?
            WHERE id = ?
        """, (name, year_group, roll_no, uid, student_id))

        conn.commit()
        conn.close()

        return jsonify({
            "success": True,
            "message": "Student updated successfully"
        })

    except Exception as e:
        return jsonify({
            "success": False,
            "message": str(e)
        }), 500


# =========================================================
# DELETE STUDENT
# =========================================================

@app.route("/api/student/<int:student_id>/delete", methods=["POST"])
@staff_required
def delete_student(student_id):

    try:
        conn = get_db()

        conn.execute(
            "DELETE FROM students WHERE id = ?",
            (student_id,)
        )

        conn.commit()
        conn.close()

        return jsonify({
            "success": True,
            "message": "Student deleted successfully"
        })

    except Exception as e:
        return jsonify({
            "success": False,
            "message": str(e)
        }), 500


# =========================================================
# LOGIN
# =========================================================

@app.route("/login", methods=["POST"])
def login():

    data = request.get_json(silent=True)

    if not data:

        return jsonify({
            "success": False,
            "message": "Invalid request"
        }), 400

    username = data.get(
        "username",
        ""
    ).strip()

    password = data.get(
        "password",
        ""
    )

    role = data.get(
        "role",
        ""
    ).lower()

    conn = get_db()

    # =====================================================
    # STUDENT LOGIN
    # =====================================================

    if role == "student":

        user = conn.execute("""
            SELECT *
            FROM students
            WHERE username = ?
            AND password = ?
        """, (
            username,
            password
        )).fetchone()

        conn.close()

        if not user:

            return jsonify({
                "success": False,
                "message": "Invalid student login"
            }), 401

        session.clear()

        session["role"] = "student"

        session["user_id"] = user["id"]

        session["username"] = user["username"]

        return jsonify({

            "success": True,

            "redirect":
                "/student/dashboard"

        })


    # =====================================================
    # STAFF LOGIN
    # =====================================================

    if role == "staff":

        user = conn.execute("""
            SELECT *
            FROM staff
            WHERE username = ?
            AND password = ?
        """, (
            username,
            password
        )).fetchone()

        conn.close()

        if not user:

            return jsonify({
                "success": False,
                "message": "Invalid staff login"
            }), 401

        session.clear()

        session["role"] = "staff"

        session["user_id"] = user["id"]

        session["username"] = user["username"]

        return jsonify({

            "success": True,

            "redirect":
                "/staff/dashboard"

        })


    conn.close()

    return jsonify({

        "success": False,

        "message":
            "Invalid role"

    }), 400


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
    staff_member = conn.execute(
        "SELECT name, username FROM staff WHERE username = ?",
        (session.get("username"),)
    ).fetchone()
    conn.close()

    staff_name = staff_member["name"] if staff_member else "Staff"

    return render_template(
        "staff_dashboard.html",
        staff_name=staff_name
    )


# =========================================================
# STAFF LOCATION
# STUDENTS USE THIS API
# =========================================================

@app.route("/api/staff/location")
@student_required
def staff_location():

    conn = get_db()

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

    conn.close()

    result = []

    for staff in staff_members:

        available = (
            staff["status"] == "IN"
        )

        result.append({

            "staff_id":
                staff["staff_id"],

            "name":
                staff["name"],

            "department":
                staff["department"],

            "designation":
                staff["designation"],

            "room":
                staff["room_id"]
                if staff["room_id"]
                else "Not Available",

            "available":
                available,

            "status":
                "AVAILABLE"
                if available
                else "NOT AVAILABLE",

            "last_scan":
                staff["timestamp"]
                if staff["timestamp"]
                else "No scan recorded"

        })

    return jsonify(result)


# =========================================================
# STUDENT LOCATION
# STAFF USE THIS API
# =========================================================

@app.route("/api/student/location")
@staff_required
def student_location():

    conn = get_db()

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

    conn.close()

    result = []

    for student in students:

        result.append({

            "id":
                student["id"],

            "roll_no":
                student["roll_no"],

            "name":
                student["name"],

            "year_group":
                normalize_year_group(
                    student["class_name"]
                ),

            "class_name":
                student["class_name"]
                if student["class_name"]
                else "2nd Year",

            "uid":
                student["uid"],

            "username":
                student["username"],

            "room":
                student["room_id"]
                if student["room_id"]
                else "Not Available",

            "status":
                student["status"]
                if student["status"]
                else "OUT",

            "timestamp":
                student["timestamp"]
                if student["timestamp"]
                else "No scan"

        })

    return jsonify(result)


@app.route("/api/year-summary")
@staff_required
def year_summary():

    conn = get_db()

    rows = conn.execute("""
        SELECT
            s.class_name,
            COUNT(*) AS total_students,
            SUM(CASE WHEN a.status = 'IN' THEN 1 ELSE 0 END) AS present_students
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
        GROUP BY s.class_name
        ORDER BY s.class_name
    """).fetchall()

    conn.close()

    summary = []

    for row in rows:
        year_group = normalize_year_group(row["class_name"])
        summary.append({
            "year_group": year_group,
            "total_students": row["total_students"],
            "present_students": row["present_students"] or 0,
            "absent_students": (row["total_students"] or 0) - (row["present_students"] or 0)
        })

    for year in YEAR_OPTIONS:
        if year == "Staff":
            continue
        if not any(item["year_group"] == year for item in summary):
            summary.append({
                "year_group": year,
                "total_students": 0,
                "present_students": 0,
                "absent_students": 0
            })

    return jsonify(summary)


@app.route("/api/room-summary")
@staff_required
def room_summary():

    conn = get_db()

    rows = conn.execute("""
        SELECT
            room_id,
            COUNT(*) AS total_scans,
            SUM(CASE WHEN person_type = 'STUDENT' THEN 1 ELSE 0 END) AS student_scans,
            SUM(CASE WHEN person_type = 'STAFF' THEN 1 ELSE 0 END) AS staff_scans
        FROM attendance
        GROUP BY room_id
        ORDER BY room_id
    """).fetchall()

    conn.close()

    summary = []
    for row in rows:
        summary.append({
            "room_id": row["room_id"],
            "total_scans": row["total_scans"],
            "student_scans": row["student_scans"] or 0,
            "staff_scans": row["staff_scans"] or 0
        })

    for room in ROOM_OPTIONS:
        if not any(item["room_id"] == room for item in summary):
            summary.append({
                "room_id": room,
                "total_scans": 0,
                "student_scans": 0,
                "staff_scans": 0
            })

    summary.sort(key=lambda item: item["room_id"])
    return jsonify(summary)


@app.route("/api/attendance/details")
@staff_required
def attendance_details():

    conn = get_db()

    rows = conn.execute("""
        SELECT
            a.name,
            a.roll_no,
            a.room_id,
            a.status,
            a.timestamp,
            s.class_name,
            s.uid
        FROM attendance a
        LEFT JOIN students s
        ON s.uid = a.uid
        WHERE a.person_type = 'STUDENT'
        ORDER BY a.timestamp DESC
    """).fetchall()

    conn.close()

    result = []
    for row in rows:
        result.append({
            "name": row["name"],
            "year_group": normalize_year_group(row["class_name"]),
            "roll_no": row["roll_no"],
            "room_id": row["room_id"],
            "status": row["status"],
            "present": row["status"] == "IN",
            "attendance_label": "Present" if row["status"] == "IN" else "Absent",
            "timestamp": row["timestamp"]
        })

    return jsonify(result)


@app.route("/api/room/<room_id>/details")
@staff_required
def room_details(room_id):

    room_key = str(room_id).strip().upper()
    if room_key not in ROOM_OPTIONS:
        return jsonify({"success": False, "message": "Invalid room"}), 400

    conn = get_db()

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
        ORDER BY a.timestamp DESC
    """, (room_key,)).fetchall()

    conn.close()

    result = []
    for row in rows:
        result.append({
            "name": row["name"],
            "year_group": normalize_year_group(row["class_name"]),
            "roll_no": row["roll_no"],
            "status": row["status"],
            "attendance_label": "Present" if row["status"] == "IN" else "Absent",
            "timestamp": row["timestamp"]
        })

    return jsonify(result)


# =========================================================
# RFID SCAN
# ESP8266 POSTS HERE
# =========================================================

@app.route("/api/scan", methods=["POST", "OPTIONS"])
def scan():

    # Handle CORS preflight
    if request.method == "OPTIONS":
        response = jsonify({"success": True})
        response.headers.add("Access-Control-Allow-Origin", "*")
        response.headers.add("Access-Control-Allow-Methods", "POST, OPTIONS")
        response.headers.add("Access-Control-Allow-Headers", "Content-Type")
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


    # =====================================================
    # CHECK STUDENT
    # =====================================================

    student = conn.execute("""
        SELECT *
        FROM students
        WHERE uid = ?
    """, (
        uid,
    )).fetchone()


    if student:

        person_type = "STUDENT"

        name = student["name"]

        roll_no = student["roll_no"]

        staff_id = None


    else:

        # =================================================
        # CHECK STAFF
        # =================================================

        staff = conn.execute("""
            SELECT *
            FROM staff
            WHERE uid = ?
        """, (
            uid,
        )).fetchone()


        if staff:

            person_type = "STAFF"

            name = staff["name"]

            roll_no = None

            staff_id = staff["staff_id"]


        else:

            conn.close()

            print("UNKNOWN RFID CARD")

            return jsonify({

                "success": False,

                "message":
                    "UNKNOWN CARD"

            }), 404


    # =====================================================
    # GET LAST STATUS
    # =====================================================

    last = conn.execute("""
        SELECT status
        FROM attendance
        WHERE uid = ?
        AND person_type = ?
        ORDER BY id DESC
        LIMIT 1
    """, (
        uid,
        person_type
    )).fetchone()


    # =====================================================
    # ALTERNATE IN / OUT
    # =====================================================

    if last and last["status"] == "IN":

        status = "OUT"

    else:

        status = "IN"


    # =====================================================
    # TIMESTAMP
    # =====================================================

    timestamp = datetime.now().strftime(
        "%Y-%m-%d %H:%M:%S"
    )


    # =====================================================
    # SAVE ATTENDANCE
    # =====================================================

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

    conn.close()


    print(
        f"{name} -> {status} -> {room_id}"
    )


    # =====================================================
    # RESPONSE TO ESP8266
    # =====================================================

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


# =========================================================
# ATTENDANCE API FOR DASHBOARD
# =========================================================

@app.route("/api/attendance")
def api_attendance():

    conn = get_db()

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

        ORDER BY id DESC

        LIMIT 50

    """).fetchall()

    conn.close()

    return jsonify([
        dict(row)
        for row in rows
    ])


# =========================================================
# EXCEL EXPORT
# =========================================================

@app.route("/export")
@staff_required
def export():

    filepath = export_excel(
        str(DATABASE)
    )

    return send_file(
        filepath,
        as_attachment=True
    )


@app.route("/export/<room_id>")
@staff_required
def export_room(room_id):

    room_key = str(room_id).strip().upper()
    if room_key not in ROOM_OPTIONS:
        return jsonify({"success": False, "message": "Invalid room"}), 400

    filepath = export_excel(
        str(DATABASE),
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
# START SERVER
# =========================================================

if __name__ == "__main__":

    print()
    print("============================================")
    print("     RFID CAMPUS CONNECT SERVER")
    print("============================================")
    print(f"Database : {DATABASE}")
    print("Server   : http://0.0.0.0:5000")
    print("Local    : http://127.0.0.1:5000")
    print("Network  : http://10.109.241.164:5000")
    print("============================================")
    print()

    app.run(

        host="0.0.0.0",

        port=5000,

        debug=True

    )