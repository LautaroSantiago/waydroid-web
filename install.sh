#!/usr/bin/env bash
#
# install.sh — Instala Waydroid + wayvnc + backend de waydroid-web
# Probado en Linux Mint / Ubuntu (base Debian). Requiere sudo.
#
set -euo pipefail

echo "== waydroid-web: instalación =="

if [ "$(id -u)" -eq 0 ]; then
  echo "No corras este script como root directamente; usa tu usuario normal (se pedirá sudo cuando haga falta)."
  exit 1
fi

command_exists() { command -v "$1" >/dev/null 2>&1; }

echo "-- Instalando dependencias base --"
sudo apt update
sudo apt install -y curl ca-certificates lxc python3 python3-venv python3-pip \
  wayvnc weston websockify git

echo "-- Instalando Waydroid --"
if ! command_exists waydroid; then
  curl https://raw.githubusercontent.com/waydroid/waydroid/main/tools/setup.sh | sudo bash -s init
else
  echo "Waydroid ya está instalado, se omite."
fi

echo "-- Habilitando el servicio de Waydroid --"
sudo systemctl enable --now waydroid-container

echo "-- Creando entorno virtual de Python para el backend --"
cd "$(dirname "$0")/backend"
python3 -m venv venv
./venv/bin/pip install --upgrade pip
./venv/bin/pip install -r requirements.txt

cat <<'EOF'

== Instalación completa ==

Pasos para arrancar el sistema:

1) Iniciar una sesión Wayland con Weston (si no tenés ya un compositor Wayland corriendo):
     weston --backend=headless-backend.so --width=1080 --height=1920 &

2) Iniciar Waydroid:
     waydroid session start &
     waydroid show-full-ui &

3) Iniciar wayvnc apuntando al display Wayland de Weston (normalmente wayland-1):
     wayvnc 0.0.0.0 5900 &

4) wayvnc habla VNC "crudo" (TCP), pero el cliente noVNC del navegador necesita
   websocket. Puenteá ambos con websockify:
     websockify 6080 localhost:5900 &

5) Iniciar el backend (sirve la web y controla instalación/lanzado de apps):
     cd backend && ./venv/bin/python app.py

6) Abrir el navegador en:
     http://localhost:8000
   Y en el campo de conexión de la pantalla, usar: localhost:6080

Ver README.md para systemd units, troubleshooting y detalles de cada paso.
EOF
