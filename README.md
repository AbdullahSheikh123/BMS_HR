# Python Biometric Attendance App

A modern, real-time GUI app for managing ZKTeco attendance machines, fetching logs, and syncing with Frappe HR Check-In. Uses a Sembast-style JSON-lines DB for local storage.

## Features
- Modern Tkinter + ttkbootstrap GUI
- Add/manage ZKTeco attendance machines
- Fetch real-time logs from devices
- View and sync logs to Frappe HR Check-In
- Secure login to Frappe (host, username, password)
- All data stored in a Sembast-style JSON-lines DB

## Setup
1. Install Python 3.8+
2. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```
3. Run the app:
   ```bash
   python main.py
   ```

## Usage
- On first launch, log in with your Frappe credentials and host.
- Add your ZKTeco attendance machines (IP, port, device ID, name).
- Fetch logs and sync to Frappe HR Check-In.

--- 