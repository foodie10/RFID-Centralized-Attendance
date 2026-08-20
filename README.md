# 🎓 RFID Centralized Attendance System
## Complete Hardware & Software Setup Guide

---

## 📋 Project Overview

This is a centralized RFID attendance tracking system for a campus with:
- **12 Rooms** with independent ESP8266 RFID readers
- **Flask Backend** for attendance management
- **Mobile & Web Dashboard** for staff and students
- **Database** with automatic attendance logging
- **Excel Export** functionality for reports

---

## 🚀 Quick Start (3 Steps)

### Step 1️⃣ Fix Firewall ⚙️
```bash
# Option A: Run as Administrator
cd C:\Users\Admin\Desktop\RFID_Centralized_Attendance
python setup.py  # Run as Administrator

# Option B: Use batch file
Double-click firewall_fix.bat (Run as Administrator)
```

### Step 2️⃣ Start Server 🖥️
```bash
cd C:\Users\Admin\Desktop\RFID_Centralized_Attendance\server
.\.venv\Scripts\Activate
python app.py

# You should see:
# Running on http://10.109.241.164:5000
# Keep this terminal open!
```

### Step 3️⃣ Access on Mobile 📱
```
Open browser on mobile (same WiFi network DJ_WIFI):
http://10.109.241.164:5000
```

---

## 📁 Project Structure

```
RFID_Centralized_Attendance/
├── README.md                          # This file
├── SETUP_GUIDE.md                     # Detailed setup instructions
├── COMPLETE_HARDWARE_CODE.ino         # Final hardware code for ESP8266
├── firewall_fix.bat                   # Quick firewall fix (Run as Admin)
├── setup.py                           # Python setup script (Run as Admin)
│
├── esp8266/                           # Arduino sketches for each room
│   ├── Room_01/Room_01.ino
│   ├── Room_02/Room_02.ino
│   ├── ... (Room_03 to Room_12)
│
└── server/                            # Flask backend
    ├── app.py                         # Main Flask application
    ├── database.py                    # Database initialization
    ├── excel_export.py                # Excel report generation
    ├── requirements.txt               # Python dependencies
    ├── attendance.db                  # SQLite database
    │
    ├── static/
    │   ├── css/style.css              # Dashboard styling
    │   ├── js/
    │   │   ├── staff.js               # Staff dashboard logic
    │   │   ├── student.js             # Student dashboard logic
    │   │   └── dashboard.js           # General dashboard
    │
    └── templates/
        ├── login.html                 # Login page
        ├── register.html              # Registration page
        ├── student_dashboard.html     # Student dashboard
        └── staff_dashboard.html       # Staff dashboard
```

---

## 📱 User Roles & Features

### 👤 Student
- ✅ Login with credentials
- ✅ View staff location
- ✅ View attendance status
- ✅ Real-time updates

### 👨‍💼 Staff
- ✅ Login with credentials
- ✅ Register students
- ✅ Edit student details
- ✅ Delete student records
- ✅ View registered students with RFID numbers
- ✅ View attendance reports
- ✅ View room-wise attendance
- ✅ Export reports to Excel

### 📡 RFID Readers (ESP8266)
- ✅ Detect RFID cards
- ✅ Send to server
- ✅ Display status on LCD
- ✅ Auto-reconnect WiFi
- ✅ 5-second timeout handling

---

## 🌐 Quick Access

| Item | Value |
|------|-------|
| **Server URL** | http://10.109.241.164:5000 |
| **WiFi Network** | DJ_WIFI |
| **WiFi Password** | Jemo2005 |
| **Database** | SQLite (attendance.db) |
| **Total Rooms** | 12 |

---

## 📖 Documentation

- **SETUP_GUIDE.md** - Complete step-by-step setup instructions
- **COMPLETE_HARDWARE_CODE.ino** - Production-ready ESP8266 code
- **firewall_fix.bat** - Automatic Windows Firewall configuration
- **setup.py** - Python setup & verification script

---

## 🚀 Getting Started

1. **Fix Firewall** (Run as Administrator):
   ```bash
   python setup.py
   ```

2. **Start Flask Server**:
   ```bash
   cd server
   .\.venv\Scripts\Activate
   python app.py
   ```

3. **Access on Mobile**:
   - Open browser
   - Go to: http://10.109.241.164:5000
   - Login with your credentials

4. **Upload to ESP8266**:
   - Use Arduino IDE
   - Select: NodeMCU 1.0 (ESP8266)
   - Upload: COMPLETE_HARDWARE_CODE.ino
   - Change ROOM_ID for each device

---

## ✨ Features

- ✅ User authentication (Student & Staff)
- ✅ Student registration & management
- ✅ RFID card scanning & tracking
- ✅ Automatic IN/OUT attendance
- ✅ Year-wise attendance reports
- ✅ Room-wise attendance tracking
- ✅ Excel export (all + per-room)
- ✅ Staff dashboard with sidebar
- ✅ Mobile-responsive design
- ✅ Edit & Delete features
- ✅ WiFi auto-reconnection
- ✅ Real-time data updates

---

## 🐛 Troubleshooting

### Mobile can't access page?
1. Run firewall_fix.bat as Administrator
2. Ensure Flask server is running
3. Verify mobile is on DJ_WIFI network
4. Try http://10.109.241.164:5000

### ESP8266 connection issues?
1. Upload COMPLETE_HARDWARE_CODE.ino
2. Check Serial Monitor for connection status
3. Verify WiFi credentials in code
4. Confirm server IP is 10.109.241.164:5000

### Server won't start?
1. Navigate to: C:\Users\Admin\Desktop\RFID_Centralized_Attendance\server
2. Activate environment: .\.venv\Scripts\Activate
3. Start server: python app.py

---

## 📄 For Complete Documentation

See **SETUP_GUIDE.md** for detailed instructions on:
- Hardware pin configuration
- Database schema
- API endpoints
- Advanced troubleshooting
- Deployment checklist

---

## 🎉 System Ready!

Your RFID Attendance System is fully configured and ready to use!

**Keep Flask server running and start scanning RFID cards!**
