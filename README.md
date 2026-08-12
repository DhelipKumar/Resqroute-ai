# ResQRoute AI — Arrival-Time-Aware Predictive Emergency Routing

> **Academic Disclaimer**: **ResQRoute AI** is an academic 3rd-year B.Tech AI & Data Science research prototype. SUMO-generated traffic is a controlled simulation environment used to evaluate predictive routing under dynamic bottleneck conditions.

---

## 1. Project Overview
Emergency medical services and fire rescue operations depend heavily on rapid travel times. Standard navigation systems calculate optimal routes based either on static road lengths or current traffic conditions at the time of departure ($T_0$). However, emergency vehicles frequently encounter severe traffic congestion that develops *after* their journey starts (e.g. at $T_0 + 5\text{min}$). 

**ResQRoute AI** introduces an arrival-time-aware predictive routing paradigm. Instead of evaluating edge travel costs at departure time, ResQRoute AI uses machine learning (XGBoost) to predict segment travel times at approximately the projected arrival time the vehicle is expected to reach each road segment.

---

## 2. Problem Statement
When an emergency vehicle departs at 08:00 AM:
- Segment A expected entry = 08:04 AM $\rightarrow$ Predict Segment A travel time around 08:04 AM
- Segment B expected entry = 08:09 AM $\rightarrow$ Predict Segment B travel time around 08:09 AM
- Segment C expected entry = 08:14 AM $\rightarrow$ Predict Segment C travel time around 08:14 AM

Existing routing solutions ignore this temporal progression, leading emergency vehicles directly into forming traffic bottlenecks. ResQRoute AI solves this by integrating **SUMO micro-simulation**, an **XGBoost travel-time regressor**, an **arrival-time-aware A* search algorithm**, dynamic **hysteresis rerouting**, and an interactive **React operations dashboard**.

---

## 3. System Architecture

```text
┌─────────────────────────┐
│  SUMO TraCI Simulator   │
└────────────┬────────────┘
             │
             ▼
┌─────────────────────────┐
│ Traffic Data Pipeline   │ (Clean, engineer temporal features, time-aware split)
└────────────┬────────────┘
             │
             ▼
┌─────────────────────────┐
│ XGBoost Travel-Time ML  │ (Predicts travel time at projected entry timestamp T_entry)
└────────────┬────────────┘
             │
             ▼
┌─────────────────────────┐
│ NetworkX Road Graph     │ (OSM OpenStreetMap junction & segment attributes)
└────────────┬────────────┘
             │
             ▼
┌─────────────────────────┐
│ Arrival-Time-Aware A*   │ (Accumulates travel cost, computes T_entry per candidate edge)
└────────────┬────────────┘
             │
             ▼
┌─────────────────────────┐
│ FastAPI REST Services   │ (12 Endpoints: routing, predict, simulation, metrics, comparison)
└────────────┬────────────┘
             │
             ▼
┌─────────────────────────┐
│ React Leaflet Dashboard │ (Real-time map, 5 KPIs, arrival timeline, live reroute alerts)
└─────────────────────────┘
```

---

## 4. Technology Stack
- **Frontend**: React, Vite, Tailwind CSS, React-Leaflet, OpenStreetMap, Recharts, Lucide-React.
- **Backend**: Python, FastAPI, Pydantic v2, Uvicorn, Python Logging.
- **Machine Learning**: XGBoost Regressor, Pandas, NumPy, Scikit-learn, Joblib.
- **Road Network & Routing**: NetworkX, OSMnx, OpenStreetMap.
- **Simulation**: SUMO (Simulation of Urban MObility), TraCI (Traffic Control Interface).
- **Testing & Plotting**: Pytest, Matplotlib.

---

## 5. Installation
Ensure Python 3.10+ and Node.js 18+ are installed.

