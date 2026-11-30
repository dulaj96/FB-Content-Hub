"""
Official Production Designer for Uni Gang LK.
Features:
- Primary Sinhala Typography: Yaldevi (Condensed, Bold, Modern Display)
- Primary English & Branding Typography: Dosis (Rounded, Modern, Aesthetic)
- Canvas: 1024x1024 (1:1 Square) Studio Format
- Top 65% Visual with Floating Official "Uni Gang LK" Logo
- Category Pill Badge (e.g. CAMPUS HACK, SCHOLARSHIP, TECH UPDATE)
- Color-accented key phrases
- Source attribution bar
- Branded precision footer:
  ─── Uni Gang LK  |  Sri Lankan Campus & Tech Community ───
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

from src.config import config, OUTPUT_DIR, ASSETS_DIR

CANVAS_WIDTH = 1024
CANVAS_HEIGHT = 1024

LOGO_PATH = ASSETS_DIR / "logo.png"

def find_browser_executable() -> Optional[str]:
    candidates = [
        # Linux / GitHub Actions runner paths
        shutil.which("google-chrome"),
        shutil.which("google-chrome-stable"),
        shutil.which("chromium"),
        shutil.which("chromium-browser"),
        "/usr/bin/google-chrome",
        "/usr/bin/google-chrome-stable",
        "/usr/bin/chromium",
        "/usr/bin/chromium-browser",
        # Windows paths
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

def get_logo_b64() -> str:
    if LOGO_PATH.exists():
        with open(LOGO_PATH, "rb") as f:
            return f"data:image/png;base64,{base64.b64encode(f.read()).decode('utf-8')}"
    return ""

def render_unigang_post_card(
    hero_img_path_or_url: str,
    badge_text: str = "CAMPUS HACK 🎓",
    line_1: str = "Campus ඉන්න ගමන් නොමිලේම ගන්න",
    line_2_part1: str = "පුළුවන් වටිනා ",
    line_2_highlight: str = "Google Certificates 5ක්",
    line_3: str = "මෙන්න apply කරන විදිහ",
    source_name: str = "Grow with Google",
    badge_color: str = "#005ad9",
    output_filename: str = "unigang_yaldevi_official.png"
) -> Path:
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    out_path = OUTPUT_DIR / output_filename

    logo_b64 = get_logo_b64()

    hero_b64 = "data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNk+M9QDwADhgGAWjR9awAAAABJRU5ErkJggg=="
    if os.path.exists(hero_img_path_or_url):
        with open(hero_img_path_or_url, "rb") as f:
            hero_b64 = f"data:image/png;base64,{base64.b64encode(f.read()).decode('utf-8')}"
    elif hero_img_path_or_url.startswith("http"):
        try:
            r = requests.get(hero_img_path_or_url, timeout=15, headers={"User-Agent": "Mozilla/5.0"})
            if r.status_code == 200:
                ct = r.headers.get("Content-Type", "image/jpeg")
                b64_str = base64.b64encode(r.content).decode("utf-8")
                hero_b64 = f"data:{ct};base64,{b64_str}"
        except Exception:
            pass

    html = f"""<!DOCTYPE html>
