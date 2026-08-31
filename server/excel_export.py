import os
from pathlib import Path
from datetime import datetime

import turso_serverless

from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter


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
        "TURSO_DATABASE_URL is not configured."
    )

if not TURSO_AUTH_TOKEN:
    raise RuntimeError(
        "TURSO_AUTH_TOKEN is not configured."
    )


# =========================================================
# PATH
# =========================================================

BASE_DIR = Path(__file__).resolve().parent

EXPORT_FOLDER = BASE_DIR / "exports"

EXPORT_FOLDER.mkdir(
    parents=True,
    exist_ok=True
)


# =========================================================
# DATABASE CONNECTION
# =========================================================

def get_db():

    return turso_serverless.connect(
        TURSO_DATABASE_URL,
        auth_token=TURSO_AUTH_TOKEN
    )


# =========================================================
# SHEET STYLE
# =========================================================

def style_sheet(ws):

    header_fill = PatternFill(
        fill_type="solid",
        fgColor="1F4E78"
    )

    header_font = Font(
        bold=True,
        color="FFFFFF"
    )

    thin_side = Side(
        style="thin",
        color="D9E2F3"
    )

    border = Border(
        left=thin_side,
        right=thin_side,
        top=thin_side,
        bottom=thin_side
    )

    for cell in ws[1]:

        cell.fill = header_fill
        cell.font = header_font
        cell.alignment = Alignment(
            horizontal="center",
            vertical="center"
        )
        cell.border = border

    for row in ws.iter_rows(
        min_row=2
    ):

        for cell in row:

            cell.alignment = Alignment(
                vertical="center"
            )

            cell.border = border


# =========================================================
# AUTO COLUMN WIDTH
# =========================================================

def adjust_columns(ws):

    for column_cells in ws.columns:

        max_length = 0

        column_letter = get_column_letter(
            column_cells[0].column
        )

        for cell in column_cells:

            try:

                value_length = len(
                    str(cell.value)
                )

                if value_length > max_length:
                    max_length = value_length

            except Exception:
                pass

        ws.column_dimensions[
            column_letter
        ].width = min(
            max_length + 3,
            40
        )


# =========================================================
# NORMALIZE YEAR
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
# EXPORT CURRENT ATTENDANCE
# =========================================================

def export_excel(
    room_id=None
):

    conn = get_db()

    try:

        wb = Workbook()

        # =================================================
        # SUMMARY SHEET
        # =================================================

        ws = wb.active

        ws.title = "Attendance"

        ws.append([
            "Timestamp",
            "Room",
            "RFID UID",
            "Person Type",
            "Roll Number",
            "Staff ID",
            "Name",
            "Status"
        ])

        if room_id:

            rows = conn.execute("""
                SELECT
                    timestamp,
                    room_id,
                    uid,
                    person_type,
                    roll_no,
                    staff_id,
                    name,
                    status
                FROM attendance
                WHERE room_id = ?
                ORDER BY timestamp
            """, (
                room_id,
            )).fetchall()

        else:

            rows = conn.execute("""
                SELECT
                    timestamp,
                    room_id,
                    uid,
                    person_type,
                    roll_no,
                    staff_id,
                    name,
                    status
                FROM attendance
                ORDER BY timestamp
            """).fetchall()

        for row in rows:

            ws.append([
                row["timestamp"],
                row["room_id"],
                row["uid"],
                row["person_type"],
                row["roll_no"],
                row["staff_id"],
                row["name"],
                row["status"]
            ])

        style_sheet(ws)

        adjust_columns(ws)


        # =================================================
        # STUDENTS SHEET
        # =================================================

        ws_students = wb.create_sheet(
            "Students"
        )

        ws_students.append([
            "Timestamp",
            "Room",
            "RFID UID",
            "Roll Number",
            "Name",
            "Year",
            "Status"
        ])

        if room_id:

            student_rows = conn.execute("""
                SELECT
                    a.timestamp,
                    a.room_id,
                    a.uid,
                    a.roll_no,
                    a.name,
                    s.class_name,
                    a.status
                FROM attendance a
                LEFT JOIN students s
                    ON s.uid = a.uid
                WHERE a.person_type = 'STUDENT'
                  AND a.room_id = ?
                ORDER BY a.timestamp
            """, (
                room_id,
            )).fetchall()

        else:

            student_rows = conn.execute("""
                SELECT
                    a.timestamp,
                    a.room_id,
                    a.uid,
                    a.roll_no,
                    a.name,
                    s.class_name,
                    a.status
                FROM attendance a
                LEFT JOIN students s
                    ON s.uid = a.uid
                WHERE a.person_type = 'STUDENT'
                ORDER BY a.timestamp
            """).fetchall()

        for row in student_rows:

            ws_students.append([
                row["timestamp"],
                row["room_id"],
                row["uid"],
                row["roll_no"],
                row["name"],
                normalize_year_group(
                    row["class_name"]
                ),
                row["status"]
            ])

        style_sheet(ws_students)

        adjust_columns(ws_students)


        # =================================================
        # STAFF SHEET
        # =================================================

        ws_staff = wb.create_sheet(
            "Staff"
        )

        ws_staff.append([
            "Timestamp",
            "Room",
            "RFID UID",
            "Staff ID",
            "Name",
            "Department",
            "Designation",
            "Status"
        ])

        if room_id:

            staff_rows = conn.execute("""
                SELECT
                    a.timestamp,
                    a.room_id,
                    a.uid,
                    a.staff_id,
                    a.name,
                    s.department,
                    s.designation,
                    a.status
                FROM attendance a
                LEFT JOIN staff s
                    ON s.staff_id = a.staff_id
                WHERE a.person_type = 'STAFF'
                  AND a.room_id = ?
                ORDER BY a.timestamp
            """, (
                room_id,
            )).fetchall()

        else:

            staff_rows = conn.execute("""
                SELECT
                    a.timestamp,
                    a.room_id,
                    a.uid,
                    a.staff_id,
                    a.name,
                    s.department,
                    s.designation,
                    a.status
                FROM attendance a
                LEFT JOIN staff s
                    ON s.staff_id = a.staff_id
                WHERE a.person_type = 'STAFF'
                ORDER BY a.timestamp
            """).fetchall()

        for row in staff_rows:

            ws_staff.append([
                row["timestamp"],
                row["room_id"],
                row["uid"],
                row["staff_id"],
                row["name"],
                row["department"],
                row["designation"],
                row["status"]
            ])

        style_sheet(ws_staff)

        adjust_columns(ws_staff)


        # =================================================
        # SAVE
        # =================================================

        if room_id:

            filename = (
                f"RFID_Attendance_{room_id}_"
                f"{datetime.now().strftime('%Y-%m-%d_%H-%M-%S')}"
                ".xlsx"
            )

        else:

            filename = (
                "RFID_Attendance_"
                f"{datetime.now().strftime('%Y-%m-%d_%H-%M-%S')}"
                ".xlsx"
            )

        filepath = EXPORT_FOLDER / filename

        wb.save(
            filepath
        )

        return str(filepath)

    finally:

        conn.close()


