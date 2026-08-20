@echo off
REM This script adds a Windows Firewall rule to allow Flask on port 5000
REM Right-click this file and select "Run as Administrator"

echo Adding Windows Firewall rule for Flask RFID Server...
netsh advfirewall firewall add rule name="Flask RFID Server" dir=in action=allow protocol=tcp localport=5000 enable=yes
netsh advfirewall firewall add rule name="Flask RFID Server Out" dir=out action=allow protocol=tcp localport=5000 enable=yes

if %errorlevel% equ 0 (
    echo.
    echo SUCCESS! Firewall rule added.
    echo Your mobile should now be able to access: http://10.109.241.164:5000
    echo.
) else (
    echo ERROR! Please run this file as Administrator.
    echo Right-click the file and select "Run as Administrator"
)

pause
