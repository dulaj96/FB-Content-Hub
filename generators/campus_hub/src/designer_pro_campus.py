"""
Uni Gang SL - Studio Editorial / Premium Campus Edition.
Combines:
1. Youth / Campus excitement (relatable student visuals, friendly Sinhala, value points)
2. High-end Silicon Valley / Harvard Student Media aesthetic:
   - Ultra-clean aesthetic white & deep navy palette
   - Elegant rounded floating card container with soft ambient glow
   - Beautiful Sinhala typography (Noto Sans Sinhala / Nirmala UI) with tight tracking
   - Vibrant gradient accent pills (#0284c7 -> #2563eb)
   - Verified checkmark icons in translucent emerald
   - Premium brand footer capsule
"""
import base64
import os
import shutil
import subprocess
import tempfile
from pathlib import Path
from typing import Dict, Any, Optional, List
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

def render_premium_campus_card(
    hero_img_url_or_path: str,
    badge_text: str,
    headline_text: str,
    highlight_phrase: str,
    key_points: List[str],
    cta_text: str = "Apply කරන Official Link එක First Comment එකේ තියෙනවා",
    output_filename: str = "unigang_pro_campus.png"
) -> Path:
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    out_path = OUTPUT_DIR / output_filename

    hero_b64 = "data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNk+M9QDwADhgGAWjR9awAAAABJRU5ErkJggg=="
    if os.path.exists(hero_img_url_or_path):
        with open(hero_img_url_or_path, "rb") as f:
            hero_b64 = f"data:image/jpeg;base64,{base64.b64encode(f.read()).decode('utf-8')}"
    elif hero_img_url_or_path.startswith("http"):
        try:
            r = requests.get(hero_img_url_or_path, timeout=15, headers={"User-Agent": "Mozilla/5.0"})
            if r.status_code == 200:
                ct = r.headers.get("Content-Type", "image/jpeg")
                b64_str = base64.b64encode(r.content).decode("utf-8")
                hero_b64 = f"data:{ct};base64,{b64_str}"
        except Exception:
            pass

    if highlight_phrase and highlight_phrase in headline_text:
        styled_headline = headline_text.replace(
            highlight_phrase,
            f"<span class='hl-gradient'>{highlight_phrase}</span>"
        )
    else:
        styled_headline = headline_text

    points_html = "".join([
        f"""
        <div class="feature-card">
          <div class="icon-wrap">
            <svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="3" stroke-linecap="round" stroke-linejoin="round">
              <polyline points="20 6 9 17 4 12"></polyline>
            </svg>
          </div>
          <span class="feature-text">{p}</span>
        </div>
        """
        for p in key_points
    ])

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
    background: #f8fafc;
    font-family: 'Noto Sans Sinhala', 'Nirmala UI', sans-serif;
    overflow: hidden;
    position: relative;
    display: flex;
    flex-direction: column;
    justify-content: space-between;
    padding: 28px;
  }}

  /* Outer Framed Card Container with soft drop-shadow */
  .main-canvas {{
    width: 100%;
    height: 100%;
    background: #ffffff;
    border-radius: 36px;
    box-shadow: 0 25px 60px -15px rgba(15, 23, 42, 0.12), 0 0 0 1px rgba(226, 232, 240, 0.8);
    display: flex;
    flex-direction: column;
    overflow: hidden;
    position: relative;
  }}

  /* Top 52% Visual Box */
  .visual-section {{
    position: relative;
    width: 100%;
    height: 650px;
    overflow: hidden;
    background: #0f172a;
  }}
  .visual-img {{
    width: 100%;
    height: 100%;
    object-fit: cover;
    object-position: center 30%;
    display: block;
  }}
  .visual-gradient {{
    position: absolute;
    bottom: 0;
    left: 0;
    width: 100%;
    height: 160px;
    background: linear-gradient(180deg, rgba(255, 255, 255, 0) 0%, rgba(255, 255, 255, 0.85) 60%, #ffffff 100%);
  }}

  /* Top Floating Brand Header */
  .floating-header {{
    position: absolute;
    top: 26px;
    left: 30px;
    right: 30px;
    display: flex;
    justify-content: space-between;
    align-items: center;
    z-index: 10;
  }}
  .brand-pill {{
    background: rgba(15, 23, 42, 0.85);
    backdrop-filter: blur(16px);
    border: 1px solid rgba(255, 255, 255, 0.25);
    padding: 9px 24px;
    border-radius: 999px;
    font-family: 'Plus Jakarta Sans', sans-serif;
    font-size: 20px;
    font-weight: 800;
    letter-spacing: 0.5px;
    color: #ffffff;
    display: flex;
    align-items: center;
    gap: 8px;
    box-shadow: 0 10px 25px rgba(0,0,0,0.3);
  }}
  .fire-emoji {{
    color: #f59e0b;
  }}

  .category-pill {{
    background: linear-gradient(135deg, #0284c7 0%, #2563eb 100%);
    color: #ffffff;
    font-family: 'Plus Jakarta Sans', sans-serif;
    font-size: 18px;
    font-weight: 800;
    letter-spacing: 1.2px;
    padding: 9px 24px;
    border-radius: 999px;
    box-shadow: 0 6px 20px rgba(37, 99, 235, 0.35);
    text-transform: uppercase;
  }}

  /* Bottom Content Area */
  .bottom-content {{
    position: relative;
    width: 100%;
    flex: 1;
    background: #ffffff;
    padding: 5px 44px 30px 44px;
    display: flex;
    flex-direction: column;
    justify-content: space-between;
    z-index: 5;
  }}

  /* Headline */
  .headline-wrap {{
    margin-bottom: 12px;
  }}
  .headline-text {{
    font-size: 43px;
    font-weight: 900;
    line-height: 1.32;
    color: #0f172a;
    letter-spacing: -0.4px;
    text-wrap: balance;
  }}
  .hl-gradient {{
    color: #0284c7;
    background: linear-gradient(135deg, #0284c7 0%, #2563eb 100%);
    -webkit-background-clip: text;
    -webkit-text-fill-color: transparent;
  }}

  /* 3 Clean Modern Feature Cards */
  .features-grid {{
    display: flex;
    flex-direction: column;
    gap: 11px;
    margin-bottom: 20px;
  }}
  .feature-card {{
    background: #f8fafc;
    border: 1.5px solid #edf2f7;
    border-radius: 18px;
    padding: 12px 20px;
    display: flex;
    align-items: center;
    gap: 14px;
  }}
  .icon-wrap {{
    width: 32px;
    height: 32px;
    background: #dcfce7;
    color: #15803d;
    border-radius: 50%;
    display: flex;
    align-items: center;
    justify-content: center;
    flex-shrink: 0;
  }}
  .feature-text {{
    font-size: 24px;
    font-weight: 700;
    color: #1e293b;
    line-height: 1.25;
  }}

  /* Clean Footer Bar */
  .footer-row {{
    display: flex;
    align-items: center;
    justify-content: space-between;
    padding-top: 15px;
    border-top: 1.5px solid #f1f5f9;
  }}
  .comment-pill {{
    background: #0f172a;
    color: #ffffff;
    font-family: 'Plus Jakarta Sans', sans-serif;
    font-size: 18px;
    font-weight: 700;
    padding: 9px 24px;
    border-radius: 999px;
    display: inline-flex;
    align-items: center;
    gap: 8px;
  }}
  .footer-brand {{
    color: #64748b;
    font-family: 'Plus Jakarta Sans', sans-serif;
    font-size: 19px;
    font-weight: 700;
    display: flex;
    align-items: center;
    gap: 8px;
  }}
  .dot-sep {{
    color: #cbd5e1;
  }}
</style>
</head>
<body>
  <div class="main-canvas">
    <!-- Top 3D / Real Student Photo -->
    <div class="visual-section">
      <img class="visual-img" src="{hero_b64}" />
      <div class="visual-gradient"></div>
    </div>

    <!-- Top Floating Header -->
    <div class="floating-header">
      <div class="brand-pill"><span class="fire-emoji">🔥</span> UNI GANG SL</div>
      <div class="category-pill">{badge_text}</div>
    </div>

    <!-- Bottom Content Card -->
    <div class="bottom-content">
      <div class="headline-wrap">
        <div class="headline-text">{styled_headline}</div>
      </div>

      <!-- 3 Key Features -->
      <div class="features-grid">
        {points_html}
      </div>

      <!-- Footer Bar -->
      <div class="footer-row">
        <div class="comment-pill">
          <span>FIRST COMMENT එක බලන්න</span>
          <span>👇</span>
        </div>
        <div class="footer-brand">
          <span>Sri Lankan Campus Community</span>
          <span class="dot-sep">•</span>
          <span>Uni Gang SL</span>
        </div>
      </div>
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
