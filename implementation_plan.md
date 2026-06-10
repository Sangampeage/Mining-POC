# MineSoilIQ Proof of Concept (POC) Implementation Plan

Build the MineSoilIQ software application POC as a modern, premium web application. It will consist of a Python backend (FastAPI, paho-mqtt, SQLite, scipy) and a React frontend (Vite, TypeScript, TailwindCSS, Leaflet, Recharts) connected via WebSockets for real-time telemetry updates.

## User Review Required

> [!IMPORTANT]
> **Scoring Formulas and Weights**:
> In the absence of detailed scientific constants in the PVRD, we propose the following rules for the POC:
> - **MSHI Weights**: pH (20%), N (15%), P (15%), K (15%), Moisture (15%), Temperature (10%), EC (10%).
> - **MSHI Normalization**: 
>   - pH: Bell curve optimal at [6.0, 7.5], scaling down to 0 at pH < 4.0 or > 9.0.
>   - NPK: Min-max normalization scaled against standard optimal ranges (N: 100, P: 50, K: 150 mg/kg).
>   - Moisture: Optimal [20%, 50%], penalized if too dry (<10%) or waterlogged (>80%).
>   - EC: Optimal <= 1.0 mS/cm, penalized linearly to 0 at >= 4.0 mS/cm.
> - **MSDI Degradation Rate**: Calculated as the linear regression slope of MSHI over the last 30 readings/days. If the slope $m$ is negative (declining health), MSDI is scaled (e.g., a drop of 15 points over 30 days maps to 100 on MSDI).
> - **Contamination risk**: Triggered if EC > 3.0 mS/cm or lab reports indicate heavy metal values above EPA thresholds (e.g. Lead > 100 mg/kg, Cadmium > 2 mg/kg).

> [!TIP]
> **MQTT Broker Setup**:
> - For the POC, we will use a public MQTT broker (e.g., `broker.hivemq.com` or `test.mosquitto.org` on port 1883) to enable instant local running without HiveMQ Cloud credentials.
> - We will provide configuration variables to easily connect to the HiveMQ Cloud free tier if you have your own credentials (broker host, username, password, SSL port 8883).

---

## Open Questions

- **MQTT Configuration**: Do you have a specific HiveMQ Cloud endpoint and credentials you would like us to hardcode/configure in `.env`, or is using a public broker (like `broker.hivemq.com`) for the POC demonstration acceptable?
- **Seed Location coordinates**: What are the lat/long coordinates of the target mine site? We will use these as seed coordinates to fetch Open-Meteo weather data and position the React map. (Default: we can use a mining region like Jharkhand, India, or Western Australia, e.g. `23.8° N, 86.4° E`).

---

## Proposed Changes

We will organize the code into two main folders in the workspace: `backend/` and `frontend/`.

### Backend Service (FastAPI + SQLite + MQTT Subscriber + Synthetic Node Generator)

We will build the backend as a modular Python service that runs:
1. The MQTT subscriber in a background thread to receive PLBoard readings.
2. The Synthetic Node Generator to simulate 6-9 nodes seeded around the real node's coordinates.
3. The FastAPI web server to expose HTTP endpoints and WebSocket updates.

#### [NEW] [database.py](file:///c:/Users/sanga/OneDrive/Desktop/eage-mining/backend/database.py)
Handles SQLite database connection, table initialization (`readings`, `node_meta`, `lab_results`), and database operations (reads/writes).

#### [NEW] [ingestion.py](file:///c:/Users/sanga/OneDrive/Desktop/eage-mining/backend/ingestion.py)
Validates incoming MQTT payloads, performs range checking, fetches weather enrichment from Open-Meteo, merges laboratory results, and triggers the scoring pipeline.

#### [NEW] [mshi.py](file:///c:/Users/sanga/OneDrive/Desktop/eage-mining/backend/scoring/mshi.py)
Computes the Mining Soil Health Index (0-100) using parameterized normalization functions and weights.

#### [NEW] [msdi.py](file:///c:/Users/sanga/OneDrive/Desktop/eage-mining/backend/scoring/msdi.py)
Uses `scipy.stats.linregress` to compute the rolling slope of MSHI scores and translate it to a degradation index (0-100).

#### [NEW] [contamination.py](file:///c:/Users/sanga/OneDrive/Desktop/eage-mining/backend/scoring/contamination.py)
Evaluates EC and lab report overrides against EPA/WHO limits to determine contamination bands.

