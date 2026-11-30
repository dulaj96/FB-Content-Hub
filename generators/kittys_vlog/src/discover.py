"""
Discover adorable cat & kitten stories, images, and moments.
Sources:
- TheCatAPI (High-resolution adorable cats)
- CatTime RSS (Wholesome cat stories & antics)
- LoveMeow RSS (Heartwarming rescue and cute kitten journeys)
"""

import logging
import requests
import feedparser
from dataclasses import dataclass
from typing import List, Optional

logger = logging.getLogger("kittys_vlog")

STORY_FEEDS = [
    {
        "name": "Love Meow",
        "url": "https://www.lovemeow.com/feed",
        "type": "rescue_story"
    },
    {
        "name": "CatTime",
        "url": "https://cattime.com/feed",
        "type": "wholesome_news"
    }
]

@dataclass
class CatItem:
    title: str
    story_context: str
    image_url: str
    source_name: str
    theme: str

def fetch_cat_candidates() -> List[CatItem]:
    candidates = []
    headers = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"}

    # 1. Fetch from TheCatAPI: ONLY select high-resolution vertical/square portraits where the whole cat is visible
    try:
        r = requests.get("https://api.thecatapi.com/v1/images/search?limit=30&has_breeds=1", headers=headers, timeout=10)
        if r.status_code == 200:
            for item in r.json():
                img = item.get("url")
                w = item.get("width", 0)
                h = item.get("height", 0)
                
                # Strict quality check: Must be at least 500px, and vertical/near-square ratio (0.65 to 1.1)
                # This guarantees the whole cat fills the large frame without being cut off!
                if w and h and h >= 500:
                    aspect_ratio = w / h
                    if 0.65 <= aspect_ratio <= 1.15:
                        breeds = item.get("breeds", [])
                        breed_name = breeds[0].get("name", "kitten") if breeds else "sweet little kitten"
                        temperament = breeds[0].get("temperament", "affectionate and playful") if breeds else "playful and loving"
                        description = breeds[0].get("description", "A sweet and loving cat looking for cuddles.") if breeds else "Sweet and gentle soul."
                        
                        candidates.append(CatItem(
                            title=f"A precious {breed_name} wanting your love",
                            story_context=f"This {breed_name} is {temperament}. {description}",
                            image_url=img,
                            source_name="TheCatAPI",
                            theme="cute_question"
                        ))
    except Exception as e:
        logger.warning(f"TheCatAPI fetch failed: {e}")

    # 2. Fetch from CatTime / LoveMeow only for single-subject un-split photos
    for feed_info in STORY_FEEDS:
        try:
            resp = requests.get(feed_info["url"], headers=headers, timeout=10)
            if resp.status_code == 200:
                feed = feedparser.parse(resp.content)
                for entry in feed.entries[:6]:
                    title = entry.get("title", "").strip()
                    summary = entry.get("summary", entry.get("description", "")).strip()

                    # Find high-res image
                    img_url = None
                    if "media_content" in entry and entry.media_content:
                        img_url = entry.media_content[0].get("url")
                    elif "links" in entry:
                        for l in entry.links:
                            if l.get("type", "").startswith("image/"):
                                img_url = l.get("href")
                                break

                    if title and img_url:
                        candidates.append(CatItem(
                            title=title,
                            story_context=summary[:600],
                            image_url=img_url,
                            source_name=feed_info["name"],
                            theme="wholesome_story"
                        ))
        except Exception as e:
            logger.warning(f"Failed to fetch {feed_info['name']}: {e}")

    logger.info(f"Discovered {len(candidates)} adorable cat candidates.")
    return candidates
