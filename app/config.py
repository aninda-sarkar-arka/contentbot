import os
from pathlib import Path

BASE_DIR = Path(__file__).parent.parent

DB_PATH: str = os.environ.get("CB_DB_PATH", str(BASE_DIR / "data" / "content.db"))
INBOX_PATH: str = os.environ.get("CB_INBOX_PATH", str(BASE_DIR / "data" / "inbox"))

ORG_NAME: str = os.environ.get("CB_ORG", "Prime Pursuit Properties")
FOUNDER_NAME: str = os.environ.get("CB_FOUNDER", "Shabab")

LLM_PROVIDER: str = os.environ.get("CB_LLM_PROVIDER", "fake")
LLM_MODEL: str = os.environ.get("CB_LLM_MODEL", "llama3.2:3b")