<html lang="si">
<head>
<meta charset="UTF-8">
<style>
  @import url('https://fonts.googleapis.com/css2?family=Dosis:wght@700;800;900&family=Yaldevi:wght@600;700;800&display=swap');

  * {{
    box-sizing: border-box;
    margin: 0;
    padding: 0;
  }}

  body {{
    width: {CANVAS_WIDTH}px;
    height: {CANVAS_HEIGHT}px;
    background-color: #ffffff;
    font-family: 'Yaldevi', sans-serif;
    overflow: hidden;
    position: relative;
    display: flex;
    flex-direction: column;
  }}

  /* Top 65% Visual Area */
  .visual-wrapper {{
    position: relative;
    width: 100%;
    height: 655px;
    background: #f8fafc;
    overflow: hidden;
  }}
  .visual-img {{
    width: 100%;
    height: 100%;
    object-fit: cover;
    object-position: center 25%;
    display: block;
  }}

  /* Floating Official Logo Badge */
  .logo-floating {{
    position: absolute;
    top: 25px;
    left: 28px;
    background: rgba(255, 255, 255, 0.94);
    backdrop-filter: blur(12px);
    border: 1.5px solid rgba(226, 232, 240, 0.9);
    padding: 7px 18px;
    border-radius: 18px;
    box-shadow: 0 10px 25px rgba(0, 0, 0, 0.16);
    display: flex;
    align-items: center;
    justify-content: center;
    z-index: 10;
  }}
  .logo-img {{
    height: 48px;
    width: auto;
    display: block;
    object-fit: contain;
  }}

  /* Bottom Content Area */
  .content-bottom {{
    position: relative;
    width: 100%;
    height: 369px;
    background: #ffffff;
    display: flex;
    flex-direction: column;
    align-items: center;
    justify-content: flex-start;
    padding: 0 40px 22px 40px;
    text-align: center;
  }}

  /* Category Badge */
  .badge-pill {{
    background-color: {badge_color};
    color: #ffffff;
    font-family: 'Dosis', sans-serif;
    font-size: 21px;
    font-weight: 800;
    letter-spacing: 2px;
    padding: 6px 36px;
    border-radius: 6px;
    text-transform: uppercase;
    display: inline-block;
    margin-top: 5px;
    margin-bottom: 12px;
    box-shadow: 0 4px 12px rgba(0, 0, 0, 0.12);
  }}

  /* Headline using Yaldevi (Condensed Modern) */
  .headline-group {{
    display: flex;
    flex-direction: column;
    align-items: center;
    justify-content: center;
    margin-bottom: 12px;
  }}
  .headline-row {{
    color: #03142e;
    font-size: 45px;
    font-weight: 800;
    line-height: 1.25;
    letter-spacing: -0.2px;
  }}
  .hl-color {{
    color: {badge_color};
  }}

  /* Source with Dosis font */
  .source-bar {{
    font-family: 'Dosis', sans-serif;
    font-size: 21px;
    font-weight: 700;
    margin-bottom: 16px;
    display: flex;
    align-items: center;
    gap: 6px;
  }}
  .source-lbl {{
    color: {badge_color};
    font-weight: 800;
  }}
  .source-name {{
    color: #03142e;
    font-weight: 800;
  }}

  /* Bottom Footer with Dosis font */
  .footer-row {{
    width: 100%;
    display: flex;
    align-items: center;
    justify-content: center;
    gap: 16px;
    margin-top: auto;
  }}
  .line-left, .line-right {{
    flex: 1;
    height: 2px;
    background-color: {badge_color};
    opacity: 0.9;
  }}
  .brand-text {{
    color: {badge_color};
    font-family: 'Dosis', sans-serif;
    font-size: 24px;
    font-weight: 900;
    letter-spacing: 1px;
  }}
  .sep-char {{
    color: #94a3b8;
    font-size: 20px;
    margin: 0 4px;
  }}
  .tagline-text {{
    color: #475569;
    font-family: 'Dosis', sans-serif;
    font-size: 20px;
    font-weight: 700;
  }}
</style>
</head>
<body>
  <div class="visual-wrapper">
    <div class="logo-floating">
      <img class="logo-img" src="{logo_b64}" alt="Uni Gang LK Logo" />
    </div>
    <img class="visual-img" src="{hero_b64}" />
  </div>

  <div class="content-bottom">
    <div class="badge-pill">{badge_text}</div>
    <div class="headline-group">
      <div class="headline-row">{line_1}</div>
      <div class="headline-row">{line_2_part1}<span class="hl-color">{line_2_highlight}</span></div>
      <div class="headline-row">{line_3}</div>
    </div>
    <div class="source-bar">
      <span class="source-lbl">Source :</span>
      <span class="source-name">{source_name}</span>
    </div>

    <div class="footer-row">
      <div class="line-left"></div>
      <span class="brand-text">Uni Gang LK</span>
      <span class="sep-char">|</span>
      <span class="tagline-text">Sri Lankan Campus & Tech Community</span>
      <div class="line-right"></div>
    </div>
  </div>
</body>
</html>"""

    browser_bin = find_browser_executable()
    if not browser_bin:
        # Fallback if no browser binary found
        canvas = Image.new("RGBA", (CANVAS_WIDTH, CANVAS_HEIGHT), (255, 255, 255, 255))
        canvas.save(out_path)
        return out_path

    with tempfile.NamedTemporaryFile(suffix=".html", mode="w", encoding="utf-8", delete=False) as tf:
        tf.write(html)
        temp_html_path = tf.name

    try:
        file_url = "file:///" + temp_html_path.replace("\\", "/")
        cmd = [
            browser_bin,
            "--headless=new",
            "--disable-gpu",
            "--no-sandbox",
            "--disable-dev-shm-usage",
            "--hide-scrollbars",
            f"--window-size={CANVAS_WIDTH},{CANVAS_HEIGHT}",
            f"--screenshot={out_path.resolve()}",
            file_url,
        ]
        subprocess.run(cmd, capture_output=True, text=True, timeout=25)
    finally:
        try:
            os.remove(temp_html_path)
        except OSError:
            pass

    return out_path
