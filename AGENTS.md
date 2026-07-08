# AGENTS.md — Project PID (Energy Prediction System)

> Status: ✅ Semua service jalan, model sudah di-train, ETL sudah align schema.

## Deskripsi
Sistem prediksi konsumsi energi berbasis data PLN, IEA, dan cuaca (WeatherAPI).
Arsitektur microservices via Docker Compose: DB → ETL → API prediksi → Dashboard.

## Stack
- Python (pandas, sqlalchemy, psycopg2, scikit-learn, joblib)
- PostgreSQL 15
- FastAPI (API prediksi)
- Streamlit + Plotly (dashboard)
- Docker Compose (4 service: db, api, dashboard, etl)

## Struktur Project
```
PROJECT/
├── db/init.sql              # schema: energy_pln, energy_international, weather
├── etl/
│   ├── pln_etl.py           # load CSV PLN -> tabel energy_pln
│   ├── iea_etl.py           # load CSV IEA -> tabel energy_international (14 sektor)
│   ├── weather-etl.py       # fetch WeatherAPI -> tabel weather (1x fetch, ga infinite loop)
│   └── run_services.py      # loop jalanin 3 ETL di atas tiap ETL_INTERVAL_SECONDS
├── models/
│   ├── train/train_model.py # RandomForestRegressor, pake standardization + feature importance
│   ├── predict/app.py       # FastAPI, endpoint GET /predict/latest
│   └── saved/                # ⚠️ KOSONG - model belum pernah di-train
├── dashboard/app.py          # Streamlit, preview tabel + hasil prediksi
└── docker-compose.yml
```

## Fixed Issues (July 2026)
- [x] **PLN ETL**: Data mapping sebelumnya pivot-table approach, sekarang baca langsung kolom yg benar
- [x] **IEA ETL**: Sebelumnya cuma extract 1 kolom (`energy_per_capita`), sekarang 14 sektor energi
- [x] **Weather ETL**: Infinite `while True` dihapus — tiap run cuma fetch 1x, looping di `run_services.py`
- [x] **docker-compose**: Service `etl` sekarang dikirim `WEATHER_API_KEY` & `WEATHER_CITY`
- [x] **Table rename**: `weather_bmkg` → `weather` (akurat krn API-nya weatherapi.com, bukan BMKG)
- [x] **ML Model**: Standardisasi tahun (z-score), evaluasi MAE/RMSE/feature importance, absolute path
- [x] **Prediction API**: Standardisasi konsisten dengan training, absolute path, response lebih bersih
- [x] **Dashboard**: API_URL fallback ke localhost kalo pake DATABASE_URL_LOCAL
- [x] **PLN ETL**: kolom `energi_gwh` diganti `jumlah_pelanggan` (sesuai data asli — CSV cuma punya jumlah pelanggan)
- [x] **Weather ETL**: Tiap run append row baru, auto-cleanup keep 100 row terakhir (gak overload)
- [x] **Schema alignment**: `energy_international` — `year`→`tahun`, `sector`→`sektor`; `weather` — +`tahun`
- [x] **Prediction API duplikat**: Query `DISTINCT wilayah, sektor` (tanpa `tahun`) biar 1 prediksi per sektor
- [x] **Dashboard error handling**: Handle response API error (`{"error": "..."}`) sebelum bikin DataFrame
- [x] **Volume mounts**: `dashboard:/app`, `models/predict/app.py:/app/app.py` — kode bisa diubah tanpa rebuild
- [x] **ML Model integrate IEA**: Training sekarang gabung PLN + IEA (14 sektor energi Indonesia) sebagai fitur
- [x] **Prediction 3 bulan**: API return `prediction_yearly` + `prediction_quarterly` (yearly/4) + weather real-time
- [x] **Adminer**: Service `adminer` di docker-compose (web GUI PostgreSQL di port 8080)

## Known Issues / Remaining
- [x] `models/saved/` kosong → sudah di-train (R² 0.9780)
- [ ] **Weather belum integrate training** — hanya tampil di response API, belum dipakai sebagai fitur karena ga ada histori
- [ ] Folder `data/bmkg/` dan `data/iea/processed/` bisa dihapus (ga kepake)

## Environment Variables (.env)
`POSTGRES_USER`, `POSTGRES_PASSWORD`, `POSTGRES_DB`, `DATABASE_URL`, `DATABASE_URL_LOCAL`,
`ETL_INTERVAL_SECONDS`, `IEA_CSV_PATH`, `PLN_RAW_PATH`, `PLN_PROCESSED_PATH`, `WEATHER_API_KEY`, `WEATHER_CITY`

## Cara Jalanin
```bash
docker compose up --build
# tunggu ETL selesai load data, lalu train model:
docker compose exec api python models/train/train_model.py
```

## Catatan
- Update "Known Issues" tiap kali ada progress/biar next session tau status terakhir.
- Kode dashboard & API bisa diedit langsung tanpa rebuild (volume mount aktif).
- Data `energy_pln` berisi `jumlah_pelanggan` (customer count), bukan konsumsi energi GWh — CSV asli memang cuma itu.
- Adminer bisa diakses di http://localhost:8080 (Server: db, User: barru, Password: password123)
