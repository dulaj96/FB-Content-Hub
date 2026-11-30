"""
Facebook Publisher & Orchestrator for Kitty's Vlog.
Fetches adorable cat stories/images, generates viral emotional captions, renders aesthetic cards,
and publishes to Facebook with Telegram notifications.
"""

import os
import sys
import json
import time
import logging
import requests
from pathlib import Path
from src.config import config
from src.discover import fetch_cat_candidates
from src.writer import generate_cat_caption
from src.designer import render_cat_card

logging.basicConfig(level=getattr(logging, config.log_level.upper(), logging.INFO),
                    format="%(asctime)s | %(levelname)-7s | %(name)s:%(funcName)s:%(lineno)d - %(message)s")
logger = logging.getLogger("kittys_vlog")

def load_history() -> dict:
    if config.history_file.exists():
        try:
            with open(config.history_file, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            return {"posted_urls": []}
    return {"posted_urls": []}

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
            msg = f"🐾 <b>New Kitty's Vlog Post</b>\n\n{caption[:400]}..."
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

    logger.info(f"Post published successfully to Facebook! ID: {post_id}")

    # Post First Comment
    if first_comment:
        c_url = f"https://graph.facebook.com/v20.0/{post_id}/comments"
        requests.post(c_url, params={"access_token": config.fb_page_access_token, "message": first_comment}, timeout=15)
        logger.info("First comment posted successfully.")

    return True

def run_pipeline():
    logger.info("Starting Kitty's Vlog Content Pipeline...")
    candidates = fetch_cat_candidates()
    if not candidates:
        logger.warning("No cat candidates found.")
        return

    history = load_history()
    posted_urls = set(history.get("posted_urls", []))

    selected = None
    for cand in candidates:
        if cand.image_url not in posted_urls:
            selected = cand
            break

    if not selected:
        logger.info("All current candidates have already been posted.")
        return

    logger.info(f"Selected Candidate: {selected.title} ({selected.source_name})")
    content = generate_cat_caption(selected)

    out_file = f"post_{int(time.time())}.png"
    overlay = content.get("card_overlay_text", "")
    img_path = render_cat_card(selected.image_url, overlay, out_file)

    success = publish_to_facebook(img_path, content["caption"], content.get("first_comment", ""))
    if success:
        send_telegram_alert(content["caption"], img_path)
        posted_urls.add(selected.image_url)
        history["posted_urls"] = list(posted_urls)
        save_history(history)
        logger.info("Pipeline completed successfully!")

if __name__ == "__main__":
    run_pipeline()
