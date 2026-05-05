"""
Library Management System - Database Backup Utility
NEU-College of Technology | DATCOM Lab
"""

import os
import subprocess
import sys
from datetime import datetime

# ── Configuration ─────────────────────────────────────────────────────────────
MYSQL_BIN   = r"C:\Program Files\MySQL\MySQL Server 8.0\bin"
MYSQLDUMP   = os.path.join(MYSQL_BIN, "mysqldump.exe")
MYSQL_EXE   = os.path.join(MYSQL_BIN, "mysql.exe")

DB_USER     = os.getenv("DB_USER",     "root")
DB_PASSWORD = os.getenv("DB_PASSWORD", "1234")
DB_HOST     = os.getenv("DB_HOST",     "localhost")
DB_PORT     = os.getenv("DB_PORT",     "3306")
DB_NAME     = "library_db"

BACKUP_DIR  = r"C:\library_management\backups"
# ──────────────────────────────────────────────────────────────────────────────


def _ensure_backup_dir() -> None:
    os.makedirs(BACKUP_DIR, exist_ok=True)


def _timestamp() -> str:
    return datetime.now().strftime("%Y%m%d_%H%M%S")


def backup_full() -> str:
    """Full backup using mysqldump — includes routines, triggers, events."""
    _ensure_backup_dir()
    filename = os.path.join(BACKUP_DIR, f"backup_full_{_timestamp()}.sql")

    cmd = [
        MYSQLDUMP,
        f"--user={DB_USER}",
        f"--host={DB_HOST}",
        f"--port={DB_PORT}",
        "--single-transaction",
        "--routines",
        "--triggers",
        "--events",
        "--add-drop-database",
        "--databases", DB_NAME,
    ]
    if DB_PASSWORD:
        cmd.insert(1, f"--password={DB_PASSWORD}")

    print(f"[...] Creating full backup → {filename}")
    with open(filename, "w", encoding="utf-8") as f:
        result = subprocess.run(cmd, stdout=f, stderr=subprocess.PIPE, text=True)

    if result.returncode != 0:
        print(f"[ERROR] Backup failed:\n{result.stderr}")
        return ""

    size_kb = os.path.getsize(filename) // 1024
    print(f"[OK]  Full backup complete — {size_kb} KB saved to:\n      {filename}")
    return filename


def list_backups() -> None:
    """List all existing backup files with size and date."""
    _ensure_backup_dir()
    files = sorted(
        [f for f in os.listdir(BACKUP_DIR) if f.endswith(".sql")],
        reverse=True,
    )
    if not files:
        print("[INFO] No backups found.")
        return

    print(f"\n{'File':<45} {'Size':>10}  {'Modified'}")
    print("-" * 75)
    for f in files:
        path     = os.path.join(BACKUP_DIR, f)
        size_kb  = os.path.getsize(path) // 1024
        modified = datetime.fromtimestamp(os.path.getmtime(path)).strftime("%Y-%m-%d %H:%M:%S")
        print(f"{f:<45} {size_kb:>8} KB  {modified}")
    print()


def restore_backup(filename: str) -> None:
    """Restore database from a .sql backup file."""
    path = os.path.join(BACKUP_DIR, filename)
    if not os.path.isfile(path):
        # Try as absolute path
        path = filename
    if not os.path.isfile(path):
        print(f"[ERROR] File not found: {path}")
        return

    confirm = input(
        f"  WARNING: This will OVERWRITE '{DB_NAME}'. Type YES to confirm: "
    ).strip()
    if confirm != "YES":
        print("[CANCELLED] Restore aborted.")
        return

    cmd = [
        MYSQL_EXE,
        f"--user={DB_USER}",
        f"--host={DB_HOST}",
        f"--port={DB_PORT}",
    ]
    if DB_PASSWORD:
        cmd.insert(1, f"--password={DB_PASSWORD}")

    print(f"[...] Restoring from {path} ...")
    with open(path, "r", encoding="utf-8") as f:
        result = subprocess.run(cmd, stdin=f, stderr=subprocess.PIPE, text=True)

    if result.returncode != 0:
        print(f"[ERROR] Restore failed:\n{result.stderr}")
    else:
        print(f"[OK]  Database '{DB_NAME}' restored successfully.")


# ── Interactive menu ──────────────────────────────────────────────────────────

MENU = """
╔══════════════════════════════════════════╗
║     LIBRARY DB BACKUP UTILITY            ║
║     NEU-College of Technology            ║
╠══════════════════════════════════════════╣
║  1. Create full backup                   ║
║  2. List existing backups                ║
║  3. Restore from backup                  ║
║  0. Exit                                 ║
╚══════════════════════════════════════════╝
"""


def main() -> None:
    print(MENU)
    while True:
        choice = input("Select option: ").strip()

        if choice == "0":
            print("Goodbye!")
            sys.exit(0)

        elif choice == "1":
            backup_full()

        elif choice == "2":
            list_backups()

        elif choice == "3":
            list_backups()
            fname = input("Enter backup filename to restore: ").strip()
            if fname:
                restore_backup(fname)
            else:
                print("[ERROR] No filename entered.")

        else:
            print("Invalid option.")

        print(MENU)


if __name__ == "__main__":
    main()
