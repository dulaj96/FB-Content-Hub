"""
Sinhala Graphic Card Generator (Kazzai Style).
Renders 1080x1350 vertical high-engagement portrait cards with:
- Top 65%: Real story hero photo with sharp red border
- Bottom 35%: Clean dark background + Nirmala UI Sinhala typography + READ CAPTION pill

Uses Chromium Headless for 100% accurate Nirmala UI Sinhala text shaping.
"""
import base64
import io
import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile
from typing import Optional
import requests
from PIL import Image

from src.config import FONTS_DIR, OUTPUT_DIR, config
from src.logger import logger
from src.writer import SinhalaStory

CANVAS_WIDTH = 1080
CANVAS_HEIGHT = 1350

def find_browser_executable() -> Optional[str]:
    candidates = [
        # Linux (GitHub Actions Runner):
        "/usr/bin/google-chrome",
        "/usr/bin/google-chrome-stable",
        "/usr/bin/chromium-browser",
        "/usr/bin/chromium",
        shutil.which("google-chrome"),
        shutil.which("google-chrome-stable"),
        shutil.which("chromium"),
        shutil.which("chromium-browser"),
        # Windows:
        r"C:\Program Files\Google\Chrome\Application\chrome.exe",
        r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
        r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
        r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
        shutil.which("chrome"),
        shutil.which("msedge"),
    ]
    for c in candidates:
        if c and os.path.exists(c):
            return c
    return None

def render_with_browser(story: SinhalaStory, hero_url_or_b64: str, out_path: Path) -> bool:
    browser_bin = find_browser_executable()
    if not browser_bin:
        logger.warning("No Chrome or Edge browser found for Sinhala rendering.")
        return False

    handle = config.brand.get("handle", "@LankanDiary")

    # Clean headlines: remove any dotted circles, isolated combining marks, or foreign scripts
    def clean_sinhala_headline(text: str) -> str:
        if not text:
            return ""
        # Remove dotted circles and orphan diacritics
        text = text.replace("\u25cc", "").replace("◌", "")
        # Remove Hebrew/Arabic/Devanagari/Tamil scripts
        text = re.sub(r"[\u0590-\u05FF\u0600-\u06FF\u0900-\u0D7F]", lambda m: "" if ord(m.group(0)) < 0x0D80 else m.group(0), text)
        # Fix known corrupted words
        text = text.replace("විලෛයාඩුර", "ක්‍රීඩා කරන").replace("විලෛයාටු", "ක්‍රීඩාව")
        text = text.replace("ටී ෂාට්", "ටී-ෂර්ට්").replace("ටී ෂර්ට්", "ටී-ෂර්ට්").replace("ෂාට්", "ටී-ෂර්ට්")
        return text.strip()

    y_headline = clean_sinhala_headline(story.card_headline_yellow)
    w_headline = clean_sinhala_headline(story.card_headline_white)

    # Embed Nirmala-Bold directly into HTML via base64 for 100% OS consistency (Windows & Linux)
    nirmala_b64 = ""
    nirmala_path = FONTS_DIR / "Nirmala-Bold.ttf"
    if nirmala_path.exists():
        try:
            with open(nirmala_path, "rb") as f:
                nirmala_b64 = base64.b64encode(f.read()).decode("utf-8")
        except Exception as e:
            logger.warning(f"Could not base64 embed Nirmala font: {e}")

    font_face_css = ""
    if nirmala_b64:
        font_face_css = f"""
  @font-face {{
    font-family: 'NirmalaExact';
    src: url('data:font/truetype;charset=utf-8;base64,{nirmala_b64}') format('truetype');
    font-weight: 700;
    font-style: normal;
  }}
"""

    html = f"""<!DOCTYPE html>
<html lang="si">
<head>
<meta charset="UTF-8">
<style>
  {font_face_css}
  * {{
    box-sizing: border-box;
    margin: 0;
    padding: 0;
    user-select: none;
  }}

  body {{
    width: {CANVAS_WIDTH}px;
    height: {CANVAS_HEIGHT}px;
    background-color: #06090f;
    font-family: 'NirmalaExact', 'Nirmala UI', sans-serif;
    overflow: hidden;
    position: relative;
  }}

  /* Top Photo Frame */
  .hero-container {{
    position: absolute;
    top: 15px;
    left: 15px;
    width: {CANVAS_WIDTH - 30}px;
    height: 800px;
    border: 4px solid rgba(220, 38, 38, 0.9);
    overflow: hidden;
    background: #111;
  }}

  .hero-img {{
    width: 100%;
    height: 100%;
    object-fit: cover;
    object-position: center top;
    display: block;
  }}

  /* Bottom Content Area: Flex container preventing any overlap */
  .content-area {{
    position: absolute;
    top: 830px;
    bottom: 95px;
    left: 50px;
    right: 50px;
    display: flex;
    flex-direction: column;
    justify-content: center;
    overflow: hidden;
  }}

  .headline-yellow {{
    color: #FACC15;
    font-size: 44px;
    font-weight: 700;
    line-height: 1.3;
    margin-bottom: 8px;
    text-shadow: 0 3px 8px rgba(0, 0, 0, 0.95);
  }}

  .headline-white {{
    color: #FFFFFF;
    font-size: 42px;
    font-weight: 700;
    line-height: 1.3;
    text-shadow: 0 3px 8px rgba(0, 0, 0, 0.95);
  }}

  /* Footer Row */
  .footer-row {{
    position: absolute;
    bottom: 30px;
    left: 50px;
    right: 50px;
    display: flex;
    justify-content: space-between;
    align-items: center;
    height: 50px;
  }}

  .pill-badge {{
    background: #0284c7;
    color: #ffffff;
    font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Arial, sans-serif;
    font-size: 19px;
    font-weight: 800;
    letter-spacing: 1.5px;
    padding: 10px 22px;
    border-radius: 8px;
    display: inline-flex;
    align-items: center;
    gap: 8px;
  }}

  .brand-handle {{
    color: #9ca3af;
    font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Arial, sans-serif;
    font-size: 22px;
    font-weight: 600;
  }}
</style>
</head>
<body>
  <div class="hero-container">
    <img class="hero-img" src="{hero_url_or_b64}" alt="Story Visual" />
  </div>

  <div class="content-area">
    <div class="headline-yellow">{y_headline}</div>
    <div class="headline-white">{w_headline}</div>
  </div>

  <div class="footer-row">
    <div class="pill-badge">
      <span>READ CAPTION</span>
      <span>🔺</span>
    </div>
    <div class="brand-handle">{handle}</div>
  </div>
</body>
</html>"""

    with tempfile.NamedTemporaryFile(suffix=".html", mode="w", encoding="utf-8", delete=False) as tf:
        tf.write(html)
        temp_html_path = tf.name

    try:
        file_url = "file:///" + temp_html_path.replace("\\", "/")
        cmd = [
            browser_bin,
            "--headless=new",
            "--no-sandbox",
            "--disable-setuid-sandbox",
            "--disable-dev-shm-usage",
            "--disable-gpu",
            "--hide-scrollbars",
            f"--window-size={CANVAS_WIDTH},{CANVAS_HEIGHT}",
            f"--screenshot={out_path.resolve()}",
            file_url,
        ]
        res = subprocess.run(cmd, capture_output=True, text=True, timeout=20)
        if res.returncode == 0 and out_path.exists() and out_path.stat().st_size > 1000:
            logger.info("Successfully rendered original Nirmala UI Sinhala card!")
            return True
        logger.warning(f"Browser screenshot failed: {res.stderr}")
        return False
    except Exception as e:
        logger.warning(f"Browser rendering exception: {e}")
        return False
    finally:
        try:
            os.remove(temp_html_path)
        except OSError:
            pass

