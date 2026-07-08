import pandas as pd
import sqlalchemy
import os
from datetime import datetime
from dotenv import load_dotenv

load_dotenv()

DB = os.getenv("DATABASE_URL") or os.getenv("DATABASE_URL_LOCAL")
engine = sqlalchemy.create_engine(DB)

CSV_PATH = os.getenv("IEA_CSV_PATH")

if not CSV_PATH or not os.path.exists(CSV_PATH):
    print("IEA CSV not found:", CSV_PATH, flush=True)
    exit()

print("Reading IEA:", CSV_PATH, flush=True)

df = pd.read_csv(CSV_PATH)

SECTOR_MAP = {
    "energy_per_capita": "total_energy",
    "coal_energy_per_capita": "coal",
    "oil_energy_per_capita": "oil",
    "gas_energy_per_capita": "gas",
    "hydro_energy_per_capita": "hydro",
    "nuclear_energy_per_capita": "nuclear",
    "solar_energy_per_capita": "solar",
    "wind_energy_per_capita": "wind",
    "biofuel_energy_per_capita": "biofuel",
    "renewables_energy_per_capita": "renewables",
    "fossil_energy_per_capita": "fossil",
    "low_carbon_energy_per_capita": "low_carbon",
    "electricity_demand_per_capita": "electricity_demand",
    "per_capita_electricity": "electricity_generation",
}

available_sectors = {col: sector for col, sector in SECTOR_MAP.items() if col in df.columns}

rows = []
for _, row in df.iterrows():
    for col, sector in available_sectors.items():
        val = row.get(col)
        if pd.isna(val):
            continue
        rows.append({
            "country": row.get("country"),
            "iso_code": row.get("iso_code"),
            "tahun": int(row.get("year", 0)),
            "sektor": sector,
            "energy_value": float(val),
            "sumber_file": os.path.basename(CSV_PATH),
            "created_at": datetime.utcnow()
        })

out = pd.DataFrame(rows)

with engine.begin() as conn:
    conn.execute(sqlalchemy.text("DELETE FROM energy_international"))

out.to_sql("energy_international", engine, if_exists="append", index=False)

print("IEA rows inserted:", len(out), flush=True)