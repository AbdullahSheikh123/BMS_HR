# Building Executable (.exe) for Python Biometric Attendance App

This guide will help you create a standalone Windows executable (.exe) file that can run on any Windows system without Python installed.

## Prerequisites

1. **Python 3.13** (or Python 3.11+) installed on your system
2. **Windows OS** (Windows 10/11 recommended)
3. **Internet connection** (for downloading dependencies)

## Quick Build (Automated)

### Option 1: Using the Batch Script (Recommended)

1. **Open Command Prompt** or PowerShell in the `python_biometric_app` folder
2. **Run the build script:**
   ```batch
   build_exe.bat
   ```
3. **Wait for the build to complete** (may take 2-5 minutes)
4. **Find your executable** in the `dist` folder: `dist\BiometricAttendanceApp.exe`

## Manual Build Steps

If you prefer to build manually or the batch script doesn't work:

### Step 1: Install PyInstaller

Open Command Prompt/PowerShell and run:
```batch
python -m pip install --upgrade pip
python -m pip install pyinstaller
```

### Step 2: Install Dependencies

Make sure all required packages are installed:
```batch
python -m pip install -r requirements.txt
```

### Step 3: Build the Executable

Run PyInstaller with the following command:
```batch
pyinstaller --name="BiometricAttendanceApp" --onefile --windowed --add-data "sembast_db.py;." --hidden-import=ttkbootstrap --hidden-import=tkcalendar --hidden-import=zk --hidden-import=requests --hidden-import=sembast_db --collect-all ttkbootstrap --collect-all tkcalendar main.py
```

### Step 4: Find Your Executable

After the build completes, you'll find the executable at:
```
dist\BiometricAttendanceApp.exe
```

## What Gets Created

After building, you'll see:
- **`dist/`** folder - Contains the final executable
- **`build/`** folder - Temporary build files (can be deleted)
- **`BiometricAttendanceApp.spec`** - Build configuration file

## Distributing the Application

### To Run on Another System:

1. **Copy the executable:**
   - Copy `dist\BiometricAttendanceApp.exe` to the target system
   - No Python installation needed!

2. **First Run:**
   - The app will create a database file (`lucrumaccess_control.db`) in the parent directory
   - Make sure the app has write permissions in its directory

3. **Database Location:**
   - The database file will be created at: `../lucrumaccess_control.db` (relative to the .exe location)
   - You may want to place the .exe in a dedicated folder

## Troubleshooting

### Issue: "Python is not recognized"
**Solution:** Add Python to your system PATH or use the full path to Python

### Issue: "Module not found" errors
**Solution:** Make sure all dependencies are installed:
```batch
python -m pip install -r requirements.txt
python -m pip install pyinstaller
```

### Issue: Antivirus flags the .exe
**Solution:** This is common with PyInstaller executables. You may need to:
- Add an exception in your antivirus
- Sign the executable with a code signing certificate (for production)

### Issue: App crashes on startup
**Solution:** 
- Check if all required files are included
- Run from Command Prompt to see error messages:
  ```batch
  BiometricAttendanceApp.exe
  ```

### Issue: Database not found
**Solution:** The app creates the database automatically. Make sure:
- The app has write permissions
- The directory structure is correct

## Advanced Options

### Create a Custom Icon

1. Create or download an `.ico` file
2. Add `--icon=your_icon.ico` to the PyInstaller command

### Reduce File Size

Add these options to reduce size (may affect compatibility):
```batch
--exclude-module matplotlib
--exclude-module numpy
--exclude-module pandas
```

### Include Additional Files

To include other files (like config files):
```batch
--add-data "config.json;."
```

## File Structure After Build

```
python_biometric_app/
├── dist/
│   └── BiometricAttendanceApp.exe  ← Your executable (copy this!)
├── build/                           ← Can be deleted
├── BiometricAttendanceApp.spec      ← Build config
├── main.py
├── sembast_db.py
└── requirements.txt
```

## Notes

- **File Size:** The executable will be around 50-100 MB (includes Python runtime)
- **First Launch:** May take a few seconds to start (extracting files)
- **Antivirus:** Some antivirus software may flag PyInstaller executables as suspicious
- **Database:** The database file is created automatically on first run

## Support

If you encounter issues:
1. Check the error messages in Command Prompt
2. Verify all dependencies are installed
3. Make sure Python version is 3.11 or higher
4. Try rebuilding with `--clean` flag: `pyinstaller --clean ...`

