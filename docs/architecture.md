# ResQRoute AI - System Architecture

## Core Idea
Emergency vehicles often experience unexpected congestion that develops *after* their journey commences.
ResQRoute AI addresses this by evaluating road segment travel times estimated at the projected **arrival time** at each segment, rather than relying solely on static departure-time conditions or shortest physical distance.

```
+------------------+         HTTP / REST API        +-------------------+
|  React + Vite    | <----------------------------> |  FastAPI Backend  |
|  Tailwind CSS UI |   (Health check & Dashboard)   |  (Python Service) |
+------------------+                                +-------------------+
                                                              |
                                                    +---------+---------+
                                                    |                   |
                                             +--------------+    +---------------+
                                             | NetworkX + A*|    | XGBoost Model |
                                             |  Predictive  |    | Arrival Time  |
                                             |   Routing    |    |  Estimator    |
                                             +--------------+    +---------------+
                                                    |                   |
                                                    +---------+---------+
                                                              |
                                                    +-------------------+
                                                    | SUMO / TraCI      |
                                                    | Traffic Simulator |
                                                    +-------------------+
```

## Phase Roadmap
- **Phase 1 (Current)**: Base Architecture, FastAPI Service, React Frontend, Health Check.
- **Phase 2**: OpenStreetMap Graph Integration (OSMnx) & Arrival-Time-Aware A* Routing Algorithm.
- **Phase 3**: XGBoost Predictive Model for Time-Dependent Edge Weight Forecasting.
- **Phase 4**: SUMO Micro-simulation & Interactive React-Leaflet Control Dashboard.
