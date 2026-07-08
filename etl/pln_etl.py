import pandas as pd
import sqlalchemy
import os
import glob
from datetime import datetime
from dotenv import load_dotenv

load_dotenv()

DB = os.getenv("DATABASE_URL") or os.getenv("DATABASE_URL_LOCAL")
engine = sqlalchemy.create_engine(DB)

RAW = os.getenv("PLN_RAW_PATH", "/data/pln/raw")
PROCESSED = os.getenv("PLN_PROCESSED_PATH", "/data/pln/processed")

os.makedirs(PROCESSED, exist_ok=True)

def process_file(path):
    print(f"Processing PLN CSV: {path}", flush=True)

    df = pd.read_csv(path, dtype=str)

    rows = []
    for _, row in df.iterrows():
        rows.append({
            "uid": row.get("id"),
            "wilayah": row.get("nama_kabupaten_kota"),
            "provinsi": row.get("nama_provinsi"),
            "sektor": row.get("golongan_tarif"),
            "jumlah_pelanggan": float(row.get("jumlah_pelanggan", 0)),
            "tahun": int(row.get("tahun", 0)),
            "sumber_file": os.path.basename(path),
            "created_at": datetime.utcnow()
        })

    out_df = pd.DataFrame(rows)

    with engine.begin() as conn:
        conn.execute(sqlalchemy.text("DELETE FROM energy_pln WHERE sumber_file = :sumber"),
                     {"sumber": os.path.basename(path)})

    out_df.to_sql("energy_pln", engine, if_exists="append", index=False)
    out_df.to_csv(f"{PROCESSED}/clean_{os.path.basename(path)}", index=False)

    print(f"Inserted {len(out_df)} PLN rows", flush=True)


for file in glob.glob(f"{RAW}/*.csv"):
    process_file(file)