"""
Configuration module for Dulaj Mithun Tech Page Automation.
"""
import os
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"
ASSETS_DIR = BASE_DIR / "assets"
FONTS_DIR = ASSETS_DIR / "fonts"
OUTPUT_DIR = BASE_DIR / "output"

class Config:
    def __init__(self):
        self.gemini_api_key = os.getenv("GEMINI_API_KEY", "")
        self.gemini_model = os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite")

        self.fb_page_id = os.getenv("FB_PAGE_ID", "")
        self.fb_page_access_token = os.getenv("FB_PAGE_ACCESS_TOKEN", "")
        self.fb_app_id = os.getenv("FB_APP_ID", "1574070324743061")
        self.fb_app_secret = os.getenv("FB_APP_SECRET", "03cfff996efe1032871103c556b27299")

        self.creator_name = os.getenv("CREATOR_NAME", "Dulaj Mithun")
        self.creator_title = os.getenv("CREATOR_TITLE", "Software Engineer")

        self.dry_run = os.getenv("DRY_RUN", "true").lower() == "true"
        self.log_level = os.getenv("LOG_LEVEL", "INFO")

        self.telegram_bot_token = os.getenv("TELEGRAM_BOT_TOKEN", "")
        self.telegram_chat_id = os.getenv("TELEGRAM_CHAT_ID", "")

        self.base_dir = BASE_DIR
        self.data_dir = DATA_DIR
        self.assets_dir = ASSETS_DIR
        self.fonts_dir = FONTS_DIR
        self.output_dir = OUTPUT_DIR
        self.history_file = DATA_DIR / "history.json"

config = Config()
