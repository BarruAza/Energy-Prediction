import pandas as pd
import sqlalchemy
import os
import joblib
import pickle
import numpy as np
from sklearn.model_selection import train_test_split
from sklearn.ensemble import RandomForestRegressor
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
from dotenv import load_dotenv

load_dotenv()

DB = os.getenv("DATABASE_URL") or os.getenv("DATABASE_URL_LOCAL")
engine = sqlalchemy.create_engine(DB)

SAVE_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "saved")
os.makedirs(SAVE_DIR, exist_ok=True)

# ====================
# 1. IEA data (target + features)
# ====================
print("Loading IEA Indonesia data...", flush=True)
iea = pd.read_sql(
    "SELECT tahun, sektor, energy_value FROM energy_international WHERE country = 'Indonesia'",
    engine
)
iea_pivot = iea.pivot(index="tahun", columns="sektor", values="energy_value").reset_index()
iea_pivot.columns.name = None

TARGET_SECTOR = "electricity_demand"
if TARGET_SECTOR not in iea_pivot.columns:
    TARGET_SECTOR = "electricity_generation"

iea_features = [c for c in iea_pivot.columns if c != "tahun" and c != TARGET_SECTOR]
print(f"Target: {TARGET_SECTOR}", flush=True)
print(f"IEA features ({len(iea_features)}): {iea_features}", flush=True)

# ====================
# 2. PLN data (jumlah pelanggan per tahun)
# ====================
print("Loading PLN data...", flush=True)
pln = pd.read_sql(
    "SELECT tahun, sektor, jumlah_pelanggan FROM energy_pln",
    engine
)
# Aggregate: total pelanggan per tahun, plus per sektor
pln_total = pln.groupby("tahun", as_index=False)["jumlah_pelanggan"].sum().rename(columns={"jumlah_pelanggan": "pln_total_all"})
pln_pivot = pln.pivot(index="tahun", columns="sektor", values="jumlah_pelanggan").reset_index()
pln_pivot.columns.name = None
pln_pivot = pln_pivot.rename(columns={c: f"pln_{c}" for c in pln_pivot.columns if c != "tahun"})

pln_features = [c for c in pln_pivot.columns if c != "tahun"]
print(f"PLN features ({len(pln_features)}): {pln_features}", flush=True)

# ====================
# 3. Gabung semua
# ====================
df = iea_pivot.merge(pln_pivot, on="tahun", how="left").merge(pln_total, on="tahun", how="left")
df = df.dropna(subset=[TARGET_SECTOR])

all_feature_cols = ["tahun"] + iea_features + pln_features
all_feature_cols = [c for c in all_feature_cols if c in df.columns]
df[all_feature_cols] = df[all_feature_cols].fillna(0)

# Standardisasi tahun
df["tahun_std"] = (df["tahun"] - df["tahun"].mean()) / df["tahun"].std()
feature_cols = ["tahun_std"] + iea_features + pln_features
feature_cols = [c for c in feature_cols if c in df.columns]

X = df[feature_cols]
y = df[TARGET_SECTOR]

X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=42)

model = RandomForestRegressor(n_estimators=300, random_state=42, n_jobs=-1)
model.fit(X_train, y_train)

y_pred = model.predict(X_test)

r2 = r2_score(y_test, y_pred)
mae = mean_absolute_error(y_test, y_pred)
rmse = np.sqrt(mean_squared_error(y_test, y_pred))

print(f"\nR²:  {r2:.4f}")
print(f"MAE: {mae:.2f} kWh/kapita")
print(f"RMSE:{rmse:.2f} kWh/kapita")

importances = model.feature_importances_
print("\nFeature importances:")
for name, imp in sorted(zip(feature_cols, importances), key=lambda x: -x[1]):
    print(f"  {name}: {imp:.4f}")

model_path = os.path.join(SAVE_DIR, "energy_model.pkl")
meta_path = os.path.join(SAVE_DIR, "metadata.pkl")

joblib.dump(model, model_path)

with open(meta_path, "wb") as f:
    pickle.dump({
        "tahun_mean": float(df["tahun"].mean()),
        "tahun_std": float(df["tahun"].std()),
        "feature_cols": feature_cols,
        "target_sector": TARGET_SECTOR,
        "iea_features": iea_features,
        "pln_features": pln_features,
    }, f)

print(f"Model saved to {model_path}")
