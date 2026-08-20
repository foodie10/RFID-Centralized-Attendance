# RFID CENTRALIZED ATTENDANCE SYSTEM
## Complete Setup Guide & Hardware Code

---

## STEP 1: Fix Windows Firewall (REQUIRED)

### Method 1: Using Batch File (Easiest)
1. Navigate to: `C:\Users\Admin\Desktop\RFID_Centralized_Attendance\`
2. Find file: `firewall_fix.bat`
3. **Right-click** on it
4. Select **"Run as administrator"**
5. Click **"Yes"** if prompted by User Account Control
6. Wait for success message
7. Press any key to close

### Method 2: Manual Windows Firewall Settings
1. Press **Windows Key + S** to open Search
2. Type: **Firewall & network protection**
3. Click **"Allow an app through firewall"**
4. Click **"Change settings"** (top right)
5. Click **"Allow another app"** (bottom)
6. Browse and select: `C:\Users\Admin\AppData\Local\Programs\Python\Python*\python.exe`
7. Click **"Add"**
8. Make sure both **Private** and **Public** are checked
9. Click **"OK"**

### Method 3: PowerShell (Admin Required)
```powershell
# Run PowerShell as Administrator, then paste:
netsh advfirewall firewall add rule name="Flask RFID Server" dir=in action=allow protocol=tcp localport=5000 enable=yes
netsh advfirewall firewall add rule name="Flask RFID Server Out" dir=out action=allow protocol=tcp localport=5000 enable=yes
```

---

## STEP 2: Start Flask Server

### On Your PC:
1. Open PowerShell or Command Prompt
2. Navigate to server folder:
   ```
   cd C:\Users\Admin\Desktop\RFID_Centralized_Attendance\server
   ```
3. Activate virtual environment:
   ```
   .\.venv\Scripts\Activate
   ```
4. Start the Flask server:
   ```
   python app.py
   ```
5. You should see:
   ```
   Running on http://10.109.241.164:5000
   ```
6. **Keep this terminal window open**

---

## STEP 3: Access on Mobile

### On Your Mobile Phone:
1. Make sure your mobile is on **same WiFi network** (DJ_WIFI)
2. Open browser (Chrome, Safari, etc.)
3. Go to: **http://10.109.241.164:5000**
4. You should see the RFID Campus Connect login page

### Troubleshooting Mobile Access:
- If page doesn't load, check:
  - ✅ Mobile WiFi is connected to DJ_WIFI
  - ✅ Flask server is still running on PC
  - ✅ Windows Firewall rule is added
  - ✅ Both devices are on same network

---

## STEP 4: Upload Hardware Code to ESP8266

### Complete Hardware Code
The complete, production-ready hardware code is provided in:
`COMPLETE_HARDWARE_CODE.ino`

### Features Included:
- ✅ WiFi auto-reconnection
- ✅ Proper HTTP timeout handling (5 seconds)
- ✅ JSON payload support
- ✅ Better error messages
- ✅ WiFi signal monitoring
- ✅ LCD display messages
- ✅ RFID card detection
- ✅ Server communication with proper headers

### Setup Instructions for Each Room:

**For ROOM_01:**
1. Open Arduino IDE
2. Open: `COMPLETE_HARDWARE_CODE.ino`
3. Update line 12: `String ROOM_ID = "ROOM_01";`
4. Update WiFi credentials (lines 10-11) if needed
5. Select Board: **NodeMCU 1.0 (ESP8266)**
6. Select Port: COM port where ESP8266 is connected
7. Click **Upload**

**For ROOM_02 to ROOM_12:**
1. Open the same code file
2. Change only line 12 to: `String ROOM_ID = "ROOM_02";` (etc.)
3. Upload to next ESP8266

### Serial Monitor Output (Expected):
```
==============================
RFID CAMPUS CONNECT
==============================
Room: ROOM_01
Initializing...
==============================

==============================
CONNECTING TO WIFI
==============================
WiFi Connected
ESP IP: 10.109.241.236
Gateway: 10.109.241.30
Subnet: 255.255.255.0
RSSI: -67

