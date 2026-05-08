@echo off
echo Starting Face Recognition Attendance System...

:: Start Backend
start cmd /k "python server.py"

:: Start Frontend
cd frontend
start cmd /k "npm run dev"

:: Open Browser
timeout /t 5
start http://localhost:5173

echo System is starting! Please wait a few seconds for the browser to open.
pause
