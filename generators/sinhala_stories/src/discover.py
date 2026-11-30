"""
Discovery module for real emotional, uplifting and historical true stories.
Scrapes top human interest feeds and subreddits with verified images.
"""
import calendar
import re
import time
from typing import Any, Dict, List, Optional
import feedparser
import requests
from bs4 import BeautifulSoup
from src.logger import logger

FEED_GROUPS = {
    'sri_lanka': [
        {'name': 'Ada Derana Sri Lanka', 'url': 'http://www.adaderana.lk/rss.php', 'category': 'sri_lanka'},
    ],
    'true_stories': [
        {'name': 'Good News Network', 'url': 'https://www.goodnewsnetwork.org/category/news/inspiring/feed/', 'category': 'true_stories'},
        {'name': 'Sunny Skyz', 'url': 'https://www.sunnyskyz.com/rss/good-news.xml', 'category': 'true_stories'},
        {'name': 'Upworthy Uplifting Stories', 'url': 'https://www.upworthy.com/feeds/feed.rss', 'category': 'true_stories'},
    ],
    'world_mysteries': [
        {'name': 'LiveScience Mysteries & Nature', 'url': 'https://www.livescience.com/feeds/all', 'category': 'world_mysteries'},
        {'name': 'ScienceDaily Bizarre & Discoveries', 'url': 'https://www.sciencedaily.com/rss/strange_offbeat.xml', 'category': 'world_mysteries'},
    ],
    'viral_news': [
        {'name': 'Indian Express Trending', 'url': 'https://indianexpress.com/section/trending/feed/', 'category': 'viral_news'},
        {'name': 'Times of India Offbeat', 'url': 'https://timesofindia.indiatimes.com/rssfeeds/296589292.cms', 'category': 'viral_news'},
        {'name': 'Hindustan Times Trending', 'url': 'https://www.hindustantimes.com/feeds/rss/trending/rssfeed.xml', 'category': 'viral_news'},
        {'name': 'BBC News World', 'url': 'http://feeds.bbci.co.uk/news/world/rss.xml', 'category': 'viral_news'},
    ],
    'kdrama_bts': [
        {'name': 'Soompi K-Drama & K-Pop', 'url': 'https://www.soompi.com/feed', 'category': 'kdrama_bts'},
        {'name': 'Koreaboo BTS & K-Entertainment', 'url': 'https://www.koreaboo.com/feed/', 'category': 'kdrama_bts'},
    ],
    'movies_cinema': [
        {'name': 'Hindustan Times Entertainment', 'url': 'https://www.hindustantimes.com/feeds/rss/entertainment/rssfeed.xml', 'category': 'movies_cinema'},
        {'name': 'Times of India Cinema & Actors', 'url': 'https://timesofindia.indiatimes.com/rssfeeds/1081479906.cms', 'category': 'movies_cinema'},
        {'name': 'E! Online Celebrity Stories', 'url': 'https://www.eonline.com/syndication/feeds/rssfeeds/topstories.xml', 'category': 'movies_cinema'},
        {'name': 'Collider Movies & Series', 'url': 'https://collider.com/feed/', 'category': 'movies_cinema'},
    ],
    'tech_gaming': [
        {'name': 'The Verge Tech & Gaming', 'url': 'https://www.theverge.com/rss/index.xml', 'category': 'tech_gaming'},
        {'name': 'IGN Gaming News', 'url': 'https://feeds.feedburner.com/ign/all', 'category': 'tech_gaming'},
    ],
}

STORY_FEEDS = [f for feeds in FEED_GROUPS.values() for f in feeds]

SUBREDDITS = ["MadeMeSmile", "UpliftingNews", "HistoryPorn"]

def clean_html(raw_html: str) -> str:
    if not raw_html:
        return ""
    soup = BeautifulSoup(raw_html, "html.parser")
    return re.sub(r"\s+", " ", soup.get_text(separator=" ")).strip()

def extract_image_url(entry: Any, raw_html: str) -> Optional[str]:
    # 1. media:content or media:thumbnail
    if hasattr(entry, "media_content") and entry.media_content:
        for mc in entry.media_content:
            if mc.get("url") and "image" in mc.get("medium", "image"):
                return mc.get("url")
    if hasattr(entry, "media_thumbnail") and entry.media_thumbnail:
        return entry.media_thumbnail[0].get("url")

    # 2. Parse from summary HTML
    if raw_html:
        soup = BeautifulSoup(raw_html, "html.parser")
        img = soup.find("img")
        if img and img.get("src") and not img.get("src").endswith(".svg"):
            return img.get("src")
    return None

def fetch_feed_stories() -> List[Dict[str, Any]]:
    stories = []
    headers = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"}
    for f in STORY_FEEDS:
        try:
            resp = requests.get(f["url"], headers=headers, timeout=10)
            if resp.status_code != 200:
                continue
            parsed = feedparser.parse(resp.content)
            for entry in parsed.entries[:10]:
                title = clean_html(getattr(entry, "title", ""))
                summary = clean_html(getattr(entry, "summary", "") or getattr(entry, "description", ""))
                link = getattr(entry, "link", "")
                
                # Extract image url (media content or og:image scraper fallback)
                img_url = extract_image_url(entry, getattr(entry, "summary", ""))
                if not img_url and link:
                    try:
                        art_resp = requests.get(link, headers=headers, timeout=6)
                        if art_resp.status_code == 200:
                            s = BeautifulSoup(art_resp.text, "html.parser")
                            og = s.find("meta", property="og:image")
                            if og and og.get("content"):
                                img_url = og.get("content")
                    except Exception:
                        pass

                if not title or not link or not img_url:
                    continue

                stories.append({
                    "title": title,
                    "summary": summary,
                    "url": link,
                    "image_url": img_url,
                    "source_name": f["name"],
                    "category": f.get("category", "viral_news"),
                    "timestamp": time.time()
                })
        except Exception as e:
            logger.warning(f"Error fetching feed {f['name']}: {e}")
    return stories

def fetch_reddit_stories() -> List[Dict[str, Any]]:
    stories = []
    headers = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) StoryBot/1.0"}
    for sub in SUBREDDITS:
        try:
            url = f"https://www.reddit.com/r/{sub}/hot.json?limit=15"
            resp = requests.get(url, headers=headers, timeout=10)
            if resp.status_code != 200:
                continue
            data = resp.json()
            for child in data.get("data", {}).get("children", []):
                post = child.get("data", {})
                title = clean_html(post.get("title", ""))
                img_url = post.get("url_overridden_by_dest") or post.get("url")

                # Check if image is a direct image file
                if not img_url or not any(img_url.lower().endswith(ext) for ext in [".jpg", ".jpeg", ".png", ".webp"]):
                    continue

                stories.append({
                    "title": title,
                    "summary": post.get("selftext", "") or title,
                    "url": f"https://reddit.com{post.get('permalink')}",
                    "image_url": img_url,
                    "source_name": f"r/{sub}",
                    "timestamp": time.time()
                })
        except Exception as e:
            logger.warning(f"Error fetching reddit r/{sub}: {e}")
    return stories

def discover_stories() -> List[Dict[str, Any]]:
    logger.info("Discovering fresh inspiring & emotional stories...")
    stories = fetch_feed_stories() + fetch_reddit_stories()
    logger.info(f"Discovered {len(stories)} stories with verified images.")
    return stories
