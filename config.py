import os
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()
BASE_DIR = Path(__file__).resolve().parent
UPLOAD_DIR = BASE_DIR / "uploads"
DATA_DIR = BASE_DIR / "data"
CHROMA_DIR = BASE_DIR / "chroma_db"
DB_PATH = DATA_DIR / "claimsaathi.sqlite3"

for path in (UPLOAD_DIR, DATA_DIR, CHROMA_DIR):
    path.mkdir(parents=True, exist_ok=True)

GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "").strip()
GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-2.5-flash-lite").strip()
MAX_FILE_MB = int(os.getenv("MAX_FILE_MB", "15"))
