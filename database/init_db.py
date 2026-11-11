from pathlib import Path
import os

from dotenv import load_dotenv
from sqlalchemy import create_engine

ROOT = Path(__file__).resolve().parents[1]
load_dotenv(ROOT / ".env")
DATABASE_URL = os.getenv(
    "DATABASE_URL",
    "postgresql+psycopg://enterprise_hr_system:enterprise@127.0.0.1:5432/enterprise_hr_system",
)

# This script destroys and recreates all project tables. Use only for disposable development data.
engine = create_engine(DATABASE_URL, pool_pre_ping=True)
with engine.begin() as connection:
    connection.exec_driver_sql((ROOT / "database" / "schema.sql").read_text(encoding="utf-8"))
    connection.exec_driver_sql((ROOT / "database" / "seed.sql").read_text(encoding="utf-8"))
print("Development database recreated from schema.sql and seed.sql.")
