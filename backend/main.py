"""
FastAPI Backend for FB Content Hub.
Integrates with all 8 automation projects on E: drive via isolated live subprocesses.
Provides API endpoints to:
1. List all available pages / channels
2. Generate fresh live AI posts + freshly rendered images on-demand for any page
3. Fetch latest generated posts with images, captions, first comments, and download URLs.
"""

import json
import logging
import os
import shutil
import subprocess
import sys
import time
import uuid
from pathlib import Path
from typing import Any, Dict, List, Optional

from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

logging.basicConfig(level=logging.INFO, format="%(asctime)s | %(levelname)-7s | %(message)s")
logger = logging.getLogger("fb_content_hub")

app = FastAPI(title="FB Content Hub API", version="2.0.0")

# Enable CORS for React frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

BACKEND_DIR = Path(__file__).resolve().parent
STATIC_DIR = BACKEND_DIR / "static"
OUTPUT_SHARED_DIR = STATIC_DIR / "outputs"
OUTPUT_SHARED_DIR.mkdir(parents=True, exist_ok=True)
LIVE_GENERATOR_SCRIPT = BACKEND_DIR / "live_generator.py"
VIDEO_GENERATOR_SCRIPT = BACKEND_DIR / "video_generator.py"
HISTORY_STORE = BACKEND_DIR / "posts_history.json"
LEDGER_STORE = BACKEND_DIR / "generated_ledger.json"
API_BASE_URL = os.getenv("API_BASE_URL", "http://localhost:8001")

# Mount static files to serve generated images directly to frontend
app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")

PAGES_CONFIG = [
    {
        "id": "a-level-lk",
        "name": "A Level LK",
        "niche": "A/L Tuition Clips & Exam Tips",
        "audience": "Sri Lankan A/L Students",
        "language": "Sinhala",
        "icon": "GraduationCap",
        "color": "from-amber-500 to-rose-600",
        "dir": "E:/campus-fb-page",
    },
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
        "niche": "AI Study Tools & Free Courses",
        "audience": "University Students LK",
        "language": "Spoken Sinhala",
        "icon": "GraduationCap",
        "color": "from-blue-500 to-indigo-600",
        "dir": "E:/campus-fb-page",
    },
    {
        "id": "sinhala-stories",
        "name": "Lankan Diary (ජීවිත කතා)",
        "niche": "Latest News, Viral & Life Stories",
        "audience": "Sri Lankan General",
        "language": "Spoken Sinhala",
        "icon": "HeartHandshake",
        "color": "from-pink-500 to-rose-600",
        "dir": "E:/sinhala-stories-fb",
    },
]


def load_posts_history() -> List[Dict[str, Any]]:
    if HISTORY_STORE.exists():
        try:
            with open(HISTORY_STORE, "r", encoding="utf-8") as f:
                data = json.load(f)
                if not isinstance(data, list):
                    return []
                # Ensure every post has a unique id and created_ts for stable sorting & React keys
                seen_ids = set()
                changed = False
                for idx, p in enumerate(data):
                    pid = p.get("id")
                    if not pid or pid in seen_ids:
                        p["id"] = f"{pid or 'post'}_{idx}_{uuid.uuid4().hex[:6]}"
                        changed = True
                    seen_ids.add(p["id"])
                    if "created_ts" not in p:
                        # Fallback: extract epoch from id if present, else descending by list order
                        ts = 0.0
                        parts = str(p["id"]).split("_")
                        for part in parts:
                            if part.isdigit() and len(part) >= 9:
                                ts = float(part)
                                break
                        p["created_ts"] = ts if ts > 0 else float(len(data) - idx)
                        changed = True
                    img_u = p.get("image_url", "")
                    if img_u.startswith("http://localhost:8000/static/"):
                        p["image_url"] = img_u.replace("http://localhost:8000", API_BASE_URL, 1)
                        changed = True
                if changed:
                    save_posts_history(data)
                return data
        except Exception:
            return []
    return []


def save_posts_history(posts: List[Dict[str, Any]]):
    with open(HISTORY_STORE, "w", encoding="utf-8") as f:
        json.dump(posts, f, indent=2, ensure_ascii=False)


def load_ledger() -> Dict[str, List[str]]:
    if LEDGER_STORE.exists():
        try:
            with open(LEDGER_STORE, "r", encoding="utf-8") as f:
                data = json.load(f)
                return data if isinstance(data, dict) else {}
        except Exception:
            return {}
    return {}


def record_in_ledger(page_id: str, *identifiers: str):
    """Persist lightweight URL/title fingerprints permanently so deleted posts never regenerate."""
    clean_ids = [s.strip() for s in identifiers if s and isinstance(s, str) and s.strip()]
    if not clean_ids:
        return
    ledger = load_ledger()
    existing = ledger.get(page_id, [])
    existing_set = set(existing)
    added = False
    for ident in clean_ids:
        if ident not in existing_set:
            existing.append(ident)
            existing_set.add(ident)
            added = True
    if added:
        # Keep up to 5000 lightweight strings (~250KB max)
        ledger[page_id] = existing[-5000:]
        with open(LEDGER_STORE, "w", encoding="utf-8") as f:
            json.dump(ledger, f, indent=2, ensure_ascii=False)


@app.get("/api/pages")
def get_pages():
    return PAGES_CONFIG


@app.get("/api/posts")
def get_posts(page_id: Optional[str] = None):
    all_posts = load_posts_history()
    if page_id and page_id != "all":
        filtered = [p for p in all_posts if p.get("page_id") == page_id]
    else:
        filtered = all_posts
    # Always sort newest first
    filtered.sort(key=lambda p: float(p.get("created_ts") or 0), reverse=True)
    return filtered


