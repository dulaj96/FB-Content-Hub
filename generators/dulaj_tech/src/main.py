"""
Facebook Publisher & Orchestrator for Dulaj Mithun Tech Page.
Handles dry-run and live publishing with First Comment source links and Telegram notifications.
"""

import os
import sys
import json
import time
import logging
import requests
from pathlib import Path
from src.config import config
from src.discover import fetch_tech_candidates, extract_article_og_image
from src.writer import generate_post_content
from src.designer import render_personal_brand_card

logging.basicConfig(level=getattr(logging, config.log_level.upper(), logging.INFO),
                    format="%(asctime)s | %(levelname)-7s | %(name)s:%(funcName)s:%(lineno)d - %(message)s")
logger = logging.getLogger("dulaj_tech_page")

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
            msg = f"🚀 <b>New Post from Dulaj Mithun Tech Page</b>\n\n{caption[:400]}..."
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

    # Upload Photo (Use 'data' instead of 'params' so Facebook multipart body preserves Unicode ZWJ \u200D ligatures)
    url = f"https://graph.facebook.com/v20.0/{config.fb_page_id}/photos"
    with open(image_path, "rb") as img:
        resp = requests.post(
            url,
            data={"access_token": config.fb_page_access_token, "caption": caption},
            files={"source": img},
            timeout=30
        )
    
    res = resp.json()
    post_id = res.get("post_id") or res.get("id")
    if not post_id:
        logger.error(f"Failed to post image to FB: {res}")
        return False

    logger.info(f"Post published successfully to Facebook! ID: {post_id}")

    # Post First Comment
    if first_comment:
        c_url = f"https://graph.facebook.com/v20.0/{post_id}/comments"
        requests.post(c_url, data={"access_token": config.fb_page_access_token, "message": first_comment}, timeout=15)
        logger.info("First comment posted successfully.")

    return True

def run_pipeline():
    logger.info("Starting Dulaj Mithun Tech Page Pipeline...")
    candidates = fetch_tech_candidates()
    if not candidates:
        logger.warning("No candidates found.")
        return

    history = load_history()
    posted_urls = set(history.get("posted_urls", []))

    selected = None
    for cand in candidates:
        if cand.url not in posted_urls:
            selected = cand
            break

    if not selected:
        logger.info("All current candidates have already been posted.")
        return

    logger.info(f"Selected Candidate: {selected.title} ({selected.source_name})")

    # Download topic image from feed or article page (og:image)
    image_url = selected.image_url
    if not image_url:
        logger.info(f"Fetching og:image from article page: {selected.url}...")
        image_url = extract_article_og_image(selected.url)

    photo_path = None
    if image_url:
        try:
            logger.info(f"Downloading topic image: {image_url}")
            headers = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"}
            img_resp = requests.get(image_url, headers=headers, timeout=15)
            if img_resp.status_code == 200:
                tmp_img = config.data_dir / f"topic_{int(time.time())}.jpg"
                with open(tmp_img, "wb") as f_img:
                    f_img.write(img_resp.content)
                photo_path = str(tmp_img)
                logger.info(f"Downloaded topic image to {photo_path}")
        except Exception as e:
            logger.warning(f"Could not download topic image: {e}")

    post_content = generate_post_content(selected)

    out_file = f"post_{int(time.time())}.png"
    img_path = render_personal_brand_card(post_content, out_file, photo_path=photo_path)

    success = publish_to_facebook(img_path, post_content["caption"], post_content.get("first_comment", ""))
    if success:
        send_telegram_alert(post_content["caption"], img_path)
        posted_urls.add(selected.url)
        history["posted_urls"] = list(posted_urls)
        save_history(history)
        logger.info("Pipeline completed successfully!")

if __name__ == "__main__":
    run_pipeline()
