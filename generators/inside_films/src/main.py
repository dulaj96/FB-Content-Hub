"""
Facebook Publisher & Orchestrator for Inside Films.
Fetches verified movie data, generates authentic review captions, renders cinematic poster cards,
and publishes to Facebook with Telegram alerts.
"""

import os
import sys
import json
import time
import logging
import requests
from pathlib import Path
from src.config import config
from src.discover import fetch_movie_candidates
from src.writer import generate_movie_review
from src.designer import render_movie_card

logging.basicConfig(level=getattr(logging, config.log_level.upper(), logging.INFO),
                    format="%(asctime)s | %(levelname)-7s | %(name)s:%(funcName)s:%(lineno)d - %(message)s")
logger = logging.getLogger("inside_films")

def load_history() -> dict:
    if config.history_file.exists():
        try:
            with open(config.history_file, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            return {"posted_movies": []}
    return {"posted_movies": []}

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
            msg = f"🎬 <b>New Inside Films Review</b>\n\n{caption[:400]}..."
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
    logger.info("Starting Inside Films Review Pipeline...")
    movies = fetch_movie_candidates()
    if not movies:
        logger.warning("No movie candidates found.")
        return

    history = load_history()
    posted_movies = set(history.get("posted_movies", []))

    selected = None
    for m in movies:
        key = f"{m.title}_{m.year}"
        if key not in posted_movies:
            selected = m
            break

    if not selected:
        logger.info("All current movie candidates have already been posted.")
        return

    logger.info(f"Selected Movie: {selected.title} ({selected.year}) - Rating: {selected.rating}")
    content = generate_movie_review(selected)

    out_file = f"review_{int(time.time())}.png"
    img_path = render_movie_card(selected, out_file)

    success = publish_to_facebook(img_path, content["caption"], content.get("first_comment", ""))
    if success:
        send_telegram_alert(content["caption"], img_path)
        posted_movies.add(f"{selected.title}_{selected.year}")
        history["posted_movies"] = list(posted_movies)
        save_history(history)
        logger.info("Inside Films Pipeline completed successfully!")

if __name__ == "__main__":
    run_pipeline()
