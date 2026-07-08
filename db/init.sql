CREATE TABLE IF NOT EXISTS energy_pln (
    id SERIAL PRIMARY KEY,
    uid TEXT,
    wilayah TEXT,
    provinsi TEXT,
    sektor TEXT,
    jumlah_pelanggan DOUBLE PRECISION,
    tahun INT,
    sumber_file TEXT,
    created_at TIMESTAMP DEFAULT now()
);

CREATE TABLE IF NOT EXISTS energy_international (
    id SERIAL PRIMARY KEY,
    country TEXT,
    iso_code TEXT,
    tahun INT,
    sektor TEXT,
    energy_value DOUBLE PRECISION,
    sumber_file TEXT,
    created_at TIMESTAMP DEFAULT now()
);

CREATE TABLE weather (
    id SERIAL PRIMARY KEY,
    location_name TEXT,
    region TEXT,
    country TEXT,
    lat DOUBLE PRECISION,
    lon DOUBLE PRECISION,
    tahun INT,
    local_time TIMESTAMP,
    temp_c DOUBLE PRECISION,
    humidity INT,
    condition TEXT,
    wind_kph DOUBLE PRECISION,
    wind_dir TEXT,
    pressure_mb DOUBLE PRECISION,
    feelslike_c DOUBLE PRECISION,
    source TEXT,
    created_at TIMESTAMP DEFAULT now()
);