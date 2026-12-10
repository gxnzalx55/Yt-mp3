"""Arranca o detiene app.py en segundo plano, sin ventana de consola.

Uso (con el pythonw.exe del entorno virtual):
    launcher.py         inicia el servidor
    launcher.py stop    lo detiene
"""
import ctypes
import os
import subprocess
import sys
import time
import urllib.request

ROOT = os.path.dirname(os.path.abspath(__file__))
PORT = int(os.environ.get("PORT", 5000))
URL = f"http://localhost:{PORT}"
LOG = os.path.join(ROOT, "server.log")
TITLE = "YouTube Downloader"

CREATE_NO_WINDOW = 0x08000000
DETACHED_PROCESS = 0x00000008


def message(text, error=False):
    ctypes.windll.user32.MessageBoxW(None, text, TITLE, 0x10 if error else 0x40)


def is_running():
    try:
        with urllib.request.urlopen(URL, timeout=2):
            return True
    except Exception:
        return False


def server_pids():
    """PIDs de procesos Python escuchando en el puerto del servidor."""
    out = subprocess.run(["netstat", "-ano", "-p", "TCP"], capture_output=True,
                         text=True, creationflags=CREATE_NO_WINDOW).stdout
    pids = set()
    for line in out.splitlines():
        parts = line.split()
        if len(parts) == 5 and parts[1].endswith(f":{PORT}") and parts[3] == "LISTENING":
            pids.add(parts[4])

    python_pids = set()
    for pid in pids:
        info = subprocess.run(["tasklist", "/FI", f"PID eq {pid}", "/FO", "CSV", "/NH"],
                              capture_output=True, text=True,
                              creationflags=CREATE_NO_WINDOW).stdout.lower()
        if "python" in info:
            python_pids.add(pid)
    return python_pids


def start():
    if is_running():
        message(f"El servidor ya está en marcha en {URL}")
        return

    pythonw = os.path.join(os.path.dirname(sys.executable), "pythonw.exe")
    env = {**os.environ, "PYTHONUNBUFFERED": "1"}
    with open(LOG, "a", encoding="utf-8") as log:
        log.write(f"\n--- Inicio {time.strftime('%Y-%m-%d %H:%M:%S')} ---\n")
        log.flush()
        subprocess.Popen([pythonw, "app.py"], cwd=ROOT, env=env,
                         stdout=log, stderr=log, stdin=subprocess.DEVNULL,
                         creationflags=DETACHED_PROCESS | CREATE_NO_WINDOW)

    for _ in range(30):
        time.sleep(0.5)
        if is_running():
            message(f"Servidor en marcha en {URL}\n\nYa puedes usar la extensión.")
            return
    message(f"El servidor no arrancó. Revisa el registro:\n{LOG}", error=True)


def stop():
    pids = server_pids()
    if not pids:
        message("El servidor no estaba en marcha.")
        return
    for pid in pids:
        subprocess.run(["taskkill", "/PID", pid, "/T", "/F"], capture_output=True,
                       creationflags=CREATE_NO_WINDOW)
    message("Servidor detenido.")


if __name__ == "__main__":
    stop() if sys.argv[1:] == ["stop"] else start()