def render_sinhala_card(story: SinhalaStory, output_filename: str = "sinhala_card.png") -> Path:
    logger.info("Rendering Kazzai-style Sinhala Graphic Card...")
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    out_path = OUTPUT_DIR / output_filename

    hero_b64 = "data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNk+M9QDwADhgGAWjR9awAAAABJRU5ErkJggg=="
    if story.image_url:
        headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
            "Accept": "image/avif,image/webp,image/apng,image/svg+xml,image/*,*/*;q=0.8",
        }
        for attempt in range(3):
            try:
                r = requests.get(story.image_url, timeout=25, headers=headers)
                if r.status_code == 200 and len(r.content) > 1000:
                    ct = r.headers.get("Content-Type", "image/jpeg")
                    if "image" not in ct:
                        ct = "image/jpeg"
                    b64_str = base64.b64encode(r.content).decode("utf-8")
                    hero_b64 = f"data:{ct};base64,{b64_str}"
                    logger.info(f"Successfully downloaded story hero image ({len(r.content)} bytes, {ct})")
                    break
            except Exception as e:
                logger.warning(f"Attempt {attempt+1} downloading hero image failed: {e}")

    rendered = render_with_browser(story, hero_b64, out_path)
    if rendered:
        # Verify rendered card is not pitch-black (must have variance and non-trivial size)
        try:
            im_check = Image.open(out_path)
            extrema = im_check.getextrema()
            # If all channels have no variance (e.g. min == max), it's blank/black
            is_blank = all(channel[0] == channel[1] for channel in extrema[:3])
            if not is_blank:
                return out_path
            logger.warning("Browser rendered a blank card! Falling back to direct Pillow composite...")
        except Exception as e:
            logger.warning(f"Image verification exception: {e}")

    logger.warning("Rendering with Pillow direct composite fallback...")
    canvas = Image.new("RGB", (CANVAS_WIDTH, CANVAS_HEIGHT), (6, 9, 15))
    if story.image_url:
        try:
            r = requests.get(story.image_url, timeout=15, headers={"User-Agent": "Mozilla/5.0"})
            if r.status_code == 200:
                hero = Image.open(io.BytesIO(r.content)).convert("RGB")
                hero = hero.resize((CANVAS_WIDTH - 30, 800), Image.Resampling.LANCZOS)
                canvas.paste(hero, (15, 15))
        except Exception as e:
            logger.warning(f"Failed to paste fallback image: {e}")
    canvas.save(out_path)
    return out_path
