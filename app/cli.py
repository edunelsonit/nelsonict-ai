import argparse
import getpass
import os
import signal
import subprocess
import sys
import time
import traceback
from pathlib import Path
from . import db
from .config import settings


def main():
    parser = argparse.ArgumentParser(description="Nelsonict AI administration")
    sub = parser.add_subparsers(dest="command", required=True)
    run = sub.add_parser("run", help="Start the web app and PDF worker")
    run.add_argument("--host", default=None)
    run.add_argument("--port", type=int, default=None)
    sub.add_parser("setup-token", help="Show local first-run setup token")
    recovery = sub.add_parser("recovery-token", help="Show or rotate the local administrator recovery token")
    recovery.add_argument("--rotate", action="store_true", help="Replace the current recovery token")
    backup = sub.add_parser("backup")
    backup.add_argument("file", type=Path)
    restore = sub.add_parser("restore", help="Restore into a new directory")
    restore.add_argument("file", type=Path)
    restore.add_argument("--destination", type=Path, required=True)
    reset = sub.add_parser("reset-password")
    reset.add_argument("username")
    args = parser.parse_args()
    if args.command == "restore":
        from .maintenance import restore_backup
        args.destination.parent.mkdir(parents=True, exist_ok=True)
        restore_backup(args.file, args.destination)
        print(f"Restored to {args.destination.resolve()}")
        print("Set NELSON_DATA_DIR in .env to this folder, then restart.")
        print("Review NELSON_MODELS_DIR, NELSON_EMBEDDING_MODEL and NELSON_ALLOWED_HOSTS.")
        print("Sessions were revoked. Sign in and select a GGUF model in Models.")
        return
    db.initialize()
    if args.command == "setup-token":
        if db.one("SELECT id FROM users LIMIT 1"):
            raise SystemExit("Setup already completed.")
        from .main import bootstrap_token
        print(bootstrap_token())
    elif args.command == "recovery-token":
        if not db.one("SELECT id FROM users WHERE role='admin' LIMIT 1"):
            raise SystemExit("Create an administrator before using recovery.")
        from .main import recovery_token
        print(recovery_token(args.rotate))
    elif args.command == "backup":
        from .maintenance import create_backup
        if args.file.exists():
            raise SystemExit("Choose a new filename; backup will not overwrite an existing file.")
        create_backup(args.file)
        print(f"Backup saved to {args.file.resolve()}")
    elif args.command == "reset-password":
        from .security import hasher
        password = getpass.getpass("New password (12–128 characters): ")
        if not 12 <= len(password) <= 128 or password != getpass.getpass("Repeat password: "):
            raise SystemExit("Password length or confirmation invalid.")
        row = db.one("SELECT id FROM users WHERE username=?", (args.username.lower(),))
        if not row:
            raise SystemExit("User not found.")
        with db.connect() as conn:
            conn.execute("UPDATE users SET password=?,disabled=0 WHERE id=?", (hasher.hash(password), row["id"]))
            conn.execute("DELETE FROM sessions WHERE user_id=?", (row["id"],))
        print("Password updated; existing sessions revoked.")
    else:
        import json
        root = settings.launch_root or settings.data_dir.resolve()
        root.mkdir(parents=True, exist_ok=True)
        restart_file, stop_file = root / "restart.request", root / "stop.request"
        stop_file.unlink(missing_ok=True)
        os.environ["NELSON_MANAGED_LAUNCH"] = "1"
        processes = []
        log_handles = []
        log_path = root / "startup.log"

        def write_log(message):
            try:
                with log_path.open("a", encoding="utf-8") as handle:
                    handle.write(time.strftime("[%Y-%m-%d %H:%M:%S] ") + message + "\n")
            except OSError:
                pass

        def stop_children():
            import psutil
            descendants=[]
            for process in processes:
                try:
                    descendants.extend(psutil.Process(process.pid).children(recursive=True))
                except psutil.NoSuchProcess:
                    pass
                if process.poll() is None:
                    process.terminate()
            for process in descendants:
                try: process.terminate()
                except psutil.NoSuchProcess: pass
            for process in processes:
                try:
                    process.wait(timeout=15)
                except subprocess.TimeoutExpired:
                    process.kill()
                    process.wait()
            _, alive = psutil.wait_procs(descendants, timeout=3)
            for process in alive:
                try: process.kill()
                except psutil.NoSuchProcess: pass
            processes.clear()

        def stop(*_):
            stop_children()
            raise SystemExit(0)
        signal.signal(signal.SIGINT, stop)
        signal.signal(signal.SIGTERM, stop)
        try:
            while True:
                restart_file.unlink(missing_ok=True)
                config_path = root / "runtime-settings.json"
                overlay = json.loads(config_path.read_text()) if config_path.exists() else {}
                host = args.host or overlay.get("bind_host", settings.bind_host)
                port = args.port or overlay.get("bind_port", settings.bind_port)
                if getattr(sys, "frozen", False):
                    worker = [sys.executable, "--worker"]
                    api = [sys.executable, "--api", host, str(port)]
                else:
                    worker = [sys.executable, "-m", "app.worker"]
                    api = [sys.executable, "-m", "uvicorn", "app.main:app", "--host", host, "--port", str(port), "--workers", "1"]
                write_log("Starting worker: " + " ".join(worker))
                worker_log = log_path.open("a", encoding="utf-8")
                log_handles.append(worker_log)
                processes.append(subprocess.Popen(worker, stdout=worker_log, stderr=subprocess.STDOUT,
                                                  text=True, bufsize=1))
                write_log("Starting API: " + " ".join(api))
                api_log = log_path.open("a", encoding="utf-8")
                log_handles.append(api_log)
                processes.append(subprocess.Popen(api, stdout=api_log, stderr=subprocess.STDOUT,
                                                  text=True, bufsize=1))
                display_host = "127.0.0.1" if host in ("0.0.0.0", "::") else host
                if ":" in display_host and not display_host.startswith("["):
                    display_host = "[" + display_host + "]"
                print(f"Nelsonict AI: http://{display_host}:{port}", flush=True)
                write_log(f"Supervisor started worker pid={processes[-2].pid}, api pid={processes[-1].pid}")
                while all(p.poll() is None for p in processes):
                    if stop_file.exists():
                        stop_file.unlink(missing_ok=True)
                        stop()
                    if restart_file.exists():
                        break
                    time.sleep(0.5)
                restarting = restart_file.exists()
                if not restarting:
                    failed = [p for p in processes if p.returncode not in (None, 0)]
                    if failed:
                        details = ", ".join(f"pid={p.pid} exit={p.returncode}" for p in failed)
                        write_log("Service exited unexpectedly: " + details)
                        print(f"Nelsonict AI stopped because a service exited unexpectedly ({details}). See {log_path}.", file=sys.stderr, flush=True)
                for process in processes:
                    write_log(f"Service pid={process.pid} exit={process.returncode}")
                stop_children()
                if not restarting:
                    break
        except Exception:
            write_log("Supervisor exception:\n" + traceback.format_exc())
            raise
        finally:
            for handle in log_handles:
                handle.close()
            stop_children()


if __name__ == "__main__":
    main()
