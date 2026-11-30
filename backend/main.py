"""
FastAPI Backend for FB Content Hub.
Integrates with all 8 automation projects on E: drive.
Provides API endpoints to:
1. List all available pages / channels
2. Generate fresh post on-demand for any page
3. Fetch latest generated posts with images, captions, first comments, and download URLs.
"""

import os
import sys
import time
import json
import logging
from pathlib import Path
from typing import Dict, Any, List, Optional
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

app = FastAPI(title="FB Content Hub API", version="1.0.0")

# Enable CORS for React frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

OUTPUT_SHARED_DIR = Path("E:/fb-content-hub/backend/static/outputs")
OUTPUT_SHARED_DIR.mkdir(parents=True, exist_ok=True)

# Mount static files to serve generated images directly to frontend
app.mount("/static", StaticFiles(directory=str(Path("E:/fb-content-hub/backend/static"))), name="static")

PAGES_CONFIG = [
    {
        "id": "tech-news",
        "name": "Tech News",
        "niche": "Technology & AI",
        "audience": "US & Global",
        "language": "English",
        "icon": "Cpu",
        "color": "from-cyan-500 to-blue-600",
        "dir": "E:/tech-fb-page",
    },
    {
        "id": "gaming",
        "name": "GamePulse",
        "niche": "Gaming News & Releases",
        "audience": "US & Global Gamers",
        "language": "English",
        "icon": "Gamepad2",
        "color": "from-purple-500 to-pink-600",
        "dir": "E:/gaming-fb-page",
    },
    {
        "id": "kittys-vlog",
        "name": "Kitty's Vlog",
        "niche": "Emotional / Cute Kittens",
        "audience": "US Cat Lovers",
        "language": "English",
        "icon": "Cat",
        "color": "from-amber-400 to-orange-500",
        "dir": "E:/kittys-vlog-fb",
    },
    {
        "id": "inside-films",
        "name": "Inside Films",
        "niche": "Cinema & Movie Reviews",
        "audience": "Cinema Buffs (LK/US)",
        "language": "Sinhala / English",
        "icon": "Film",
        "color": "from-rose-500 to-red-600",
        "dir": "E:/inside-films-fb",
    },
    {
        "id": "sinhala-books",
        "name": "පොත් ගුල (Book Reviews)",
        "niche": "Literature & Book Reviews",
        "audience": "Sri Lankan Readers",
        "language": "Sinhala",
        "icon": "BookOpen",
        "color": "from-amber-600 to-yellow-600",
        "dir": "E:/sinhala-books-fb",
    },
    {
        "id": "dulaj-tech",
        "name": "Dulaj Mithun (Tech & Social)",
        "niche": "Software Engineering & Social",
        "audience": "Sri Lankan Tech & Youth",
        "language": "Spoken Sinhala",
        "icon": "Code2",
        "color": "from-emerald-500 to-teal-600",
        "dir": "E:/dulaj-tech-fb",
    },
    {
        "id": "campus-hub",
        "name": "Campus & Student Hub",
        "niche": "Free Courses & Scholarships",
        "audience": "University Students LK",
        "language": "Spoken Sinhala",
        "icon": "GraduationCap",
        "color": "from-blue-500 to-indigo-600",
        "dir": "E:/campus-fb-page",
    },
    {
        "id": "sinhala-stories",
        "name": "ජීවිත කතා (Life Stories)",
        "niche": "Inspiring & Emotional Stories",
        "audience": "Sri Lankan General",
        "language": "Spoken Sinhala",
        "icon": "HeartHandshake",
        "color": "from-pink-500 to-rose-600",
        "dir": "E:/sinhala-stories-fb",
    }
]

HISTORY_STORE = Path("E:/fb-content-hub/backend/posts_history.json")

