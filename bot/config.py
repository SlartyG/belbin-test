import os
from pathlib import Path

from dotenv import load_dotenv

load_dotenv(Path(__file__).resolve().parent.parent / ".env")

BOT_TOKEN = os.getenv("BOT_TOKEN")

_raw_proxy = os.getenv("HTTP_PROXY")
HTTP_PROXY = _raw_proxy.strip() if _raw_proxy and _raw_proxy.strip() else None
