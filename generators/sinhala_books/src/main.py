"""
Publisher & Orchestrator for Sinhala Books Facebook Automation.
Handles discovery, review generation, card design, and Facebook publishing.
"""

import os
import sys
import json
import time
import logging
import requests
from pathlib import Path
from src.config import config
from src.discover import fetch_book_candidates
from src.writer import generate_book_review
from src.designer import render_book_card

logging.basicConfig(level=getattr(logging, config.log_level.upper(), logging.INFO),
                    format="%(asctime)s | %(levelname)-7s | %(name)s:%(funcName)s:%(lineno)d - %(message)s")
logger = logging.getLogger("sinhala_books")

def load_history() -> dict:
    if config.history_file.exists():
        try:
            with open(config.history_file, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            return {"posted_books": []}
    return {"posted_books": []}

def save_history(history: dict):
    config.data_dir.mkdir(parents=True, exist_ok=True)
    with open(config.history_file, "w", encoding="utf-8") as f:
        json.dump(history, f, indent=2, ensure_ascii=False)

def send_telegram_alert(caption: str, image_path: Path):
    if not config.telegram_bot_token or not config.telegram_chat_id:
        return
    url = f"https://api.telegram.org/bot{config.telegram_bot_token}/sendPhoto"
    try:
        with open(image_path, "rb") as photo:
            msg = f"📚 <b>New Sinhala Book Review</b>\n\n{caption[:400]}..."
            requests.post(url, data={"chat_id": config.telegram_chat_id, "caption": msg, "parse_mode": "HTML"}, files={"photo": photo}, timeout=15)
    except Exception as e:
        logger.warning(f"Telegram alert failed: {e}")

def publish_to_facebook(image_path: Path, caption: str, first_comment: str) -> bool:
    if config.dry_run or not config.fb_page_access_token or not config.fb_page_id:
        logger.info("[DRY RUN / NO FB CREDENTIALS] - Skipping real Facebook API call.")
        logger.info(f"Generated Image: {image_path}")
        logger.info(f"Caption:\n{caption}")
        logger.info(f"First Comment:\n{first_comment}")
        return True

    # Upload Photo
    url = f"https://graph.facebook.com/v20.0/{config.fb_page_id}/photos"
    with open(image_path, "rb") as img:
        resp = requests.post(url, params={"access_token": config.fb_page_access_token, "caption": caption}, files={"source": img}, timeout=30)
    
    res = resp.json()
    post_id = res.get("post_id") or res.get("id")
    if not post_id:
        logger.error(f"Failed to post image to FB: {res}")
        return False

    logger.info(f"Book post published successfully to Facebook! ID: {post_id}")

    # Post First Comment
    if first_comment:
        c_url = f"https://graph.facebook.com/v20.0/{post_id}/comments"
        requests.post(c_url, params={"access_token": config.fb_page_access_token, "message": first_comment}, timeout=15)
        logger.info("First comment posted successfully.")

    return True

def run_pipeline():
    logger.info("Starting Sinhala Books Review Pipeline...")
    books = fetch_book_candidates()
    if not books:
        logger.warning("No book candidates found.")
        return

    history = load_history()
    posted_books = set(history.get("posted_books", []))

    selected = None
    for b in books:
        if b.title not in posted_books:
            selected = b
            break

    if not selected:
        logger.info("All book candidates have already been posted.")
        return

    logger.info(f"Selected Book: {selected.title} by {selected.author}")
    review_content = generate_book_review(selected)

    out_file = f"book_{int(time.time())}.png"
    img_path = render_book_card(selected, review_content, out_file)

    success = publish_to_facebook(img_path, review_content["caption"], review_content.get("first_comment", ""))
    if success:
        send_telegram_alert(review_content["caption"], img_path)
        posted_books.add(selected.title)
        history["posted_books"] = list(posted_books)
        save_history(history)
        logger.info("Sinhala Book Pipeline completed successfully!")

if __name__ == "__main__":
    run_pipeline()
