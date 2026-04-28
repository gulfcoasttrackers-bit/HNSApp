# HNS — Home Network Security & Administration App

> **Security Governance** — This application is under the supervision of the **CyberSecurity Specialist (Project Orbit)**.
> All changes touching authentication, authorization, network exposure, telemetry, audit logic, privilege elevation, secrets, or API data exposure must be reviewed by that agent/role before merging.
> See [`.github/agents/cybersecurity-specialist.agent.md`](.github/agents/cybersecurity-specialist.agent.md) and [`.github/copilot-instructions.md`](.github/copilot-instructions.md).

A locally hosted, real-time web dashboard for monitoring network traffic, detecting security threats, auditing your machine's security posture, and inspecting active network connections — all running on your Mac with zero cloud dependencies.

---

## Features

| Panel | Description |
|---|---|
| **Live Traffic** | Real-time upload/download rates per network interface, rolling 30-point area chart |
| **Threats** | Heuristic detection of traffic spikes, risky open ports, and connection floods — severity-coloured |
| **Security Audit** | Scored posture check (0–100) covering firewall, open ports, authentication, disk encryption, and patch management |
| **Traffic Sources** | Live table of active network connections with process name, remote IP, port, protocol, and status — auto-refreshes every 5 s |

---

## Prerequisites

| Requirement | Version | Notes |
|---|---|---|
| macOS | 12+ | Intel or Apple Silicon |
| Python | 3.9+ | `/usr/bin/python3` (system) works |
| Node.js | **v20** | v25 has a dyld ABI crash on macOS — use v20 via nvm |
| nvm | any | `~/.nvm/nvm.sh` |

Install Python dependencies once:

```bash
cd backend
python3 -m pip install -r requirements.txt
```

Install Node dependencies once:

```bash
export PATH="$HOME/.nvm/versions/node/v20.20.2/bin:$PATH"
cd frontend
npm install
```

---

## Current Runtime Ports

| Service | Bind | Port | Notes |
|---|---|---|---|
| HNS Frontend (Vite) | `127.0.0.1` | `5173` | Main UI |
| HNS Backend (FastAPI) | `127.0.0.1` | `8002` | HNS API + audit + WebSocket |
| Orbit API (shared backend route group) | `127.0.0.1` | `8001` | Orbit snapshot/chat endpoints |

> Port `8000` is deprecated in this workspace and should remain unused.

---

## Manual Start

### Backend

```bash
cd "/Users/studiomac/Documents/AppDev/HNS App/backend"
python3 -m uvicorn main:app --host 127.0.0.1 --port 8002
```

### Backend (Elevated, for complete audit visibility)

```bash
cd "/Users/studiomac/Documents/AppDev/HNS App/backend"
sudo python3 -m uvicorn main:app --host 127.0.0.1 --port 8002
```

Use elevated mode when you need full open-port/process visibility in `/api/v1/audit`.

### Frontend

```bash
export PATH="$HOME/.nvm/versions/node/v20.20.2/bin:$PATH"
cd "/Users/studiomac/Documents/AppDev/HNS App/frontend"
npm run dev
```

Open **http://localhost:5173** in your browser.

---

## Docker Compose (optional)

```bash
docker compose up --build
```

> The backend uses `network_mode: host` so psutil can read real interface counters.

---

## API Endpoints

| Method | Path | Description |
|---|---|---|
| `GET` | `/health` | Liveness check |
| `GET` | `/api/v1/traffic` | Current traffic snapshot (all interfaces) |
| `GET` | `/api/v1/traffic/sources` | Active network connections with process info |
| `GET` | `/api/v1/threats` | Active threat list with severity counts |
| `GET` | `/api/v1/audit` | Security audit report (score 0–100) |
| `WS` | `/ws/live` | Real-time push of traffic + threats every 2 s |

Interactive docs: **http://127.0.0.1:8002/docs**

---

## Smoke Test Results (April 20, 2026)

```
[1] Health (8002)     PASS  {"status":"ok","app":"HNS - Home Network Security"}
[2] Threat telemetry  PASS  Orbit integration active on port 8001
[3] Frontend          PASS  HTTP 200 on port 5173
[4] Security audit    PASS  score=100/100 | pass=5 warn=0 fail=0 (elevated run)
[5] Open ports        PASS  14 listening | risky ports: []
```

---

## Project Structure

```
HNS App/
├── backend/
│   ├── main.py                  # FastAPI app + WebSocket push loop
│   ├── requirements.txt
│   ├── Dockerfile
│   └── app/
│       ├── core/
│       │   ├── config.py        # pydantic-settings (host, port, CORS, ws interval)
│       │   └── schemas.py       # All Pydantic models
│       ├── api/
│       │   ├── traffic.py       # /traffic + /traffic/sources routes
│       │   ├── threats.py       # /threats route
│       │   └── audit.py         # /audit route
│       └── services/
│           ├── traffic_monitor.py   # psutil interface I/O sampling
│           ├── threat_detector.py   # Heuristic threat scanning
│           └── security_auditor.py  # macOS security posture checks
├── frontend/
│   ├── src/
│   │   ├── App.tsx              # Root layout
│   │   ├── api/index.ts         # Fetch wrapper for all REST calls
│   │   ├── types/index.ts       # TypeScript interfaces
│   │   ├── hooks/
│   │   │   ├── useLiveData.ts   # WebSocket hook (auto-reconnect)
│   │   │   └── useAudit.ts      # TanStack Query hook (60 s refresh)
│   │   └── components/
│   │       ├── Header.tsx            # App title + WS status
│   │       ├── TrafficPanel.tsx      # Area chart + interface table
│   │       ├── TrafficSourcesPanel.tsx  # Connection sources table
│   │       ├── ThreatsPanel.tsx      # Threat list
│   │       └── AuditPanel.tsx        # Score ring + findings
│   └── package.json
├── docker-compose.yml
└── README.md
```

---

## Known Constraints

- **`/traffic/sources`** — falls back to per-process enumeration when not running as root. Run the backend with `sudo` when you need full system-wide socket visibility.
- **Security audit** — non-elevated mode may report a warning for open-port visibility. Elevated mode on port `8002` clears this when permissions allow full enumeration.
- **Node v25** — broken on this macOS due to a `libc++` ABI mismatch. Always use Node v20 via nvm.
