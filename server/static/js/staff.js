let students = [];
let attendanceData = [];

function showSection(sectionId) {
    document.querySelectorAll('.content-panel').forEach(panel => {
        panel.classList.add('hidden');
    });
    document.querySelectorAll('.nav-link').forEach(link => link.classList.remove('active'));

    const panel = document.getElementById(sectionId);
    if (panel) {
        panel.classList.remove('hidden');
    }

    const nav = document.querySelector(`a[href="#${sectionId}"]`);
    if (nav) nav.classList.add('active');
}

document.querySelectorAll('.nav-link').forEach(link => {
    link.addEventListener('click', (event) => {
        const target = link.getAttribute('href');
        if (target && target.startsWith('#')) {
            event.preventDefault();
            showSection(target.replace('#', ''));
        }
    });
});

async function loadStudents() {
    try {
        const response = await fetch('/api/student/location');
        if (!response.ok) return;

        students = await response.json();
        displayStudents(students);
        renderStudentYearSummary(students);
    } catch (error) {
        console.error('Student location error:', error);
    }
}

async function loadAttendanceDetails() {
    try {
        const response = await fetch('/api/attendance/details');
        if (!response.ok) return;

        attendanceData = await response.json();
        displayAttendance(attendanceData);
        renderAttendanceYearSummary(attendanceData);
        loadRoomAttendance();
    } catch (error) {
        console.error('Attendance details error:', error);
    }
}

function renderStudentYearSummary(data) {
    const target = document.getElementById('studentYearSummary');
    if (!target) return;

    const groups = {};
    data.forEach(student => {
        const year = student.year_group || student.class_name || '2nd Year';
        if (!groups[year]) groups[year] = [];
        groups[year].push(student);
    });

    target.innerHTML = '';
    Object.keys(groups).forEach(year => {
        const card = document.createElement('div');
        card.className = 'summary-card';
        card.innerHTML = `
            <span>${year}</span>
            <strong>${groups[year].length}</strong>
            <small>Registered students</small>
        `;
        target.appendChild(card);
    });
}

function renderAttendanceYearSummary(data) {
    const target = document.getElementById('attendanceYearSummary');
    if (!target) return;

    const groups = {};
    data.forEach(item => {
        const year = item.year_group || '2nd Year';
        if (!groups[year]) groups[year] = { present: 0, total: 0 };
        groups[year].total += 1;
        if (item.present) groups[year].present += 1;
    });

    target.innerHTML = '';
    Object.keys(groups).forEach(year => {
        const card = document.createElement('div');
        const count = groups[year];
        card.className = 'summary-card';
        card.innerHTML = `
            <span>${year}</span>
            <strong>${count.present}</strong>
            <small>${count.total} total • ${count.total - count.present} absent</small>
        `;
        target.appendChild(card);
    });
}

function displayStudents(data) {
    const table = document.getElementById('studentTable');
    if (!table) return;

    table.innerHTML = '';

    data.forEach(student => {
        const row = document.createElement('tr');
        const studentId = student.id || student.roll_no;
        row.innerHTML = `
            <td><strong>${student.name}</strong></td>
            <td>${student.year_group || student.class_name || '2nd Year'}</td>
            <td>${student.roll_no}</td>
            <td>${student.uid || 'N/A'}</td>
            <td>
                <button class="action-btn edit-btn" onclick="openEditModal('${studentId}', '${student.name}', '${student.year_group || student.class_name}', '${student.roll_no}', '${student.uid || ''}')">Edit</button>
                <button class="action-btn delete-btn" onclick="deleteStudent('${studentId}')">Delete</button>
            </td>
        `;
        table.appendChild(row);
    });
}

function openEditModal(studentId, name, year, rollNo, uid) {
    const editData = { studentId, name, year, rollNo, uid };
    sessionStorage.setItem('editStudentData', JSON.stringify(editData));
    
    const modal = document.getElementById('editStudentModal');
    if (!modal) {
        createEditModal();
    }
    
    document.getElementById('editStudentName').value = name;
    document.getElementById('editStudentYear').value = year;
    document.getElementById('editStudentRoll').value = rollNo;
    document.getElementById('editStudentUid').value = uid;
    document.getElementById('editStudentModal').style.display = 'flex';
}

function closeEditModal() {
    const modal = document.getElementById('editStudentModal');
    if (modal) modal.style.display = 'none';
    sessionStorage.removeItem('editStudentData');
}

