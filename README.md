# StreetLightShield Local

Local-first streetlight failure detection and maintenance-prioritization dashboard.

## Features

- Streetlight asset registry
- Citizen issue reports
- Local night-image inspection
- OpenCV visual condition signals
- Electricity anomaly signals
- Explainable multi-factor failure-priority scoring
- Work-order creation
- Plotly analytics
- SQLite local persistence
- No cloud AI APIs or external services

## Safety boundary

The score is a maintenance-priority heuristic. It does not certify that a streetlight is broken. Field verification remains required before operational action.

## Run

```bash
python3 -m venv .venv
source .venv/bin/activate
python3 -m pip install --upgrade pip
python3 -m pip install -r requirements.txt
python3 -m streamlit run app.py --server.port 8503
```

Open http://localhost:8503