#### [NEW] [decisions.py](file:///c:/Users/sanga/OneDrive/Desktop/eage-mining/backend/scoring/decisions.py)
Translates MSHI, MSDI, and contamination bands into plain-English recommended actions.

#### [NEW] [mqtt_subscriber.py](file:///c:/Users/sanga/OneDrive/Desktop/eage-mining/backend/mqtt_subscriber.py)
Listens to MQTT topic `nodes/+/reading` via `paho-mqtt` and forwards payloads to `ingestion.py`.

#### [NEW] [synthetic_generator.py](file:///c:/Users/sanga/OneDrive/Desktop/eage-mining/backend/synthetic_generator.py)
Periodically generates synthetic readings for 6-9 virtual nodes by applying slight random offsets to the real node (`R001`) parameter baseline.

#### [NEW] [main.py](file:///c:/Users/sanga/OneDrive/Desktop/eage-mining/backend/main.py)
FastAPI application defining REST API endpoints (`/nodes`, `/nodes/{id}/readings`, `/nodes/{id}/scores`, `/nodes/{id}/trend`), managing connected WebSocket clients for live updates, and coordinating the background subscriber/simulator tasks on startup.

---

### Frontend Dashboard (React + TypeScript + TailwindCSS + Leaflet + Recharts)

We will generate a premium, high-fidelity dark-mode user interface using Vite.

#### [NEW] [package.json](file:///c:/Users/sanga/OneDrive/Desktop/eage-mining/frontend/package.json)
Standard NPM package config including dependencies for Lucide React (icons), Leaflet + React-Leaflet (maps), Recharts (charts), and TailwindCSS (styling).

#### [NEW] [tailwind.config.js](file:///c:/Users/sanga/OneDrive/Desktop/eage-mining/frontend/tailwind.config.js)
Tailwind CSS configuration with a custom dark-mode palette and smooth transition animations.

#### [NEW] [App.tsx](file:///c:/Users/sanga/OneDrive/Desktop/eage-mining/frontend/src/App.tsx)
Main dashboard container with sidebar navigation (Overview, Map, Trends, Alerts) and the live WebSocket subscriber state.

#### [NEW] [OverviewPage.tsx](file:///c:/Users/sanga/OneDrive/Desktop/eage-mining/frontend/src/pages/OverviewPage.tsx)
Grid of summary KPI cards (Average Health, Degradation Warnings, Critical Alert Count) and a sortable table of all active nodes.

#### [NEW] [MapPage.tsx](file:///c:/Users/sanga/OneDrive/Desktop/eage-mining/frontend/src/pages/MapPage.tsx)
Leaflet map rendering the mine site with interactive markers colored by MSHI health band, showing real-time popups of soil status.

#### [NEW] [TrendsPage.tsx](file:///c:/Users/sanga/OneDrive/Desktop/eage-mining/frontend/src/pages/TrendsPage.tsx)
Chart builder to select a node and plot parameter historical trends (pH, NPK, moisture, MSHI/MSDI) over 30 or 90 days.

#### [NEW] [AlertsPage.tsx](file:///c:/Users/sanga/OneDrive/Desktop/eage-mining/frontend/src/pages/AlertsPage.tsx)
List of active threshold breaches (MSHI < 40 or MSDI > 60) paired with interactive decision cards recommending specific treatments (e.g. lime application, cover crops).

---

### Configuration & Tooling

#### [NEW] [requirements.txt](file:///c:/Users/sanga/OneDrive/Desktop/eage-mining/requirements.txt)
Python library dependencies: `fastapi`, `uvicorn`, `paho-mqtt`, `scipy`, `requests`, `websockets`.

#### [NEW] [run_poc.bat](file:///c:/Users/sanga/OneDrive/Desktop/eage-mining/run_poc.bat)
Windows batch file to install backend dependencies, bootstrap the Vite frontend (if not initialized), and launch both the backend server and frontend dev server simultaneously.

---

## Verification Plan

### Automated Verification
We will write a python script `verify_backend.py` to:
1. Initialize the SQLite database.
2. Publish sample MQTT messages to `nodes/R001/reading` to verify MQTT broker connection, schema validation, and Open-Meteo weather enrichment.
3. Validate that scoring calculations (MSHI/MSDI) run correctly and populate database tables.
4. Hit REST endpoints using `requests` and verify JSON structures.

### Manual Verification
1. Open the React frontend in the browser and confirm:
   - Live data updates automatically as MQTT readings arrive.
   - The map pins render at correct coordinates with color-coded health bands.
   - Historical line charts load properly.
   - Action recommendations display correctly based on input readings.
