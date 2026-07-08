from fastapi import FastAPI
import pandas as pd
import sqlalchemy
import os
import joblib
import pickle
from dotenv import load_dotenv

load_dotenv()
app = FastAPI(title="Energy Prediction API")

DB = os.getenv("DATABASE_URL") or os.getenv("DATABASE_URL_LOCAL")
engine = sqlalchemy.create_engine(DB)

BASE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "models", "saved")

model = None
tahun_mean = None
tahun_std = None
feature_cols = []
target_sector = None
iea_features = []
pln_features = []

model_path = os.path.join(BASE, "energy_model.pkl")
meta_path = os.path.join(BASE, "metadata.pkl")

if os.path.exists(model_path) and os.path.exists(meta_path):
    model = joblib.load(model_path)
    with open(meta_path, "rb") as f:
        meta = pickle.load(f)
    tahun_mean = meta["tahun_mean"]
    tahun_std = meta["tahun_std"]
    feature_cols = meta["feature_cols"]
    target_sector = meta["target_sector"]
    iea_features = meta["iea_features"]
    pln_features = meta["pln_features"]
    print(f"Model loaded. Target: {target_sector}", flush=True)
else:
    print("WARNING: Model not found. Run 'python models/train/train_model.py' first.", flush=True)


def get_latest_weather():
    try:
        w = pd.read_sql("SELECT temp_c, humidity, condition, wind_kph FROM weather ORDER BY id DESC LIMIT 1", engine)
        if not w.empty:
            return w.iloc[0].to_dict()
    except Exception:
        pass
    return {}


@app.get("/predict/latest")
def get_latest():
    if model is None:
        return {"error": "Model not trained yet."}

    latest_tahun = int(pd.read_sql(
        "SELECT MAX(tahun) FROM energy_international WHERE country = 'Indonesia'",
        engine
    ).iloc[0, 0])
    next_year = latest_tahun + 1

    # IEA features
    iea = pd.read_sql(
        "SELECT tahun, sektor, energy_value FROM energy_international WHERE country = 'Indonesia'",
        engine
    )
    iea_pivot = iea.pivot(index="tahun", columns="sektor", values="energy_value").reset_index()
    iea_pivot.columns.name = None
    row = iea_pivot[iea_pivot["tahun"] == latest_tahun].copy()
    if row.empty:
        return {"error": "No IEA data for latest year."}

    # PLN features
    pln = pd.read_sql("SELECT tahun, sektor, jumlah_pelanggan FROM energy_pln", engine)
    pln_pivot = pln.pivot(index="tahun", columns="sektor", values="jumlah_pelanggan").reset_index()
    pln_pivot.columns.name = None
    pln_row = pln_pivot[pln_pivot["tahun"] == latest_tahun].copy()

    row["tahun"] = next_year
    row["tahun_std"] = (next_year - tahun_mean) / tahun_std

    for col in iea_features:
        if col not in row.columns:
            row[col] = 0

    if not pln_row.empty:
        for col in pln_features:
            pln_col = col.replace("pln_", "")
            if pln_col in pln_row.columns:
                row[col] = pln_row[pln_col].values[0]
            else:
                row[col] = 0
    else:
        for col in pln_features:
            row[col] = 0

    row[feature_cols] = row[feature_cols].fillna(0)

    pred_yearly = float(model.predict(row[feature_cols])[0])
    pred_quarterly = pred_yearly / 4

    weather = get_latest_weather()

    return {
        "target": f"{target_sector} (kWh/kapita)",
        "sumber_data": "IEA + PLN Cirebon + Cuaca",
        "tahun": next_year,
        "prediction_yearly": round(pred_yearly, 2),
        "prediction_quarterly": round(pred_quarterly, 2),
        "temp_c": weather.get("temp_c"),
        "humidity": weather.get("humidity"),
        "condition": weather.get("condition"),
    }
