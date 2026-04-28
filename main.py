import tkinter as tk
from tkinter import messagebox, ttk
import ttkbootstrap as tb
from ttkbootstrap.constants import *

import requests
from sembast_db import SembastDB
from zk import ZK, const
from tkcalendar import DateEntry
import json
import os
import sys
import threading
import time

# Save the original ttk.Entry for monkey-patching workaround
_original_ttk_entry = ttk.Entry

# Get database file path - works for both script and exe
def get_db_path():
    """Get database path that works for both script and exe"""
    if getattr(sys, 'frozen', False):
        # Running as compiled exe
        base_path = os.path.dirname(sys.executable)
    else:
        # Running as script
        base_path = os.path.dirname(os.path.abspath(__file__))
        base_path = os.path.dirname(base_path)  # Go up one level
    db_path = os.path.join(base_path, 'lucrumaccess_control.db')
    return db_path

DB_FILE = get_db_path()


def get_app_config_dir():
    """Directory for last_login.json and machines.json (exe folder or folder containing main.py)."""
    if getattr(sys, "frozen", False):
        return os.path.dirname(sys.executable)
    return os.path.dirname(os.path.abspath(__file__))


def last_login_json_path():
    return os.path.join(get_app_config_dir(), "last_login.json")


def machines_json_path():
    return os.path.join(get_app_config_dir(), "machines.json")


def frappe_login(host, username, password):
    try:
        url = f"{host.rstrip('/')}/api/method/login"
        session = requests.Session()
        resp = session.post(url, data={"usr": username, "pwd": password}, timeout=10)
        if resp.status_code == 200 and resp.json().get('message') == 'Logged In':
            return session
        else:
            return None
    except Exception as e:
        print(f"Login error: {e}")
        return None

class LoginWindow:
    def __init__(self, root, on_success):
        self.root = root
        self.on_success = on_success
        self.root.title("Frappe Login - Attendance App")
        self.root.geometry("400x300")
        try:
            self.root.state('zoomed')
        except:
            self.root.attributes('-zoomed', True)
        self.style = tb.Style("superhero")
        self.frame = tb.Frame(self.root, padding=30)
        self.frame.pack(expand=True)

        tb.Label(self.frame, text="Frappe Host", font=("Segoe UI", 12)).pack(pady=5)
        self.host_entry = tb.Entry(self.frame, width=30)
        self.host_entry.pack(pady=5)
        tb.Label(self.frame, text="Username", font=("Segoe UI", 12)).pack(pady=5)
        self.user_entry = tb.Entry(self.frame, width=30)
        self.user_entry.pack(pady=5)
        tb.Label(self.frame, text="Password", font=("Segoe UI", 12)).pack(pady=5)
        self.pass_entry = tb.Entry(self.frame, width=30, show="*")
        self.pass_entry.pack(pady=5)
        self.login_btn = tb.Button(self.frame, text="Login", style="success.TButton", command=self.try_login)
        self.login_btn.pack(pady=8)
        self.quick_login_btn = tb.Button(
            self.frame,
            text="Quick login (saved credentials)",
            style="info.TButton",
            command=self.quick_login,
        )
        self.quick_login_btn.pack(pady=(0, 16))
        self.status_label = tb.Label(self.frame, text="", font=("Segoe UI", 10))
        self.status_label.pack(pady=(0, 8))

        # Load last login details if available
        self._load_last_login()
        self._try_auto_login()

    def _load_last_login(self):
        data = self._read_saved_login()
        if not data:
            return
        self.host_entry.insert(0, data.get("host", ""))
        self.user_entry.insert(0, data.get("user", ""))
        pwd = data.get("password", data.get("pwd", ""))
        if pwd:
            self.pass_entry.insert(0, pwd)

    def _read_saved_login(self):
        path = last_login_json_path()
        legacy = os.path.join(os.getcwd(), "last_login.json")
        try:
            if os.path.exists(path):
                with open(path, "r", encoding="utf-8") as f:
                    return json.load(f)
            if os.path.exists(legacy):
                with open(legacy, "r", encoding="utf-8") as f:
                    return json.load(f)
        except Exception as e:
            print(f"Error loading last login: {e}")
        return None

    def _try_auto_login(self):
        data = self._read_saved_login()
        if not data:
            return
        host = (data.get("host") or "").strip()
        user = (data.get("user") or "").strip()
        pwd = (data.get("password") or data.get("pwd") or "").strip()
        if not (host and user and pwd):
            return
        self.status_label.config(text="Logging in with saved credentials...")
        self.login_btn.config(state="disabled")
        self.quick_login_btn.config(state="disabled")
        threading.Thread(target=self._auto_login_with_saved, args=(host, user, pwd), daemon=True).start()

    def _auto_login_with_saved(self, host, user, pwd):
        session = frappe_login(host, user, pwd)
        self.root.after(0, lambda: self._handle_auto_login_result(session, host, user, pwd))

    def _handle_auto_login_result(self, session, host, user, pwd):
        self.login_btn.config(state="normal")
        self.quick_login_btn.config(state="normal")
        if session:
            self._save_last_login(host, user, pwd)
            self.on_success(session, host, user)
        else:
            self.status_label.config(text="Saved login failed. Please login manually.")

    def _save_last_login(self, host, user, password):
        try:
            with open(last_login_json_path(), "w", encoding="utf-8") as f:
                json.dump(
                    {"host": host, "user": user, "password": password},
                    f,
                    indent=2,
                )
        except Exception as e:
            print(f"Error saving last login: {e}")

    def try_login(self):
        host = self.host_entry.get().strip()
        user = self.user_entry.get().strip()
        pwd = self.pass_entry.get().strip()
        if not (host and user and pwd):
            messagebox.showerror("Error", "All fields are required.")
            return
        session = frappe_login(host, user, pwd)
        if session:
            self._save_last_login(host, user, pwd)
            self.on_success(session, host, user)
        else:
            messagebox.showerror("Login Failed", "Invalid credentials or server error.")

    def quick_login(self):
        path = last_login_json_path()
        legacy = os.path.join(os.getcwd(), "last_login.json")
        try:
            if os.path.exists(path):
                with open(path, "r", encoding="utf-8") as f:
                    data = json.load(f)
            elif os.path.exists(legacy):
                with open(legacy, "r", encoding="utf-8") as f:
                    data = json.load(f)
            else:
                messagebox.showwarning(
                    "Quick login",
                    "No saved credentials. Log in once with Login to save host, username, and password.",
                )
                return
        except Exception as e:
            messagebox.showerror("Quick login", f"Could not read saved login: {e}")
            return
        host = (data.get("host") or "").strip()
        user = (data.get("user") or "").strip()
        pwd = (data.get("password") or data.get("pwd") or "").strip()
        if not (host and user and pwd):
            messagebox.showerror(
                "Quick login",
                "Saved file is missing host, user, or password. Use Login once after filling all fields.",
            )
            return
        session = frappe_login(host, user, pwd)
        if session:
            self._save_last_login(host, user, pwd)
            self.on_success(session, host, user)
        else:
            messagebox.showerror("Quick login", "Saved credentials were rejected. Update password and use Login.")