function createEditModal() {
    const modal = document.createElement('div');
    modal.id = 'editStudentModal';
    modal.className = 'modal';
    modal.innerHTML = `
        <div class="modal-content">
            <div class="modal-header">
                <h2>Edit Student</h2>
                <button class="close-btn" onclick="closeEditModal()">×</button>
            </div>
            <div class="form-grid">
                <input type="text" id="editStudentName" placeholder="Student Name" required>
                <select id="editStudentYear">
                    <option value="2nd Year">2nd Year</option>
                    <option value="3rd Year">3rd Year</option>
                    <option value="Final Year">Final Year</option>
                </select>
                <input type="text" id="editStudentRoll" placeholder="Roll Number" required>
                <input type="text" id="editStudentUid" placeholder="RFID Number" required>
            </div>
            <div class="modal-actions">
                <button class="primary-button" onclick="saveEditStudent()">Save Changes</button>
                <button class="secondary-button" onclick="closeEditModal()">Cancel</button>
            </div>
        </div>
    `;
    document.body.appendChild(modal);
}

async function saveEditStudent() {
    const data = JSON.parse(sessionStorage.getItem('editStudentData') || '{}');
    const payload = {
        roll_no: document.getElementById('editStudentRoll').value,
        name: document.getElementById('editStudentName').value,
        year_group: document.getElementById('editStudentYear').value,
        uid: document.getElementById('editStudentUid').value
    };

    const response = await fetch(`/api/student/${data.studentId}/update`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(payload)
    });

    const result = await response.json();
    if (result.success) {
        closeEditModal();
        loadStudents();
    } else {
        alert('Error updating student: ' + result.message);
    }
}

async function deleteStudent(studentId) {
    if (confirm('Are you sure you want to delete this student?')) {
        const response = await fetch(`/api/student/${studentId}/delete`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' }
        });

        const result = await response.json();
        if (result.success) {
            loadStudents();
        } else {
            alert('Error deleting student: ' + result.message);
        }
    }
}

function displayAttendance(data) {
    const table = document.getElementById('attendanceTable');
    if (!table) return;

    table.innerHTML = '';
    data.forEach(item => {
        const row = document.createElement('tr');
        row.innerHTML = `
            <td>${item.name}</td>
            <td>${item.year_group || '2nd Year'}</td>
            <td>${item.roll_no}</td>
            <td>${item.status}</td>
            <td>${item.attendance_label}</td>
            <td>${item.timestamp}</td>
        `;
        table.appendChild(row);
    });
}

async function loadRoomAttendance() {
    for (let roomNumber = 1; roomNumber <= 12; roomNumber++) {
        const roomId = `ROOM_${String(roomNumber).padStart(2, '0')}`;
        try {
            const response = await fetch(`/api/room/${roomId}/details`);
            if (!response.ok) continue;
            const records = await response.json();
            const tableKey = roomId.toLowerCase().replace(/_/g, '-') + '-table';
            const table = document.getElementById(tableKey);
            if (!table) continue;

            table.innerHTML = '';
            records.forEach(record => {
                const row = document.createElement('tr');
                row.innerHTML = `
                    <td>${record.name}</td>
                    <td>${record.year_group || '2nd Year'}</td>
                    <td>${record.roll_no}</td>
                    <td>${record.status}</td>
                    <td>${record.attendance_label}</td>
                    <td>${record.timestamp}</td>
                `;
                table.appendChild(row);
            });
        } catch (error) {
            console.error(`Room ${roomId} load error:`, error);
        }
    }
}

function filterStudents() {
    const search = document.getElementById('search').value.toLowerCase();
    const filtered = students.filter(student =>
        student.name.toLowerCase().includes(search) ||
        student.roll_no.toLowerCase().includes(search) ||
        (student.uid || '').toLowerCase().includes(search) ||
        (student.year_group || student.class_name || '').toLowerCase().includes(search)
    );

    displayStudents(filtered);
}

async function registerStudent(event) {
    event.preventDefault();

    const payload = {
        person_type: 'student',
        name: document.getElementById('student_name').value,
        year_group: document.getElementById('student_year_group').value,
        roll_no: document.getElementById('student_roll_no').value,
        uid: document.getElementById('student_uid').value,
        username: document.getElementById('student_username').value,
        password: document.getElementById('student_password').value
    };

    const response = await fetch('/api/register', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(payload)
    });

    const result = await response.json();
    const message = document.getElementById('studentRegisterMessage');
    message.innerText = result.message;

    if (result.success) {
        document.getElementById('studentRegistrationForm').reset();
        loadStudents();
        loadAttendanceDetails();
    }
}

document.getElementById('studentRegistrationForm')?.addEventListener('submit', registerStudent);

