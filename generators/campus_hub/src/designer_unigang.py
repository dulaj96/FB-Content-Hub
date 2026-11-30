"""
Uni Gang SL Template Designer.
Faithfully replicates the clean, professional, high-authority Tech/Campus news style:
- Clean light / subtle gradient background with dot grid & accent curves
- 3D Tech Visual / Mockup in center
- Category pill badge (e.g. NEWS / OPPORTUNITY / TECH)
- Bold, high-contrast Sinhala headline with color-accented keywords
- Source attribution (e.g. Source: FreeCodeCamp.org)
- Bottom branded footer bar: Uni Gang SL | Student & Tech Community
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
CANVAS_HEIGHT = 1080  # Square 1:1 format as in Lakshan Weerasinghe references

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

def render_unigang_card(
    headline: str,
    highlight_word: str,
    category_badge: str = "NEWS",
    source_name: str = "Uni Gang News",
    hero_image_url: Optional[str] = None,
    output_filename: str = "unigang_card.png"
) -> Path:
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    out_path = OUTPUT_DIR / output_filename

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

    # Process headline to highlight the chosen keyword in bright blue or orange/red
    if highlight_word and highlight_word in headline:
        styled_headline = headline.replace(
            highlight_word,
            f"<span class='highlight'>{highlight_word}</span>"
        )
    else:
        styled_headline = headline

    browser_bin = find_browser_executable()
    if not browser_bin:
        canvas = Image.new("RGBA", (CANVAS_WIDTH, CANVAS_HEIGHT), (255, 255, 255, 255))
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
    background: #ffffff;
    font-family: 'Nirmala UI', sans-serif;
    overflow: hidden;
    position: relative;
    display: flex;
    flex-direction: column;
    justify-content: space-between;
  }}

  /* Subtle background grid & curves */
  .bg-grid {{
    position: absolute;
    top: 25px;
    right: 35px;
    display: grid;
    grid-template-columns: repeat(5, 8px);
    grid-gap: 12px;
    z-index: 1;
  }}
  .bg-grid span {{
    width: 8px;
    height: 8px;
    background-color: #3b82f6;
    border-radius: 50%;
    opacity: 0.75;
  }}

  /* Top Section: Visual / Mockup */
  .visual-wrapper {{
    position: relative;
    width: 100%;
    height: 640px;
    display: flex;
    align-items: center;
    justify-content: center;
    padding: 20px 40px 0 40px;
    z-index: 2;
  }}
  .hero-img {{
    max-width: 90%;
    max-height: 580px;
    object-fit: contain;
    border-radius: 18px;
    filter: drop-shadow(0 20px 30px rgba(0, 0, 0, 0.12));
  }}

  /* Bottom Content Area */
  .content-container {{
    position: relative;
    width: 100%;
    padding: 0 45px 30px 45px;
    text-align: center;
    display: flex;
    flex-direction: column;
    align-items: center;
    z-index: 3;
  }}

  /* Category Badge */
  .badge-category {{
    background-color: #0284c7;
    color: #ffffff;
    font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
    font-size: 19px;
    font-weight: 800;
    letter-spacing: 2.5px;
    padding: 6px 26px;
    border-radius: 6px;
    display: inline-block;
    margin-bottom: 18px;
    text-transform: uppercase;
  }}

  /* Headline */
  .main-headline {{
    font-size: 42px;
    font-weight: 800;
    line-height: 1.32;
    color: #0f172a;
    max-width: 980px;
    margin-bottom: 15px;
    text-wrap: balance;
  }}
  .highlight {{
    color: #0284c7;
  }}

  /* Source */
  .source-tag {{
    font-size: 20px;
    font-weight: 600;
    color: #0284c7;
    margin-bottom: 22px;
    font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
  }}
  .source-label {{
    color: #ef4444;
    font-weight: 700;
  }}

  /* Footer Bar */
  .footer-bar {{
    width: 100%;
    display: flex;
    align-items: center;
    justify-content: center;
    position: relative;
    padding-top: 14px;
    border-top: 1.5px solid #e2e8f0;
  }}
  .footer-brand {{
    color: #0284c7;
    font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
    font-size: 20px;
    font-weight: 800;
    letter-spacing: 0.5px;
  }}
  .footer-divider {{
    margin: 0 16px;
    color: #94a3b8;
    font-size: 20px;
  }}
  .footer-tagline {{
    color: #475569;
    font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
    font-size: 19px;
    font-weight: 600;
  }}
</style>
</head>
<body>
  <!-- Background Grid Dots -->
  <div class="bg-grid">
    <span></span><span></span><span></span><span></span><span></span>
    <span></span><span></span><span></span><span></span><span></span>
    <span></span><span></span><span></span><span></span><span></span>
  </div>

  <!-- Hero Visual -->
  <div class="visual-wrapper">
    <img class="hero-img" src="{hero_b64}" alt="Tech Visual" />
  </div>

  <!-- Bottom Details -->
  <div class="content-container">
    <div class="badge-category">{category_badge}</div>
    <div class="main-headline">{styled_headline}</div>
    <div class="source-tag"><span class="source-label">Source :</span> {source_name}</div>
    
    <!-- Footer -->
    <div class="footer-bar">
      <span class="footer-brand">Uni Gang SL</span>
      <span class="footer-divider">|</span>
      <span class="footer-tagline">Sri Lankan Campus & Tech Community</span>
    </div>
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
