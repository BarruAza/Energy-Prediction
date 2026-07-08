# Energy Prediction System (PID)

Predict Indonesia's electricity demand (kWh per capita) using data from **PLN**, **IEA**, and **WeatherAPI**.

## Architecture

```
┌──────────┐    ┌──────────┐    ┌──────────┐    ┌─────────────┐
│   ETL    │───▶│   DB     │───▶│   API    │───▶│  Dashboard  │
│ (Python) │    │(Postgres)│    │(FastAPI) │    │ (Streamlit) │
└──────────┘    └──────────┘    └──────────┘    └─────────────┘
     │                                                │
     │ 3 data sources:                                │
     ├─ PLN CSV (customer counts per sector)          │
     ├─ IEA CSV (energy per capita, 14 sectors)       │
     └─ WeatherAPI (real-time temp, humidity)         │
                                                      │
     Prediction: electricity_demand (kWh/capita) ◀────┘
```

## Services

| Service | Port | Description |
|---|---|---|
| **db** | 5432 | PostgreSQL 15 |
| **etl** | — | Runs all ETLs in a loop (PLN + IEA + Weather) |
| **api** | 8000 | FastAPI — `GET /predict/latest` |
| **dashboard** | 8501 | Streamlit — user-friendly dashboard |
| **adminer** | 8080 | Web-based PostgreSQL GUI |

## Data Sources

- **PLN** — Customer count per tariff category in Cirebon (2020–2024)
- **IEA** — International Energy Agency data for Indonesia (14 energy sectors, 1965–2024)
- **WeatherAPI** — Real-time weather for Cirebon (temp, humidity, condition)

## How to Run

```bash
# 1. Start all services
docker compose up --build -d

# 2. Wait for ETL to load data, then train the model
docker compose exec api python models/train/train_model.py

# 3. Open dashboard
open http://localhost:8501
```

## Prediction

The model predicts **electricity_demand** (kWh per capita) for Indonesia:
- **R² score**: ~0.978
- **Annual prediction**: next year's estimated consumption
- **Quarterly prediction**: annual / 4 (3-month estimate)

### API Endpoint

```bash
curl http://localhost:8000/predict/latest
```

Response:
```json
{
  "target": "electricity_demand (kWh/kapita)",
  "tahun": 2025,
  "prediction_yearly": 1187.22,
  "prediction_quarterly": 296.80,
  "temp_c": 22.5,
  "humidity": 74
}
```

## Stack

- Python (pandas, scikit-learn, FastAPI, Streamlit)
- PostgreSQL 15
- Docker Compose
- RandomForestRegressor

## Project Structure

```
PROJECT/
├── db/init.sql                  # Database schema
├── etl/
│   ├── pln_etl.py               # PLN CSV → energy_pln table
│   ├── iea_etl.py               # IEA CSV → energy_international table
│   ├── weather-etl.py           # WeatherAPI → weather table
│   └── run_services.py          # Loop runner for all ETLs
├── models/
│   ├── train/train_model.py     # Train RandomForest with PLN + IEA
│   ├── predict/app.py           # FastAPI prediction endpoint
│   └── saved/                   # Trained model files (gitignored)
├── dashboard/app.py             # Streamlit dashboard
├── docker-compose.yml
└── .env                         # Environment variables (gitignored)
```

## Environment Variables

See `.env.example` or `docker-compose.yml` for required variables:
`POSTGRES_USER`, `POSTGRES_PASSWORD`, `POSTGRES_DB`, `DATABASE_URL`,
`WEATHER_API_KEY`, `WEATHER_CITY`, `IEA_CSV_PATH`, etc.

## Access Adminer

```
http://localhost:8080
Server: db | User: barru | Password: password123 | DB: energydb
```