showSection('welcome');
loadStudents();
loadAttendanceDetails();

setInterval(() => {

    loadStudents();

    loadAttendanceForYear(selectedAttendanceYear);

}, 5000);
// =========================================================
// YEAR-WISE ATTENDANCE
// =========================================================

let selectedAttendanceYear = "2nd Year";


// =========================================================
// SELECT YEAR
// =========================================================

function selectAttendanceYear(year, button) {

    selectedAttendanceYear = year;

    // ---------------------------------------------
    // Update active button
    // ---------------------------------------------

    document
        .querySelectorAll(".year-filter-button")
        .forEach(function (btn) {

            btn.classList.remove("active");

        });


    if (button) {

        button.classList.add("active");

    }


    // ---------------------------------------------
    // Load selected year
    // ---------------------------------------------

    loadAttendanceForYear(
        selectedAttendanceYear
    );
}


// =========================================================
// LOAD ATTENDANCE
// =========================================================

async function loadAttendanceForYear(year) {

    try {

        const response = await fetch(
            "/api/attendance/details?year="
            + encodeURIComponent(year)
        );


        if (!response.ok) {

            throw new Error(
                "Unable to load attendance"
            );

        }


        const data = await response.json();


        // ---------------------------------------------
        // TABLE
        // ---------------------------------------------

        const table =
            document.getElementById(
                "attendanceTable"
            );


        if (!table) {
            return;
        }


        table.innerHTML = "";


        // ---------------------------------------------
        // SUMMARY
        // ---------------------------------------------

        let total = data.length;

        let present = data.filter(
            function (student) {

                return student.status === "IN";

            }
        ).length;


        let absent = data.filter(
            function (student) {

                return student.status === "OUT";

            }
        ).length;


        const summary =
            document.getElementById(
                "attendanceYearSummary"
            );


        if (summary) {

            summary.innerHTML = `

                <div class="attendance-summary-grid">

                    <div class="attendance-summary-card">

                        <span class="summary-title">
                            ${year} - Total
                        </span>

                        <span class="summary-value">
                            ${total}
                        </span>

                    </div>


                    <div class="attendance-summary-card">

                        <span class="summary-title">
                            Present
                        </span>

                        <span class="summary-value">
                            ${present}
                        </span>

                    </div>


                    <div class="attendance-summary-card">

                        <span class="summary-title">
                            Absent
                        </span>

                        <span class="summary-value">
                            ${absent}
                        </span>

                    </div>

                </div>

            `;

        }


        // ---------------------------------------------
        // NO DATA
        // ---------------------------------------------

        if (data.length === 0) {

            table.innerHTML = `

                <tr>

                    <td
                        colspan="7"
                        style="
                            text-align:center;
                            padding:30px;
                        "
                    >
                        No attendance recorded for
                        ${year} today.

                    </td>

                </tr>

            `;

            return;
        }


        // ---------------------------------------------
        // TABLE ROWS
        // ---------------------------------------------

        data.forEach(
            function (student) {

                const row =
                    document.createElement("tr");


                row.innerHTML = `

                    <td>
                        ${escapeAttendanceHtml(
                            student.name
                        )}
                    </td>

                    <td>
                        ${escapeAttendanceHtml(
                            student.year_group
                        )}
                    </td>

                    <td>
                        ${escapeAttendanceHtml(
                            student.roll_no
                        )}
                    </td>

                    <td>
                        ${student.status}
                    </td>

                    <td>
                        ${student.attendance_label}
                    </td>

                    <td>
                        ${escapeAttendanceHtml(
                            student.room_id
                        )}
                    </td>

                    <td>
                        ${escapeAttendanceHtml(
                            student.timestamp
                        )}
                    </td>

                `;


                table.appendChild(row);

            }
        );


    } catch (error) {

        console.error(
            "Attendance error:",
            error
        );

    }

}


// =========================================================
// HTML ESCAPE
// =========================================================

function escapeAttendanceHtml(value) {

    if (
        value === null
        ||
        value === undefined
    ) {

        return "";

    }


    return String(value)
        .replace(
            /&/g,
            "&amp;"
        )
        .replace(
            /</g,
            "&lt;"
        )
        .replace(
            />/g,
            "&gt;"
        )
        .replace(
            /"/g,
            "&quot;"
        )
        .replace(
            /'/g,
            "&#039;"
        );

}


// =========================================================
// INITIAL ATTENDANCE LOAD
// =========================================================

document.addEventListener(
    "DOMContentLoaded",
    function () {

        loadAttendanceForYear(
            "2nd Year"
        );

    }
);