# =========================================================
# DAILY YEAR EXCEL
# =========================================================

def export_daily_year_excel(
    year,
    report_date
):

    year = normalize_year_group(
        year
    )

    conn = get_db()

    try:

        wb = Workbook()

        ws = wb.active

        ws.title = year[:31]

        ws.append([
            "Timestamp",
            "Room",
            "RFID UID",
            "Roll Number",
            "Student Name",
            "Year",
            "Status"
        ])

        rows = conn.execute("""
            SELECT
                a.timestamp,
                a.room_id,
                a.uid,
                a.roll_no,
                a.name,
                s.class_name,
                a.status
            FROM attendance a
            INNER JOIN students s
                ON s.uid = a.uid
            WHERE a.person_type = 'STUDENT'
              AND substr(a.timestamp, 1, 10) = ?
              AND s.class_name = ?
            ORDER BY a.timestamp
        """, (
            report_date,
            year
        )).fetchall()

        for row in rows:

            ws.append([
                row["timestamp"],
                row["room_id"],
                row["uid"],
                row["roll_no"],
                row["name"],
                normalize_year_group(
                    row["class_name"]
                ),
                row["status"]
            ])

        style_sheet(ws)

        adjust_columns(ws)


        # =================================================
        # SUMMARY SHEET
        # =================================================

        summary = wb.create_sheet(
            "Summary"
        )

        summary.append([
            "Year",
            "Report Date",
            "Total Records",
            "IN",
            "OUT"
        ])

        total_records = len(rows)

        in_count = sum(
            1
            for row in rows
            if row["status"] == "IN"
        )

        out_count = sum(
            1
            for row in rows
            if row["status"] == "OUT"
        )

        summary.append([
            year,
            report_date,
            total_records,
            in_count,
            out_count
        ])

        style_sheet(summary)

        adjust_columns(summary)


        # =================================================
        # ROOM SUMMARY
        # =================================================

        room_sheet = wb.create_sheet(
            "Room Summary"
        )

        room_sheet.append([
            "Room",
            "Total Records",
            "IN",
            "OUT"
        ])

        room_rows = conn.execute("""
            SELECT
                room_id,
                COUNT(*) AS total_records,
                SUM(
                    CASE
                        WHEN status = 'IN'
                        THEN 1
                        ELSE 0
                    END
                ) AS in_count,
                SUM(
                    CASE
                        WHEN status = 'OUT'
                        THEN 1
                        ELSE 0
                    END
                ) AS out_count
            FROM attendance a
            INNER JOIN students s
                ON s.uid = a.uid
            WHERE a.person_type = 'STUDENT'
              AND substr(a.timestamp, 1, 10) = ?
              AND s.class_name = ?
            GROUP BY room_id
            ORDER BY room_id
        """, (
            report_date,
            year
        )).fetchall()

        for row in room_rows:

            room_sheet.append([
                row["room_id"],
                row["total_records"],
                row["in_count"] or 0,
                row["out_count"] or 0
            ])

        style_sheet(room_sheet)

        adjust_columns(room_sheet)


        # =================================================
        # SAVE
        # =================================================

        filename = (
            f"RFID_Attendance_{year.replace(' ', '_')}_"
            f"{report_date}.xlsx"
        )

        filepath = EXPORT_FOLDER / filename

        wb.save(
            filepath
        )

        return str(filepath)

    finally:

        conn.close()