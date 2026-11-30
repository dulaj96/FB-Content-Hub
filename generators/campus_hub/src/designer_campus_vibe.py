"""
Youth / Campus Native Designer for Uni Gang SL.
Designed specifically to feel deeply relatable, exciting, and native to Sri Lankan Campus culture:
- Top Visual: Real youth / university campus vibes (students laughing, coding, batch trip/graduation or dynamic modern visuals)
- Tag badge: e.g. "🎓 CAMPUS OPPORTUNITY" or "🔥 CAMPUS HACK"
- Hook Title: Large, bold spoken Sinhala typography that speaks directly to students:
  e.g. "Campus ඉන්න ගමන් නොමිලේම ගන්න පුළුවන් Google Certificates 5ක්!"
- 3 Clear value pills (Deadlines, 100% Free, Zero Cost)
- Friendly Footer: "Uni Gang SL • යාලුවොත් එක්ක Share කරගන්න ❤️"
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
CANVAS_HEIGHT = 1350  # 4:5 Portrait — Dominates mobile feed, 25% bigger than 1:1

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

def render_campus_native_card(
    hero_img_url_or_path: str,
    badge_text: str,
    headline_text: str,
    highlight_phrase: str,
    key_points: List[str],
    source_name: str = "Uni Gang Official",
    output_filename: str = "unigang_campus_native.png"
) -> Path:
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    out_path = OUTPUT_DIR / output_filename

    # Prepare hero image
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

    # Highlight phrase in headline
    if highlight_phrase and highlight_phrase in headline_text:
        styled_headline = headline_text.replace(
            highlight_phrase,
            f"<span class='hl-accent'>{highlight_phrase}</span>"
        )
    else:
        styled_headline = headline_text

    # Points HTML
    points_html = "".join([
        f"<div class='point-item'><span class='check-badge'>✓</span><span class='point-txt'>{p}</span></div>"
        for p in key_points
    ])

    html = f"""<!DOCTYPE html>
