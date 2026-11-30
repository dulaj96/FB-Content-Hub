"""
Deduplication and history manager.
Stores posting history in data/history.json (keeps last 500 items).
Prevents duplicate URLs, highly similar titles, and repeated keyword clusters within 72 hours.
"""
import difflib
import json
import re
import time
from pathlib import Path
from typing import Any, Dict, List, Optional
from src.config import DATA_DIR
from src.logger import logger

HISTORY_FILE = DATA_DIR / "history.json"
MAX_HISTORY_ENTRIES = 500
TOPIC_COOLDOWN_SECONDS = 72 * 3600  # 72 hours

def load_history() -> List[Dict[str, Any]]:
    if not HISTORY_FILE.exists():
        return []
    try:
        with open(HISTORY_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception as e:
        logger.error(f"Error loading history.json: {e}")
        return []

def save_history(history: List[Dict[str, Any]]) -> None:
    try:
        with open(HISTORY_FILE, "w", encoding="utf-8") as f:
            json.dump(history[-MAX_HISTORY_ENTRIES:], f, indent=2)
    except Exception as e:
        logger.error(f"Error saving history.json: {e}")

def extract_tokens(text: str) -> set:
    words = re.findall(r"\b[a-zA-Z0-9]{3,}\b", text.lower())
    stop_words = {
        "the", "and", "for", "with", "this", "that", "from", "are", "was",
        "were", "will", "new", "how", "what", "why", "who", "has", "have"
    }
    return {w for w in words if w not in stop_words}

def is_duplicate(candidate: Dict[str, Any], history: Optional[List[Dict[str, Any]]] = None) -> bool:
    """
    Checks whether candidate was already posted or is too similar to recent posts.
    """
    if history is None:
        history = load_history()

    now = time.time()
    cand_url = candidate.get("url", "").strip().lower()
    cand_title = candidate.get("title", "").strip().lower()
    cand_tokens = extract_tokens(cand_title)

    for item in reversed(history):
        item_time = item.get("timestamp", 0)
        is_recent = (now - item_time) < TOPIC_COOLDOWN_SECONDS

        # 1. Exact URL match
        if cand_url and item.get("url", "").strip().lower() == cand_url:
            logger.info(f"Dedupe hit: URL match ({cand_url})")
            return True

        # 2. Title similarity check (difflib)
        prev_title = item.get("title", "").strip().lower()
        sim_ratio = difflib.SequenceMatcher(None, cand_title, prev_title).ratio()
        if sim_ratio > 0.65:
            logger.info(f"Dedupe hit: High title similarity ({sim_ratio:.2f}) with '{prev_title}'")
            return True

        # 3. Topic keyword cluster overlap within 72 hours
        if is_recent and cand_tokens:
            prev_tokens = extract_tokens(prev_title)
            prev_keywords = set(item.get("topic_keywords", []))
            all_prev_keys = prev_tokens | prev_keywords
            shared = cand_tokens & all_prev_keys
            # If 3 or more significant keyword overlaps
            if len(shared) >= 3:
                logger.info(f"Dedupe hit: 72h keyword cluster overlap {shared} with '{prev_title}'")
                return True

    return False

def record_post(post_data: Dict[str, Any]) -> None:
    history = load_history()
    entry = {
        "id": post_data.get("id", str(int(time.time()))),
        "url": post_data.get("source_url", ""),
        "title": post_data.get("headline", ""),
        "topic_keywords": list(extract_tokens(post_data.get("headline", "") + " " + post_data.get("caption", ""))),
        "post_type": post_data.get("post_type", ""),
        "timestamp": time.time(),
        "fb_post_id": post_data.get("fb_post_id", "DRY_RUN")
    }
    history.append(entry)
    save_history(history)
    logger.info(f"Recorded post to history: {entry['title']}")
