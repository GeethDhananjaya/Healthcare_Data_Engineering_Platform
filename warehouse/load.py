import os
import pandas as pd
from sqlalchemy import create_engine
from dotenv import load_dotenv
from urllib.parse import quote_plus

# Load environment variables
load_dotenv()

DB_USER = os.getenv("DB_USER")
DB_PASSWORD = os.getenv("DB_PASSWORD")
DB_HOST = os.getenv("DB_HOST")
DB_PORT = os.getenv("DB_PORT")
DB_NAME = os.getenv("DB_NAME")

# Encode password to handle special characters like @
ENC_PASSWORD = quote_plus(DB_PASSWORD)

DATABASE_URL = (
    f"postgresql+psycopg2://{DB_USER}:{ENC_PASSWORD}@{DB_HOST}:{DB_PORT}/{DB_NAME}"
)

engine = create_engine(DATABASE_URL)

PROCESSED_DIR = os.path.join("data", "processed")


def load_table(file_name, table_name):
    path = os.path.join(PROCESSED_DIR, file_name)

    if not os.path.exists(path):
        raise FileNotFoundError(f"Processed file not found: {path}")

    df = pd.read_csv(path)
    df.to_sql(table_name, engine, if_exists="replace", index=False)

    print(f"✅ Loaded {file_name} → {table_name}")


def run():
    print("📦 Loading data into PostgreSQL...\n")

    load_table("sales_clean.csv", "fact_sales")
    load_table("inventory_clean.csv", "dim_inventory")
    load_table("deliveries_clean.csv", "fact_deliveries")

    print("\n Data successfully loaded into warehouse!")


if __name__ == "__main__":
    run()