class MainApp:
    def __init__(self, session, host, user, root):
        self.session = session
        self.host = host
        self.user = user
        self.db = SembastDB(DB_FILE)
        self._init_machines_storage()
        self.config = self._load_config()
        if self.db.get("employees") is not None:
            self.db.delete("employees")
        self.root = root  # Use the existing window
        self.root.title("Attendance Dashboard")
        self.root.geometry("900x600")
        # Maximize window on Windows
        try:
            self.root.state('zoomed')
        except:
            # Fallback for non-Windows systems
            self.root.attributes('-zoomed', True)
        tb.Label(self.root, text=f"Welcome, {user}", font=("Segoe UI", 16, "bold")).pack(pady=10)

        stats_frame = tb.Frame(self.root)
        stats_frame.pack(fill="x", padx=20, pady=(0, 10))
        self.total_logs_var = tk.StringVar(value="Total: 0")
        self.synced_logs_var = tk.StringVar(value="Synced: 0")
        self.failed_logs_var = tk.StringVar(value="Failed: 0")
        self.pending_logs_var = tk.StringVar(value="Pending: 0")
        tb.Label(stats_frame, textvariable=self.total_logs_var, font=("Segoe UI", 11, "bold")).pack(side="left", padx=(0, 20))
        tb.Label(stats_frame, textvariable=self.synced_logs_var, font=("Segoe UI", 11, "bold")).pack(side="left", padx=(0, 20))
        tb.Label(stats_frame, textvariable=self.failed_logs_var, font=("Segoe UI", 11, "bold")).pack(side="left", padx=(0, 20))
        tb.Label(stats_frame, textvariable=self.pending_logs_var, font=("Segoe UI", 11, "bold")).pack(side="left", padx=(0, 20))

        # Global Search Bar
        search_frame = tb.Frame(self.root)
        search_frame.pack(fill="x", padx=20, pady=(0, 5))
        tb.Label(search_frame, text="Global Search:", font=("Segoe UI", 10, "bold")).pack(side="left", padx=(0, 5))
        self.global_search_var = tk.StringVar()
        search_entry = tb.Entry(search_frame, textvariable=self.global_search_var, width=40)
        search_entry.pack(side="left", padx=(0, 5))
        tb.Button(search_frame, text="Search", style="info.TButton", command=self._global_search).pack(side="left")
        search_entry.bind('<Return>', lambda e: self._global_search())

        # Tabs
        self.notebook = tb.Notebook(self.root)
        self.notebook.pack(fill="both", expand=True, padx=20, pady=10)

        # Device Management Tab
        self.device_tab = tb.Frame(self.notebook)
        self.notebook.add(self.device_tab, text="Devices")
        self._build_device_tab()

        # Logs Tab
        self.logs_tab = tb.Frame(self.notebook)
        self.notebook.add(self.logs_tab, text="Logs")
        self._build_logs_tab()

        # Sync Tab
        self.sync_tab = tb.Frame(self.notebook)
        self.notebook.add(self.sync_tab, text="Sync")
        self._build_sync_tab()

        # Configuration Tab
        self.config_tab = tb.Frame(self.notebook)
        self.notebook.add(self.config_tab, text="Configuration")
        self._build_config_tab()

        self._build_errors_tab()

        self._stop_sync = False
        # One manual or auto fetch/sync at a time; auto uses non-blocking acquire
        self._fetch_sync_lock = threading.Lock()
        
        # Fetch logs immediately on startup (last 5 days) and then auto-sync
        def initial_fetch_and_sync():
            # Fetch logs from all devices immediately
            self._auto_fetch_logs_from_all_devices(blocking_lock=True)
            # Wait a bit then sync
            time.sleep(5)
            self._auto_sync_unsynced_logs(blocking_lock=True)
        threading.Thread(target=initial_fetch_and_sync, daemon=True).start()
        
        # Start auto-fetch and auto-sync (every 5 minutes)
        self._start_auto_fetch_and_sync()

        self.root.protocol("WM_DELETE_WINDOW", self._on_close)

    def _on_close(self):
        self._stop_sync = True
        self.root.destroy()

    def _init_machines_storage(self):
        """Devices live only in machines.json. Create file from legacy DB once, then drop devices from DB."""
        path = machines_json_path()
        if not os.path.exists(path):
            legacy = self.db.get_all("devices")
            if legacy:
                try:
                    with open(path, "w", encoding="utf-8") as f:
                        json.dump(legacy, f, indent=2)
                except Exception as e:
                    print(f"Error writing machines.json: {e}")
        if self.db.get("devices") is not None:
            self.db.delete("devices")

    def _get_devices(self):
        path = machines_json_path()
        if not os.path.exists(path):
            return []
        try:
            with open(path, "r", encoding="utf-8") as f:
                data = json.load(f)
            return data if isinstance(data, list) else []
        except Exception as e:
            print(f"Error loading machines.json: {e}")
            return []

    def _load_config(self):
        config = self.db.get("config")
        if not isinstance(config, dict):
            config = {}
        defaults = {"fetch_back_days": 4}
        for key, value in defaults.items():
            config.setdefault(key, value)
        return config

    def _save_config(self):
        self.db.set("config", self.config)

    def _build_config_tab(self):
        tb.Label(self.config_tab, text="Configuration", font=("Segoe UI", 14, "bold")).pack(pady=12, anchor="w", padx=10)
        form_frame = tb.Frame(self.config_tab, padding=10)
        form_frame.pack(fill="x", padx=10)

        tb.Label(form_frame, text="Fetch back days:", font=("Segoe UI", 11)).grid(row=0, column=0, sticky="e", padx=5, pady=5)
        self.fetch_back_days_var = tk.StringVar(value=str(self.config.get("fetch_back_days", 4)))
        tb.Entry(form_frame, textvariable=self.fetch_back_days_var, width=10).grid(row=0, column=1, sticky="w", padx=5, pady=5)
        tb.Label(form_frame, text="Number of backward days to fetch check-ins automatically.", font=("Segoe UI", 9), foreground="#555").grid(row=1, column=0, columnspan=2, sticky="w", padx=5)

        btn_frame = tb.Frame(self.config_tab, padding=10)
        btn_frame.pack(fill="x", padx=10, pady=10)
        tb.Button(btn_frame, text="Save Configuration", style="primary.TButton", command=self._save_config_values).pack(side="left")
        self.config_status_label = tb.Label(btn_frame, text="", font=("Segoe UI", 10))
        self.config_status_label.pack(side="left", padx=10)

    def _save_config_values(self):
        try:
            days = int(self.fetch_back_days_var.get().strip())
            if days < 0:
                raise ValueError("Fetch days must be non-negative")
        except Exception:
            messagebox.showerror("Invalid value", "Please enter a valid number of days.")
            return
        self.config["fetch_back_days"] = max(1, min(days, 30))
        self._save_config()
        self.config_status_label.config(text="Configuration saved.")

    def _persist_devices(self, devices):
        try:
            with open(machines_json_path(), "w", encoding="utf-8") as f:
                json.dump(devices, f, indent=2)
        except Exception as e:
            print(f"Error writing machines.json: {e}")

    def _machine_display_name(self, log):
        """Resolve machines.json entry name for log['device_id']; fallback to id or em dash."""
        did = log.get("device_id")
        key = "" if did is None else str(did).strip()
        for d in self._get_devices():
            if str(d.get("id", "")).strip() == key:
                name = (d.get("name") or "").strip()
                return name if name else key
        return key if key else "—"

    @staticmethod
    def _sync_state_label(log):
        """Pending / Failed / Synced for sync tab and Excel."""
        if log.get("synced"):
            return "Synced"
        if log.get("sync_failed"):
            return "Failed"
        return "Pending"

    def _merge_logs_into_db(self, changed_logs):
        if not changed_logs:
            return
        all_logs = self.db.get_all("logs") or []
        index = {
            (l.get("device_id"), l.get("user_id"), l.get("timestamp")): idx
            for idx, l in enumerate(all_logs)
        }
        for log in changed_logs:
            key = (log.get("device_id"), log.get("user_id"), log.get("timestamp"))
            if key in index:
                all_logs[index[key]] = log
            else:
                index[key] = len(all_logs)
                all_logs.append(log)
        self.db.set("logs", all_logs)

    def _auto_fetch_logs_from_all_devices(self, blocking_lock=False):
        """Fetch logs from all enabled devices for the last 5 days (including current day).

        If blocking_lock is False (periodic auto-fetch), skips when manual fetch/sync holds the lock.
        """
        from datetime import datetime, timedelta
        if not self._fetch_sync_lock.acquire(blocking=blocking_lock):
            return
        try:
            devices = self._get_devices()
            if not devices:
                return
            
            # Get date range based on configured back days
            fetch_days = int(self.config.get("fetch_back_days", 4))
            fetch_days = max(1, min(fetch_days, 30))
            to_dt = datetime.now().replace(hour=23, minute=59, second=59)
            from_dt = (datetime.now() - timedelta(days=fetch_days)).replace(hour=0, minute=0, second=0)
            
            enabled_devices = [d for d in devices if d.get("enable")]
            if not enabled_devices:
                return
            
            logs = self.db.get_all("logs") or []
            existing_log_keys = {
                (l.get("device_id"), l.get("user_id"), l.get("timestamp"))
                for l in logs
            }
            total_new_logs = 0
            
            for device in enabled_devices:
                try:
                    # Connect to device
                    zk = ZK(device['ip'], port=device['port'], timeout=5, password=0, force_udp=False, ommit_ping=False)
                    conn = zk.connect()
                    conn.disable_device()
                    
                    # Fetch attendance
                    attendance = conn.get_attendance()
                    
                    new_logs = []
                    for att in attendance:
                        log_time = att.timestamp
                        # Only process logs from last 5 days
                        if log_time < from_dt or log_time > to_dt:
                            continue
                        
                        log = {
                            "device_id": device['id'],
                            "user_id": att.user_id,
                            "timestamp": log_time.strftime('%Y-%m-%d %H:%M:%S'),
                            "punch": att.punch,
                            "synced": False
                        }
                        
                        # Avoid duplicates
                        key = (log['device_id'], log['user_id'], log['timestamp'])
                        if key not in existing_log_keys:
                            existing_log_keys.add(key)
                            new_logs.append(log)
                    
                    # Add new logs
                    logs.extend(new_logs)
                    total_new_logs += len(new_logs)
                    
                    conn.enable_device()
                    conn.disconnect()
                    
                except Exception as e:
                    self.log_error(f"Auto-fetch failed for device {device.get('name', device.get('id'))}: {e}")
                    continue
            
            # Save all logs
            if total_new_logs > 0:
                self.db.set("logs", logs)
                # Refresh UI if needed
                if hasattr(self, 'logs_table'):
                    self.root.after(0, self._refresh_logs_table)
                if hasattr(self, 'sync_logs_table'):
                    self.root.after(0, self._refresh_sync_table)
            
        except Exception as e:
            self.log_error(f"Error in auto-fetch logs: {e}")
        finally:
            self._fetch_sync_lock.release()

    def _auto_sync_unsynced_logs(self, blocking_lock=False):
        """Auto-sync unsynced logs to Frappe HR.

        If blocking_lock is False, skips when manual fetch/sync holds the lock.
        """
        from datetime import datetime
        if not self._fetch_sync_lock.acquire(blocking=blocking_lock):
            return
        try:
            logs = self.db.get_all("logs")
            if logs is None:
                logs = []
            
            # Get unsynced logs
            unsynced_logs = [log for log in logs if not log.get("synced", False)]
            if not unsynced_logs:
                return
            
            synced_count = 0
            failed_count = 0
            
            def persist_and_refresh_sync():
                self.db.set("logs", logs)
                if hasattr(self, "sync_logs_table"):
                    self.root.after(0, self._refresh_sync_table)
                if hasattr(self, "logs_table"):
                    self.root.after(0, self._refresh_logs_table)

            for log in unsynced_logs:
                try:
                    # Check if employee exists in Frappe HR
                    emp_id = log["user_id"]
                    emp_url = f"{self.host.rstrip('/')}/api/resource/Employee/{emp_id}"
                    emp_resp = self.session.get(emp_url, timeout=10)
                    
                    if emp_resp.status_code == 404:
                        log["sync_failed"] = True
                        self.log_error(f"Auto-sync skipped: Employee {emp_id} not found in Frappe")
                        persist_and_refresh_sync()
                        continue
                    elif emp_resp.status_code != 200:
                        log["sync_failed"] = True
                        failed_count += 1
                        self.log_error(f"Auto-sync failed: Employee check error {emp_resp.status_code} for {emp_id}")
                        persist_and_refresh_sync()
                        continue
                    
                    # Prepare payload
                    punch_val = log.get("punch", 1)
                    frappe_log_type = "IN" if punch_val == 0 else "OUT"
                    payload = {
                        "employee": log["user_id"],
                        "time": log["timestamp"],
                        "device_id": log["device_id"],
                        "log_type": frappe_log_type,
                    }
                    
                    # Check if already exists
                    checkin_url = f"{self.host.rstrip('/')}/api/resource/Employee Checkin?fields=[%22name%22]&filters=[[\"employee\",%22=%22,\"{log['user_id']}\"],[\"time\",%22=%22,\"{log['timestamp']}\"],[\"log_type\",%22=%22,\"{frappe_log_type}\"]]"
                    checkin_resp = self.session.get(checkin_url, timeout=10)
                    
                    if checkin_resp.status_code == 200:
                        data = checkin_resp.json()
                        if data.get("data") and len(data["data"]) > 0:
                            # Already exists
                            log["synced"] = True
                            log["synced_at"] = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
                            log.pop("sync_failed", None)
                            synced_count += 1
                            persist_and_refresh_sync()
                            continue
                    
                    # Try to sync
                    url = f"{self.host.rstrip('/')}/api/resource/Employee Checkin"
                    resp = self.session.post(url, json=payload, timeout=10)
                    
                    if resp.status_code in (200, 201):
                        log["synced"] = True
                        log["synced_at"] = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
                        log.pop("sync_failed", None)
                        synced_count += 1
                    else:
                        log["sync_failed"] = True
                        failed_count += 1
                        self.log_error(f"Auto-sync failed for {emp_id} at {log['timestamp']}: {resp.text}")
                    persist_and_refresh_sync()
                except Exception as e:
                    log["sync_failed"] = True
                    failed_count += 1
                    self.log_error(f"Auto-sync exception for {log.get('user_id')} at {log.get('timestamp')}: {e}")
                    persist_and_refresh_sync()
            
        except Exception as e:
            self.log_error(f"Error in auto-sync logs: {e}")
        finally:
            self._fetch_sync_lock.release()

    def _start_auto_fetch_and_sync(self):
        """Start periodic auto-fetch and auto-sync (every 5 minutes)"""
        def periodic_task():
            # Wait 5 minutes before first run
            time.sleep(300)
            
            while not self._stop_sync:
                try:
                    # Fetch logs from all devices (last 5 days); skip if manual work holds lock
                    self._auto_fetch_logs_from_all_devices(blocking_lock=False)
                    
                    # Wait a bit before syncing
                    time.sleep(10)
                    
                    # Auto-sync unsynced logs; skip if manual work holds lock
                    self._auto_sync_unsynced_logs(blocking_lock=False)
                    
                except Exception as e:
                    self.log_error(f"Error in periodic auto-fetch/sync: {e}")
                
                # Wait 5 minutes before next cycle
                if not self._stop_sync:
                    time.sleep(300)
        
        threading.Thread(target=periodic_task, daemon=True).start()

    def _global_search(self):
        query = self.global_search_var.get().strip().lower()
        if not query:
            messagebox.showinfo("Search", "Please enter a search term.")
            return
        results = []
        # Search logs
        for log in self.db.get_all("logs"):
            if any(query in str(log.get(k, "")).lower() for k in ("device_id", "user_id", "timestamp", "punch")):
                results.append(("Log", log))
        # Search devices
        for dev in self._get_devices():
            if any(query in str(dev.get(k, "")).lower() for k in ("id", "name", "ip", "port")):
                results.append(("Device", dev))
        # Search errors (newest first, same retention as Errors tab)
        for err in self._errors_newest_first(self._errors_apply_retention_persist()):
            if query in str(err.get("message", "")).lower() or query in str(err.get("timestamp", "")).lower():
                results.append(("Error", err))
        if not results:
            messagebox.showinfo("Search Results", "No results found.")
            return
        # Show results in a popup
        self._show_search_results(results)

    def _show_search_results(self, results):
        win = tk.Toplevel(self.root)
        win.title("Search Results")
        win.geometry("700x400")
        tree = ttk.Treeview(win, columns=("type", "data"), show="headings")
        tree.heading("type", text="Type")
        tree.heading("data", text="Data (summary)")
        tree.column("type", width=100, anchor="center")
        tree.column("data", width=580, anchor="w")
        for typ, data in results:
            summary = " | ".join(f"{k}: {v}" for k, v in data.items() if v and k != "synced")
            tree.insert("", "end", values=(typ, summary[:200]))
        tree.pack(fill="both", expand=True, padx=10, pady=10)
        ttk.Button(win, text="Close", command=win.destroy).pack(pady=5)

    def _cleanup_old_logs(self):
        """Delete logs that are:
        1. Successfully synced more than 48 hours ago
        2. Older than 5 days (regardless of sync status)
        """
        try:
            from datetime import datetime, timedelta
            logs = self.db.get_all("logs")
            if not logs:
                return
            
            now = datetime.now()
            forty_eight_hours_ago = now - timedelta(hours=48)
            five_days_ago = now - timedelta(days=5)
            
            logs_to_keep = []
            deleted_synced = 0
            deleted_old = 0
            
            for log in logs:
                should_delete = False
                
                # Check if log is older than 5 days
                try:
                    log_timestamp = datetime.strptime(log.get("timestamp", ""), '%Y-%m-%d %H:%M:%S')
                    if log_timestamp < five_days_ago:
                        should_delete = True
                        deleted_old += 1
                except (ValueError, TypeError):
                    # If timestamp is invalid, skip this check
                    pass
                
                # Check if log was synced successfully more than 48 hours ago
                if not should_delete and log.get("synced") == True:
                    synced_at = log.get("synced_at")
                    if synced_at:
                        try:
                            synced_time = datetime.strptime(synced_at, '%Y-%m-%d %H:%M:%S')
                            if synced_time < forty_eight_hours_ago:
                                should_delete = True
                                deleted_synced += 1
                        except (ValueError, TypeError):
                            # If synced_at is invalid, skip this check
                            pass
                
                if not should_delete:
                    logs_to_keep.append(log)
            
            # Update database with cleaned logs
            if deleted_synced > 0 or deleted_old > 0:
                self.db.set("logs", logs_to_keep)
                # Refresh UI if needed
                if hasattr(self, 'logs_table'):
                    self.root.after(0, self._refresh_logs_table)
                if hasattr(self, 'sync_logs_table'):
                    self.root.after(0, self._refresh_sync_table)
        except Exception as e:
            # Log error but don't crash the app
            self.log_error(f"Error during log cleanup: {e}")

    def _build_device_tab(self):
        # Add Device Form
        form = tb.Labelframe(self.device_tab, text="Add Device", padding=10)
        form.pack(fill="x", padx=10, pady=10)
        tb.Label(form, text="Device Name:").grid(row=0, column=0, sticky="e", padx=5, pady=5)
        tb.Label(form, text="Device ID:").grid(row=1, column=0, sticky="e", padx=5, pady=5)
        tb.Label(form, text="IP Address:").grid(row=2, column=0, sticky="e", padx=5, pady=5)
        tb.Label(form, text="Port:").grid(row=3, column=0, sticky="e", padx=5, pady=5)

        self.device_name_var = tk.StringVar()
        self.device_id_var = tk.StringVar()
        self.device_ip_var = tk.StringVar()
        self.device_port_var = tk.StringVar()
        self.device_enable_var = tk.BooleanVar(value=True)

        tb.Entry(form, textvariable=self.device_name_var, width=20).grid(row=0, column=1, padx=5, pady=5)
        tb.Entry(form, textvariable=self.device_id_var, width=20).grid(row=1, column=1, padx=5, pady=5)
        tb.Entry(form, textvariable=self.device_ip_var, width=20).grid(row=2, column=1, padx=5, pady=5)
        tb.Entry(form, textvariable=self.device_port_var, width=20).grid(row=3, column=1, padx=5, pady=5)
        tb.Checkbutton(form, text="Enable", variable=self.device_enable_var, style="success.TCheckbutton").grid(row=4, column=1, sticky="w", padx=5, pady=5)
        btn_frame = tb.Frame(form)
        btn_frame.grid(row=5, column=0, columnspan=2, pady=10)
        tb.Button(btn_frame, text="Add Device", style="primary.TButton", command=self.add_device).pack(side="left", padx=5)
        tb.Button(btn_frame, text="Test Connection", style="info.TButton", command=self.test_device_connection).pack(side="left", padx=5)

        # Device List
        self.device_list_frame = tb.Labelframe(self.device_tab, text="Registered Devices", padding=10)
        self.device_list_frame.pack(fill="both", expand=True, padx=10, pady=10)
        self.device_tree = tb.Treeview(self.device_list_frame, columns=("id", "name", "ip", "port", "enabled"), show="headings", height=8)
        for col, label in zip(["id", "name", "ip", "port", "enabled"], ["ID", "Name", "IP Address", "Port", "Enabled"]):
            self.device_tree.heading(col, text=label)
            self.device_tree.column(col, width=100 if col!="name" else 150, anchor="center")
        self.device_tree.pack(fill="both", expand=True)
        self._refresh_device_list()

        # Remove/Enable/Disable Buttons
        btn_frame = tb.Frame(self.device_list_frame)
        btn_frame.pack(pady=5)
        tb.Button(btn_frame, text="Remove Device", style="danger.TButton", command=self.remove_device).pack(side="left", padx=5)
        tb.Button(btn_frame, text="Toggle Enable", style="warning.TButton", command=self.toggle_enable_device).pack(side="left", padx=5)

    def add_device(self):
        name = self.device_name_var.get().strip()
        device_id = self.device_id_var.get().strip()
        ip = self.device_ip_var.get().strip()
        port = self.device_port_var.get().strip()
        enabled = self.device_enable_var.get()
        if not (name and device_id and ip and port):
            messagebox.showerror("Error", "All fields are required.")
            return
        try:
            port = int(port)
        except ValueError:
            messagebox.showerror("Error", "Port must be a number.")
            return
        device = {"id": device_id, "name": name, "ip": ip, "port": port, "enable": enabled}
        devices = list(self._get_devices())
        devices.append(device)
        self._persist_devices(devices)
        self._refresh_device_list()
        self._refresh_log_device_menu()
        # Only refresh filter menu if it exists
        if hasattr(self, 'filter_device_menu'):
            self._refresh_filter_device_menu()
        self.device_name_var.set("")
        self.device_id_var.set("")
        self.device_ip_var.set("")
        self.device_port_var.set("")
        self.device_enable_var.set(True)

    def test_device_connection(self):
        ip = self.device_ip_var.get().strip()
        port = self.device_port_var.get().strip()
        if not (ip and port):
            messagebox.showerror("Error", "IP and Port are required.")
            return
        try:
            port = int(port)
        except ValueError:
            messagebox.showerror("Error", "Port must be a number.")
            return
        zk = ZK(ip, port=port, timeout=5, password=0, force_udp=False, ommit_ping=False)
        try:
            conn = zk.connect()
            # Test connection by getting device info
            device_info = conn.get_firmware_version()
            conn.disconnect()
            messagebox.showinfo("Success", f"Connection successful!\nDevice Firmware: {device_info}")
        except Exception as e:
            self.log_error(f"Device connection failed: {e}")
            messagebox.showerror("Connection Failed", f"Could not connect: {e}")

    def _refresh_device_list(self):
        for row in self.device_tree.get_children():
            self.device_tree.delete(row)
        devices = self._get_devices()
        for d in devices:
            self.device_tree.insert("", "end", values=(d.get("id"), d.get("name"), d.get("ip"), d.get("port"), "Yes" if d.get("enable") else "No"))

    def remove_device(self):
        selected = self.device_tree.selection()
        if not selected:
            messagebox.showwarning("Warning", "Select a device to remove.")
            return
        item = self.device_tree.item(selected[0])
        device_id = item['values'][0]
        device_name = item['values'][1]
        # Confirm deletion
        if not messagebox.askyesno("Confirm Delete", f"Are you sure you want to remove device '{device_name}' (ID: {device_id})?"):
            return
        try:
            devices = list(self._get_devices())
            initial_count = len(devices)
            # Ensure we compare as strings to avoid type mismatch
            devices = [d for d in devices if str(d.get("id", "")) != str(device_id)]
            if len(devices) == initial_count:
                messagebox.showerror("Error", "Device not found in machines.json.")
                return
            self._persist_devices(devices)
            # Refresh UI immediately
            self._refresh_device_list()
            self._refresh_log_device_menu()
            # Only refresh filter menu if it exists
            if hasattr(self, 'filter_device_menu'):
                self._refresh_filter_device_menu()
            # Update the root window to ensure UI refresh
            self.root.update_idletasks()
            messagebox.showinfo("Success", f"Device '{device_name}' has been removed.")
        except Exception as e:
            messagebox.showerror("Error", f"Failed to remove device: {e}")
            self.log_error(f"Error removing device: {e}")

    def toggle_enable_device(self):
        selected = self.device_tree.selection()
        if not selected:
            messagebox.showwarning("Warning", "Select a device to enable/disable.")
            return
        item = self.device_tree.item(selected[0])
        device_id = item['values'][0]
        devices = list(self._get_devices())
        for d in devices:
            if d.get("id") == device_id:
                d["enable"] = not d.get("enable", True)
        self._persist_devices(devices)
        self._refresh_device_list()

    def _build_logs_tab(self):
        import datetime
        tb.Label(self.logs_tab, text="All Records", font=("Segoe UI", 14, "bold")).pack(pady=10, anchor="w")
        filter_frame = tb.Frame(self.logs_tab)
        filter_frame.pack(fill="x", padx=10, pady=5)
        # Type filter
        tb.Label(filter_frame, text="Type:").pack(side="left", padx=2)
        self.logs_type_var = tk.StringVar(value="All")
        type_menu = ttk.Combobox(filter_frame, textvariable=self.logs_type_var, width=10, state="readonly", values=["All", "Check-in", "Check-out"])
        type_menu.pack(side="left", padx=2)
        # Sync status filter
        tb.Label(filter_frame, text="Sync:").pack(side="left", padx=2)
        self.logs_status_filter_var = tk.StringVar(value="All")
        sync_menu = ttk.Combobox(filter_frame, textvariable=self.logs_status_filter_var, width=10, state="readonly", values=["All", "true", "false"])
        sync_menu.pack(side="left", padx=2)
        # Date range filter
        tb.Label(filter_frame, text="Date Range:").pack(side="left", padx=2)
        self.logs_from_date_var = tk.StringVar()
        self.logs_to_date_var = tk.StringVar()
        from_entry = tb.Entry(filter_frame, textvariable=self.logs_from_date_var, width=12)
        from_entry.pack(side="left", padx=2)
        from_entry.insert(0, datetime.date.today().strftime("%Y-%m-%d"))
        tb.Label(filter_frame, text="-").pack(side="left")
        to_entry = tb.Entry(filter_frame, textvariable=self.logs_to_date_var, width=12)
        to_entry.pack(side="left", padx=2)
        to_entry.insert(0, datetime.date.today().strftime("%Y-%m-%d"))
        tb.Button(filter_frame, text="Apply", style="info.TButton", command=self._logs_reset_and_refresh).pack(side="left", padx=8)

        # Sub-filter: employee user id from device
        subfilter_frame = tb.Frame(self.logs_tab)
        subfilter_frame.pack(fill="x", padx=10, pady=2)
        self.logs_emp_id_var = tk.StringVar()
        tb.Label(subfilter_frame, text="Employee ID:").pack(side="left", padx=2)
        tb.Entry(subfilter_frame, textvariable=self.logs_emp_id_var, width=18).pack(side="left", padx=2)

        # Device selection for log fetching
        device_frame = tb.Labelframe(self.logs_tab, text="Select Device", padding=10)
        device_frame.pack(fill="x", padx=10, pady=10)
        tb.Label(device_frame, text="Device:").pack(side="left", padx=5)
        self.log_device_var = tk.StringVar()
        self.log_device_menu = tb.Combobox(device_frame, textvariable=self.log_device_var, width=30, state="readonly")
        self.log_device_menu.pack(side="left", padx=5)
        self._refresh_log_device_menu()
        tb.Button(device_frame, text="Fetch Logs", command=self.fetch_logs).pack(side="left", padx=10)
        
        # Progress bar for fetch logs
        self.fetch_progress_frame = tb.Frame(self.logs_tab)
        self.fetch_progress_frame.pack(fill="x", padx=10, pady=5)
        self.fetch_progress_label = tb.Label(self.fetch_progress_frame, text="Fetching logs...", font=("Segoe UI", 9))
        self.fetch_progress_label.pack(side="left", padx=5)
        self.fetch_progress_bar = tb.Progressbar(self.fetch_progress_frame, mode='determinate', length=300)
        self.fetch_progress_bar.pack(side="left", padx=5, fill="x", expand=True)
        self.fetch_progress_percent = tb.Label(self.fetch_progress_frame, text="0%", font=("Segoe UI", 9))
        self.fetch_progress_percent.pack(side="left", padx=5)
        self.fetch_progress_frame.pack_forget()  # Hide initially
        
        # Action buttons frame
        action_frame = tb.Frame(self.logs_tab)
        action_frame.pack(fill="x", padx=10, pady=5)
        tb.Button(action_frame, text="Delete All Logs", style="danger.TButton", command=self.delete_all_logs).pack(side="left", padx=5)

        # Pagination controls
        pagination_frame = tb.Frame(self.logs_tab)
        pagination_frame.pack(fill="x", padx=10, pady=(0, 10))
        self.logs_prev_page_btn = tb.Button(pagination_frame, text="Previous", style="secondary.TButton", command=self._logs_prev_page)
        self.logs_prev_page_btn.pack(side="left", padx=5)
        self.logs_next_page_btn = tb.Button(pagination_frame, text="Next", style="secondary.TButton", command=self._logs_next_page)
        self.logs_next_page_btn.pack(side="left", padx=5)
        self.logs_page_label = tb.Label(pagination_frame, text="Page 1 of 1")
        self.logs_page_label.pack(side="left", padx=10)
        self.logs_summary_label = tb.Label(pagination_frame, text="Showing 0 of 0 records")
        self.logs_summary_label.pack(side="left", padx=10)

        self.logs_page = 1
        self.logs_page_size = 100

        # Logs Table with vertical scrollbar
        logs_frame = tb.Frame(self.logs_tab)
        logs_frame.pack(fill="both", expand=True, padx=10, pady=10)
        columns = ("type", "employee", "machine", "timestamp", "synced")
        self.logs_table = tb.Treeview(logs_frame, columns=columns, show="headings", height=15)
        for col, label in zip(columns, ["Type", "Employee", "Machine", "Timestamp", "Synced"]):
            self.logs_table.heading(col, text=label)
            self.logs_table.column(col, width=160 if col == "machine" else (180 if col == "timestamp" else 100), anchor="center")
        logs_scrollbar = ttk.Scrollbar(logs_frame, orient="vertical", command=self.logs_table.yview)
        self.logs_table.configure(yscrollcommand=logs_scrollbar.set)
        self.logs_table.pack(side="left", fill="both", expand=True)
        logs_scrollbar.pack(side="right", fill="y")
        self._refresh_logs_table()

    def _logs_prev_page(self):
        if getattr(self, 'logs_page', 1) > 1:
            self.logs_page -= 1
            self._refresh_logs_table()

    def _logs_next_page(self):
        self.logs_page += 1
        self._refresh_logs_table()

    def delete_all_logs(self):
        """Delete all logs from database after confirmation"""
        try:
            logs = self.db.get_all("logs")
            # Handle None or empty list
            if logs is None:
                logs = []
            
            # Also check UI table count as fallback
            ui_log_count = len(self.logs_table.get_children()) if hasattr(self, 'logs_table') else 0
            
            log_count = len(logs) if logs else 0
            
            # If database shows 0 but UI has logs, use UI count
            if log_count == 0 and ui_log_count > 0:
                log_count = ui_log_count
                # Try to get logs again - maybe database connection issue
                try:
                    logs = self.db.get_all("logs")
                    if logs is None:
                        logs = []
                    log_count = len(logs) if logs else ui_log_count
                except Exception as e:
                    self.log_error(f"Error re-reading logs: {e}")
                    # Use UI count if database read fails
                    if ui_log_count > 0:
                        log_count = ui_log_count
            
            if log_count == 0:
                messagebox.showinfo("Info", "No logs to delete.")
                return
            
            # Confirm deletion
            if not messagebox.askyesno("Confirm Delete All", 
                                       f"Are you sure you want to delete ALL {log_count} logs from the database?\n\nThis action cannot be undone."):
                return
            
            # Clear all logs
            self.db.set("logs", [])
            # Refresh UI
            self._refresh_logs_table()
            # Also refresh sync table if it exists
            if hasattr(self, 'sync_logs_table'):
                self._refresh_sync_table()
            messagebox.showinfo("Success", f"All {log_count} logs have been deleted successfully.")
        except Exception as e:
            messagebox.showerror("Error", f"Failed to delete logs: {e}")
            self.log_error(f"Error deleting all logs: {e}")

    def _refresh_log_device_menu(self):
        devices = self._get_devices()
        device_names = [f"{d.get('name')} ({d.get('ip')}:{d.get('port')})" for d in devices if d.get("enable")]
        self.log_device_menu['values'] = ["All"] + device_names
        if device_names:
            self.log_device_menu.current(0)

    def _refresh_filter_device_menu(self):
        devices = self._get_devices()
        device_names = [f"{d.get('name')} ({d.get('ip')}:{d.get('port')})" for d in devices if d.get("enable")]
        self.filter_device_menu['values'] = ["All"] + device_names
        self.filter_device_menu.current(0)

    def fetch_logs(self):
        from datetime import datetime
        devices = self._get_devices()
        if not devices:
            messagebox.showwarning("No Devices", "No devices available.")
            return
        selected = self.log_device_var.get()
        if not selected:
            messagebox.showwarning("No Device Selected", "Please select a device.")
            return
        # Find device by name/ip/port
        for d in devices:
            label = f"{d.get('name')} ({d.get('ip')}:{d.get('port')})"
            if label == selected:
                device = d
                break
        else:
            messagebox.showerror("Device Not Found", "Selected device not found.")
            return
        # Get date range from UI
        from_date = self.logs_from_date_var.get().strip()
        to_date = self.logs_to_date_var.get().strip()
        try:
            from_dt = datetime.strptime(from_date, "%Y-%m-%d").replace(hour=0, minute=0, second=0)
            to_dt = datetime.strptime(to_date, "%Y-%m-%d").replace(hour=23, minute=59, second=59)
        except Exception:
            from_dt = None
            to_dt = None
        # Run fetch in background thread with progress bar
        import threading
        
        def do_fetch():
            self._fetch_sync_lock.acquire()
            try:
                # Show progress bar
                self.root.after(0, lambda: self.fetch_progress_frame.pack(fill="x", padx=10, pady=5))
                self.root.after(0, lambda: self.fetch_progress_bar.config(value=0, maximum=100))
                self.root.after(0, lambda: self.fetch_progress_percent.config(text="0%"))
                self.root.after(0, lambda: self.fetch_progress_label.config(text="Connecting to device..."))
                
                # Connect to ZKTeco device
                zk = ZK(device['ip'], port=device['port'], timeout=5, password=0, force_udp=False, ommit_ping=False)
                conn = zk.connect()
                
                self.root.after(0, lambda: self.fetch_progress_bar.config(value=10))
                self.root.after(0, lambda: self.fetch_progress_percent.config(text="10%"))
                self.root.after(0, lambda: self.fetch_progress_label.config(text="Disabling device..."))
                
                conn.disable_device()
                
                self.root.after(0, lambda: self.fetch_progress_bar.config(value=20))
                self.root.after(0, lambda: self.fetch_progress_percent.config(text="20%"))
                self.root.after(0, lambda: self.fetch_progress_label.config(text="Fetching attendance data..."))
                
                attendance = conn.get_attendance()
                total_attendance = len(attendance)
                
                self.root.after(0, lambda: self.fetch_progress_bar.config(value=30))
                self.root.after(0, lambda: self.fetch_progress_percent.config(text="30%"))
                self.root.after(0, lambda: self.fetch_progress_label.config(text=f"Processing {total_attendance} records..."))
                
                logs = self.db.get_all("logs") or []
                existing_log_keys = {
                    (l.get('device_id'), l.get('user_id'), l.get('timestamp'))
                    for l in logs
                }
                new_logs = []
                
                for idx, att in enumerate(attendance):
                    log_time = att.timestamp
                    if from_dt and log_time < from_dt:
                        continue
                    if to_dt and log_time > to_dt:
                        continue
                    log = {
                        "device_id": device['id'],
                        "user_id": att.user_id,
                        "timestamp": att.timestamp.strftime('%Y-%m-%d %H:%M:%S'),
                        "punch": att.punch,
                        "synced": False
                    }
                    # Avoid duplicates (by device_id, user_id, timestamp)
                    key = (log['device_id'], log['user_id'], log['timestamp'])
                    if key not in existing_log_keys:
                        existing_log_keys.add(key)
                        new_logs.append(log)
                    
                    # Update progress (30% to 80%)
                    if total_attendance > 0:
                        progress = 30 + int((idx + 1) / total_attendance * 50)
                        percent_text = f"{progress}%"
                        current_idx = idx + 1
                        self.root.after(0, lambda p=progress, pt=percent_text, ci=current_idx, ta=total_attendance: self._update_fetch_progress(p, pt, f"Processing {ci}/{ta} records..."))
                
                self.root.after(0, lambda: self.fetch_progress_bar.config(value=85))
                self.root.after(0, lambda: self.fetch_progress_percent.config(text="85%"))
                self.root.after(0, lambda: self.fetch_progress_label.config(text="Saving logs to database..."))
                
                # Only add new logs
                logs.extend(new_logs)
                self.db.set("logs", logs)
                
                self.root.after(0, lambda: self.fetch_progress_bar.config(value=95))
                self.root.after(0, lambda: self.fetch_progress_percent.config(text="95%"))
                self.root.after(0, lambda: self.fetch_progress_label.config(text="Re-enabling device..."))
                
                conn.enable_device()
                conn.disconnect()
                
                # Complete progress
                self.root.after(0, lambda: self.fetch_progress_bar.config(value=100))
                self.root.after(0, lambda: self.fetch_progress_percent.config(text="100%"))
                self.root.after(0, lambda: self.fetch_progress_label.config(text="Complete!"))
                
                # Hide progress bar after a short delay
                self.root.after(500, lambda: self.fetch_progress_frame.pack_forget())
                
                # Refresh table and show success message
                self.root.after(0, lambda: self._refresh_logs_table())
                self.root.after(500, lambda: messagebox.showinfo("Success", f"Fetched {len(new_logs)} logs from device in selected date range."))
                
            except Exception as e:
                # Hide progress bar on error
                self.root.after(0, lambda: self.fetch_progress_frame.pack_forget())
                error_msg = f"Failed to fetch logs: {e}"
                self.root.after(0, lambda: messagebox.showerror("Error", error_msg))
                self.log_error(f"Error fetching logs: {e}")
            finally:
                self._fetch_sync_lock.release()
        
        threading.Thread(target=do_fetch, daemon=True).start()
    
    def _update_fetch_progress(self, value, percent_text, label_text):
        """Helper method to update progress bar safely"""
        self.fetch_progress_bar.config(value=value)
        self.fetch_progress_percent.config(text=percent_text)
        self.fetch_progress_label.config(text=label_text)

    def _refresh_logs_table(self):
        import threading
        def do_refresh():
            import datetime
            logs = self.db.get_all("logs")
            if logs is None:
                logs = []
            
            # Filters - get once
            type_filter = self.logs_type_var.get()
            sync_filter = self.logs_status_filter_var.get()
            emp_id_filter = self.logs_emp_id_var.get().strip()
            from_date = self.logs_from_date_var.get().strip()
            to_date = self.logs_to_date_var.get().strip()
            
            # Pre-parse date filters once
            from_dt = None
            to_dt = None
            from_date_str = None
            to_date_str = None
            if from_date:
                try:
                    from_dt = datetime.datetime.strptime(from_date, "%Y-%m-%d")
                    from_dt = from_dt.replace(hour=0, minute=0, second=0)
                    from_date_str = from_date  # For string comparison optimization
                except Exception:
                    pass
            if to_date:
                try:
                    to_dt = datetime.datetime.strptime(to_date, "%Y-%m-%d")
                    to_dt = to_dt.replace(hour=23, minute=59, second=59)
                    to_date_str = to_date  # For string comparison optimization
                except Exception:
                    pass
            
            # Pre-compute punch name mapping
            # 0 = Check-in, 1 = Check-out, 255 = Break Out (treat as Check-out)
            punch_name_map = {0: "Check-in", 1: "Check-out", 255: "Check-out"}
            
            # Pre-compute sync status strings
            sync_true_str = "true"
            sync_false_str = "false"
            
            filtered_logs = []
            
            # Optimize: Apply cheapest filters first, use string comparison for dates when possible
            for log in logs:
                # Quick string-based date filter (much faster than parsing)
                timestamp = log.get("timestamp", "")
                if not timestamp:
                    continue
                
                # String comparison for date filtering (faster than parsing)
                if from_date_str and timestamp < from_date_str:
                    continue
                if to_date_str and timestamp[:10] > to_date_str:  # Compare date part only
                    continue
                
                # If string comparison passed but we need exact time filtering, parse only then
                if from_dt or to_dt:
                    try:
                        log_dt = datetime.datetime.strptime(timestamp, "%Y-%m-%d %H:%M:%S")
                        if from_dt and log_dt < from_dt:
                            continue
                        if to_dt and log_dt > to_dt:
                            continue
                    except Exception:
                        continue
                
                # Sync filter (cheap - no parsing needed)
                synced_val = log.get("synced", False)
                synced_str = sync_true_str if synced_val else sync_false_str
                if sync_filter != "All" and synced_str != sync_filter:
                    continue
                
                # Type filter (cheap)
                punch_val = log.get("punch")
                # Map punch values: 0=Check-in, 1=Check-out, 255=Break Out (as Check-out), others default to Check-out
                punch_name = punch_name_map.get(punch_val, "Check-out")
                if type_filter != "All" and punch_name != type_filter:
                    continue
                
                # Employee ID filter (cheap - exact match)
                user_id = log.get("user_id", "")
                if emp_id_filter and emp_id_filter != user_id:
                    continue
                
                filtered_logs.append((log, punch_name))
            
            total_records = len(filtered_logs)
            total_pages = max(1, (total_records + self.logs_page_size - 1) // self.logs_page_size)
            if self.logs_page > total_pages:
                self.logs_page = total_pages
            start_index = (self.logs_page - 1) * self.logs_page_size
            end_index = start_index + self.logs_page_size
            page_rows = filtered_logs[start_index:end_index]
            
            # Batch insert into treeview for better performance
            def update_ui():
                # Clear table efficiently
                for row in self.logs_table.get_children():
                    self.logs_table.delete(row)
                
                # Prepare only page rows data
                rows_to_insert = []
                for log, punch_name in page_rows:
                    emp_id = log.get("user_id", "")
                    machine_label = self._machine_display_name(log)
                    synced_str = sync_true_str if log.get("synced", False) else sync_false_str
                    rows_to_insert.append((punch_name, emp_id, machine_label, log.get("timestamp", ""), synced_str))
                
                for row_data in rows_to_insert:
                    self.logs_table.insert("", "end", values=row_data)
                
                self.logs_page_label.config(text=f"Page {self.logs_page} of {total_pages}")
                self.logs_summary_label.config(text=f"Showing {len(page_rows)} of {total_records} records")
                self.logs_prev_page_button_state = "normal" if self.logs_page > 1 else "disabled"
                self.logs_next_page_button_state = "normal" if self.logs_page < total_pages else "disabled"
                self.logs_prev_page_btn.config(state=self.logs_prev_page_button_state)
                self.logs_next_page_btn.config(state=self.logs_next_page_button_state)
                self._update_summary_counts()
            
            # Update UI in main thread
            self.root.after(0, update_ui)
        
        threading.Thread(target=do_refresh, daemon=True).start()

    def _update_summary_counts(self):
        logs = self.db.get_all("logs") or []
        total = len(logs)
        synced = sum(1 for log in logs if log.get("synced", False))
        failed = sum(1 for log in logs if log.get("sync_failed", False) and not log.get("synced", False))
        pending = total - synced - failed
        self.total_logs_var.set(f"Total: {total}")
        self.synced_logs_var.set(f"Synced: {synced}")
        self.failed_logs_var.set(f"Failed: {failed}")
        self.pending_logs_var.set(f"Pending: {pending}")

    def _logs_reset_and_refresh(self):
        self.logs_page = 1
        self._refresh_logs_table()

    def _build_sync_tab(self):
        import datetime
        tb.Label(self.sync_tab, text="All Records", font=("Segoe UI", 14, "bold")).pack(pady=10, anchor="w")
        filter_frame = tb.Frame(self.sync_tab)
        filter_frame.pack(fill="x", padx=10, pady=5)
        # Type filter
        tb.Label(filter_frame, text="Type:").pack(side="left", padx=2)
        self.sync_type_var = tk.StringVar(value="All")
        type_menu = ttk.Combobox(filter_frame, textvariable=self.sync_type_var, width=10, state="readonly", values=["All", "Check-in", "Check-out"])
        type_menu.pack(side="left", padx=2)
        type_menu.bind("<<ComboboxSelected>>", lambda e: self._sync_reset_and_refresh())
        # Sync status filter
        tb.Label(filter_frame, text="Sync:").pack(side="left", padx=2)
        self.sync_status_filter_var = tk.StringVar(value="All")
        sync_menu = ttk.Combobox(filter_frame, textvariable=self.sync_status_filter_var, width=10, state="readonly", values=["All", "Pending", "Failed", "Synced"])
        sync_menu.pack(side="left", padx=2)
        sync_menu.bind("<<ComboboxSelected>>", lambda e: self._sync_reset_and_refresh())
        # Note: Date range filter removed - showing all available logs
        tb.Button(filter_frame, text="Refresh", style="info.TButton", command=self._sync_reset_and_refresh).pack(side="left", padx=8)

        # Sub-filter: employee user id from device
        subfilter_frame = tb.Frame(self.sync_tab)
        subfilter_frame.pack(fill="x", padx=10, pady=2)
        self.sync_emp_id_var = tk.StringVar()
        tb.Label(subfilter_frame, text="Employee ID:").pack(side="left", padx=2)
        tb.Entry(subfilter_frame, textvariable=self.sync_emp_id_var, width=18).pack(side="left", padx=2)

        # Pagination controls
        pagination_frame = tb.Frame(self.sync_tab)
        pagination_frame.pack(fill="x", padx=10, pady=(0, 10))
        self.sync_prev_page_btn = tb.Button(pagination_frame, text="Previous", style="secondary.TButton", command=self._sync_prev_page)
        self.sync_prev_page_btn.pack(side="left", padx=5)
        self.sync_next_page_btn = tb.Button(pagination_frame, text="Next", style="secondary.TButton", command=self._sync_next_page)
        self.sync_next_page_btn.pack(side="left", padx=5)
        self.sync_page_label = tb.Label(pagination_frame, text="Page 1 of 1")
        self.sync_page_label.pack(side="left", padx=10)
        self.sync_summary_label = tb.Label(pagination_frame, text="Showing 0 of 0 records")
        self.sync_summary_label.pack(side="left", padx=10)

        self.sync_page = 1
        self.sync_page_size = 100

        # Table
        sync_frame = tb.Frame(self.sync_tab)
        sync_frame.pack(fill="both", expand=True, padx=10, pady=10)
        columns = ("type", "employee", "machine", "timestamp", "synced")
        self.sync_logs_table = tb.Treeview(sync_frame, columns=columns, show="headings", height=15)
        for col, label in zip(columns, ["Type", "Employee", "Machine", "Timestamp", "Status"]):
            self.sync_logs_table.heading(col, text=label)
            self.sync_logs_table.column(col, width=160 if col == "machine" else (100 if col == "synced" else (180 if col == "timestamp" else 100)), anchor="center")
        sync_scrollbar = ttk.Scrollbar(sync_frame, orient="vertical", command=self.sync_logs_table.yview)
        self.sync_logs_table.configure(yscrollcommand=sync_scrollbar.set)
        self.sync_logs_table.pack(side="left", fill="both", expand=True)
        sync_scrollbar.pack(side="right", fill="y")

        # Footer
        footer_frame = tb.Frame(self.sync_tab)
        footer_frame.pack(fill="x", padx=10, pady=5, side="bottom")
        self.sync_counter_var = tk.StringVar(value="Synced: 0 | Pending: 0 | Failed: 0 | Total: 0")
        tb.Label(footer_frame, textvariable=self.sync_counter_var, font=("Segoe UI", 10, "bold")).pack(side="left", padx=2)
        tb.Button(footer_frame, text="Force Sync All", style="primary.TButton", command=self.sync_logs).pack(side="right", padx=5)
        tb.Button(footer_frame, text="Export to Excel", style="success.TButton", command=self._export_sync_to_excel).pack(side="right", padx=5)
        self.sync_progress = tb.Progressbar(footer_frame, orient="horizontal", length=200, mode="determinate")
        self.sync_progress.pack(side="left", padx=10)
        self._refresh_sync_table()

    def _sync_prev_page(self):
        if getattr(self, 'sync_page', 1) > 1:
            self.sync_page -= 1
            self._refresh_sync_table()

    def _sync_next_page(self):
        self.sync_page += 1
        self._refresh_sync_table()

    def _sync_reset_and_refresh(self):
        self.sync_page = 1
        self._refresh_sync_table()

    def _refresh_sync_table(self):
        import datetime
        # Clear table
        for row in self.sync_logs_table.get_children():
            self.sync_logs_table.delete(row)
        
        # Get logs from database
        try:
            logs = self.db.get_all("logs")
            if logs is None:
                logs = []
        except Exception as e:
            self.log_error(f"Error loading logs from database: {e}")
            logs = []
        
        # Filters (no date filter - show all logs)
        type_filter = self.sync_type_var.get()
        sync_filter = self.sync_status_filter_var.get()
        emp_id_filter = self.sync_emp_id_var.get().strip()
        
        filtered_logs = []
        
        for log in logs:
            # Skip logs with invalid timestamp format
            try:
                log_timestamp = log.get("timestamp", "")
                if not log_timestamp:
                    continue
                # Just validate timestamp format, don't filter by date
                datetime.datetime.strptime(log_timestamp, "%Y-%m-%d %H:%M:%S")
            except Exception:
                # Skip logs with invalid timestamp format
                continue
            # Type filter
            punch_val = log.get("punch")
            # Map punch values: 0=Check-in, 1=Check-out, 255=Break Out (as Check-out), others default to Check-out
            if punch_val == 0:
                punch_name = "Check-in"
            else:
                punch_name = "Check-out"  # Treat 1, 255, and any other value as Check-out
            if type_filter != "All" and punch_name != type_filter:
                continue
            state_label = MainApp._sync_state_label(log)
            if sync_filter != "All" and state_label != sync_filter:
                continue
            if emp_id_filter and emp_id_filter != log.get("user_id", ""):
                continue
            filtered_logs.append((log, punch_name))
        synced_count = 0
        failed_count = 0
        pending_count = 0
        total_records = len(filtered_logs)
        total_pages = max(1, (total_records + self.sync_page_size - 1) // self.sync_page_size)
        if self.sync_page > total_pages:
            self.sync_page = total_pages
        start_index = (self.sync_page - 1) * self.sync_page_size
        end_index = start_index + self.sync_page_size
        page_rows = filtered_logs[start_index:end_index]
        for log, punch_name in page_rows:
            emp_id = log.get("user_id", "")
            machine_label = self._machine_display_name(log)
            state_label = MainApp._sync_state_label(log)
            if state_label == "Synced":
                synced_count += 1
            elif state_label == "Failed":
                failed_count += 1
            else:
                pending_count += 1
            
            self.sync_logs_table.insert("", "end", values=(punch_name, emp_id, machine_label, log.get("timestamp", ""), state_label))
        
        self._sync_filtered_logs = [log for log, punch_name in filtered_logs]
        
        counter_text = f"Synced: {synced_count} | Pending: {pending_count} | Failed: {failed_count} | Total: {total_records}"
        self.sync_counter_var.set(counter_text)
        self.sync_page_label.config(text=f"Page {self.sync_page} of {total_pages}")
        self.sync_summary_label.config(text=f"Showing {len(page_rows)} of {total_records} records")
        self.sync_prev_page_btn.config(state="normal" if self.sync_page > 1 else "disabled")
        self.sync_next_page_btn.config(state="normal" if self.sync_page < total_pages else "disabled")
        self._update_summary_counts()

    def sync_logs(self):
        import threading
        FORCE_SYNC_CHUNK = 50

        def do_sync():
            from datetime import datetime
            all_logs = self.db.get_all("logs") or []
            logs = [log for log in all_logs if not log.get("synced", False)]
            if not logs:
                self.sync_counter_var.set("No pending logs to sync.")
                return
            self._fetch_sync_lock.acquire()
            try:
                total_logs = len(logs)
                synced_count = 0
                failed_count = 0
                total_chunks = (total_logs + FORCE_SYNC_CHUNK - 1) // FORCE_SYNC_CHUNK
                self.sync_counter_var.set(
                    f"Chunk 1/{total_chunks} | Synced: 0 | Failed: 0 | Pending: {total_logs} | Total: {total_logs}"
                )
                self.sync_progress['maximum'] = total_logs
                self.sync_progress['value'] = 0
                employee_cache = {}
                checkin_cache = {}
                for chunk_start in range(0, len(logs), FORCE_SYNC_CHUNK):
                    chunk = logs[chunk_start : chunk_start + FORCE_SYNC_CHUNK]
                    chunk_num = chunk_start // FORCE_SYNC_CHUNK + 1
                    for offset, log in enumerate(chunk):
                        i = chunk_start + offset + 1
                        try:
                            emp_id = log["user_id"]
                            if emp_id in employee_cache:
                                emp_exists = employee_cache[emp_id]
                            else:
                                emp_url = f"{self.host.rstrip('/')}/api/resource/Employee/{emp_id}"
                                emp_resp = self.session.get(emp_url, timeout=10)
                                emp_exists = emp_resp.status_code == 200
                                employee_cache[emp_id] = emp_exists
                            if not emp_exists:
                                log["sync_failed"] = True
                                failed_count += 1
                                error_msg = f"Failed to sync log for user {log['user_id']} at {log['timestamp']} (device {log['device_id']}): Employee not found or lookup failed."
                                self.log_error(error_msg)
                                status = "Failed"
                                self.sync_progress['value'] = i
                                self.sync_counter_var.set(
                                    f"Chunk {chunk_num}/{total_chunks} | Synced: {synced_count} | Failed: {failed_count} | Pending: {total_logs - i} | Total: {total_logs}"
                                )
                                self.root.update_idletasks()
                                continue
                            punch_val = log.get("punch", 1)
                            frappe_log_type = "IN" if punch_val == 0 else "OUT"
                            checkin_key = (log['user_id'], log['timestamp'], frappe_log_type)
                            if checkin_key in checkin_cache:
                                already_exists = checkin_cache[checkin_key]
                            else:
                                checkin_url = f"{self.host.rstrip('/')}/api/resource/Employee Checkin?fields=[%22name%22]&filters=[[\"employee\",%22=%22,\"{log['user_id']}\"],[\"time\",%22=%22,\"{log['timestamp']}\"],[\"log_type\",%22=%22,\"{frappe_log_type}\"]]"
                                checkin_resp = self.session.get(checkin_url, timeout=10)
                                already_exists = checkin_resp.status_code == 200 and checkin_resp.json().get("data") and len(checkin_resp.json().get("data")) > 0
                                checkin_cache[checkin_key] = already_exists
                            if already_exists:
                                log["synced"] = True
                                log["synced_at"] = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
                                log.pop("sync_failed", None)
                                synced_count += 1
                                error_msg = f"Skipped log for user {log['user_id']} at {log['timestamp']} (device {log['device_id']}): Already exists in Frappe."
                                self.log_error(error_msg)
                                status = "Synced"
                                self.sync_progress['value'] = i
                                self.sync_counter_var.set(
                                    f"Chunk {chunk_num}/{total_chunks} | Synced: {synced_count} | Failed: {failed_count} | Pending: {total_logs - i} | Total: {total_logs}"
                                )
                                self.root.update_idletasks()
                                continue
                            url = f"{self.host.rstrip('/')}/api/resource/Employee Checkin"
                            resp = self.session.post(url, json={
                                "employee": log["user_id"],
                                "time": log["timestamp"],
                                "device_id": log["device_id"],
                                "log_type": frappe_log_type,
                            }, timeout=10)
                            if resp.status_code in (200, 201):
                                log["synced"] = True
                                log["synced_at"] = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
                                log.pop("sync_failed", None)
                                synced_count += 1
                                status = "Synced"
                            else:
                                log["sync_failed"] = True
                                error_msg = f"Failed to sync log for user {log['user_id']} at {log['timestamp']} (device {log['device_id']}): {resp.text}"
                                self.log_error(error_msg)
                                failed_count += 1
                                status = "Failed"
                        except Exception as e:
                            log["sync_failed"] = True
                            error_msg = f"Exception syncing log for user {log['user_id']} at {log['timestamp']} (device {log['device_id']}): {e}"
                            self.log_error(error_msg)
                            failed_count += 1
                            status = "Failed"
                        self.sync_progress['value'] = i
                        self.sync_counter_var.set(
                            f"Chunk {chunk_num}/{total_chunks} | Synced: {synced_count} | Failed: {failed_count} | Pending: {total_logs - i} | Total: {total_logs}"
                        )
                        self.root.update_idletasks()
                    self._merge_logs_into_db(chunk)
                self.sync_counter_var.set(f"Sync complete. Synced: {synced_count} | Failed: {failed_count} | Total: {total_logs}")
                self._cleanup_old_logs()
                self.root.after(0, self._refresh_sync_table)
            finally:
                self._fetch_sync_lock.release()
        threading.Thread(target=do_sync, daemon=True).start()

    def _export_sync_to_excel(self):
        import pandas as pd
        from tkinter import filedialog
        logs = self._sync_filtered_logs if hasattr(self, '_sync_filtered_logs') else []
        if not logs:
            messagebox.showinfo("Export", "No logs to export.")
            return
        data = []
        for log in logs:
            punch_val = log.get("punch")
            # Map punch values: 0=Check-in, 1/255/others=Check-out
            punch_name = "Check-in" if punch_val == 0 else "Check-out"
            data.append({
                "Type": punch_name,
                "Employee": log.get("user_id", ""),
                "Machine": self._machine_display_name(log),
                "Timestamp": log.get("timestamp", ""),
                "Status": MainApp._sync_state_label(log),
            })
        df = pd.DataFrame(data)
        file_path = filedialog.asksaveasfilename(defaultextension=".xlsx", filetypes=[("Excel files", "*.xlsx")])
        if file_path:
            df.to_excel(file_path, index=False)
            messagebox.showinfo("Export", f"Exported to {file_path}")

    @staticmethod
    def _trim_errors_to_last_5_days(errors):
        """Keep only entries from the last 5 days (same window as attendance logs). Unparseable timestamps are kept."""
        from datetime import datetime, timedelta

        cutoff = datetime.now() - timedelta(days=5)
        kept = []
        for err in errors:
            ts = err.get("timestamp") or ""
            try:
                t = datetime.strptime(ts, "%Y-%m-%d %H:%M:%S")
                if t >= cutoff:
                    kept.append(err)
            except (ValueError, TypeError):
                kept.append(err)
        return kept

    def _sync_error_log_txt(self, errors):
        try:
            with open("error_log.txt", "w", encoding="utf-8") as f:
                for err in sorted(errors, key=lambda e: e.get("timestamp") or ""):
                    f.write(f"[{err.get('timestamp', '')}] {err.get('message', '')}\n")
        except Exception as e:
            print(f"Error writing to error_log.txt: {e}")

    def _errors_apply_retention_persist(self):
        """Return errors list with only last 5 days; update DB and error_log.txt if rows were dropped."""
        raw = list(self.db.get_all("errors"))
        trimmed = self._trim_errors_to_last_5_days(raw)
        if len(trimmed) != len(raw):
            self.db.set("errors", trimmed)
            self._sync_error_log_txt(trimmed)
        return trimmed

    def log_error(self, message):
        errors = self._trim_errors_to_last_5_days(self.db.get_all("errors"))
        from datetime import datetime
        timestamp = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        errors.append({"timestamp": timestamp, "message": message})
        errors = self._trim_errors_to_last_5_days(errors)
        self.db.set("errors", errors)
        self._sync_error_log_txt(errors)
        if hasattr(self, "errors_table"):
            self.root.after(0, self._refresh_errors_table)

    def _build_errors_tab(self):
        self.errors_tab = tb.Frame(self.notebook)
        self.notebook.add(self.errors_tab, text="Errors")
        tb.Label(self.errors_tab, text="Error Log", font=("Segoe UI", 12)).pack(pady=10)
        self.errors_table = tb.Treeview(self.errors_tab, columns=("timestamp", "message"), show="headings", height=15)
        self.errors_table.heading("timestamp", text="Timestamp")
        self.errors_table.heading("message", text="Message")
        self.errors_table.column("timestamp", width=150, anchor="center")
        self.errors_table.column("message", width=600, anchor="w")
        self.errors_table.pack(fill="both", expand=True, padx=10, pady=10)
        self._refresh_errors_table()

    @staticmethod
    def _errors_newest_first(errors):
        from datetime import datetime

        def sort_key(err):
            ts = err.get("timestamp") or ""
            try:
                return datetime.strptime(ts, "%Y-%m-%d %H:%M:%S")
            except (ValueError, TypeError):
                return datetime.min

        out = list(errors)
        out.sort(key=sort_key, reverse=True)
        return out

    def _refresh_errors_table(self):
        trimmed = self._errors_apply_retention_persist()
        for row in self.errors_table.get_children():
            self.errors_table.delete(row)
        for err in self._errors_newest_first(trimmed):
            self.errors_table.insert("", "end", values=(err.get("timestamp"), err.get("message")))

def main():
    root = tb.Window(themename="superhero")
    def on_login_success(session, host, user):
        # Clear all widgets from root instead of destroying the window
        for widget in root.winfo_children():
            widget.destroy()
        MainApp(session, host, user, root)
    LoginWindow(root, on_login_success)
    root.mainloop()

if __name__ == "__main__":
    main() 