```bash
# Clone repository
git clone https://github.com/user/resqroute-ai.git
cd resqroute-ai

# Create and activate Python virtual environment
python -m venv venv
# Windows:
venv\Scripts\activate
# Linux/macOS:
source venv/bin/activate

# Install Python backend & ML dependencies
pip install -r requirements.txt
```

---

## 6. Frontend Setup
```bash
# Navigate to frontend directory
cd frontend

# Install Node modules
npm install

# Start Vite development server
npm run dev
```
The React Operations Control Dashboard will be available at **`http://localhost:5173`**.

---

## 7. Backend Setup
```bash
# From project root
cd backend

# Launch FastAPI backend via Uvicorn
python -m uvicorn app.main:app --reload --port 8000
```
Interactive OpenAPI Swagger documentation will be available at **`http://localhost:8000/docs`**.

---

## 8. ML Training
To train the XGBoost travel-time regressor and persist evaluation metrics (`MAE`, `RMSE`, `R²`):

```bash
python ml/train_model.py
```
Model artifacts will be saved to `ml/models/xgboost_travel_time.json` and evaluation metrics to `ml/models/evaluation_metrics.json`.

---

## 9. SUMO Setup
Install Eclipse SUMO (Simulation of Urban MObility) and ensure `SUMO_HOME` environment variable is configured:

```bash
# Set SUMO_HOME (Windows example)
set SUMO_HOME=C:\Program Files (x86)\Eclipse\Sumo

# Generate SUMO XML networks and run simulation controller
python simulation/sumo_manager.py
```

---

## 10. Running the Application
1. **Terminal 1**: Start FastAPI Backend (`uvicorn app.main:app --port 8000`).
2. **Terminal 2**: Start React Frontend (`npm run dev`).
3. Open browser to `http://localhost:5173`. Select emergency parameters and click **"Find Predictive Route"**.

---

## 11. Running Experiments
To run the automated 45-trial benchmark evaluation across 5 SUMO scenarios $\times$ 3 routing methods and generate comparison charts:

