import subprocess, time, sys, os
from dotenv import load_dotenv

load_dotenv()

ETL_INTERVAL = int(os.getenv("ETL_INTERVAL_SECONDS", "10"))

os.chdir("/app")

while True:
    print("\n=== Running PLN ETL ===", flush=True)
    subprocess.run([sys.executable, "pln_etl.py"])

    print("\n=== Running IEA ETL ===", flush=True)
    subprocess.run([sys.executable, "iea_etl.py"])

    print("\n=== Running Weather ETL ===", flush=True)
    subprocess.run([sys.executable, "weather-etl.py"])

    print(f"\n=== Sleeping {ETL_INTERVAL} sec ===", flush=True)
    time.sleep(ETL_INTERVAL)