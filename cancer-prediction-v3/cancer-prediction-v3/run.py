#!/usr/bin/env python3
"""
OncoVQC — single-terminal launcher.

Usage:
  python run.py            Dev mode: FastAPI (:8000) + React dev server (:3000)
                           in ONE terminal, with combined logs. Open :3000.
  python run.py --prod     Build the React app once, then serve EVERYTHING from
                           FastAPI on a single port. Open http://localhost:8000
  python run.py --install  Install Python + Node deps first, then run dev mode.

Ctrl+C stops all child processes cleanly.
"""
import os, sys, time, signal, subprocess, threading, shutil

ROOT = os.path.dirname(os.path.abspath(__file__))
FRONTEND = os.path.join(ROOT, "frontend")
procs = []


def sh(cmd, cwd=None):
    print(f"\n$ {' '.join(cmd)}")
    return subprocess.run(cmd, cwd=cwd, check=True)


def stream(proc, tag, color):
    for line in iter(proc.stdout.readline, b""):
        sys.stdout.write(f"\033[{color}m[{tag}]\033[0m {line.decode(errors='ignore')}")
        sys.stdout.flush()


def spawn(cmd, cwd, tag, color):
    p = subprocess.Popen(cmd, cwd=cwd, stdout=subprocess.PIPE,
                         stderr=subprocess.STDOUT, bufsize=1)
    procs.append(p)
    threading.Thread(target=stream, args=(p, tag, color), daemon=True).start()
    return p


def npm_cmd():
    return "npm.cmd" if os.name == "nt" else "npm"


def ensure_node_modules():
    if not os.path.isdir(os.path.join(FRONTEND, "node_modules")):
        print(">> Installing frontend dependencies (first run only)...")
        sh([npm_cmd(), "install"], cwd=FRONTEND)


def shutdown(*_):
    print("\n>> Shutting down...")
    for p in procs:
        try:
            p.terminate()
        except Exception:
            pass
    time.sleep(1)
    for p in procs:
        try:
            p.kill()
        except Exception:
            pass
    sys.exit(0)


def main():
    args = set(sys.argv[1:])
    signal.signal(signal.SIGINT, shutdown)
    signal.signal(signal.SIGTERM, shutdown)

    if "--install" in args:
        sh([sys.executable, "-m", "pip", "install", "-r",
            os.path.join(ROOT, "requirements.txt")])
        sh([npm_cmd(), "install"], cwd=FRONTEND)

    if "--prod" in args:
        ensure_node_modules()
        print(">> Building frontend...")
        sh([npm_cmd(), "run", "build"], cwd=FRONTEND)
        print("\n" + "=" * 60)
        print("  OncoVQC running in PROD mode (single port)")
        print("  Open:  http://localhost:8000")
        print("  Docs:  http://localhost:8000/docs   |   Ctrl+C to stop")
        print("=" * 60 + "\n")
        # Serve everything from uvicorn (it auto-mounts frontend/build)
        os.chdir(ROOT)
        spawn([sys.executable, "-m", "uvicorn", "backend.main:app",
               "--host", "0.0.0.0", "--port", "8000"], ROOT, "api", "36")
    else:
        ensure_node_modules()
        print("\n" + "=" * 60)
        print("  OncoVQC running in DEV mode")
        print("  Frontend: http://localhost:3000   (open this)")
        print("  Backend:  http://localhost:8000   |   Docs: /docs")
        print("  Ctrl+C to stop everything")
        print("=" * 60 + "\n")
        spawn([sys.executable, "-m", "uvicorn", "backend.main:app",
               "--reload", "--host", "0.0.0.0", "--port", "8000"], ROOT, "api", "36")
        time.sleep(2)
        env_cmd = [npm_cmd(), "start"]
        p = subprocess.Popen(env_cmd, cwd=FRONTEND, stdout=subprocess.PIPE,
                             stderr=subprocess.STDOUT, bufsize=1,
                             env={**os.environ, "BROWSER": "none"})
        procs.append(p)
        threading.Thread(target=stream, args=(p, "web", "35"), daemon=True).start()

    while True:
        time.sleep(1)
        if all(p.poll() is not None for p in procs):
            print(">> All processes exited.")
            break


if __name__ == "__main__":
    main()
