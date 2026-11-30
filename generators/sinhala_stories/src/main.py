"""
Main Orchestrator for Sinhala Stories Facebook Automation.
"""
import argparse
import hashlib
import json
import sys
import time
from pathlib import Path

from src.config import DATA_DIR, config
from src.logger import logger
from src.discover import discover_stories
from src.writer import generate_sinhala_story
from src.designer import render_sinhala_card
from src.publisher import upload_photo_post, send_telegram_alert

HISTORY_FILE = DATA_DIR / "history.json"

def load_history() -> set:
    if HISTORY_FILE.exists():
        try:
            with open(HISTORY_FILE, "r", encoding="utf-8") as f:
                data = json.load(f)
                return set(data) if isinstance(data, list) else set()
        except Exception as e:
            logger.warning(f"Error loading history: {e}")
    return set()

def save_to_history(story_id: str):
    history = list(load_history())
    if story_id not in history:
        history.append(story_id)
        # Keep last 500 published stories
        history = history[-500:]
        try:
            with open(HISTORY_FILE, "w", encoding="utf-8") as f:
                json.dump(history, f, ensure_ascii=False, indent=2)
        except Exception as e:
            logger.warning(f"Error saving history: {e}")

def run_pipeline(dry_run: bool = False):
    logger.info("=" * 65)
    logger.info(f"Starting Sinhala Stories Automation Pipeline (Dry Run: {dry_run})")
    logger.info("=" * 65)

    stories = discover_stories()
    if not stories:
        logger.warning("No stories found.")
        return False

    history = load_history()
    # Find all fresh unposted candidates
    unposted = [s for s in stories if (s.get("url") or s.get("title")) not in history]
    if not unposted:
        logger.warning("All discovered stories have already been published recently!")
        return False

    # Rotate categories fairly so one niche (e.g. movies/actors) doesn't dominate consecutively
    import random
    from collections import defaultdict
    by_category = defaultdict(list)
    for s in unposted:
        cat = s.get("category", "viral_news")
        by_category[cat].append(s)

    # Pick a random active category, giving fair chance to Sri Lanka, True Stories, Tech/Gaming, K-Drama, etc.
    available_cats = list(by_category.keys())
    chosen_cat = random.choice(available_cats)
    candidate = by_category[chosen_cat][0]

    logger.info(f"Selected Candidate [Category: {chosen_cat}]: {candidate['title']} (from {candidate['source_name']})")

    # Generate Spoken Sinhala Narrative
    story = generate_sinhala_story(candidate)

    # Render Kazzai-Style Sinhala Card Image
    out_img = f"sinhala_story_{int(time.time())}.png"
    card_path = render_sinhala_card(story, output_filename=out_img)

    # Prepare caption with hashtags
    tags_str = " ".join(story.hashtags or config.hashtags_pool[:4])
    full_caption = f"{story.caption}\n\n.\n.\n{tags_str}"

    if dry_run or not config.fb_page_id or not config.fb_page_access_token:
        logger.info("=" * 65)
        logger.info("[DRY RUN / PREVIEW MODE]")
        logger.info(f"Generated Card Image: {card_path}")
        logger.info(f"Yellow Headline: {story.card_headline_yellow}")
        logger.info(f"White Headline: {story.card_headline_white}")
        logger.info(f"Spoken Sinhala Caption:\n{full_caption}")
        logger.info("=" * 65)
        return True

    # Real Facebook Publishing
    logger.info(f"Publishing to Facebook Page: {config.fb_page_id}...")
    res = upload_photo_post(card_path, full_caption)
    fb_id = res.get("post_id") or res.get("id")
    logger.info(f"Successfully published! Facebook ID: {fb_id}")

    # Mark as published in history
    sid = candidate.get("url") or candidate.get("title")
    if sid:
        save_to_history(sid)
        logger.info(f"Recorded '{sid}' to published history.")

    # Telegram Alert
    fb_link = f"https://www.facebook.com/{fb_id}"
    send_telegram_alert(story, card_path, fb_link)
    logger.info("Telegram photo alert sent.")
    return True

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--dry-run", action="store_true", help="Preview without publishing to FB")
    args = parser.parse_args()
    success = run_pipeline(dry_run=args.dry_run)
    sys.exit(0 if success else 1)
