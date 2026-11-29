"""
One-command launcher:   python app.py

Starts the FastAPI backend (http://127.0.0.1:8000) and the Next.js frontend
(http://localhost:3000), waits until the API is healthy, opens the browser, and
shuts both down cleanly on Ctrl+C.

Options:
  --prod        build + serve the production frontend instead of `next dev`
  --reload      auto-reload the backend on code changes
  --no-browser  do not open the browser
  --install     force `pip install` / `npm ci` before starting
"""
from __future__ import annotations

import argparse
import os
import shutil
import signal
import socket
import subprocess
import sys
import threading
import time
import urllib.error
import urllib.request
import webbrowser
from pathlib import Path

ROOT = Path(__file__).resolve().parent
FRONTEND = ROOT / "frontend"
BACKEND_APP = "backend.app.main:app"
API_HOST, API_PORT = "127.0.0.1", 8000
WEB_PORT = 3000
IS_WIN = os.name == "nt"

procs: list[subprocess.Popen[str]] = []


def log(msg: str) -> None:
    print(f"[sii] {msg}", flush=True)


def fail(msg: str) -> None:
    print(f"[sii] ERROR: {msg}", file=sys.stderr, flush=True)
    stop_all()
    sys.exit(1)


def node_command() -> str:
    """Find Node.js 22.13+ or 24+, including common Windows local installs."""
    candidates = [shutil.which("node"), shutil.which("node.exe")]
    candidates.extend(str(p) for p in (Path.home() / ".node22").glob("node-v22*/*/node.exe"))
    candidates.extend(str(p) for p in (Path.home() / ".node22").glob("node-v22*/node.exe"))
    for candidate in filter(None, candidates):
        try:
            version = (
                subprocess.check_output([candidate, "--version"], text=True, stderr=subprocess.DEVNULL)
                .strip()
                .lstrip("v")
            )
            major, minor, *_ = (int(part) for part in version.split("."))
            if major >= 24 or (major == 22 and minor >= 13):
                return str(Path(candidate).resolve())
        except (OSError, ValueError, subprocess.CalledProcessError):
            continue
    raise RuntimeError("Node.js 22.13+ or 24+ is required. Install Node 22.13+ and retry.")


def port_free(port: int) -> bool:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 0)
        return s.connect_ex(("127.0.0.1", port)) != 0


def wait_http(url: str, timeout: int, proc: subprocess.Popen[str] | None = None) -> bool:
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        if proc is not None and proc.poll() is not None:
            return False
        try:
            with urllib.request.urlopen(url, timeout=3) as response:
                if response.status < 500:
                    return True
        except (OSError, urllib.error.URLError):
            time.sleep(0.5)
    return False


def pump(proc: subprocess.Popen[str], tag: str) -> None:
    assert proc.stdout is not None
    for line in proc.stdout:
        print(f"[{tag}] {line.rstrip()}", flush=True)


def spawn(cmd: list[str], cwd: Path, env: dict[str, str], tag: str) -> subprocess.Popen[str]:
    kwargs: dict[str, object] = {}
    if IS_WIN:
        kwargs["creationflags"] = subprocess.CREATE_NEW_PROCESS_GROUP
    else:
        kwargs["start_new_session"] = True
    proc = subprocess.Popen(
        cmd,
        cwd=cwd,
        env=env,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        encoding="utf-8",
        errors="replace",
        bufsize=1,
        **kwargs,  # type: ignore[arg-type]
    )
    procs.append(proc)
    threading.Thread(target=pump, args=(proc, tag), daemon=True).start()
    return proc


def kill_tree(proc: subprocess.Popen[str]) -> None:
    if proc.poll() is not None:
        return
    try:
        if IS_WIN:
            subprocess.run(
                ["taskkill", "/PID", str(proc.pid), "/T", "/F"],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                check=False,
            )
        else:
            os.killpg(os.getpgid(proc.pid), signal.SIGTERM)
    except Exception:
        proc.kill()
    try:
        proc.wait(timeout=8)
    except subprocess.TimeoutExpired:
        proc.kill()


def stop_all() -> None:
    for proc in reversed(procs):
        kill_tree(proc)


def run(cmd: list[str], cwd: Path, env: dict[str, str] | None = None) -> None:
    log(f"$ {' '.join(cmd)}  (in {cwd.name}/)")
    if subprocess.run(cmd, cwd=cwd, env=env).returncode != 0:
        fail(f"Command failed: {' '.join(cmd)}")