<html lang="si">
<head>
<meta charset="UTF-8">
<style>
  @import url('https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@700;800;900&family=Noto+Sans+Sinhala:wght@700;800;900&display=swap');

  * {{
    box-sizing: border-box;
    margin: 0;
    padding: 0;
  }}

  body {{
    width: {CANVAS_WIDTH}px;
    height: {CANVAS_HEIGHT}px;
    background: #0f172a;
    font-family: 'Noto Sans Sinhala', 'Nirmala UI', sans-serif;
    color: #ffffff;
    overflow: hidden;
    position: relative;
    display: flex;
    flex-direction: column;
  }}

  /* Top 62% Hero Visual */
  .hero-wrapper {{
    position: relative;
    width: 100%;
    height: 720px;
    overflow: hidden;
    background: #1e293b;
  }}
  .hero-img {{
    width: 100%;
    height: 100%;
    object-fit: cover;
    object-position: center 25%;
    display: block;
  }}

  /* Dark Vignette and Gradient to text base */
  .hero-overlay {{
    position: absolute;
    top: 0;
    left: 0;
    width: 100%;
    height: 100%;
    background: linear-gradient(180deg, rgba(15, 23, 42, 0.2) 0%, rgba(15, 23, 42, 0.4) 60%, #0f172a 100%);
  }}

  /* Top Brand Header Pill */
  .top-header {{
    position: absolute;
    top: 35px;
    left: 45px;
    right: 45px;
    display: flex;
    justify-content: space-between;
    align-items: center;
    z-index: 10;
  }}
  .brand-badge {{
    background: rgba(15, 23, 42, 0.85);
    backdrop-filter: blur(12px);
    border: 1.5px solid rgba(255, 255, 255, 0.2);
    padding: 10px 24px;
    border-radius: 999px;
    font-family: 'Plus Jakarta Sans', sans-serif;
    font-size: 21px;
    font-weight: 800;
    letter-spacing: 0.5px;
    color: #ffffff;
    display: flex;
    align-items: center;
    gap: 8px;
    box-shadow: 0 8px 24px rgba(0, 0, 0, 0.4);
  }}
  .fire-icon {{
    color: #f59e0b;
  }}

  .category-pill {{
    background: #2563eb;
    color: #ffffff;
    font-family: 'Plus Jakarta Sans', sans-serif;
    font-size: 19px;
    font-weight: 800;
    letter-spacing: 1.5px;
    padding: 10px 24px;
    border-radius: 999px;
    box-shadow: 0 4px 18px rgba(37, 99, 235, 0.5);
    text-transform: uppercase;
  }}

  /* Bottom Content Sheet */
  .content-sheet {{
    position: relative;
    width: 100%;
    flex: 1;
    display: flex;
    flex-direction: column;
    justify-content: space-between;
    padding: 10px 48px 38px 48px;
    background: #0f172a;
    z-index: 5;
  }}

  /* Headline */
  .headline-container {{
    margin-top: 10px;
  }}
  .headline-txt {{
    font-size: 47px;
    font-weight: 900;
    line-height: 1.34;
    color: #ffffff;
    letter-spacing: -0.4px;
    text-shadow: 0 2px 12px rgba(0,0,0,0.8);
  }}
  .hl-accent {{
    color: #facc15; /* High-energy Warm Yellow for student attention */
    text-decoration: underline;
    text-decoration-color: #f59e0b;
    text-underline-offset: 8px;
  }}

  /* Key Feature Bullets */
  .points-container {{
    display: flex;
    flex-direction: column;
    gap: 13px;
    margin: 18px 0;
  }}
  .point-item {{
    display: flex;
    align-items: center;
    gap: 14px;
    background: rgba(30, 41, 59, 0.7);
    border: 1px solid rgba(255, 255, 255, 0.08);
    backdrop-filter: blur(8px);
    padding: 12px 22px;
    border-radius: 16px;
  }}
  .check-badge {{
    width: 28px;
    height: 28px;
    background: #10b981;
    color: #ffffff;
    border-radius: 50%;
    display: flex;
    align-items: center;
    justify-content: center;
    font-weight: 900;
    font-size: 16px;
    flex-shrink: 0;
  }}
  .point-txt {{
    font-size: 26px;
    font-weight: 700;
    color: #e2e8f0;
    line-height: 1.25;
  }}

  /* Bottom Action Row */
  .action-row {{
    display: flex;
    justify-content: space-between;
    align-items: center;
    padding-top: 14px;
    border-top: 1px solid rgba(255, 255, 255, 0.12);
  }}
  .comment-pill {{
    background: #f59e0b;
    color: #020617;
    font-family: 'Plus Jakarta Sans', sans-serif;
    font-size: 20px;
    font-weight: 800;
    padding: 10px 24px;
    border-radius: 999px;
    display: flex;
    align-items: center;
    gap: 8px;
    box-shadow: 0 4px 16px rgba(245, 158, 11, 0.4);
  }}
  .batch-share {{
    color: #94a3b8;
    font-size: 20px;
    font-weight: 600;
    display: flex;
    align-items: center;
    gap: 6px;
  }}
</style>
</head>
<body>
  <!-- Top Hero Photo -->
  <div class="hero-wrapper">
    <img class="hero-img" src="{hero_b64}" />
    <div class="hero-overlay"></div>
  </div>

  <!-- Floating Brand & Category Top Bar -->
  <div class="top-header">
    <div class="brand-badge"><span class="fire-icon">🔥</span> UNI GANG SL</div>
    <div class="category-pill">{badge_text}</div>
  </div>

  <!-- Content Sheet -->
  <div class="content-sheet">
    <div class="headline-container">
      <div class="headline-txt">{styled_headline}</div>
    </div>

    <!-- 3 Quick Value Bullets (What students get) -->
    <div class="points-container">
      {points_html}
    </div>

    <!-- Bottom CTA Bar -->
    <div class="action-row">
      <div class="comment-pill">
        <span>FIRST COMMENT එක බලන්න</span>
        <span>👇</span>
      </div>
      <div class="batch-share">
        <span>Batch එකේ යාලුවන්ට Share කරන්න</span>
        <span>❤️</span>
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
