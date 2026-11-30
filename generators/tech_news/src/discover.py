"""
Topic discovery module.
Pulls fresh candidates from free RSS feeds and Hacker News Firebase API.
Filters, scores by recency and relevance, and removes banned topics.
"""
import calendar
import re
import time
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional
import feedparser
import requests
from bs4 import BeautifulSoup
from src.config import config
from src.logger import logger

RSS_FEEDS = [
    {"name": "The Verge", "url": "https://www.theverge.com/rss/index.xml"},
    {"name": "TechCrunch", "url": "https://techcrunch.com/feed/"},
    {"name": "Ars Technica", "url": "https://feeds.arstechnica.com/arstechnica/index"},
    {"name": "Wired Tech", "url": "https://www.wired.com/feed/category/gear/latest/rss"},
    {"name": "Engadget", "url": "https://www.engadget.com/rss.xml"},
    {"name": "MIT Tech Review", "url": "https://www.technologyreview.com/feed/"},
    {"name": "VentureBeat AI", "url": "https://venturebeat.com/category/ai/feed/"},
]

HN_TOP_STORIES_URL = "https://hacker-news.firebaseio.com/v0/topstories.json"
HN_ITEM_URL = "https://hacker-news.firebaseio.com/v0/item/{}.json"

def clean_html(raw_html: str) -> str:
    if not raw_html:
        return ""
    soup = BeautifulSoup(raw_html, "html.parser")
    text = soup.get_text(separator=" ")
    return re.sub(r"\s+", " ", text).strip()

def contains_banned_content(text: str, banned_list: List[str]) -> bool:
    text_lower = text.lower()
    for term in banned_list:
        term_clean = term.lower().strip()
        if term_clean and re.search(r"\b" + re.escape(term_clean) + r"\b", text_lower):
            return True
    return False

def parse_entry_timestamp(entry: Any) -> Optional[float]:
    if hasattr(entry, "published_parsed") and entry.published_parsed:
        return float(calendar.timegm(entry.published_parsed))
    if hasattr(entry, "updated_parsed") and entry.updated_parsed:
        return float(calendar.timegm(entry.updated_parsed))
    return time.time()

def fetch_rss_candidates(feed_meta: Dict[str, str], max_age_hours: int = 48) -> List[Dict[str, Any]]:
    candidates = []
    feed_name = feed_meta["name"]
    feed_url = feed_meta["url"]
    try:
        # 10s timeout on RSS request
        resp = requests.get(feed_url, timeout=10, headers={"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"})
        if resp.status_code != 200:
            logger.warning(f"Feed {feed_name} returned status {resp.status_code}")
            return []
        parsed = feedparser.parse(resp.content)
        now = time.time()
        max_age_sec = max_age_hours * 3600

        for entry in parsed.entries[:20]:
            ts = parse_entry_timestamp(entry) or now
            if now - ts > max_age_sec:
                continue

            title = clean_html(getattr(entry, "title", ""))
            summary = clean_html(getattr(entry, "summary", "") or getattr(entry, "description", ""))
            link = getattr(entry, "link", "")

            if not title or not link:
                continue

            # Try extracting media from feed or fallback to fetching og:image
            image_url = None
            if hasattr(entry, "media_content") and entry.media_content:
                for mc in entry.media_content:
                    if mc.get("url") and "image" in mc.get("medium", "image"):
                        image_url = mc.get("url")
                        break
            elif hasattr(entry, "media_thumbnail") and entry.media_thumbnail:
                image_url = entry.media_thumbnail[0].get("url")

            candidates.append({
                "title": title,
                "summary": summary,
                "url": link,
                "source_name": feed_name,
                "timestamp": ts,
                "image_url": image_url,
            })
    except Exception as e:
        logger.warning(f"Error fetching RSS {feed_name}: {e}")
    return candidates

def fetch_hn_candidates(limit: int = 15, max_age_hours: int = 48) -> List[Dict[str, Any]]:
    candidates = []
    try:
        resp = requests.get(HN_TOP_STORIES_URL, timeout=8)
        if resp.status_code != 200:
            return []
        story_ids = resp.json()[:limit]
        now = time.time()
        max_age_sec = max_age_hours * 3600

        for sid in story_ids:
            try:
                item_resp = requests.get(HN_ITEM_URL.format(sid), timeout=5)
                if item_resp.status_code != 200:
                    continue
                data = item_resp.json()
                if not data or data.get("type") != "story":
                    continue

                ts = float(data.get("time", now))
                if now - ts > max_age_sec:
                    continue

                title = clean_html(data.get("title", ""))
                url = data.get("url") or f"https://news.ycombinator.com/item?id={sid}"

                candidates.append({
                    "title": title,
                    "summary": f"Discussion on Hacker News with {data.get('score', 0)} points and {data.get('descendants', 0)} comments.",
                    "url": url,
                    "source_name": "Hacker News",
                    "timestamp": ts,
                })
            except Exception:
                continue
    except Exception as e:
        logger.warning(f"Error fetching Hacker News: {e}")
    return candidates

def score_candidate(candidate: Dict[str, Any], topics: List[str]) -> float:
    title_lower = candidate["title"].lower()
    text = (candidate["title"] + " " + candidate["summary"]).lower()
    score = 0.0

    # Demote non-tech pop-culture / TV shows / cartoons (e.g., Bob's Burgers)
    non_tech_filter = ["animated show", "voice actor", "season 16", "tv show", "movie", "celebrity", "hollywood"]
    for bad_word in non_tech_filter:
        if bad_word in text:
            score -= 20.0

    # Recency score (0 to 10 points): newer = higher
    age_hours = (time.time() - candidate["timestamp"]) / 3600.0
    recency_score = max(0.0, 10.0 - (age_hours / 4.8))
    score += recency_score

    # Keyword match score - high weight for real core tech topics
    core_tech_keywords = [
        "ai", "artificial intelligence", "robot", "robotics", "chip", "semiconductor",
        "nvidia", "apple", "google", "meta", "openai", "smartphone", "cybersecurity",
        "software", "app", "quantum", "gadget", "electric vehicle", "ev", "space", "biotech"
    ]
    for kw in core_tech_keywords:
        if re.search(r"\b" + re.escape(kw) + r"\b", text):
            score += 5.0
        if re.search(r"\b" + re.escape(kw) + r"\b", title_lower):
            score += 6.0

    return score

def discover_topics(max_candidates: int = 30) -> List[Dict[str, Any]]:
    """
    Main discovery entry point. Gathers all candidates, filters banned content,
    scores them, and returns sorted by relevance.
    """
    all_candidates: List[Dict[str, Any]] = []

    # 1. Fetch RSS
    for f in RSS_FEEDS:
        items = fetch_rss_candidates(f)
        all_candidates.extend(items)

    # 2. Fetch HN
    hn_items = fetch_hn_candidates()
    all_candidates.extend(hn_items)

    logger.info(f"Discovered {len(all_candidates)} raw candidate articles.")

    # Filter banned topics
    banned = config.banned
    filtered = []
    for c in all_candidates:
        full_text = f"{c['title']} {c['summary']}"
        if contains_banned_content(full_text, banned):
            continue
        c["score"] = score_candidate(c, config.topics)
        filtered.append(c)

    # Sort descending by score
    filtered.sort(key=lambda x: x["score"], reverse=True)
    logger.info(f"{len(filtered)} candidates passed filtering and were scored.")
    return filtered[:max_candidates]
