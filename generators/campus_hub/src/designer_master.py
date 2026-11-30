"""
Master Graphic Engine for Uni Gang SL.
Replicates the exact dual-style templates from the reference images:

Template 1: Modern Tech Split (Gemini / Java style)
- Top 60%: Full 3D Tech Visual with glossy reflection & smooth gradient fade
- Center: Solid Pill Badge (e.g. NEWS / UPDATE) with soft glow
- Middle: Bold High-contrast Sinhala typography with color-highlighted keyword (Red/Orange or Blue)
- Meta: Source : domain.com with red/blue label
- Bottom: Slim footer line with Brand & Tagline:
  ─── Uni Gang SL  |  Sri Lankan Campus & Tech Community ───

Template 2: App & Feature Showcase (Google Maps style)
- Top: Category Pill + Bold Headline on clean white background with blue road curve
- Center: High-res Product Mockup / Dashboard screen floating
- Bottom: Floating White Capsule Pill:
  [ Uni Gang SL  |  Sri Lankan Campus & Tech Community ]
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
CANVAS_HEIGHT = 1080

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

def render_template_1(
    hero_img_path: str,
    badge_text: str,
    badge_color: str, # "blue" or "orange"
    headline_html: str,
    source_url: str,
    output_filename: str = "unigang_template_1.png"
) -> Path:
    """Template 1: 3D Visual on top, text at bottom (Java / Gemini style)."""
    out_path = OUTPUT_DIR / output_filename
    
    with open(hero_img_path, "rb") as f:
        hero_b64 = f"data:image/png;base64,{base64.b64encode(f.read()).decode('utf-8')}"

    badge_bg = "#005ad9" if badge_color == "blue" else "#d83800"
    source_label_col = "#d83800" if badge_color == "orange" else "#005ad9"
    source_val_col = "#005ad9" if badge_color == "orange" else "#005ad9"
    line_col = "#d83800" if badge_color == "orange" else "#005ad9"

    html = f"""<!DOCTYPE html>
<html lang="si">
<head>
<meta charset="UTF-8">
<style>
  @import url('https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@600;700;800;900&family=Noto+Sans+Sinhala:wght@700;800;900&display=swap');

  * {{
    box-sizing: border-box;
    margin: 0;
    padding: 0;
  }}

  body {{
    width: {CANVAS_WIDTH}px;
    height: {CANVAS_HEIGHT}px;
    background-color: #ffffff;
    font-family: 'Noto Sans Sinhala', 'Nirmala UI', sans-serif;
    overflow: hidden;
    position: relative;
    display: flex;
    flex-direction: column;
  }}

  /* Top 3D Scene */
  .visual-container {{
    position: relative;
    width: 100%;
    height: 645px;
    overflow: hidden;
    background: #f1f5f9;
  }}
  .visual-img {{
    width: 100%;
    height: 100%;
    object-fit: cover;
    object-position: center top;
    display: block;
  }}
  .fade-overlay {{
    position: absolute;
    bottom: 0;
    left: 0;
    width: 100%;
    height: 140px;
    background: linear-gradient(to bottom, rgba(255,255,255,0) 0%, rgba(255,255,255,0.7) 45%, #ffffff 100%);
  }}

  /* Bottom Content Area */
  .bottom-area {{
    position: relative;
    width: 100%;
    flex: 1;
    display: flex;
    flex-direction: column;
    align-items: center;
    justify-content: space-between;
    padding: 10px 50px 30px 50px;
    text-align: center;
    background: #ffffff;
  }}

  /* News Badge */
  .badge {{
    background-color: {badge_bg};
    color: #ffffff;
    font-family: 'Plus Jakarta Sans', sans-serif;
    font-size: 21px;
    font-weight: 800;
    letter-spacing: 2.5px;
    padding: 7px 34px;
    border-radius: 6px;
    text-transform: uppercase;
    display: inline-block;
    box-shadow: 0 4px 12px rgba(0, 0, 0, 0.15);
  }}

  /* Headline */
  .headline {{
    color: #02122c;
    font-size: 42px;
    font-weight: 900;
    line-height: 1.34;
    max-width: 980px;
    margin: 8px 0 10px 0;
    letter-spacing: -0.3px;
  }}
  .hl-blue {{ color: #005ad9; }}
  .hl-orange {{ color: #d83800; }}

  /* Source */
  .source {{
    font-family: 'Plus Jakarta Sans', sans-serif;
    font-size: 20px;
    margin-bottom: 12px;
  }}
  .source-lbl {{
    color: {source_label_col};
    font-weight: 700;
  }}
  .source-val {{
    color: #02122c;
    font-weight: 700;
  }}

  /* Minimal Footer Line */
  .footer-line-wrapper {{
    width: 100%;
    display: flex;
    align-items: center;
    justify-content: center;
    gap: 16px;
  }}
  .f-line {{
    flex: 1;
    height: 2px;
    background-color: {line_col};
    opacity: 0.85;
  }}
  .f-brand {{
    color: {line_col};
    font-family: 'Plus Jakarta Sans', sans-serif;
    font-size: 20px;
    font-weight: 800;
    letter-spacing: 0.5px;
  }}
  .f-sep {{
    color: #94a3b8;
    font-size: 19px;
  }}
  .f-tag {{
    color: #475569;
    font-family: 'Plus Jakarta Sans', sans-serif;
    font-size: 18px;
    font-weight: 600;
  }}
</style>
</head>
<body>
  <div class="visual-container">
    <img class="visual-img" src="{hero_b64}" />
    <div class="fade-overlay"></div>
  </div>

  <div class="bottom-area">
    <div class="badge">{badge_text}</div>
    <div class="headline">{headline_html}</div>
    <div class="source"><span class="source-lbl">Source :</span> <span class="source-val">{source_url}</span></div>
    <div class="footer-line-wrapper">
      <div class="f-line"></div>
      <span class="f-brand">Uni Gang SL</span>
      <span class="f-sep">|</span>
      <span class="f-tag">Sri Lankan Campus & Tech Community</span>
      <div class="f-line"></div>
    </div>
  </div>
</body>
</html>"""

    browser_bin = find_browser_executable()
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
        subprocess.run(cmd, capture_output=True, text=True, timeout=20)
    finally:
        try:
            os.remove(temp_html_path)
        except OSError:
            pass

    return out_path

