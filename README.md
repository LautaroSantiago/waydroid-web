# waydroid-web

Corré **Waydroid** (Android real, sobre el kernel de Linux) y controlalo desde el navegador: pantalla en vivo vía VNC + panel web para instalar, lanzar y desinstalar APKs.

![Linux](https://img.shields.io/badge/Linux-FCC624?style=for-the-badge&logo=linux&logoColor=black)
![Python](https://img.shields.io/badge/Python-3776AB?style=for-the-badge&logo=python&logoColor=white)
![Flask](https://img.shields.io/badge/Flask-000000?style=for-the-badge&logo=flask&logoColor=white)
![Android](https://img.shields.io/badge/Android-3DDC84?style=for-the-badge&logo=android&logoColor=white)

## ¿Qué es esto?

No es un emulador de Android corriendo dentro del navegador (eso, con compatibilidad real de APKs, no es viable hoy vía WASM). En cambio, este proyecto:

1. Corre **Waydroid** en tu máquina Linux — un contenedor que ejecuta Android real usando el kernel del host (binder/ashmem), con compatibilidad ARM real.
2. Expone su pantalla por **wayvnc** (servidor VNC para Wayland).
3. Puentea ese VNC a **websocket** con `websockify`, para que un cliente **noVNC** pueda mostrarlo en el navegador.
4. Un backend en **Flask** te deja instalar/lanzar/desinstalar APKs desde una interfaz web, sin tocar la terminal.

Pensado para uso en **LAN/localhost**. No incluye autenticación — no lo expongas a internet sin agregar la tuya.

## Arquitectura

```
 navegador                 host Linux
┌─────────────┐   ws      ┌───────────────────────────────────┐
│  index.html │◄─────────►│ websockify :6080 → wayvnc :5900    │
│  (noVNC)    │           │              │                      │
│             │   http    │              ▼                      │
│  panel de   │◄─────────►│ Flask :8000  ── waydroid CLI        │
│  apps       │           │              ── weston (Wayland)    │
└─────────────┘           │              ── Waydroid container  │
                           └───────────────────────────────────┘
```

## Requisitos

- Distro basada en Debian/Ubuntu (probado en Linux Mint).
- Kernel con soporte `binder`/`ashmem` (la mayoría de los kernels modernos ya lo traen o Waydroid los provee via módulo).
- Python 3.

## Instalación

```bash
git clone <este-repo>
cd waydroid-web
chmod +x install.sh
./install.sh
```

El script instala Waydroid, wayvnc, websockify y las dependencias del backend en un entorno virtual.

## Uso

```bash
# 1) Compositor Wayland headless
weston --backend=headless-backend.so --width=1080 --height=1920 &

# 2) Waydroid
waydroid session start &
waydroid show-full-ui &

# 3) Servidor VNC sobre el display de Weston
wayvnc 0.0.0.0 5900 &

# 4) Puente websocket para el navegador
websockify 6080 localhost:5900 &

# 5) Backend + frontend
cd backend && ./venv/bin/python app.py
```

Abrí `http://localhost:8000`, conectá la pantalla con `localhost:6080` y arrastrá una `.apk` al panel para instalarla.

## API del backend

| Método | Ruta                  | Descripción                          |
|--------|------------------------|---------------------------------------|
| GET    | `/api/status`          | Estado de la sesión de Waydroid       |
| GET    | `/api/apps`            | Lista de apps instaladas              |
| POST   | `/api/apps/install`    | Instala una APK (`multipart/form-data`, campo `apk`) |
| POST   | `/api/apps/launch`     | Lanza una app (`{"package": "..."}`)  |
| POST   | `/api/apps/remove`     | Desinstala una app (`{"package": "..."}`) |

## Automatizar con systemd (opcional)

Para no tener que levantar todo a mano, podés crear unidades `systemd --user` para `weston`, `waydroid session start`, `wayvnc`, `websockify` y `backend/app.py`, en ese orden con `After=`/`Requires=` encadenados. No incluidas por defecto para mantener el setup transparente y fácil de debuggear.

## Limitaciones conocidas

- Algunas APKs con fuertes chequeos anti-emulador/anti-root pueden no funcionar.
- Sin Google Play Services salvo que instales GApps por separado (fuera del alcance de este repo).
- Pensado para un solo usuario/sesión de Waydroid por host.
- Sin autenticación: restringilo a tu LAN o agregá tu propia capa de auth/reverse proxy antes de exponerlo.

## Autor

- GitHub: [LautaroSantiago](https://github.com/LautaroSantiago)
- LinkedIn: [lautaro-subeldia](https://linkedin.com/in/lautaro-subeldia/)