```bash
python ml/experiment_runner.py
```
Output results will be written to:
- [`data/processed/experimental_results.csv`](file:///c:/Dhelip%20Kumar/req/resqroute-ai/data/processed/experimental_results.csv)
- [`data/processed/experimental_summary.csv`](file:///c:/Dhelip%20Kumar/req/resqroute-ai/data/processed/experimental_summary.csv)
- [`docs/images/chart_travel_times.png`](file:///c:/Dhelip%20Kumar/req/resqroute-ai/docs/images/chart_travel_times.png)
- [`docs/images/chart_eta_error.png`](file:///c:/Dhelip%20Kumar/req/resqroute-ai/docs/images/chart_eta_error.png)
- [`docs/images/chart_reroute_counts.png`](file:///c:/Dhelip%20Kumar/req/resqroute-ai/docs/images/chart_reroute_counts.png)

---

## 12. API Documentation (12 REST Endpoints)

| Method | Endpoint | Description |
| :--- | :--- | :--- |
| `GET` | `/` | System root & health references |
| `GET` | `/api/health` | Health check endpoint |
| `GET` | `/api/status` | System operational status, graph node/edge counts, ML status |
| `GET` | `/api/traffic` | Live segment speeds and corridor traffic status |
| `POST` | `/api/route` | Computes arrival-time-aware predictive route with Leaflet coordinates & segment ETAs |
| `POST` | `/api/routing/reroute` | Evaluates mid-journey rerouting with hysteresis thresholding |
| `GET` | `/api/routing/reroute-events` | Retrieves log history of dynamic rerouting events |
| `POST` | `/api/predict` | Standalone XGBoost travel-time inference for a segment and target time |
| `POST` | `/api/simulation/start` | Starts SUMO simulation for a selected scenario |
| `POST` | `/api/simulation/pause` | Pauses simulation timesteps |
| `POST` | `/api/simulation/reset` | Resets simulation clock and vehicle positions |
| `GET` | `/api/simulation/status` | Returns simulation run status and recorded metrics count |
| `GET` | `/api/model/metrics` | Returns empirical XGBoost MAE, RMSE, R² scores, and feature names |
| `GET` | `/api/results/comparison` | Returns 3-way comparative benchmark matrix |

---

## 13. Folder Structure
```text
resqroute-ai/
├── backend/
│   └── app/
│       ├── main.py                  # FastAPI application with 12 REST endpoints
│       ├── schemas.py               # Pydantic v2 request/response models
│       └── services/                # Decoupled service layer (ML, Routing, Simulation)
├── frontend/
│   ├── src/
│   │   ├── components/              # Views, Leaflet map, & Panels
│   │   └── services/                # API service & mock fallback layer
│   ├── package.json
│   └── vite.config.js
├── ml/
│   ├── pipeline.py                  # Traffic data pipeline & temporal preprocessor
│   ├── train_model.py               # XGBoost model trainer
│   ├── predict_service.py           # Travel-time prediction service
│   ├── road_network.py              # OSMnx road graph manager & caching
│   ├── predictive_routing.py        # Arrival-time-aware A* search router
│   ├── baselines.py                 # RouteComparator (Shortest Dist vs Current vs ResQRoute)
│   ├── dynamic_rerouter.py          # Dynamic rerouting engine with thresholding
│   └── experiment_runner.py         # Multi-trial benchmark runner
├── simulation/
│   ├── scenario_generator.py        # SUMO XML network & route demand generator (5 scenarios)
│   └── sumo_manager.py              # SUMO TraCI simulation controller & CSV exporter
├── data/
│   ├── raw/                         # Synthetic & SUMO simulation datasets
│   └── processed/                   # Experimental CSV benchmark results
├── docs/
│   ├── images/                      # Generated Matplotlib charts
│   └── experimental_evaluation_report.md
├── tests/                           # 34 automated Pytest unit tests
└── requirements.txt
```

---

## 14. Limitations
1. **Prototype Network Area**: Built using a localized urban OpenStreetMap extract (Chennai corridor prototype) for fast execution.
2. **SUMO Synthetic Baseline**: SUMO traffic scenarios are controlled synthetic micro-simulations, not live GPS probe feeds.
3. **Static Fleet Allocation**: Focuses on single-vehicle route optimization rather than multi-fleet dispatch matching.

---

## 15. Future Scope
1. **Deep Graph Neural Networks (Spatio-Temporal GNNs)**: Incorporating Graph Convolutional Networks (GCN / STGCN) for multi-step spatial speed prediction.
2. **V2X Communication Integration**: Real-time traffic signal preemption (Green Wave corridor coordination via V2I).
3. **Multi-Emergency Fleet Dispatch**: Joint dispatch and hospital destination selection algorithm considering emergency room capacity.

---

## 📋 Implementation Checklist

- [x] **Completed**:
  - Phase 1 Architecture & Folders
  - Phase 2 Frontend Dashboard
  - Phase 3 Data Pipeline
  - Phase 4 XGBoost Travel Time Model
  - Phase 5 Road Network Graph
  - Phase 6 Arrival-Time-Aware A* Routing
  - Phase 7 Routing Baselines
  - Phase 8 SUMO Simulation
  - Phase 9 FastAPI Integration
  - Phase 10 Frontend/Backend Connection
  - Phase 11 Dynamic Rerouting & Thresholding
  - Phase 12 Complete Product Dashboard
  - Phase 13 Multi-Trial Experimental Evaluation
  - Phase 14 Engineering Review & Documentation
- [x] **Tested**:
  - 34 Automated Pytest Unit Tests (`100% Pass Rate`)
  - Vite Frontend Production Build (`2115 modules transformed in 10.59s`)
- [ ] **Optional**:
  - Docker containerization for full backend/frontend orchestration.
- [ ] **Future Scope**:
  - Spatio-Temporal Graph Neural Networks (ST-GNN)
  - V2I Traffic Signal Green-Wave Coordination