==============================
WIFI INFORMATION
==============================
SSID: DJ_WIFI
ESP IP: 10.109.241.236
Gateway: 10.109.241.30
Subnet: 255.255.255.0
RSSI: -67
Server: http://10.109.241.164:5000/api/scan
==============================

==============================
SYSTEM READY
Room: ROOM_01
Waiting for RFID...
==============================
```

---

## PIN CONFIGURATION FOR ESP8266

```
RFID Reader Pins:
┌─────────────────┬──────────────┬─────────┐
│ RFID Pin        │ ESP8266 Pin  │ D-Pin   │
├─────────────────┼──────────────┼─────────┤
│ SDA (Chip Sel.) │ GPIO15       │ D8      │
│ SCK             │ GPIO14       │ D5      │
│ MOSI            │ GPIO13       │ D7      │
│ MISO            │ GPIO12       │ D6      │
│ RST             │ GPIO0        │ D3      │
│ GND             │ GND          │ GND     │
│ 3.3V            │ 3.3V         │ 3.3V    │
└─────────────────┴──────────────┴─────────┘

LCD Display (I2C):
┌─────────────┬──────────────┐
│ LCD Pin     │ ESP8266 Pin  │
├─────────────┼──────────────┤
│ SCL         │ GPIO5 (D1)   │
│ SDA         │ GPIO4 (D2)   │
│ GND         │ GND          │
│ VCC         │ 5V or 3.3V   │
└─────────────┴──────────────┘
```

---

## DEVICE CREDENTIALS FOR LOGIN

### Student Login:
- **Role:** Student
- **Username:** (assigned during registration)
- **Password:** (set during registration)

### Staff Login:
- **Role:** Staff
- **Username:** (assigned during registration)
- **Password:** (set during registration)

---

## SERVER ENDPOINTS

### For Students:
- Login: `POST /login`
- Dashboard: `GET /student/dashboard`
- Staff Location: `GET /api/staff/location`

### For Staff:
- Login: `POST /login`
- Dashboard: `GET /staff/dashboard`
- Register Student: `POST /api/register`
- Student Location: `GET /api/student/location`
- Update Student: `POST /api/student/<id>/update`
- Delete Student: `POST /api/student/<id>/delete`
- Attendance Details: `GET /api/attendance/details`
- Room Details: `GET /api/room/<room_id>/details`
- Export All: `GET /export`
- Export Room: `GET /export/<room_id>`

### For ESP8266 RFID Readers:
- Scan RFID: `POST /api/scan`
  ```json
  {
    "room_id": "ROOM_01",
    "uid": "F878244A"
  }
  ```

---

## TROUBLESHOOTING

### Mobile can't access the page:
1. ✅ Run firewall_fix.bat as administrator
2. ✅ Keep Flask server running (don't close terminal)
3. ✅ Both mobile and PC on same WiFi
4. ✅ Try refreshing page (F5)

### ESP8266 connection fails:
1. ✅ Upload new COMPLETE_HARDWARE_CODE.ino
2. ✅ Check Serial Monitor for detailed errors
3. ✅ Verify WiFi credentials in code
4. ✅ Check server IP is correct: 10.109.241.164

### Server won't start:
1. ✅ Navigate to correct folder: `cd server`
2. ✅ Activate virtual environment first
3. ✅ Check Python is installed: `python --version`
4. ✅ Install requirements: `pip install -r requirements.txt`

---

## QUICK REFERENCE

| Item | Value |
|------|-------|
| Server IP | http://10.109.241.164:5000 |
| Local Access | http://127.0.0.1:5000 |
| WiFi SSID | DJ_WIFI |
| WiFi Password | Jemo2005 |
| Port | 5000 |
| Database | attendance.db |
| Rooms | 12 (ROOM_01 to ROOM_12) |
| ESP8266 Timeout | 5 seconds |

---

## SUPPORT

If you encounter any issues:
1. Check the troubleshooting section above
2. Review Serial Monitor output on ESP8266
3. Check Flask server console for errors
4. Verify firewall settings
5. Restart Flask server and try again

