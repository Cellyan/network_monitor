# Lab Network Equipment Dashboard

Lightweight FastAPI + React dashboard for documenting lab equipment and running explicit, user-triggered network checks.

This repository is prepared for public sharing. It does not include a local SQLite database, uploaded files, archived lab snapshots, or real lab topology data. The startup seed creates a small placeholder topology using reserved documentation IP ranges; replace it with your own inventory after cloning.

## Backend

```bash
cd backend
python3 -m venv .venv
. .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload
```

The API creates the SQLite database on startup. Defaults are in `backend/app/config.py` and can be overridden with environment variables. See `backend/.env.example` for non-secret sample settings.

## Frontend

```bash
cd frontend
npm install
npm run dev
```

The frontend calls `/api` by default through the Vite proxy.

## Windows LAN Runner

On a Windows PC, install Python 3.11+ and Node.js LTS, then double-click `run_windows.bat`.

If Windows says `npm` is not recognized, Node.js is missing or its PATH has not refreshed. Install Node.js LTS from <https://nodejs.org/>, or run this in PowerShell:

```powershell
winget install OpenJS.NodeJS.LTS
```

After installing Node.js, close the Command Prompt window and run `run_windows.bat` again.

If a previous run failed with `Cannot find module ... frontend\node_modules\npm\bin\npm-cli.js`, delete `frontend\node_modules` and run `run_windows.bat` again. The current runner also detects and removes incomplete frontend dependencies automatically.

The script installs missing dependencies, starts the backend on `127.0.0.1:8000`, and starts the frontend on `0.0.0.0:5173`. Other PCs on the same local network can open:

```text
http://THIS_PC_IP:5173
```

Use `ipconfig` on the Windows PC to find `THIS_PC_IP`.

## Safety Notes

The app does not run background scans, automatic polling, DHCP queries, or router logins. Network operations occur only from explicit API actions such as ping, traceroute, refresh, refresh all, and rediscover IPs.

Rediscovery is disabled for seeded example subnets. For your own environment, only enable scanning on local subnets you have configured intentionally. Public IP ranges are rejected by default.

## Public Repo Hygiene

Before publishing changes, keep these generated/local paths out of the repository:

```text
backend/labnet.db
backend/uploads/
archive/
backend/.venv/
frontend/node_modules/
frontend/dist/
```
