"""
Discover verified new technologies and major social media updates:
- WhatsApp / Meta / Instagram / YouTube / TikTok platform updates & new features
- Major AI breakthroughs, developer tools, software engineering insights
- Cybersecurity / online safety tips for everyday users
"""

import logging
import feedparser
import requests
from bs4 import BeautifulSoup
from dataclasses import dataclass
from typing import List, Optional

logger = logging.getLogger("dulaj_tech_page")

# Feeds focused on Sri Lankan Tech + Major Global Tech/Mobile features
FEEDS = [
    {
        "name": "ReadMe LK",
        "url": "https://readme.lk/feed",
        "category": "sri_lanka_tech"
    },
    {
        "name": "WABetaInfo",
        "url": "https://wabetainfo.com/feed/",
        "category": "social_media_features"
    },
    {
        "name": "9to5Mac (Apple & iOS)",
        "url": "https://9to5mac.com/feed/",
        "category": "apple_ecosystem"
    },
    {
        "name": "9to5Google (Android & Google AI)",
        "url": "https://9to5google.com/feed/",
        "category": "android_google"
    },
    {
        "name": "The Verge",
        "url": "https://www.theverge.com/rss/index.xml",
        "category": "new_tech"
    },
    {
        "name": "TechCrunch",
        "url": "https://techcrunch.com/category/apps/feed/",
        "category": "social_media_features"
    },
    {
        "name": "BleepingComputer",
        "url": "https://www.bleepingcomputer.com/feed/",
        "category": "security_awareness"
    }
]

@dataclass
class TechArticle:
    title: str
    url: str
    summary: str
    source_name: str
    category: str
    image_url: Optional[str] = None

def extract_article_og_image(url: str) -> Optional[str]:
    """Scrapes the og:image from the article page to get the exact high-res topic image."""
    try:
        headers = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"}
        resp = requests.get(url, headers=headers, timeout=8)
        if resp.status_code == 200:
            soup = BeautifulSoup(resp.text, "html.parser")
            og_img = soup.find("meta", property="og:image")
            if og_img and og_img.get("content"):
                return og_img.get("content").strip()
            # Fallback to twitter:image
            tw_img = soup.find("meta", attrs={"name": "twitter:image"})
            if tw_img and tw_img.get("content"):
                return tw_img.get("content").strip()
    except Exception as e:
        logger.debug(f"Could not fetch og:image from {url}: {e}")
    return None

def fetch_tech_candidates() -> List[TechArticle]:
    candidates = []
    headers = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"}

    for feed_info in FEEDS:
        try:
            resp = requests.get(feed_info["url"], headers=headers, timeout=12)
            if resp.status_code != 200:
                logger.warning(f"Feed {feed_info['name']} returned status {resp.status_code}")
                continue
            feed = feedparser.parse(resp.content)
            for entry in feed.entries[:8]:
                title = entry.get("title", "").strip()
                link = entry.get("link", "").strip()
                summary = entry.get("summary", entry.get("description", "")).strip()

                img = None
                if "media_content" in entry and entry.media_content:
                    img = entry.media_content[0].get("url")
                elif "links" in entry:
                    for l in entry.links:
                        if l.get("type", "").startswith("image/"):
                            img = l.get("href")
                            break

                if title and link:
                    candidates.append(TechArticle(
                        title=title,
                        url=link,
                        summary=summary[:700],
                        source_name=feed_info["name"],
                        category=feed_info["category"],
                        image_url=img
                    ))
        except Exception as e:
            logger.warning(f"Failed to fetch {feed_info['name']}: {e}")

    logger.info(f"Discovered {len(candidates)} tech & social candidates.")
    return candidates