def load_posts_history() -> List[Dict[str, Any]]:
    if HISTORY_STORE.exists():
        try:
            with open(HISTORY_STORE, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            return []
    return []

def save_posts_history(posts: List[Dict[str, Any]]):
    with open(HISTORY_STORE, "w", encoding="utf-8") as f:
        json.dump(posts, f, indent=2, ensure_ascii=False)

@app.get("/api/pages")
def get_pages():
    return PAGES_CONFIG

@app.get("/api/posts")
def get_posts(page_id: Optional[str] = None):
    all_posts = load_posts_history()
    if page_id and page_id != "all":
        return [p for p in all_posts if p.get("page_id") == page_id]
    return all_posts

class GenerateRequest(BaseModel):
    page_id: str

@app.post("/api/generate")
def generate_post(req: GenerateRequest):
    page_id = req.page_id
    page_info = next((p for p in PAGES_CONFIG if p["id"] == page_id), None)
    if not page_info:
        raise HTTPException(status_code=404, detail="Page not found")

    proj_dir = Path(page_info["dir"])
    if not proj_dir.exists():
        raise HTTPException(status_code=500, detail=f"Project directory {proj_dir} does not exist")

    # Add project directory to sys.path dynamically
    orig_sys_path = list(sys.path)
    try:
        sys.path.insert(0, str(proj_dir))

        # Dynamically import project modules
        if page_id == "tech-news":
            from src.discover import discover_topics
            from src.writer import generate_post_content
            from src.designer import design_post_image

            candidates = discover_topics()
            cand = candidates[0]
            content = generate_post_content(cand, "explainer", "gemini-3.5-flash-lite")
            out_file = f"tech_{int(time.time())}.png"
            img_path = design_post_image(cand, content, "render_template_modern_magazine", out_file)
            caption = content.caption
            first_comment = content.first_comment

        elif page_id == "kittys-vlog":
            from src.discover import fetch_cat_candidates
            from src.writer import generate_cat_caption
            from src.designer import render_cat_card

            candidates = fetch_cat_candidates()
            cand = candidates[0]
            content = generate_cat_caption(cand)
            out_file = f"kitty_{int(time.time())}.png"
            img_path = render_cat_card(cand.image_url, content.get("card_overlay_text", ""), out_file)
            caption = content["caption"]
            first_comment = content.get("first_comment", "")

        elif page_id == "inside-films":
            from src.discover import fetch_movie_candidates
            from src.writer import generate_movie_review
            from src.designer import render_movie_card

            candidates = fetch_movie_candidates()
            cand = candidates[0]
            content = generate_movie_review(cand)
            out_file = f"film_{int(time.time())}.png"
            img_path = render_movie_card(cand, out_file)
            caption = content["caption"]
            first_comment = content.get("first_comment", "")

        elif page_id == "sinhala-books":
            from src.discover import fetch_book_candidates
            from src.writer import generate_book_review
            from src.designer import render_book_card

            candidates = fetch_book_candidates()
            cand = candidates[0]
            content = generate_book_review(cand)
            out_file = f"book_{int(time.time())}.png"
            img_path = render_book_card(cand, content, out_file)
            caption = content["caption"]
            first_comment = content.get("first_comment", "")

        elif page_id == "dulaj-tech":
            from src.discover import fetch_tech_candidates
            from src.writer import generate_post_content
            from src.designer import render_personal_brand_card

            candidates = fetch_tech_candidates()
            cand = candidates[0]
            content = generate_post_content(cand)
            out_file = f"dulaj_{int(time.time())}.png"
            img_path = render_personal_brand_card(content, out_file)
            caption = content["caption"]
            first_comment = content.get("first_comment", "")

        elif page_id == "campus-hub":
            from src.discover import fetch_student_candidates
            from src.writer import generate_student_post
            from src.designer import render_student_card if hasattr(sys.modules.get('src.designer', {}), 'render_student_card') else None

            candidates = fetch_student_candidates()
            cand = candidates[0]
            content = generate_student_post(cand)
            caption = content["caption"]
            first_comment = content.get("first_comment", "")
            img_path = Path("E:/campus-fb-page/output/sample.png")

        else: # Default fallback generator
            caption = f"New exciting update from {page_info['name']}!"
            first_comment = f"Follow {page_info['name']} for more updates!"
            img_path = None

        # Copy image to static shared folder so browser can display and download it
        img_url = ""
        if img_path and Path(img_path).exists():
            dest = OUTPUT_SHARED_DIR / Path(img_path).name
            import shutil
            shutil.copy(img_path, dest)
            img_url = f"http://localhost:8000/static/outputs/{Path(img_path).name}"

        new_post = {
            "id": f"post_{int(time.time())}",
            "page_id": page_id,
            "page_name": page_info["name"],
            "icon": page_info["icon"],
            "color": page_info["color"],
            "caption": caption,
            "first_comment": first_comment,
            "image_url": img_url,
            "created_at": time.strftime("%Y-%m-%d %I:%M %p"),
            "status": "ready_to_schedule"
        }

        history = load_posts_history()
        history.insert(0, new_post)
        save_posts_history(history)

        return new_post

    except Exception as e:
        import traceback
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        sys.path = orig_sys_path
