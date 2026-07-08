import streamlit as st
import pandas as pd
import sqlalchemy
import os
import requests
import time
from datetime import datetime
from dotenv import load_dotenv

load_dotenv()

DB = os.getenv("DATABASE_URL") or os.getenv("DATABASE_URL_LOCAL")
API_URL = os.getenv("API_URL") or (os.getenv("DATABASE_URL_LOCAL") and "http://localhost:8000") or "http://api:8000"

engine = sqlalchemy.create_engine(DB)

st.set_page_config(page_title="Dashboard Prediksi Energi", layout="wide")
st.title("Dashboard Prediksi Energi Indonesia")
st.caption(f"Update terakhir: {datetime.now().strftime('%d %B %Y %H:%M')}")

# ------------------------------
# Weather info
# ------------------------------
st.subheader("Cuaca Terkini (Cirebon)")
try:
    w = pd.read_sql("SELECT temp_c, humidity, condition, wind_kph, feelslike_c FROM weather ORDER BY id DESC LIMIT 1", engine)
    if not w.empty:
        wrow = w.iloc[0]
        col1, col2, col3, col4 = st.columns(4)
        col1.metric("Suhu", f"{wrow['temp_c']}°C", f"terasa {wrow['feelslike_c']}°C")
        col2.metric("Kelembaban", f"{wrow['humidity']}%")
        col3.metric("Kondisi", wrow['condition'])
        col4.metric("Angin", f"{wrow['wind_kph']} km/j")
    else:
        st.info("Data cuaca belum tersedia.")
except Exception as e:
    st.warning(f"Gagal ambil data cuaca: {e}")

# ------------------------------
# Helper: API retry
# ------------------------------
def get_with_retry(url, retries=5, delay=3):
    for i in range(retries):
        try:
            response = requests.get(url)
            response.raise_for_status()
            return response.json()
        except Exception as e:
            st.info(f"API coba lagi ({i+1}/{retries}): {e}")
            time.sleep(delay)
    st.error("Gagal terhubung ke API prediksi.")
    return None

# ------------------------------
# Prediction
# ------------------------------
st.subheader("Prediksi Konsumsi Energi 3 Bulan ke Depan")
st.caption("Berdasarkan data IEA (International Energy Agency) + cuaca real-time")

data = get_with_retry(f"{API_URL}/predict/latest")
if data and isinstance(data, dict):
    if "error" in data:
        st.error(data["error"])
    else:
        col1, col2, col3 = st.columns(3)
        col1.metric(
            "Konsumsi / Tahun",
            f"{data['prediction_yearly']:,.0f}",
            f"{data['target']}"
        )
        col2.metric(
            "Konsumsi / 3 Bulan",
            f"{data['prediction_quarterly']:,.0f}",
            "kWh per kapita"
        )
        col3.metric(
            "Tahun Prediksi",
            data["tahun"]
        )

        st.info(
            f"Prediksi untuk tahun **{data['tahun']}**: "
            f"rata-rata konsumsi energi Indonesia **{data['prediction_yearly']:,.0f} kWh/kapita/tahun**, "
            f"atau sekitar **{data['prediction_quarterly']:,.0f} kWh/kapita** per 3 bulan."
        )

        if data.get("temp_c"):
            st.caption(
                f"Kondisi cuaca saat prediksi: {data['temp_c']}°C, "
                f"kelembaban {data['humidity']}%, "
                f"{data['condition']}"
            )
elif data is None:
    st.warning("API belum merespon. Coba refresh.")
else:
    st.info("Belum ada data prediksi.")

# ------------------------------
# Historical data
# ------------------------------
with st.expander("Lihat Data Historis"):
    st.subheader("Konsumsi Energi Indonesia per Kapita")
    try:
        iea = pd.read_sql(
            "SELECT tahun, sektor, energy_value "
            "FROM energy_international "
            "WHERE country = 'Indonesia' AND sektor = 'electricity_demand' "
            "ORDER BY tahun",
            engine
        )
        if not iea.empty:
            iea["energy_value"] = iea["energy_value"].apply(lambda x: f"{x:,.0f}")
            iea.columns = ["Tahun", "Sektor", "kWh/kapita"]
            st.dataframe(iea, use_container_width=True)
        else:
            st.info("Data historis belum tersedia.")
    except Exception as e:
        st.warning(f"{e}")

    st.subheader("PLN Cirebon (Jumlah Pelanggan per Sektor)")
    try:
        pln = pd.read_sql(
            "SELECT wilayah, sektor, tahun, jumlah_pelanggan "
            "FROM energy_pln ORDER BY tahun, sektor",
            engine
        )
        if not pln.empty:
            pln["jumlah_pelanggan"] = pln["jumlah_pelanggan"].apply(lambda x: f"{x:,.0f}")
            pln.columns = ["Wilayah", "Sektor", "Tahun", "Pelanggan"]
            st.dataframe(pln, use_container_width=True)
    except Exception as e:
        st.warning(f"{e}")