def main() -> int:
    ap = argparse.ArgumentParser(description="Run the SII backend and frontend")
    ap.add_argument("--prod", action="store_true", help="build and serve the optimized Next.js app")
    ap.add_argument("--reload", action="store_true", help="auto-reload the backend on code changes")
    ap.add_argument("--no-browser", action="store_true", help="do not open a browser tab")
    ap.add_argument("--install", action="store_true", help="force pip/npm dependency install before starting")
    args = ap.parse_args()

    if not (3, 11) <= sys.version_info[:2] <= (3, 13):
        fail(f"Python 3.11-3.13 is supported; found {sys.version.split()[0]}.")
    if not (ROOT / "backend" / "app" / "main.py").is_file() or not FRONTEND.is_dir():
        fail("Run this from the project root (needs backend/ and frontend/).")

    try:
        node = node_command()
    except RuntimeError as exc:
        fail(str(exc))

    node_dir = str(Path(node).parent)
    env = os.environ.copy()
    env["PATH"] = node_dir + os.pathsep + env.get("PATH", "")

    npm = shutil.which("npm", path=env["PATH"]) or shutil.which("npm.cmd", path=env["PATH"])
    if not npm:
        fail("npm was not found alongside Node.js. Install Node 22.13+ from https://nodejs.org")

    for port, name in ((API_PORT, "backend"), (WEB_PORT, "frontend")):
        if not port_free(port):
            fail(f"Port {port} ({name}) is already in use. Close the other process and retry.")

    # ---- dependencies ----
    req = ROOT / "backend" / "requirements.txt"
    try:
        import fastapi  # noqa: F401
        import joblib  # noqa: F401
        import numpy  # noqa: F401
        import pandas  # noqa: F401
        import scipy  # noqa: F401
        import sklearn  # noqa: F401
        import uvicorn  # noqa: F401

        need_pip = args.install
    except ImportError:
        need_pip = True
    if need_pip and req.is_file():
        run([sys.executable, "-m", "pip", "install", "-r", str(req)], ROOT, env)

    if args.install or not (FRONTEND / "node_modules").is_dir():
        install_cmd = [npm, "ci"] if (FRONTEND / "package-lock.json").is_file() else [npm, "install"]
        run(install_cmd, FRONTEND, env)

    # ---- environment (127.0.0.1 avoids Node's IPv6 localhost resolution trap) ----
    api_url = f"http://{API_HOST}:{API_PORT}"
    env["PYTHONPATH"] = os.pathsep.join(p for p in (str(ROOT), env.get("PYTHONPATH", "")) if p)
    env["PYTHONUNBUFFERED"] = "1"
    env["CORS_ORIGINS"] = ",".join(f"http://{host}:{WEB_PORT}" for host in ("localhost", "127.0.0.1"))
    env["NEXT_PUBLIC_API_URL"] = api_url
    env["NEXT_TELEMETRY_DISABLED"] = "1"

    # ---- backend ----
    log("Starting backend...")
    api_cmd = [sys.executable, "-m", "uvicorn", BACKEND_APP, "--host", API_HOST, "--port", str(API_PORT)]
    if args.reload:
        api_cmd.append("--reload")
    api = spawn(api_cmd, ROOT, env, "api")
    if not wait_http(f"{api_url}/health", 90, api):
        fail("Backend did not become healthy at http://127.0.0.1:8000/health.")
    log(f"Backend ready  -> {api_url}   (docs: {api_url}/docs)")

    # ---- frontend ----
    log("Starting frontend...")
    if args.prod:
        run([npm, "run", "build"], FRONTEND, env)
        fe_cmd = [npm, "run", "start", "--", "-p", str(WEB_PORT)]
    else:
        fe_cmd = [npm, "run", "dev", "--", "-p", str(WEB_PORT)]
    web = spawn(fe_cmd, FRONTEND, env, "web")
    if not wait_http(f"http://127.0.0.1:{WEB_PORT}", 120, web):
        fail("Frontend did not start within 120s.")
    web_url = f"http://localhost:{WEB_PORT}"
    log(f"Frontend ready -> {web_url} (also http://127.0.0.1:{WEB_PORT})")
    log("Press Ctrl+C to stop both.")
    if not args.no_browser:
        webbrowser.open(web_url)

    try:
        while True:
            if api.poll() is not None:
                fail("Backend exited unexpectedly.")
            if web.poll() is not None:
                fail("Frontend exited unexpectedly.")
            time.sleep(0.5)
    except KeyboardInterrupt:
        log("Shutting down...")
        return 0
    finally:
        stop_all()


if __name__ == "__main__":
    raise SystemExit(main())