@app.delete("/api/posts/{post_id}")
def delete_post(post_id: str):
    posts = load_posts_history()
    target = next((p for p in posts if p.get("id") == post_id), None)
    if not target:
        raise HTTPException(status_code=404, detail="Post not found")

    # Preserve topic fingerprint permanently in ledger before deleting files
    record_in_ledger(
        target.get("page_id", ""),
        target.get("source_url", ""),
        target.get("source_title", ""),
    )

    # Delete actual image/video file(s) from disk to free local storage
    freed_bytes = 0
    for media_key in ("image_url", "video_url"):
        media_url = target.get(media_key, "")
        if "/static/outputs/" in media_url:
            fname = media_url.split("/static/outputs/")[-1].split("?")[0]
            media_file = OUTPUT_SHARED_DIR / fname
            if media_file.exists() and media_file.is_file():
                try:
                    freed_bytes += media_file.stat().st_size
                    media_file.unlink()
                except Exception as e:
                    logger.warning(f"Could not delete static file {media_file}: {e}")

    local_src = target.get("local_source_image", "")
    if local_src:
        src_path = Path(local_src)
        if src_path.exists() and src_path.is_file():
            try:
                freed_bytes += src_path.stat().st_size
                src_path.unlink()
            except Exception as e:
                logger.warning(f"Could not delete source image {src_path}: {e}")

    filtered = [p for p in posts if p.get("id") != post_id]
    save_posts_history(filtered)
    logger.info(f"Deleted post {post_id} and freed {freed_bytes / 1024:.1f} KB")
    return {"deleted": post_id, "freed_kb": round(freed_bytes / 1024, 1)}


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

    env = os.environ.copy()
    env["PYTHONIOENCODING"] = "utf-8"
    env["PYTHONUTF8"] = "1"
    env["HUB_LEDGER_FILE"] = str(LEDGER_STORE)

    logger.info(f"Running live generator for [{page_id}] in {proj_dir} ...")

    try:
        proc = subprocess.run(
            [sys.executable, str(LIVE_GENERATOR_SCRIPT), page_id],
            cwd=str(proj_dir),
            env=env,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=150,
        )
    except subprocess.TimeoutExpired:
        raise HTTPException(
            status_code=504,
            detail=f"Live generation for {page_info['name']} timed out. Please try again.",
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to start generator: {e}")

    if proc.returncode != 0:
        err_lines = [line.strip() for line in (proc.stderr or "").splitlines() if line.strip()]
        short_err = err_lines[-1] if err_lines else "Unknown error in generator"
        logger.error(f"Live generator failed for [{page_id}]:\n{proc.stderr}")
        raise HTTPException(status_code=500, detail=f"Live generation failed: {short_err}")

    # Parse RESULT_JSON line from stdout
    result_data = None
    for line in reversed((proc.stdout or "").splitlines()):
        if line.startswith("RESULT_JSON:"):
            try:
                result_data = json.loads(line[len("RESULT_JSON:"):])
                break
            except Exception as e:
                logger.error(f"Failed to parse RESULT_JSON: {e}")

    if not result_data:
        logger.error(f"No RESULT_JSON in output for [{page_id}]. stdout:\n{proc.stdout}")
        raise HTTPException(status_code=500, detail="Generator completed without returning post data.")

    caption = result_data.get("caption", "")
    first_comment = result_data.get("first_comment", "")
    img_path_str = result_data.get("image_path", "")

    # Move newly rendered image to static shared folder (avoids keeping 2 heavy copies on disk)
    img_url = ""
    local_src_img = ""
    if img_path_str:
        src_img = Path(img_path_str)
        if not src_img.is_absolute():
            src_img = proj_dir / src_img
        if src_img.exists():
            out_filename = f"{page_id}_{int(time.time())}_{src_img.name}"
            dest = OUTPUT_SHARED_DIR / out_filename
            try:
                shutil.move(str(src_img), str(dest))
            except Exception:
                shutil.copy2(src_img, dest)
                local_src_img = str(src_img)
            img_url = f"{API_BASE_URL}/static/outputs/{out_filename}"
        else:
            logger.warning(f"Generated image path does not exist: {src_img}")

    # Permanently record topic fingerprint so it will NEVER be regenerated even if deleted later
    record_in_ledger(
        page_id,
        result_data.get("source_url", ""),
        result_data.get("source_title", ""),
    )

    now_ts = time.time()
    new_post = {
        "id": f"post_{page_id}_{int(now_ts)}_{uuid.uuid4().hex[:6]}",
        "page_id": page_id,
        "page_name": page_info["name"],
        "icon": page_info["icon"],
        "color": page_info["color"],
        "caption": caption,
        "first_comment": first_comment,
        "image_url": img_url,
        "local_source_image": local_src_img,
        "source_title": result_data.get("source_title", ""),
        "source_url": result_data.get("source_url", ""),
        "published_at": result_data.get("published_at", ""),
        "created_ts": now_ts,
        "created_at": time.strftime("%Y-%m-%d %I:%M:%S %p"),
        "status": "ready_to_schedule",
    }

    history = load_posts_history()
    history.insert(0, new_post)
    save_posts_history(history)

    logger.info(f"Live post generated for [{page_id}] -> {img_url}")
    return new_post


@app.post("/api/generate-video")
def generate_video_reel(req: GenerateRequest):
    page_id = req.page_id
    if page_id != "sinhala-stories":
        raise HTTPException(status_code=400, detail="Video Reel generation is currently enabled for Lankan Diary (sinhala-stories).")

    page_info = next((p for p in PAGES_CONFIG if p["id"] == page_id), None)
    if not page_info:
        raise HTTPException(status_code=404, detail="Page not found")

    proj_dir = Path(page_info["dir"])
    if not proj_dir.exists():
        raise HTTPException(status_code=500, detail=f"Project directory {proj_dir} does not exist")

    env = os.environ.copy()
    env["PYTHONIOENCODING"] = "utf-8"
    env["PYTHONUTF8"] = "1"
    env["HUB_LEDGER_FILE"] = str(LEDGER_STORE)

    logger.info(f"Running live VIDEO REEL generator for [{page_id}] in {proj_dir} ...")

    try:
        proc = subprocess.run(
            [sys.executable, str(VIDEO_GENERATOR_SCRIPT)],
            cwd=str(proj_dir),
            env=env,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=480,
        )
    except subprocess.TimeoutExpired:
        raise HTTPException(
            status_code=504,
            detail="Video Reel generation timed out. Please try again.",
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to start video generator: {e}")

    if proc.returncode != 0:
        err_lines = [line.strip() for line in (proc.stderr or "").splitlines() if line.strip()]
        short_err = err_lines[-1] if err_lines else "Unknown error in video generator"
        logger.error(f"Video generator failed:\n{proc.stderr}")
        raise HTTPException(status_code=500, detail=f"Video generation failed: {short_err}")

    result_data = None
    for line in reversed((proc.stdout or "").splitlines()):
        if line.startswith("RESULT_JSON:"):
            try:
                result_data = json.loads(line[len("RESULT_JSON:"):])
                break
            except Exception as e:
                logger.error(f"Failed to parse video RESULT_JSON: {e}")

    if not result_data:
        logger.error(f"No RESULT_JSON from video generator. stdout:\n{proc.stdout}")
        raise HTTPException(status_code=500, detail="Video generator completed without returning post data.")

    video_path_str = result_data.get("video_path", "")
    video_url = ""
    local_src_video = ""
    if video_path_str:
        src_vid = Path(video_path_str)
        if not src_vid.is_absolute():
            src_vid = proj_dir / src_vid
        if src_vid.exists():
            out_filename = f"{page_id}_reel_{int(time.time())}_{src_vid.name}"
            dest = OUTPUT_SHARED_DIR / out_filename
            try:
                shutil.move(str(src_vid), str(dest))
            except Exception:
                shutil.copy2(src_vid, dest)
                local_src_video = str(src_vid)
            video_url = f"{API_BASE_URL}/static/outputs/{out_filename}"
        else:
            raise HTTPException(status_code=500, detail=f"Rendered video file not found: {src_vid}")

    # Permanently record topic so it never repeats even after deleting the MP4
    record_in_ledger(
        page_id,
        result_data.get("source_url", ""),
        result_data.get("source_title", ""),
    )

    now_ts = time.time()
    new_post = {
        "id": f"reel_{page_id}_{int(now_ts)}_{uuid.uuid4().hex[:6]}",
        "page_id": page_id,
        "page_name": page_info["name"],
        "icon": page_info["icon"],
        "color": page_info["color"],
        "media_type": "video",
        "caption": result_data.get("caption", ""),
        "first_comment": result_data.get("first_comment", ""),
        "image_url": "",
        "video_url": video_url,
        "duration_sec": result_data.get("duration_sec", 0),
        "photos_used": result_data.get("photos_used", 0),
        "local_source_image": local_src_video,
        "source_title": result_data.get("source_title", ""),
        "source_url": result_data.get("source_url", ""),
        "created_ts": now_ts,
        "created_at": time.strftime("%Y-%m-%d %I:%M:%S %p"),
        "status": "ready_to_schedule",
    }

    history = load_posts_history()
    history.insert(0, new_post)
    save_posts_history(history)

    logger.info(f"Live VIDEO REEL generated for [{page_id}] -> {video_url}")
    return new_post


DUB_PROGRESS: Dict[str, Dict[str, Any]] = {}


@app.get("/api/dub-progress/{job_id}")
def get_dub_progress(job_id: str):
    return DUB_PROGRESS.get(job_id, {"percent": 0, "stage": "Starting...", "done": False})


@app.post("/api/dub-video")
async def dub_video_endpoint(
    url: Optional[str] = Form(None),
    crop_watermarks: bool = Form(True),
    crop_top: float = Form(0.0),
    crop_bottom: float = Form(0.0),
    crop_sides: float = Form(0.05),
    voice_vol: float = Form(1.5),
    bgm_vol: float = Form(0.15),
    cut_ranges_json: str = Form("[]"),
    job_id: Optional[str] = Form(None),
    file: Optional[UploadFile] = File(None),
):
    """Download a viral video URL (or accept uploaded MP4) and dub it into Lanka Buzz style Sinhala."""
    import tempfile
    from video_dubber import run_dub_video

    page_id = "sinhala-stories"
    page_info = next((p for p in PAGES_CONFIG if p["id"] == page_id), None)
    if not page_info:
        raise HTTPException(status_code=404, detail="Lankan Diary page not found.")

    clean_url = (url or "").strip()
    if not clean_url and not file:
        raise HTTPException(status_code=400, detail="Please provide a video URL or upload an MP4 file.")

    def _on_progress(pct: int, stage: str):
        if job_id:
            DUB_PROGRESS[job_id] = {"percent": pct, "stage": stage, "done": pct >= 100}

    tmp_upload_path: Optional[Path] = None
    try:
        if file and file.filename:
            suffix = Path(file.filename).suffix or ".mp4"
            with tempfile.NamedTemporaryFile(delete=False, suffix=suffix, prefix="dub_up_") as tf:
                tf.write(await file.read())
                tmp_upload_path = Path(tf.name)

        import asyncio
        result_data = await asyncio.to_thread(
            run_dub_video,
            video_url=clean_url or None,
            local_video_path=tmp_upload_path,
            crop_top=crop_top,
            crop_bottom=crop_bottom,
            crop_sides=crop_sides if crop_watermarks else 0.0,
            voice_vol=voice_vol,
            bgm_vol=bgm_vol,
            progress_cb=_on_progress,
        )
        _on_progress(100, "Completed!")
    except Exception as e:
        if job_id:
            DUB_PROGRESS[job_id] = {"percent": 0, "stage": f"Error: {e}", "done": True}
        logger.exception("Video dubbing failed")
        raise HTTPException(status_code=500, detail=f"Video dubbing failed: {e}")
    finally:
        if tmp_upload_path and tmp_upload_path.exists():
            try:
                tmp_upload_path.unlink()
            except OSError:
                pass

    out_path = Path(result_data["video_path"])
    video_url = f"{API_BASE_URL}/static/outputs/{out_path.name}"
    now_ts = time.time()
    new_post = {
        "id": f"dub_{page_id}_{int(now_ts)}_{uuid.uuid4().hex[:6]}",
        "page_id": page_id,
        "page_name": page_info["name"],
        "icon": page_info["icon"],
        "color": page_info["color"],
        "media_type": "video",
        "caption": result_data.get("caption", ""),
        "first_comment": result_data.get("first_comment", ""),
        "image_url": "",
        "video_url": video_url,
        "duration_sec": result_data.get("duration_sec", 0),
        "photos_used": result_data.get("segments_count", 0),
        "local_source_image": "",
        "source_title": result_data.get("source_title", "Sinhala Dubbed Reel"),
        "source_url": result_data.get("source_url", ""),
        "created_ts": now_ts,
        "created_at": time.strftime("%Y-%m-%d %I:%M:%S %p"),
        "status": "ready_to_schedule",
    }

    history = load_posts_history()
    history.insert(0, new_post)
    save_posts_history(history)

    logger.info(f"Live DUBBED REEL generated for [{page_id}] -> {video_url}")
    return new_post


@app.get("/api/session-video")
def get_session_video(session_dir: str):
    """Serve the downloaded source.mp4 from a dubbing session for live crop/cut preview."""
    from fastapi.responses import FileResponse
    p = Path(session_dir) / "source.mp4"
    if not p.exists():
        raise HTTPException(status_code=404, detail="Session video not found.")
    return FileResponse(str(p), media_type="video/mp4")


@app.post("/api/dub-script")
async def dub_script_endpoint(
    url: Optional[str] = Form(None),
    file: Optional[UploadFile] = File(None),
):
    """Prepare source video & generate Sinhala dubbing script so user can record their own voice."""
    import asyncio
    import tempfile
    from video_dubber import prepare_dub_script

    clean_url = (url or "").strip()
    if not clean_url and not file:
        raise HTTPException(status_code=400, detail="Please provide a video URL or upload an MP4 file.")

    tmp_upload_path: Optional[Path] = None
    try:
        if file and file.filename:
            suffix = Path(file.filename).suffix or ".mp4"
            with tempfile.NamedTemporaryFile(delete=False, suffix=suffix, prefix="dub_up_") as tf:
                tf.write(await file.read())
                tmp_upload_path = Path(tf.name)

        data = await asyncio.to_thread(
            prepare_dub_script,
            video_url=clean_url or None,
            local_video_path=tmp_upload_path,
        )
        return data
    except Exception as e:
        logger.exception("Dub script generation failed")
        raise HTTPException(status_code=500, detail=f"Script generation failed: {e}")
    finally:
        if tmp_upload_path and tmp_upload_path.exists():
            try:
                tmp_upload_path.unlink()
            except OSError:
                pass


@app.post("/api/dub-regenerate-script")
async def dub_regenerate_script_endpoint(session_dir: str = Form(...)):
    """Re-analyze the already-downloaded source.mp4 audio & frames to regenerate a better Sinhala script."""
    import asyncio
    from video_dubber import prepare_dub_script

    src_mp4 = Path(session_dir) / "source.mp4"
    if not src_mp4.exists():
        raise HTTPException(status_code=404, detail="Session video expired. Please generate again.")
    try:
        data = await asyncio.to_thread(prepare_dub_script, local_video_path=src_mp4)
        if isinstance(data, dict) and data.get("session_dir"):
            import urllib.parse
            data["preview_url"] = f"{API_BASE_URL}/api/session-video?session_dir={urllib.parse.quote(data['session_dir'])}"
        return data
    except Exception as e:
        logger.exception("Regenerate dub script failed")
        raise HTTPException(status_code=500, detail=f"Regenerate failed: {e}")


@app.post("/api/dub-render-custom")
async def dub_render_custom_endpoint(
    session_dir: str = Form(...),
    segments_json: str = Form(...),
    caption: str = Form(""),
    hashtags_json: str = Form("[]"),
    video_url: str = Form(""),
    crop_top: float = Form(0.0),
    crop_bottom: float = Form(0.0),
    crop_sides: float = Form(0.05),
    voice_vol: float = Form(1.5),
    bgm_vol: float = Form(0.15),
    cut_ranges_json: str = Form("[]"),
    wm_blur_json: str = Form("null"),
    page_id: str = Form("sinhala-stories"),
    job_id: Optional[str] = Form(None),
    audio: UploadFile = File(...),
):
    """Render dubbed Reel using user's own recorded microphone audio."""
    import asyncio
    import tempfile
    from video_dubber import render_dub_with_custom_audio

    page_info = next((p for p in PAGES_CONFIG if p["id"] == page_id), None)
    if not page_info:
        raise HTTPException(status_code=404, detail="Lankan Diary page not found.")

    def _on_progress(pct: int, stage: str):
        if job_id:
            DUB_PROGRESS[job_id] = {"percent": pct, "stage": stage, "done": pct >= 100}

    sess_path = Path(session_dir)
    tmp_audio: Optional[Path] = None
    try:
        suffix = Path(audio.filename or "voice.webm").suffix or ".webm"
        with tempfile.NamedTemporaryFile(delete=False, suffix=suffix, prefix="usr_rec_") as tf:
            tf.write(await audio.read())
            tmp_audio = Path(tf.name)

        segments = json.loads(segments_json)
        hashtags = json.loads(hashtags_json)
        cut_ranges = json.loads(cut_ranges_json or "[]")
        result_data = await asyncio.to_thread(
            render_dub_with_custom_audio,
            session_dir=sess_path,
            custom_audio_path=tmp_audio,
            segments=segments,
            caption=caption,
            hashtags=hashtags,
            video_url=video_url,
            crop_top=crop_top,
            crop_bottom=crop_bottom,
            crop_sides=crop_sides,
            voice_vol=voice_vol,
            bgm_vol=bgm_vol,
            cut_ranges=cut_ranges,
            wm_blur=json.loads(wm_blur_json or "null"),
            page_id=page_id,
            progress_cb=_on_progress,
        )
        _on_progress(100, "Completed!")
    except Exception as e:
        if job_id:
            DUB_PROGRESS[job_id] = {"percent": 0, "stage": f"Error: {e}", "done": True}
        logger.exception("Custom voice dubbing failed")
        raise HTTPException(status_code=500, detail=f"Custom voice dubbing failed: {e}")
    finally:
        if tmp_audio and tmp_audio.exists():
            try:
                tmp_audio.unlink()
            except OSError:
                pass

    out_path = Path(result_data["video_path"])
    video_url_out = f"{API_BASE_URL}/static/outputs/{out_path.name}"
    now_ts = time.time()
    new_post = {
        "id": f"dub_{page_id}_{int(now_ts)}_{uuid.uuid4().hex[:6]}",
        "page_id": page_id,
        "page_name": page_info["name"],
        "icon": page_info["icon"],
        "color": page_info["color"],
        "media_type": "video",
        "caption": result_data.get("caption", ""),
        "first_comment": result_data.get("first_comment", ""),
        "image_url": "",
        "video_url": video_url_out,
        "duration_sec": result_data.get("duration_sec", 0),
        "photos_used": len(segments),
        "local_source_image": "",
        "source_title": result_data.get("source_title", "Sinhala Dubbed Reel (Human Voice)"),
        "source_url": result_data.get("source_url", ""),
        "created_ts": now_ts,
        "created_at": time.strftime("%Y-%m-%d %I:%M:%S %p"),
        "status": "ready_to_schedule",
    }
    history = load_posts_history()
    history.insert(0, new_post)
    save_posts_history(history)
    return new_post


class CoverRequest(BaseModel):
    post_id: str


@app.post("/api/alevel-render")
async def alevel_render_endpoint(
    video_url: str = Form(""),
    hook_title: str = Form(""),
    sir_name: str = Form(""),
    crop_top: float = Form(0.0),
    crop_bottom: float = Form(0.0),
    crop_sides: float = Form(0.05),
    video_file: Optional[UploadFile] = File(None),
):
    """Render an A Level LK 9:16 Reel keeping the Tuition Sir's original voice + watermark + credit."""
    import asyncio
    import subprocess
    import tempfile
    import imageio_ffmpeg
    from video_dubber import build_crop_scale_filter, download_video_url

    video_bytes = await video_file.read() if (video_file is not None and video_file.filename) else None

    def _render_sync(v_bytes: Optional[bytes]):
        ffmpeg_exe = imageio_ffmpeg.get_ffmpeg_exe()
        with tempfile.TemporaryDirectory(prefix="alevel_") as td:
            tmp_dir = Path(td)
            src_mp4 = tmp_dir / "src.mp4"
            if v_bytes is not None:
                src_mp4.write_bytes(v_bytes)
            elif video_url.strip():
                download_video_url(video_url.strip(), src_mp4)
            else:
                raise ValueError("Please provide a video URL or upload an MP4 file.")

            out_mp4 = OUTPUT_SHARED_DIR / f"alevel_lk_{int(time.time())}.mp4"
            crop_f = build_crop_scale_filter(crop_top, crop_bottom, crop_sides)
            wm_f = "drawtext=fontfile='E\\:/sinhala-stories-fb/assets/fonts/Nirmala-Bold.ttf':text='A LEVEL LK':fontsize=46:fontcolor=white@0.25:x=(w-text_w)/2:y=(h-text_h)/2:shadowcolor=black@0.30:shadowx=2:shadowy=2"
            vf = f"{crop_f},{wm_f}"
            proc = subprocess.run(
                [
                    ffmpeg_exe, "-y", "-i", str(src_mp4),
                    "-vf", vf,
                    "-c:v", "libx264", "-preset", "fast", "-crf", "22",
                    "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart",
                    str(out_mp4),
                ],
                capture_output=True, text=True, timeout=180,
            )
            if proc.returncode != 0 or not out_mp4.exists():
                raise RuntimeError(f"FFmpeg render failed: {proc.stderr[-300:]}")
            return out_mp4

    try:
        out_mp4 = await asyncio.to_thread(_render_sync, video_bytes)
    except Exception as e:
        logger.exception("A Level LK render failed")
        raise HTTPException(status_code=500, detail=f"A Level LK render failed: {e}")

    credit_line = f"\n\n📌 Credit: {sir_name.strip()}" if sir_name.strip() else ""
    hook_line = hook_title.strip() or "A/L ළමයි හැමෝම අනිවාර්යයෙන්ම බලන්න! 🎓🔥"
    caption = (
        f"{hook_line}{credit_line}\n\n"
        "තවත් යාලුවන්ටත් බලන්න Share කරන්න! ❤️\n\n"
        "🎓 අපේ Campus ගැන්සියත් එක්ක එකතු වෙන්න Groups වලට Join වෙන්න:\n"
        "👉 The Uni Gang - කැම්පස් ගැන්සිය: https://web.facebook.com/share/g/18yVyCTF6L/\n"
        "👉 Uni Gang of Singles - තනිකඩයින්ගේ කැම්පස් ගැන්සිය: https://web.facebook.com/share/g/195PMfK95A/"
    )
    video_static_url = f"{API_BASE_URL}/static/outputs/{out_mp4.name}"
    new_post = {
        "id": f"alevel_{int(time.time())}",
        "page_id": "a-level-lk",
        "type": "video",
        "video_url": video_static_url,
        "caption": caption,
        "hashtags": ["#ALevelLK", "#SriLankaAL", "#StudyMotivation", "#UniGangLK"],
        "created_at": datetime.now().strftime("%Y-%m-%d %I:%M:%S %p"),
        "status": "ready",
    }
    history = load_posts_history()
    history.insert(0, new_post)
    save_posts_history(history)
    return {"post": new_post}


@app.post("/api/video-editor/render")
async def video_editor_render(
    clips: List[UploadFile] = File(...),
    audio_file: Optional[UploadFile] = File(None),
    bgm_mode: str = Form("none"),
    bgm_vol: float = Form(0.20),
    watermark_text: str = Form(""),
    aspect: str = Form("9:16"),
    mute_original: bool = Form(True),
):
    """InShot-style multi-clip video editor: join clips, set aspect ratio, add watermark, and mix audio/BGM."""
    import asyncio
    import subprocess
    import tempfile
    import imageio_ffmpeg

    clip_bytes_list = [(c.filename or f"clip_{i}.mp4", await c.read()) for i, c in enumerate(clips)]
    custom_audio_bytes = await audio_file.read() if (audio_file is not None and audio_file.filename) else None
    custom_audio_ext = Path(audio_file.filename).suffix if (audio_file is not None and audio_file.filename) else ".mp3"

    def _run_editor():
        ffmpeg_exe = imageio_ffmpeg.get_ffmpeg_exe()
        dims = {"9:16": (1080, 1920), "1:1": (1080, 1080), "16:9": (1920, 1080)}.get(aspect, (1080, 1920))
        tw, th = dims
        with tempfile.TemporaryDirectory(prefix="vid_ed_") as td:
            tmp = Path(td)
            norm_clips = []
            for idx, (fname, data) in enumerate(clip_bytes_list):
                raw_p = tmp / f"raw_{idx}{Path(fname).suffix or '.mp4'}"
                raw_p.write_bytes(data)
                norm_p = tmp / f"norm_{idx}.mp4"
                vf = f"scale={tw}:{th}:force_original_aspect_ratio=increase:flags=lanczos,crop={tw}:{th},fps=30,format=yuv420p"
                if watermark_text.strip():
                    safe_wm = watermark_text.strip().replace("'", "")
                    vf += f",drawtext=fontfile='E\\:/sinhala-stories-fb/assets/fonts/Nirmala-Bold.ttf':text='{safe_wm}':fontsize=44:fontcolor=white@0.25:x=(w-text_w)/2:y=(h-text_h)/2:shadowcolor=black@0.30:shadowx=2:shadowy=2"
                p1 = subprocess.run(
                    [ffmpeg_exe, "-y", "-i", str(raw_p), "-vf", vf, "-c:v", "libx264", "-preset", "fast", "-crf", "16", "-c:a", "aac", "-b:a", "192k", "-ar", "44100", "-ac", "2", "-movflags", "+faststart", str(norm_p)],
                    capture_output=True, text=True, timeout=180,
                )
                if p1.returncode != 0 or not norm_p.exists():
                    raise RuntimeError(f"Clip {idx+1} failed: {p1.stderr[-300:]}")
                norm_clips.append(norm_p)

            concat_txt = tmp / "concat.txt"
            concat_txt.write_text("\n".join(f"file '{p.as_posix()}'" for p in norm_clips), encoding="utf-8")
            joined_mp4 = tmp / "joined.mp4"
            subprocess.run(
                [ffmpeg_exe, "-y", "-f", "concat", "-safe", "0", "-i", str(concat_txt), "-c", "copy", str(joined_mp4)],
                capture_output=True, text=True, timeout=120, check=True,
            )

            out_mp4 = OUTPUT_SHARED_DIR / f"edited_reel_{int(time.time())}.mp4"
            has_bgm = bgm_mode == "auto"
            bgm_path = None
            if has_bgm:
                from bgm_picker import pick_next_bgm
                bgm_path = pick_next_bgm()
                if not bgm_path.exists():
                    has_bgm = False

            if custom_audio_bytes is not None:
                aud_p = tmp / f"voice{custom_audio_ext or '.mp3'}"
                aud_p.write_bytes(custom_audio_bytes)
                if has_bgm and bgm_path:
                    fc = f"[1:a]volume=1.3[va];[2:a]volume={max(0.0, min(0.8, float(bgm_vol))):.2f}[ba];[va][ba]amix=inputs=2:duration=first:dropout_transition=2:normalize=0[aout]"
                    cmd = [ffmpeg_exe, "-y", "-i", str(joined_mp4), "-i", str(aud_p), "-stream_loop", "-1", "-i", str(bgm_path), "-filter_complex", fc, "-map", "0:v", "-map", "[aout]", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart", str(out_mp4)]
                else:
                    cmd = [ffmpeg_exe, "-y", "-i", str(joined_mp4), "-i", str(aud_p), "-map", "0:v", "-map", "1:a", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart", str(out_mp4)]
                subprocess.run(cmd, capture_output=True, text=True, timeout=120, check=True)
            elif has_bgm and bgm_path:
                if mute_original:
                    fc = f"[1:a]volume={max(0.0, min(0.8, float(bgm_vol))):.2f}[aout]"
                    cmd = [ffmpeg_exe, "-y", "-i", str(joined_mp4), "-stream_loop", "-1", "-i", str(bgm_path), "-filter_complex", fc, "-map", "0:v", "-map", "[aout]", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart", str(out_mp4)]
                else:
                    fc = f"[0:a]volume=1.0[oa];[1:a]volume={max(0.0, min(0.8, float(bgm_vol))):.2f}[ba];[oa][ba]amix=inputs=2:duration=first:dropout_transition=2:normalize=0[aout]"
                    cmd = [ffmpeg_exe, "-y", "-i", str(joined_mp4), "-stream_loop", "-1", "-i", str(bgm_path), "-filter_complex", fc, "-map", "0:v", "-map", "[aout]", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart", str(out_mp4)]
                subprocess.run(cmd, capture_output=True, text=True, timeout=120, check=True)
            elif mute_original:
                cmd = [ffmpeg_exe, "-y", "-i", str(joined_mp4), "-an", "-c:v", "copy", "-movflags", "+faststart", str(out_mp4)]
                subprocess.run(cmd, capture_output=True, text=True, timeout=120, check=True)
            else:
                out_mp4.write_bytes(joined_mp4.read_bytes())

            return f"{API_BASE_URL}/static/outputs/{out_mp4.name}"

    try:
        video_url = await asyncio.to_thread(_run_editor)
        return {"video_url": video_url}
    except Exception as e:
        logger.exception("Video editor render failed")
        raise HTTPException(status_code=500, detail=f"Video editor failed: {e}")


@app.post("/api/generate-cover")
async def generate_cover_endpoint(req: CoverRequest):
    """Generate a separate 9:16 Reel Cover / Thumbnail PNG for an existing video post."""
    import asyncio
    from video_dubber import generate_reel_cover

    history = load_posts_history()
    post = next((p for p in history if p.get("id") == req.post_id), None)
    if not post or not post.get("video_url"):
        raise HTTPException(status_code=404, detail="Video post not found.")

    mp4_name = post["video_url"].split("/static/outputs/")[-1]
    mp4_path = OUTPUT_SHARED_DIR / mp4_name
    raw_line = (post.get("caption") or "").splitlines()[0].strip()
    if len(raw_line) > 85:
        first_line = raw_line[:85].rsplit(" ", 1)[0].strip() + "..."
    else:
        first_line = raw_line
    hook_text = first_line or post.get("source_title") or "මේක දැක්කම පුදුම හිතෙයි!"

    try:
        pid = post.get("page_id")
        brand = "campus-hub" if pid == "campus-hub" else ("dulaj-tech" if pid == "dulaj-tech" else ("a-level-lk" if pid == "a-level-lk" else "lankan-diary"))
        out_png = await asyncio.to_thread(generate_reel_cover, mp4_path, hook_text, brand)
    except Exception as e:
        logger.exception("Cover generation failed")
        raise HTTPException(status_code=500, detail=f"Cover generation failed: {e}")

    cover_url = f"{API_BASE_URL}/static/outputs/{out_png.name}"
    post["cover_url"] = cover_url
    save_posts_history(history)
    return {"post_id": req.post_id, "cover_url": cover_url}


@app.post("/api/campus-reel-script")
async def campus_reel_script_endpoint():
    """Generate a Campus AI-Tool / Free-Course Reel script + custom Gemini visuals."""
    import asyncio
    from campus_video import prepare_campus_reel_script

    try:
        return await asyncio.to_thread(prepare_campus_reel_script)
    except Exception as e:
        logger.exception("Campus reel script failed")
        raise HTTPException(status_code=500, detail=f"Campus script failed: {e}")


@app.post("/api/campus-reel-from-screenshots")
async def campus_reel_from_screenshots_endpoint(
    topic_hint: str = Form(""),
    files: List[UploadFile] = File(...),
):
    """Accept multiple screenshots, analyze them in order, and generate a Uni Gang LK Sinhala script."""
    import asyncio
    import tempfile
    from campus_video import prepare_campus_reel_from_screenshots

    tmp_paths: List[Path] = []
    try:
        for idx, f in enumerate(files[:8]):
            suffix = Path(f.filename or f"ss_{idx}.png").suffix or ".png"
            with tempfile.NamedTemporaryFile(delete=False, suffix=suffix, prefix=f"camp_ss_{idx}_") as tf:
                tf.write(await f.read())
                tmp_paths.append(Path(tf.name))
        return await asyncio.to_thread(prepare_campus_reel_from_screenshots, tmp_paths, topic_hint)
    except Exception as e:
        logger.exception("Campus screenshot script failed")
        raise HTTPException(status_code=500, detail=f"Screenshot script failed: {e}")
    finally:
        for p in tmp_paths:
            if p.exists():
                try:
                    p.unlink()
                except OSError:
                    pass


@app.post("/api/campus-reel-upload-slide")
async def campus_reel_upload_slide(
    session_dir: str = Form(...),
    seg_index: int = Form(...),
    image: UploadFile = File(...),
):
    """Replace a specific Campus Reel segment slide with a user-uploaded screenshot."""
    from campus_video import _fit_vertical_slide
    sess_path = Path(session_dir)
    if not sess_path.exists():
        raise HTTPException(status_code=404, detail="Session expired. Please generate script again.")
    raw_p = sess_path / f"raw_up_{seg_index}{Path(image.filename or 'ss.png').suffix or '.png'}"
    raw_p.write_bytes(await image.read())
    slide_p = sess_path / f"slide_{seg_index}.jpg"
    _fit_vertical_slide(raw_p, slide_p)
    return {"ok": True, "seg_index": seg_index}


@app.post("/api/campus-reel-render")
async def campus_reel_render_endpoint(
    session_dir: str = Form(...),
    segments_json: str = Form(...),
    caption: str = Form(""),
    hashtags_json: str = Form("[]"),
    source_title: str = Form(""),
    source_url: str = Form(""),
    voice_vol: float = Form(1.5),
    bgm_vol: float = Form(0.15),
    audio: UploadFile = File(...),
):
    """Render Campus Reel with user's recorded voiceover."""
    import asyncio
    import tempfile
    from campus_video import render_campus_reel_with_voice

    page_id = "campus-hub"
    page_info = next((p for p in PAGES_CONFIG if p["id"] == page_id), None)
    if not page_info:
        raise HTTPException(status_code=404, detail="Campus page not found.")

    sess_path = Path(session_dir)
    tmp_audio: Optional[Path] = None
    try:
        with tempfile.NamedTemporaryFile(delete=False, suffix=".webm", prefix="camp_rec_") as tf:
            tf.write(await audio.read())
            tmp_audio = Path(tf.name)

        segments = json.loads(segments_json)
        hashtags = json.loads(hashtags_json)
        result_data = await asyncio.to_thread(
            render_campus_reel_with_voice,
            session_dir=sess_path,
            custom_audio_path=tmp_audio,
            segments=segments,
            caption=caption,
            hashtags=hashtags,
            source_title=source_title,
            source_url=source_url,
            voice_vol=voice_vol,
            bgm_vol=bgm_vol,
        )
        if sess_path.exists():
            shutil.rmtree(sess_path, ignore_errors=True)
    except Exception as e:
        logger.exception("Campus reel render failed")
        raise HTTPException(status_code=500, detail=f"Campus reel render failed: {e}")
    finally:
        if tmp_audio and tmp_audio.exists():
            try:
                tmp_audio.unlink()
            except OSError:
                pass

    out_path = Path(result_data["video_path"])
    video_url_out = f"{API_BASE_URL}/static/outputs/{out_path.name}"
    now_ts = time.time()
    new_post = {
        "id": f"campus_reel_{int(now_ts)}_{uuid.uuid4().hex[:6]}",
        "page_id": page_id,
        "page_name": page_info["name"],
        "icon": page_info["icon"],
        "color": page_info["color"],
        "media_type": "video",
        "caption": result_data.get("caption", ""),
        "first_comment": result_data.get("first_comment", ""),
        "image_url": "",
        "video_url": video_url_out,
        "duration_sec": result_data.get("duration_sec", 0),
        "photos_used": len(segments),
        "local_source_image": "",
        "source_title": result_data.get("source_title", "Campus Reel"),
        "source_url": result_data.get("source_url", ""),
        "created_ts": now_ts,
        "created_at": time.strftime("%Y-%m-%d %I:%M:%S %p"),
        "status": "ready_to_schedule",
    }
    history = load_posts_history()
    history.insert(0, new_post)
    save_posts_history(history)
    return new_post


@app.post("/api/dub-video")
async def dub_video_endpoint(
    page_id: str = Form("sinhala-stories"),
    url: str = Form(""),
    crop_watermarks: bool = Form(True),
    file: Optional[UploadFile] = File(None),
):
    """Dub a viral TikTok / YouTube Short / IG Reel URL or uploaded MP4 into Lanka Buzz style Sinhala."""
    page_info = PAGES_MAP.get(page_id)
    if not page_info:
        raise HTTPException(status_code=404, detail=f"Unknown page_id: {page_id}")

    source_url = (url or "").strip()
    if not source_url and not file:
        raise HTTPException(status_code=400, detail="Please provide a video URL or upload an MP4 file.")

    import tempfile
    from video_dubber import run_dub_video

    tmp_upload_path = None
    try:
        if file and file.filename:
            suffix = Path(file.filename).suffix or ".mp4"
            with tempfile.NamedTemporaryFile(delete=False, suffix=suffix, prefix="dub_up_") as tf:
                shutil.copyfileobj(file.file, tf)
                tmp_upload_path = Path(tf.name)

        result_data = run_dub_video(
            source_url=source_url or None,
            local_video_path=tmp_upload_path,
            crop_watermarks=crop_watermarks,
        )
    except Exception as e:
        logger.error(f"Video dubbing failed: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"Video dubbing failed: {e}")
    finally:
        if tmp_upload_path and tmp_upload_path.exists():
            try:
                tmp_upload_path.unlink()
            except OSError:
                pass

    out_path = Path(result_data["video_path"])
    video_url = f"{API_BASE_URL}/static/outputs/{out_path.name}"

    now_ts = time.time()
    new_post = {
        "id": f"dub_{page_id}_{int(now_ts)}_{uuid.uuid4().hex[:6]}",
        "page_id": page_id,
        "page_name": page_info["name"],
        "icon": page_info["icon"],
        "color": page_info["color"],
        "media_type": "video",
        "caption": result_data.get("caption", ""),
        "first_comment": result_data.get("first_comment", ""),
        "image_url": "",
        "video_url": video_url,
        "duration_sec": result_data.get("duration_sec", 0),
        "photos_used": result_data.get("segments_count", 0),
        "local_source_image": "",
        "source_title": result_data.get("source_title", "Sinhala Dubbed Reel"),
        "source_url": source_url,
        "created_ts": now_ts,
        "created_at": time.strftime("%Y-%m-%d %I:%M:%S %p"),
        "status": "ready_to_schedule",
    }

    history = load_posts_history()
    history.insert(0, new_post)
    save_posts_history(history)

    logger.info(f"Dubbed VIDEO REEL generated for [{page_id}] -> {video_url}")
    return new_post


