# CowTwin Live — Real-Time Dairy Intelligence

CowTwin is a mobile-first, real-time herd health dashboard built for dairy farmers and veterinarians. It turns live collar and milk telemetry into clear animal-level risk signals, early intervention guidance, and cooperative outbreak awareness.

> **Hackathon-ready demo:** Runs entirely with realistic simulated telemetry—no sensors, cloud keys, or external database required.

## What it does

- Displays a color-coded herd grid with animated radial risk gauges.
- Streams live risk-score updates over a WebSocket every three seconds.
- Provides CowTwin profiles with SCC, yield, and activity trends.
- Explains risk in plain language and gives a recommended next action.
- Includes an outbreak cluster map, vet referral queue, treatment logging, and AMR monitoring.
- Offers a herd-aware chat assistant and English / Hindi / Tamil UI controls.
- Installs as a lightweight Progressive Web App (PWA).

## Architecture

The backend uses independently mounted FastAPI routers, so each can be split into a microservice after the hackathon:

| Module | Responsibility |
| --- | --- |
| Auth service | Demo session/token endpoint |
| Ingestion service | Accepts collar, SCC, yield, and activity telemetry |
| ML inference service | Computes and serves per-cow risk state |
| Advisor/RAG service | Returns herd-aware guidance |
| Alert dispatch service | Active alerts and treatment logging |
| Analytics service | Herd KPIs and outbreak-map clusters |

## Run locally

Prerequisite: Python 3.10+.

```powershell
git clone https://github.com/YOUR-USERNAME/cowtwin-live.git
cd cowtwin-live
py -m pip install -r requirements.txt
py -m uvicorn app:app --reload --port 8000
```

Or on Windows, double-click `start.ps1` from PowerShell:

```powershell
.\start.ps1
```

Open [http://localhost:8000](http://localhost:8000). Interactive API documentation is at [http://localhost:8000/docs](http://localhost:8000/docs).

## Docker

```powershell
docker build -t cowtwin-live .
docker run --rm -p 8000:8000 cowtwin-live
```

## Live API

| Endpoint | Purpose |
| --- | --- |
| `GET /api/analytics/dashboard` | Herd wellness and yield KPIs |
| `GET /api/inference/cows` | Live cow risk scores |
| `POST /api/ingestion/telemetry` | Push a sensor reading and broadcast updates |
| `GET /api/inference/cows/{cow_id}` | CowTwin profile, trends, and explanation |
| `POST /api/advisor/ask` | Herd assistant response |
| `POST /api/alerts/treatments` | Save a clinical treatment record |
| `WS /ws/live` | Real-time telemetry stream |

## Simulate a real sensor update

```powershell
Invoke-RestMethod -Method Post -Uri http://localhost:8000/api/ingestion/telemetry `
  -ContentType 'application/json' `
  -Body '{"cow_id":"CT-1042","scc":520,"yield_liters":16.2,"activity":31}'
```

The Lakshmi card updates live in every connected browser tab.

## Upload to GitHub

Create an empty GitHub repository named `cowtwin-live`, then run:

```powershell
git init
git add .
git commit -m "Build CowTwin Live real-time dairy intelligence platform"
git branch -M main
git remote add origin https://github.com/YOUR-USERNAME/cowtwin-live.git
git push -u origin main
```

## Suggested GitHub description

**Real-time dairy herd intelligence platform with FastAPI, WebSockets, predictive cow-risk scoring, vet workflows, and a mobile-first PWA dashboard.**
