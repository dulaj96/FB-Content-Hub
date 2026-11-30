"""
Master Orchestrator for FB Content Hub.
Runs generators for all 8 channels (or a selected channel)
and outputs structured JSON to frontend/public/data/posts.json
and images to frontend/public/posts/ for zero-backend Vercel hosting!
"""

import os
import sys
import time
import json
import logging
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
FRONTEND_PUBLIC = BASE_DIR / "frontend" / "public"
POSTS_DATA_FILE = FRONTEND_PUBLIC / "data" / "posts.json"
POSTS_IMG_DIR = FRONTEND_PUBLIC / "posts"

POSTS_IMG_DIR.mkdir(parents=True, exist_ok=True)
POSTS_DATA_FILE.parent.mkdir(parents=True, exist_ok=True)

logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s")
logger = logging.getLogger("hub_orchestrator")

CHANNELS = [
    {"id": "tech-news", "name": "Tech News", "folder": "tech_news", "icon": "Cpu", "color": "from-cyan-500 to-blue-600"},
    {"id": "gaming", "name": "GamePulse", "folder": "gaming", "icon": "Gamepad2", "color": "from-purple-500 to-pink-600"},
    {"id": "kittys-vlog", "name": "Kitty's Vlog", "folder": "kittys_vlog", "icon": "Cat", "color": "from-amber-400 to-orange-500"},
    {"id": "inside-films", "name": "Inside Films", "folder": "inside_films", "icon": "Film", "color": "from-rose-500 to-red-600"},
    {"id": "sinhala-books", "name": "පොත් ගුල (Book Reviews)", "folder": "sinhala_books", "icon": "BookOpen", "color": "from-amber-600 to-yellow-600"},
    {"id": "dulaj-tech", "name": "Dulaj Mithun (Tech)", "folder": "dulaj_tech", "icon": "Code2", "color": "from-emerald-500 to-teal-600"},
    {"id": "campus-hub", "name": "Campus & Student Hub", "folder": "campus_hub", "icon": "GraduationCap", "color": "from-blue-500 to-indigo-600"},
    {"id": "sinhala-stories", "name": "ජීවිත කතා", "folder": "sinhala_stories", "icon": "HeartHandshake", "color": "from-pink-500 to-rose-600"},
]

def load_existing_posts():
    if POSTS_DATA_FILE.exists():
        try:
            with open(POSTS_DATA_FILE, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            return []
    return []

def save_posts(posts):
    with open(POSTS_DATA_FILE, "w", encoding="utf-8") as f:
        json.dump(posts, f, indent=2, ensure_ascii=False)

def main():
    logger.info("FB Content Hub Master Orchestrator initialized.")
    existing = load_existing_posts()
    logger.info(f"Loaded {len(existing)} existing posts.")

if __name__ == "__main__":
    main()
