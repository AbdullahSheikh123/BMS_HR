@echo off
echo ========================================
echo Building Python Biometric App Executable
echo ========================================
echo.

REM Check if Python is available
python --version >nul 2>&1
if errorlevel 1 (
    echo ERROR: Python is not installed or not in PATH
    echo Please install Python 3.13 or later
    pause
    exit /b 1
)

echo Step 1: Installing PyInstaller...
python -m pip install --upgrade pip
python -m pip install pyinstaller

echo.
echo Step 2: Installing dependencies...
python -m pip install -r requirements.txt

echo.
echo Step 3: Building executable...
pyinstaller --name="BiometricAttendanceApp" ^
    --onefile ^
    --windowed ^
    --icon=NONE ^
    --add-data "sembast_db.py;." ^
    --hidden-import=ttkbootstrap ^
    --hidden-import=tkcalendar ^
    --hidden-import=zk ^
    --hidden-import=requests ^
    --hidden-import=sembast_db ^
    --collect-all ttkbootstrap ^
    --collect-all tkcalendar ^
    main.py

echo.
echo ========================================
echo Build Complete!
echo ========================================
echo.
echo The executable is located at:
echo dist\BiometricAttendanceApp.exe
echo.
echo You can now copy this .exe file to any Windows system
echo and run it without Python installed.
echo.
pause

