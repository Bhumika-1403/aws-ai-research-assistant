# AWS AI Research Assistant — Enterprise Edition

A full-stack AI Research Assistant built with **React.js + Vite + Three.js** on the frontend and **Python FastAPI + SQLite** on the backend. It runs safely in **Mock AI Mode** by default (zero AWS credentials or cost required) while retrieving **real visual references from Wikimedia Commons** and **real reference sources from Wikipedia / Tavily**, and maintaining a modular **AWS-ready service architecture** for Amazon Bedrock, S3, RDS, and IAM.

## Key Capabilities

- **Enterprise Dark Interface:** Responsive dark navy/charcoal workspace with electric blue/cyan accents, glassmorphism panels, and 6 functional views (`Overview`, `New Research`, `Research History`, `Saved Research`, `Sources Library`, and `Settings`).
- **Interactive 3D Research Globe:** Lightweight Three.js rotating digital globe with connected regional nodes, orbital rings, mouse tilt interaction, and a clean static fallback when WebGL is unavailable.
- **Interactive AWS Region Selector:** Persistent region selector covering 8 AWS regions (`us-east-1`, `us-east-2`, `us-west-2`, `eu-west-1`, `eu-central-1`, `ap-south-1`, `ap-southeast-1`, `ap-southeast-2`), clearly distinguishing selected target regions from verified connections.
- **Interactive API & Diagnostics Panel:** Clickable status control inspecting live backend health, frontend status, AI provider mode, selected region, and connection diagnostics.
- **10-Section Research Reports:** Executive Summary, Key Findings with clickable `[1]`, `[2]` citations, Detailed Explanation, Technical Architecture, Important Concepts, Advantages & Limitations, Practical Applications, Wikimedia Commons Visual References, Source Citations, and Further Reading.
- **Persistent SQLite Storage:** Saves research history, bookmarked reports, source library aggregations, and workspace settings in `backend/data/research_assistant.db` behind a repository interface designed for future AWS RDS migration.

## Project Structure

- `backend/app/main.py` — FastAPI entry point, CORS, and error handling
- `backend/app/api/research.py` — `/api/health`, `/api/research`, `/api/research/history`, `/api/sources`, `/api/overview`
- `backend/app/api/settings.py` — `/api/settings` (`GET`/`PUT`) and `/api/diagnostics/check`
- `backend/app/services/storage.py` — Modular repository interface + SQLite implementation
- `backend/app/services/image_service.py` — Modular image retrieval + Wikimedia Commons API provider
- `backend/app/services/source_providers.py` — Tavily Search API, Wikipedia API, and clearly labeled Mock fallback providers
- `backend/app/services/aws/` — Separate readiness modules for `bedrock_service.py`, `s3_service.py`, `rds_service.py`, and `iam_service.py`
- `frontend/src/` — Modular React components (`OverviewView`, `ResearchForm`, `ResearchResult`, `HistoryView`, `SourcesLibraryView`, `SettingsView`, `ResearchGlobe3D`, `TopBar`, `StatusPanel`, `SidebarNav`)

## Setup & Running Locally

### 1. Backend

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
.\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

Optional: copy `.env.example` to `.env` and set `TAVILY_API_KEY` on the backend only if you want live Tavily web search in addition to the free Wikipedia + Wikimedia Commons providers. Never place credentials in `frontend/`.

### 2. Frontend

```powershell
cd frontend
npm install
npm run dev -- --host 127.0.0.1 --port 5173
```

Open **http://127.0.0.1:5173** in Chrome.

## Verification Commands

```powershell
# Backend unit & API tests
cd backend
.\.venv\Scripts\python.exe -m pytest -v

# Frontend production bundle check
cd frontend
npm run build
```
