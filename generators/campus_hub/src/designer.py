"""
Campus & Student Opportunity Image Card Designer.
Renders high-engagement 1080x1350 (4:5 portrait) educational cards.
Uses Chromium Headless for 100% accurate Nirmala UI Sinhala typography rendering.
"""
import base64
import os
import shutil
import subprocess
import tempfile
from pathlib import Path
from typing import Dict, Any, Optional
import requests
from PIL import Image

from src.config import config, OUTPUT_DIR

CANVAS_WIDTH = 1080
CANVAS_HEIGHT = 1350

def find_browser_executable() -> Optional[str]:
    candidates = [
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

def render_campus_card(post_data: Dict[str, Any], hero_image_url: Optional[str] = None, output_filename: str = "campus_card.png") -> Path:
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    out_path = OUTPUT_DIR / output_filename

    card_title = post_data.get("card_title", "Campus & Career Opportunity")
    bullets = post_data.get("card_bullets", [])
    bullets_html = "".join([f"<li><span class='bullet-icon'>✦</span><span>{b}</span></li>" for b in bullets])

    hero_b64 = "data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNk+M9QDwADhgGAWjR9awAAAABJRU5ErkJggg=="
    if hero_image_url:
        headers = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"}
        try:
            r = requests.get(hero_image_url, timeout=15, headers=headers)
            if r.status_code == 200 and len(r.content) > 1000:
                ct = r.headers.get("Content-Type", "image/jpeg")
                b64_str = base64.b64encode(r.content).decode("utf-8")
                hero_b64 = f"data:{ct};base64,{b64_str}"
        except Exception:
            pass

    browser_bin = find_browser_executable()
    if not browser_bin:
        # Fallback to simple Pillow canvas
        canvas = Image.new("RGBA", (CANVAS_WIDTH, CANVAS_HEIGHT), (15, 23, 42, 255))
        canvas.save(out_path)
        return out_path

    html = f"""<!DOCTYPE html>
<html lang="si">
<head>
<meta charset="UTF-8">
<style>
  * {{
    box-sizing: border-box;
    margin: 0;
    padding: 0;
  }}
  body {{
    width: {CANVAS_WIDTH}px;
    height: {CANVAS_HEIGHT}px;
    background: radial-gradient(circle at 80% 20%, #1e1b4b 0%, #0f172a 60%, #020617 100%);
    font-family: 'Nirmala UI', sans-serif;
    color: #ffffff;
    overflow: hidden;
    position: relative;
    padding: 40px;
    display: flex;
    flex-direction: column;
    justify-content: space-between;
  }}

  /* Top Badge Bar */
  .top-bar {{
    display: flex;
    justify-content: space-between;
    align-items: center;
  }}
  .badge {{
    background: linear-space;
    background: #2563eb;
    color: #ffffff;
    padding: 10px 24px;
    border-radius: 999px;
    font-size: 22px;
    font-weight: 800;
    letter-spacing: 1px;
    display: inline-flex;
    align-items: center;
    gap: 10px;
    box-shadow: 0 4px 15px rgba(37, 99, 235, 0.4);
  }}
  .brand-tag {{
    font-size: 24px;
    color: #94a3b8;
    font-weight: 600;
    letter-spacing: 0.5px;
  }}

  /* Hero Image Box */
  .hero-box {{
    width: 100%;
    height: 520px;
    border-radius: 28px;
    overflow: hidden;
    border: 3px solid rgba(59, 130, 246, 0.4);
    box-shadow: 0 20px 40px rgba(0,0,0,0.6);
    position: relative;
    background: #1e293b;
    margin: 20px 0;
  }}
  .hero-img {{
    width: 100%;
    height: 100%;
    object-fit: cover;
    display: block;
  }}

  /* Content Box */
  .content-card {{
    background: rgba(30, 41, 59, 0.75);
    border: 1px solid rgba(255, 255, 255, 0.1);
    backdrop-filter: blur(16px);
    border-radius: 28px;
    padding: 35px 40px;
    box-shadow: 0 15px 35px rgba(0,0,0,0.4);
  }}
  .title {{
    font-size: 44px;
    font-weight: 800;
    line-height: 1.3;
    color: #fde047;
    margin-bottom: 25px;
    text-shadow: 0 2px 10px rgba(0,0,0,0.8);
  }}
  .bullet-list {{
    list-style: none;
    display: flex;
    flex-direction: column;
    gap: 16px;
  }}
  .bullet-list li {{
    display: flex;
    align-items: flex-start;
    gap: 14px;
    font-size: 29px;
    font-weight: 600;
    color: #f1f5f9;
    line-height: 1.35;
  }}
  .bullet-icon {{
    color: #38bdf8;
    font-size: 26px;
    flex-shrink: 0;
    margin-top: 2px;
  }}

  /* Footer */
  .footer {{
    display: flex;
    justify-content: space-between;
    align-items: center;
    padding: 10px 15px 0 15px;
  }}
  .cta-pill {{
    background: #f59e0b;
    color: #000;
    font-weight: 800;
    font-size: 22px;
    padding: 12px 28px;
    border-radius: 999px;
    display: flex;
    align-items: center;
    gap: 8px;
    box-shadow: 0 4px 15px rgba(245, 158, 11, 0.4);
  }}
  .footer-sub {{
    color: #64748b;
    font-size: 20px;
    font-weight: 500;
  }}
</style>
</head>
<body>
  <div class="top-bar">
    <div class="badge">🎓 STUDENT OPPORTUNITY</div>
    <div class="brand-tag">@CampusLifeLK</div>
  </div>

  <div class="hero-box">
    <img class="hero-img" src="{hero_b64}" alt="Opportunity Photo" />
  </div>

  <div class="content-card">
    <div class="title">{card_title}</div>
    <ul class="bullet-list">
      {bullets_html}
    </ul>
  </div>

  <div class="footer">
    <div class="cta-pill">
      <span>READ FIRST COMMENT</span>
      <span>👇</span>
    </div>
    <div class="footer-sub">Share with Campus Friends ❤️</div>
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
            "--disable-gpu",
            "--hide-scrollbars",
            f"--window-size={CANVAS_WIDTH},{CANVAS_HEIGHT}",
            f"--screenshot={out_path.resolve()}",
            file_url,
        ]
        res = subprocess.run(cmd, capture_output=True, text=True, timeout=20)
        if res.returncode == 0 and out_path.exists():
            return out_path
    finally:
        try:
            os.remove(temp_html_path)
        except OSError:
            pass

    return out_path
