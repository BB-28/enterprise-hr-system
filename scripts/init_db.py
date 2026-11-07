from pathlib import Path
import os
from dotenv import load_dotenv
from sqlalchemy import create_engine

load_dotenv()
url = os.getenv("DATABASE_URL","postgresql+psycopg://personnel:personnel@127.0.0.1:5432/personnel")
root = Path(__file__).resolve().parents[1]
engine = create_engine(url)
with engine.begin() as conn:
    conn.exec_driver_sql((root/"db/schema.sql").read_text(encoding="utf-8"))
    conn.exec_driver_sql((root/"db/seed.sql").read_text(encoding="utf-8"))
print("Database initialized successfully.")
