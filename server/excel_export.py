import sqlite3
import os

from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment
from openpyxl.utils import get_column_letter

from datetime import datetime


DATABASE = "attendance.db"


def style_sheet(ws):

    header_fill = PatternFill(
        fill_type="solid",
        fgColor="0F4C5C"
    )

    header_font = Font(
        color="FFFFFF",
        bold=True
    )

    for cell in ws[1]:

        cell.fill = header_fill
        cell.font = header_font
        cell.alignment = Alignment(
            horizontal="center"
        )

    ws.freeze_panes = "A2"

    ws.auto_filter.ref = ws.dimensions


def adjust_columns(ws):

    for column in ws.columns:

        max_length = 0

        column_letter = get_column_letter(
            column[0].column
        )

        for cell in column:

            try:

                length = len(
                    str(cell.value)
                )

                if length > max_length:
                    max_length = length

            except Exception:
                pass

        ws.column_dimensions[
            column_letter
        ].width = min(
            max_length + 3,
            35
        )


def export_excel(database=DATABASE, room_id=None):

    conn = sqlite3.connect(database)

    conn.row_factory = sqlite3.Row

    # =====================================================
    # CREATE WORKBOOK
    # =====================================================

    wb = Workbook()

    default_sheet = wb.active
    wb.remove(default_sheet)

    room_list = [room_id] if room_id else [f"ROOM_{room_number:02d}" for room_number in range(1, 13)]

    # =====================================================
    # SUMMARY SHEET
    # =====================================================

    ws = wb.create_sheet("Summary")

    ws.append(["RFID CENTRALIZED ATTENDANCE SYSTEM"])
    ws.append(["Generated On", datetime.now().strftime("%Y-%m-%d %H:%M:%S")])
    ws.append([])
    ws.append(["Room", "Total Scans", "Student Scans", "Staff Scans"])

    for current_room in room_list:

        total = conn.execute("""
            SELECT COUNT(*)
            FROM attendance
            WHERE room_id = ?
        """, (current_room,)).fetchone()[0]

        students = conn.execute("""
            SELECT COUNT(*)
            FROM attendance
            WHERE room_id = ?
            AND person_type = 'STUDENT'
        """, (current_room,)).fetchone()[0]

        staff = conn.execute("""
            SELECT COUNT(*)
            FROM attendance
            WHERE room_id = ?
            AND person_type = 'STAFF'
        """, (current_room,)).fetchone()[0]

        ws.append([current_room, total, students, staff])

    for cell in ws[4]:
        cell.fill = PatternFill(fill_type="solid", fgColor="0F4C5C")
        cell.font = Font(color="FFFFFF", bold=True)

    adjust_columns(ws)

    # =====================================================
    # STUDENT ATTENDANCE
    # =====================================================

    ws = wb.create_sheet("Student_Attendance")
    ws.append(["Timestamp", "Room", "RFID UID", "Roll Number", "Student Name", "Status"])

    rows = conn.execute("""
        SELECT
            timestamp,
            room_id,
            uid,
            roll_no,
            name,
            status
        FROM attendance
        WHERE person_type = 'STUDENT'
        AND room_id IN ({})
        ORDER BY timestamp
    """.format(", ".join("?" for _ in room_list)), room_list).fetchall()

    for row in rows:
        ws.append([row["timestamp"], row["room_id"], row["uid"], row["roll_no"], row["name"], row["status"]])

    style_sheet(ws)
    adjust_columns(ws)

    # =====================================================
    # STAFF LOCATION
    # =====================================================

    ws = wb.create_sheet("Staff_Location")
    ws.append(["Timestamp", "Room", "RFID UID", "Staff ID", "Staff Name", "Department", "Designation", "Status"])

    rows = conn.execute("""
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
        ON a.staff_id = s.staff_id
        WHERE a.person_type = 'STAFF'
        AND a.room_id IN ({})
        ORDER BY a.timestamp
    """.format(", ".join("?" for _ in room_list)), room_list).fetchall()

    for row in rows:

        ws.append([
            row["timestamp"],
            row["room_id"],
            row["uid"],
            row["staff_id"],
            row["name"],
            row["department"],
            row["designation"],
            row["status"]
        ])

    style_sheet(ws)

    adjust_columns(ws)

    # =====================================================
    # ROOM SHEETS
    # =====================================================

    for current_room in room_list:

        ws = wb.create_sheet(
            f"{current_room}"
        )

        ws.append([
            "Timestamp",
            "RFID UID",
            "Person Type",
            "Roll Number",
            "Staff ID",
            "Name",
            "Status"
        ])

        rows = conn.execute("""
            SELECT
                timestamp,
                uid,
                person_type,
                roll_no,
                staff_id,
                name,
                status
            FROM attendance
            WHERE room_id = ?
            ORDER BY timestamp
        """, (current_room,)).fetchall()

        for row in rows:
            ws.append([
                row["timestamp"],
                row["uid"],
                row["person_type"],
                row["roll_no"],
                row["staff_id"],
                row["name"],
                row["status"]
            ])

        style_sheet(ws)
        adjust_columns(ws)

    conn.close()

    # =====================================================
    # SAVE FILE
    # =====================================================

    export_folder = "exports"

    os.makedirs(
        export_folder,
        exist_ok=True
    )

    if room_id:
        filename = (
            f"RFID_Attendance_{room_id}_"
            + datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
            + ".xlsx"
        )
    else:
        filename = (
            "RFID_Attendance_"
            + datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
            + ".xlsx"
        )

    filepath = os.path.join(
        export_folder,
        filename
    )

    wb.save(filepath)

    return filepath