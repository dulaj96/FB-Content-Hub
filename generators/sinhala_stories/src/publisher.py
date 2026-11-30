"""
Publisher module for Facebook Graph API + Telegram notification for Sinhala Stories.
"""
from pathlib import Path
from typing import Dict, Any, Optional
import requests
from src.config import config
from src.logger import logger
from src.writer import SinhalaStory

def upload_photo_post(image_path: Path, caption: str) -> Dict[str, Any]:
    url = f"https://graph.facebook.com/{config.fb_api_version}/{config.fb_page_id}/photos"
    params = {
        "access_token": config.fb_page_access_token,
        "caption": caption
    }
    with open(image_path, "rb") as f:
        files = {"source": f}
        resp = requests.post(url, params=params, files=files, timeout=30)
    return resp.json()

def send_telegram_alert(story: SinhalaStory, image_path: Path, fb_url: Optional[str] = None) -> bool:
    token = config.telegram_bot_token
    chat_id = config.telegram_chat_id
    if not token or not chat_id:
        return False

    link_str = f"\n\n🔗 Live Link: {fb_url}" if fb_url else ""
    msg = (
        f"🇱🇰 *New Sinhala Story Published to Facebook!*\n\n"
        f"📌 *Headline:* {story.card_headline_yellow} {story.card_headline_white}\n"
        f"📖 *Source:* {story.source_name}"
        f"{link_str}"
    )

    try:
        url = f"https://api.telegram.org/bot{token}/sendPhoto"
        with open(image_path, "rb") as f:
            r = requests.post(url, data={"chat_id": chat_id, "caption": msg, "parse_mode": "Markdown"}, files={"photo": f}, timeout=15)
            return r.status_code == 200
    except Exception as e:
        logger.warning(f"Telegram error: {e}")
        return False
