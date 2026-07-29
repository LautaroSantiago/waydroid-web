"""
waydroid-web backend
---------------------
Backend liviano en Flask que expone un puñado de endpoints para:
  - listar las apps instaladas en Waydroid
  - instalar una APK subida desde el navegador
  - lanzar / desinstalar una app por su package name
  - reportar el estado de la sesión de Waydroid

Pensado para uso en LAN/localhost únicamente. No incluye autenticación:
NO lo expongas directamente a internet sin agregar auth propia (ver README).
"""
import re
import subprocess
from pathlib import Path

from flask import Flask, jsonify, request, send_from_directory

BASE_DIR = Path(__file__).resolve().parent
FRONTEND_DIR = BASE_DIR.parent / "frontend"
UPLOAD_DIR = BASE_DIR / "uploads"
UPLOAD_DIR.mkdir(exist_ok=True)

app = Flask(__name__, static_folder=None)

PACKAGE_RE = re.compile(r"^[a-zA-Z][a-zA-Z0-9_]*(\.[a-zA-Z][a-zA-Z0-9_]*)+$")


def run_waydroid(*args, timeout=60):
    """Ejecuta `waydroid <args>` y devuelve (returncode, stdout, stderr)."""
    try:
        result = subprocess.run(
            ["waydroid", *args],
            capture_output=True,
            text=True,
            timeout=timeout,
        )
        return result.returncode, result.stdout, result.stderr
    except FileNotFoundError:
        return 127, "", "El comando 'waydroid' no está instalado o no está en el PATH."
    except subprocess.TimeoutExpired:
        return 124, "", f"Timeout ejecutando waydroid {' '.join(args)}"


def parse_app_list(raw: str):
    """Parsea la salida de `waydroid app list` en una lista de dicts."""
    apps = []
    current = {}
    for line in raw.splitlines():
        line = line.strip()
        if not line:
            if current:
                apps.append(current)
                current = {}
            continue
        if ":" in line:
            key, _, value = line.partition(":")
            current[key.strip().lower()] = value.strip()
    if current:
        apps.append(current)
    return apps


# ---------------------------------------------------------------------------
# Frontend estático
# ---------------------------------------------------------------------------

@app.route("/")
def index():
    return send_from_directory(FRONTEND_DIR, "index.html")


@app.route("/<path:filename>")
def frontend_assets(filename):
    return send_from_directory(FRONTEND_DIR, filename)


# ---------------------------------------------------------------------------
# API
# ---------------------------------------------------------------------------

@app.route("/api/status")
def status():
    rc, out, err = run_waydroid("status", timeout=10)
    running = rc == 0 and "RUNNING" in out.upper()
    return jsonify({"running": running, "raw": out or err})


@app.route("/api/apps")
def list_apps():
    rc, out, err = run_waydroid("app", "list", timeout=15)
    if rc != 0:
        return jsonify({"error": err or "No se pudo listar apps"}), 500
    return jsonify({"apps": parse_app_list(out)})


@app.route("/api/apps/install", methods=["POST"])
def install_app():
    if "apk" not in request.files:
        return jsonify({"error": "Falta el archivo 'apk'"}), 400

    file = request.files["apk"]
    filename = file.filename or ""
    if not filename.lower().endswith(".apk"):
        return jsonify({"error": "El archivo debe tener extensión .apk"}), 400

    safe_name = re.sub(r"[^A-Za-z0-9_.-]", "_", filename)
    dest = UPLOAD_DIR / safe_name
    file.save(dest)

    rc, out, err = run_waydroid("app", "install", str(dest), timeout=120)
    if rc != 0:
        return jsonify({"error": err or "Falló la instalación", "output": out}), 500
    return jsonify({"ok": True, "output": out})


@app.route("/api/apps/launch", methods=["POST"])
def launch_app():
    data = request.get_json(silent=True) or {}
    package = data.get("package", "")
    if not PACKAGE_RE.match(package):
        return jsonify({"error": "Nombre de paquete inválido"}), 400

    rc, out, err = run_waydroid("app", "launch", package, timeout=20)
    if rc != 0:
        return jsonify({"error": err or "No se pudo lanzar la app"}), 500
    return jsonify({"ok": True})


@app.route("/api/apps/remove", methods=["POST"])
def remove_app():
    data = request.get_json(silent=True) or {}
    package = data.get("package", "")
    if not PACKAGE_RE.match(package):
        return jsonify({"error": "Nombre de paquete inválido"}), 400

    rc, out, err = run_waydroid("app", "remove", package, timeout=30)
    if rc != 0:
        return jsonify({"error": err or "No se pudo desinstalar la app"}), 500
    return jsonify({"ok": True})


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=8000)
