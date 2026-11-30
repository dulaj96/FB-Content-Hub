"""
Configuration loader that validates environment variables and niche.json settings.
"""
import json
import os
from pathlib import Path
from typing import Any, Dict, List, Optional
from dotenv import load_dotenv

# Load local .env if present
load_dotenv()

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"
ASSETS_DIR = BASE_DIR / "assets"
FONTS_DIR = ASSETS_DIR / "fonts"
OUTPUT_DIR = BASE_DIR / "output"

def load_niche_config() -> Dict[str, Any]:
    niche_file = DATA_DIR / "niche.json"
    if not niche_file.exists():
        raise FileNotFoundError(f"niche.json not found at {niche_file}")
    with open(niche_file, "r", encoding="utf-8") as f:
        return json.load(f)

class Config:
    def __init__(self):
        self.niche_data: Dict[str, Any] = load_niche_config()

        # Operational Flags
        self.paused: bool = os.getenv("PAUSED", "false").lower() in ("true", "1", "yes")
        self.debug: bool = os.getenv("DEBUG", "false").lower() in ("true", "1", "yes")

        # Gemini
        self.gemini_api_key: str = os.getenv("GEMINI_API_KEY", "")
        self.gemini_model: str = os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite")

        # Facebook Graph API
        self.fb_page_id: str = os.getenv("FB_PAGE_ID", "")
        self.fb_page_access_token: str = os.getenv("FB_PAGE_ACCESS_TOKEN", "")
        self.fb_app_id: str = os.getenv("FB_APP_ID", "")
        self.fb_app_secret: str = os.getenv("FB_APP_SECRET", "")
        self.fb_api_version: str = os.getenv("FB_API_VERSION", "v20.0")

        # GitHub Actions context (optional)
        self.github_token: str = os.getenv("GITHUB_TOKEN", "")
        self.github_repository: str = os.getenv("GITHUB_REPOSITORY", "")

        # Telegram Notifications
        self.telegram_bot_token: str = os.getenv("TELEGRAM_BOT_TOKEN", "")
        self.telegram_chat_id: str = os.getenv("TELEGRAM_CHAT_ID", "")

        # Niche parameters
        self.niche_name: str = self.niche_data.get("niche", "New technology")
        self.audience: str = self.niche_data.get("audience", "")
        self.voice: str = self.niche_data.get("voice", "")
        self.topics: List[str] = self.niche_data.get("topics", [])
        self.banned: List[str] = self.niche_data.get("banned", [])
        self.brand: Dict[str, Any] = self.niche_data.get("brand", {})
        self.hashtags_pool: List[str] = self.niche_data.get("hashtags_pool", [])
        self.post_types: List[str] = self.niche_data.get("post_types", [])
        self.schedule_slots: Dict[str, Any] = self.niche_data.get("schedule_slots", {})

config = Config()
