from pathlib import Path


BASE_DIR = Path(__file__).resolve().parent.parent

DATA_DIR = BASE_DIR / "data"
DATABASE_DIR = BASE_DIR / "database"
MODELS_DIR = BASE_DIR / "models"

CSV_PATH = DATA_DIR / "csv_data.csv"
DATABASE_PATH = DATABASE_DIR / "price_model.db"
SCHEMA_PATH = DATABASE_DIR / "schema.sql"

MODEL_PATH = MODELS_DIR / "price_model.joblib"
MODEL_VERSION = 1
