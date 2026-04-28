# PowerShell script to build executable
Write-Host "========================================" -ForegroundColor Cyan
Write-Host "Building Python Biometric App Executable" -ForegroundColor Cyan
Write-Host "========================================" -ForegroundColor Cyan
Write-Host ""

# Check if Python is available
try {
    $pythonVersion = python --version 2>&1
    Write-Host "Found: $pythonVersion" -ForegroundColor Green
} catch {
    Write-Host "ERROR: Python is not installed or not in PATH" -ForegroundColor Red
    Write-Host "Please install Python 3.13 or later" -ForegroundColor Red
    Read-Host "Press Enter to exit"
    exit 1
}

Write-Host "Step 1: Installing PyInstaller..." -ForegroundColor Yellow
python -m pip install --upgrade pip
python -m pip install pyinstaller

Write-Host ""
Write-Host "Step 2: Installing dependencies..." -ForegroundColor Yellow
python -m pip install -r requirements.txt

Write-Host ""
Write-Host "Step 3: Building executable..." -ForegroundColor Yellow
pyinstaller --name="BiometricAttendanceApp" `
    --onefile `
    --windowed `
    --icon=NONE `
    --add-data "sembast_db.py;." `
    --hidden-import=ttkbootstrap `
    --hidden-import=tkcalendar `
    --hidden-import=zk `
    --hidden-import=requests `
    --hidden-import=sembast_db `
    --collect-all ttkbootstrap `
    --collect-all tkcalendar `
    main.py

Write-Host ""
Write-Host "========================================" -ForegroundColor Cyan
Write-Host "Build Complete!" -ForegroundColor Green
Write-Host "========================================" -ForegroundColor Cyan
Write-Host ""
Write-Host "The executable is located at:" -ForegroundColor Yellow
Write-Host "dist\BiometricAttendanceApp.exe" -ForegroundColor Green
Write-Host ""
Write-Host "You can now copy this .exe file to any Windows system" -ForegroundColor Cyan
Write-Host "and run it without Python installed." -ForegroundColor Cyan
Write-Host ""
Read-Host "Press Enter to exit"

