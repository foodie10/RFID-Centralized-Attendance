# 🔐 WINDOWS FIREWALL FIX - VISUAL GUIDE

## ⚠️ Why This Matters

Your mobile shows: **"ERR_CONNECTION_TIMED_OUT"**

This means Windows Firewall is blocking port 5000.

**Solution: Add a firewall rule to allow Flask server**

---

## 🎯 FASTEST METHOD (30 seconds)

### Step 1: Run firewall_fix.bat

**Location:**
```
C:\Users\Admin\Desktop\RFID_Centralized_Attendance\firewall_fix.bat
```

**Steps:**
1. **Find** the file in Windows Explorer
2. **Right-click** on `firewall_fix.bat`
3. Select **"Run as administrator"**

![Right-click Menu]
├── Run as administrator ← CLICK THIS
├── Run
├── Open
└── Properties

4. Click **"Yes"** if prompted by User Account Control

![UAC Prompt]
Do you want to allow this app to make changes?
┌─────────────────┐
│ No  │    Yes ✓  │
└─────────────────┘

5. **Wait** for success message
6. **Close** the window

---

## 🔧 METHOD 2 - Python Script (20 seconds)

### Step 1: Run setup.py

**Location:**
```
C:\Users\Admin\Desktop\RFID_Centralized_Attendance\setup.py
```

**Steps:**
1. Right-click `setup.py`
2. Select **"Run with Python"**
3. When prompted, **allow as administrator**
4. Script will:
   - Add firewall rules
   - Verify configuration
   - Show next steps

---

## 🛡️ METHOD 3 - Manual Windows Firewall Settings

### Step 1: Open Windows Firewall

**Steps:**
1. Press **Windows Key + S** to search
2. Type: `Firewall & network protection`
3. Click the result

![Windows Search]
Search box: "Firewall & network"
Results:
└─ Firewall & network protection

### Step 2: Allow App Through Firewall

**Steps:**
1. Click **"Allow an app through firewall"** (right side)

![Firewall Settings]
┌─────────────────────────────────────┐
│ Windows Defender Firewall           │
├─────────────────────────────────────┤
│                                     │
│ Allow an app through firewall ──→ CLICK
│                                     │
└─────────────────────────────────────┘

2. Click **"Change settings"** (button at top)

![Firewall Options]
┌─────────────────────────────┐
│ ✓ Change settings           │
│   Allowed apps              │
│   Advanced settings          │
└─────────────────────────────┘

3. Click **"Allow another app"** (button at bottom)

![Add App Dialog]
┌──────────────────────┐
│ Add an app           │
│ Browse │ Add │ Remove│
│                      │
│ ✓ Private            │
│ ✓ Public             │
└──────────────────────┘

### Step 3: Select Python

**Steps:**
1. Click **"Browse"** button
2. Navigate to: 
   ```
   C:\Users\Admin\AppData\Local\Programs\Python\Python*
   ```
3. Select: **python.exe**
4. Click **"Add"**
5. Make sure both **Private** and **Public** are checked ✓

### Step 4: Click OK

Click **"OK"** to save changes

---

## ⚡ METHOD 4 - PowerShell Command (Advanced)

### Step 1: Open PowerShell as Administrator

**Steps:**
1. Press **Windows Key**
2. Type: `PowerShell`
3. **Right-click** "Windows PowerShell"
4. Click **"Run as administrator"**

### Step 2: Copy-Paste Command

```powershell
netsh advfirewall firewall add rule name="Flask RFID Server" dir=in action=allow protocol=tcp localport=5000 enable=yes
```

### Step 3: Press Enter

Wait for success message:
```
Ok.
```

---

## ✅ VERIFICATION

### How to Verify Firewall Rule Was Added

**Method 1: Using firewall_fix.bat**
- If you see: "SUCCESS! Firewall rule added."
- Then firewall is configured ✅

**Method 2: Check in Settings**
1. Go to: Windows Defender Firewall
2. Click: "Allow an app through firewall"
3. Scroll down and look for:
   - "Flask RFID Server - Inbound" ✅
   - "Flask RFID Server - Outbound" ✅

**Method 3: Test Mobile Access**
1. Start Flask server: `python app.py`
2. On mobile: Go to http://10.109.241.164:5000
3. If page loads → Firewall is fixed ✅

---

## 🔄 AFTER FIXING FIREWALL

### Now Test Mobile Access:

1. **Make sure Flask server is running**
   ```bash
   cd C:\Users\Admin\Desktop\RFID_Centralized_Attendance\server
   .\.venv\Scripts\Activate
   python app.py
   ```

2. **Open mobile browser**
   - Check mobile is on **DJ_WIFI** network
   - Go to: **http://10.109.241.164:5000**

3. **Expected Result**
   - You should see: RFID Campus Connect login page
   - NOT: "ERR_CONNECTION_TIMED_OUT"

---

## 🆘 STILL NOT WORKING?

### Check These:

**☑️ Firewall rule added?**
- Run: `firewall_fix.bat` again
- Or check manually in Windows Defender Firewall

**☑️ Flask server running?**
- Terminal should show:
  ```
  Running on http://10.109.241.164:5000
  Press CTRL+C to quit
  ```
- If not: `cd server` then `python app.py`

**☑️ Mobile on same WiFi?**
- Mobile Settings → WiFi
- Should be connected to: **DJ_WIFI**
- PC also on: **DJ_WIFI**

**☑️ Correct URL?**
- Use: http://10.109.241.164:5000
- NOT: localhost
- NOT: 127.0.0.1 (that's only for PC)

**☑️ Firewall blocking?**
- Try disabling firewall temporarily to test
- (Just for testing, then re-enable with rule)

---

## 📋 QUICK CHECKLIST

| Item | Status | Action |
|------|--------|--------|
| Firewall rule added | ❓ | Run firewall_fix.bat |
| Flask server running | ❓ | `python app.py` |
| Mobile on DJ_WIFI | ❓ | Check WiFi settings |
| URL is correct | ❓ | Use http://10.109.241.164:5000 |

---

## 🎯 NEXT STEPS

Once firewall is fixed:
1. ✅ Mobile can access the page
2. ✅ Start using the system
3. ✅ Upload hardware code to ESP8266
4. ✅ Register students
5. ✅ Start scanning RFID cards

---

## 📞 NEED HELP?

See documentation files:
- **README.md** - Overview
- **SETUP_GUIDE.md** - Detailed setup
- **FILES_SUMMARY.md** - What's what

---

**Firewall is the only thing blocking you from success!**
**Run firewall_fix.bat and mobile access will work!** 🎉

