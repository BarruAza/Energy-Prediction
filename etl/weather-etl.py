import requests
import pandas as pd
import sqlalchemy
import os
from datetime import datetime
from dotenv import load_dotenv

load_dotenv()

DB = os.getenv("DATABASE_URL") or os.getenv("DATABASE_URL_LOCAL")
engine = sqlalchemy.create_engine(DB)

API_KEY = os.getenv("WEATHER_API_KEY")
CITY = os.getenv("WEATHER_CITY", "Cirebon")

def fetch_weather():
    url = f"https://api.weatherapi.com/v1/current.json?key={API_KEY}&q={CITY}&aqi=no"
    print("Fetching weather for:", CITY, flush=True)

    try:
        r = requests.get(url, timeout=15)
        if r.status_code != 200:
            print("API status:", r.status_code, flush=True)
            return None
        return r.json()
    except Exception as e:
        print("Fetch error:", e, flush=True)
        return None

print("Fetching Weather Data", flush=True)
data = fetch_weather()

if data:
    local_time_str = data["location"]["localtime"]
    row = {
        "location_name": data["location"]["name"],
        "region": data["location"]["region"],
        "country": data["location"]["country"],
        "lat": data["location"]["lat"],
        "lon": data["location"]["lon"],
        "tahun": int(local_time_str[:4]),
        "local_time": local_time_str,
        "temp_c": data["current"]["temp_c"],
        "humidity": data["current"]["humidity"],
        "condition": data["current"]["condition"]["text"],
        "wind_kph": data["current"]["wind_kph"],
        "wind_dir": data["current"]["wind_dir"],
        "pressure_mb": data["current"]["pressure_mb"],
        "feelslike_c": data["current"]["feelslike_c"],
        "source": "weatherapi.com",
        "created_at": datetime.utcnow()
    }

    df = pd.DataFrame([row])

    df.to_sql("weather", engine, if_exists="append", index=False)

    with engine.begin() as conn:
        conn.execute(sqlalchemy.text(
            "DELETE FROM weather WHERE id NOT IN (SELECT id FROM weather ORDER BY id DESC LIMIT 100)"
        ))

    print(f"Inserted 1 weather row at {row['local_time']}", flush=True)
else:
    print("No weather data", flush=True)
