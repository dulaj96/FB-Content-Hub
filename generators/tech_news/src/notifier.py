"""
Telegram notification module.
Sends instant alerts with photo and Facebook post link when a new post is published.
"""
from pathlib import Path
from typing import Optional
import requests
from src.config import config
from src.logger import logger
from src.writer import PostContent

def send_telegram_post_notification(post: PostContent, image_path: Path, fb_post_url: Optional[str] = None) -> bool:
    token = config.telegram_bot_token
    chat_id = config.telegram_chat_id

    if not token or not chat_id:
        logger.info("Telegram notification skipped: Bot token or Chat ID not configured.")
        return False

    fb_link_str = f"\n\n🔗 Live Post: {fb_post_url}" if fb_post_url else ""
    caption_text = (
        f"🚀 New Tech News Published to Facebook! 🇺🇸\n\n"
        f"📌 Headline: {post.headline}\n"
        f"⚡ Type: #{post.post_type.upper()}\n"
        f"📖 Source: {post.source_name}"
        f"{fb_link_str}"
    )

    try:
        # Send Photo with Caption
        url = f"https://api.telegram.org/bot{token}/sendPhoto"
        with open(image_path, "rb") as photo_file:
            files = {"photo": photo_file}
            data = {
                "chat_id": chat_id,
                "caption": caption_text,
            }
            resp = requests.post(url, data=data, files=files, timeout=20)
            if resp.status_code == 200 and resp.json().get("ok"):
                logger.info("Telegram notification sent successfully!")
                return True
            else:
                logger.warning(f"Telegram photo send failed: {resp.text}")
    except Exception as e:
        logger.warning(f"Error sending Telegram notification: {e}")

    # Fallback: Plain text message
    try:
        text_url = f"https://api.telegram.org/bot{token}/sendMessage"
        resp = requests.post(text_url, json={"chat_id": chat_id, "text": caption_text, "parse_mode": "Markdown"}, timeout=10)
        return resp.status_code == 200
    except Exception:
        return False
