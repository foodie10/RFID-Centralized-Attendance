#!/usr/bin/env python3
"""
RFID System Setup & Firewall Configuration Script
Run this as Administrator to automatically fix firewall issues
"""

import subprocess
import sys
import os
from pathlib import Path

def is_admin():
    """Check if script is running as administrator"""
    try:
        return os.getuid() == 0
    except AttributeError:
        # Windows
        import ctypes
        try:
            return ctypes.windll.shell.IsUserAnAdmin()
        except:
            return False

def add_firewall_rule():
    """Add Windows Firewall rule for Flask port 5000"""
    print("\n" + "="*60)
    print("ADDING WINDOWS FIREWALL RULES")
    print("="*60)
    
    rules = [
        {
            "name": "Flask RFID Server - Inbound",
            "dir": "in",
            "port": "5000"
        },
        {
            "name": "Flask RFID Server - Outbound",
            "dir": "out",
            "port": "5000"
        }
    ]
    
    for rule in rules:
        try:
            cmd = f'netsh advfirewall firewall add rule name="{rule["name"]}" dir={rule["dir"]} action=allow protocol=tcp localport={rule["port"]} enable=yes'
            print(f"\nAdding rule: {rule['name']}")
            print(f"Command: {cmd}")
            
            result = subprocess.run(cmd, shell=True, capture_output=True, text=True)
            
            if result.returncode == 0 or "already exists" in result.stdout.lower():
                print(f"✅ SUCCESS: {rule['name']}")
            else:
                print(f"⚠️  WARNING: {result.stdout}")
                if result.stderr:
                    print(f"Error: {result.stderr}")
        except Exception as e:
            print(f"❌ ERROR: {e}")
    
    print("\n" + "="*60)
    print("FIREWALL CONFIGURATION COMPLETE")
    print("="*60)

def verify_server():
    """Verify Flask server configuration"""
    print("\n" + "="*60)
    print("VERIFYING SERVER CONFIGURATION")
    print("="*60)
    
    server_dir = Path(__file__).parent / "server"
    app_file = server_dir / "app.py"
    db_file = server_dir / "attendance.db"
    requirements_file = server_dir / "requirements.txt"
    
    checks = {
        "Server Directory": server_dir.exists(),
        "Flask App (app.py)": app_file.exists(),
        "Database": db_file.exists(),
        "Requirements": requirements_file.exists(),
    }
    
    print("\nConfiguration Checks:")
    for check, result in checks.items():
        status = "✅" if result else "❌"
        print(f"  {status} {check}")
    
    if all(checks.values()):
        print("\n✅ All checks passed! Server is ready.")
    else:
        print("\n⚠️  Some components are missing. Please verify installation.")
    
    print("\n" + "="*60)

def print_instructions():
    """Print setup instructions"""
    print("\n" + "="*60)
    print("NEXT STEPS")
    print("="*60)
    print("""
1. FIREWALL
   ✅ Windows Firewall rules have been added
   
2. START FLASK SERVER
   Open PowerShell/CMD and run:
   
   cd C:\\Users\\Admin\\Desktop\\RFID_Centralized_Attendance\\server
   .\.venv\\Scripts\\Activate
   python app.py
   
3. ACCESS ON MOBILE
   Go to: http://10.109.241.164:5000
   (Make sure mobile is on DJ_WIFI network)
   
4. UPLOAD HARDWARE CODE
   Use COMPLETE_HARDWARE_CODE.ino in Arduino IDE
   Upload to each ESP8266 room device
   
5. VERIFY CONNECTION
   Check Serial Monitor on ESP8266 for:
   - WiFi connected
   - Server URL confirmed
   - RFID waiting message

For more details, see: SETUP_GUIDE.md
""")
    print("="*60 + "\n")

def main():
    """Main execution"""
    print("\n")
    print("╔" + "="*58 + "╗")
    print("║" + " "*58 + "║")
    print("║" + "  RFID CENTRALIZED ATTENDANCE SYSTEM".center(58) + "║")
    print("║" + "  Setup & Firewall Configuration".center(58) + "║")
    print("║" + " "*58 + "║")
    print("╚" + "="*58 + "╝")
    
    # Check admin privileges
    if not is_admin():
        print("\n⚠️  WARNING: This script requires Administrator privileges!")
        print("\nPlease right-click this script and select:")
        print("'Run as administrator'")
        print("\nOr run in PowerShell with:")
        print("Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser")
        sys.exit(1)
    
    # Add firewall rules
    add_firewall_rule()
    
    # Verify server
    verify_server()
    
    # Print instructions
    print_instructions()

if __name__ == "__main__":
    main()
