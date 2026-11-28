import os
from pathlib import Path
from dotenv import load_dotenv

# 1. Resolve project root directory and load .env secrets
BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / ".env")

class Settings:
    GEMINI_API_KEY: str = os.getenv("GEMINI_API_KEY", "")
    CHAT_MODELS: list[str] = ["gemini-3.5-flash-lite", "gemini-2.5-flash"]
    EMBED_MODEL: str = "gemini-embedding-001"

    # Storage paths (SQLite ledger + ChromaDB vector store)
    DATA_DIR: Path = BASE_DIR / "data"
    SQLITE_DB_PATH: Path = DATA_DIR / "finguard.db"
    CHROMA_DIR: Path = BASE_DIR / "chroma_db"

    # Tiered Fast-Path Risk Thresholds (INR)
    HIGH_VALUE_THRESHOLD_INR: float = 40000.0
    VELOCITY_WINDOW_MINUTES: int = 10
    VELOCITY_MAX_TXNS: int = 3

settings = Settings()
settings.DATA_DIR.mkdir(parents=True, exist_ok=True)