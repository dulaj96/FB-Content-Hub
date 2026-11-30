"""
Campus Meme Renderer for Uni Gang LK
Renders modern Facebook viral meme cards:
- Clean white border / modern Twitter/FB header meme style
- Crisp Sinhala typography with Yaldevi font
- Uni Gang LK branding and logo
"""

import os
import base64
import tempfile
import subprocess
from pathlib import Path
from src.designer_identical import find_browser_executable

HTML_MEME_TEMPLATE = """<!DOCTYPE html>
<html lang="si">
<head>
<meta charset="UTF-8">
<style>
  @import url('https://fonts.googleapis.com/css2?family=Yaldevi:wght@600;700;800&family=Dosis:wght@700;800&display=swap');

  * {{
    box-sizing: border-box;
    margin: 0;
    padding: 0;
  }}

  body {{
    width: 1080px;
    height: 1080px;
    background-color: #0b0f19;
    font-family: 'Yaldevi', sans-serif;
    display: flex;
    justify-content: center;
    align-items: center;
    padding: 30px;
  }}

  .meme-card {{
    width: 1020px;
    height: 1020px;
    background: #ffffff;
    border-radius: 28px;
    overflow: hidden;
    display: flex;
    flex-direction: column;
    box-shadow: 0 25px 60px rgba(0, 0, 0, 0.45);
    border: 3px solid #e2e8f0;
  }}

  /* Top Header with Uni Gang Brand & Tag */
  .meme-header {{
    padding: 24px 36px 18px 36px;
    display: flex;
    align-items: center;
    justify-content: space-between;
    background: #ffffff;
    border-bottom: 2px solid #f1f5f9;
  }}

  .brand-left {{
    display: flex;
    align-items: center;
    gap: 16px;
  }}

  .brand-logo {{
    width: 50px;
    height: 50px;
    border-radius: 12px;
    object-fit: contain;
    background: #005ad9;
    padding: 4px;
  }}

  .brand-meta {{
    display: flex;
    flex-direction: column;
  }}

  .brand-name {{
    font-family: 'Dosis', sans-serif;
    font-size: 26px;
    font-weight: 800;
    color: #0f172a;
    letter-spacing: 0.5px;
  }}

  .brand-handle {{
    font-family: 'Dosis', sans-serif;
    font-size: 16px;
    font-weight: 700;
    color: #64748b;
  }}

  .meme-tag {{
    background: #fee2e2;
    color: #dc2626;
    font-family: 'Dosis', sans-serif;
    font-size: 17px;
    font-weight: 800;
    padding: 8px 18px;
    border-radius: 30px;
    letter-spacing: 0.8px;
    display: flex;
    align-items: center;
    gap: 6px;
  }}

  /* Relatable Sinhala Hook Text */
  .meme-caption {{
    padding: 24px 36px;
    font-size: 38px;
    font-weight: 800;
    color: #1e293b;
    line-height: 1.35;
    background: #ffffff;
  }}

  .meme-caption .highlight {{
    color: #005ad9;
    background: #eff6ff;
    padding: 2px 10px;
    border-radius: 8px;
  }}

  /* Meme Visual Container */
  .meme-visual-box {{
    flex: 1;
    width: 100%;
    position: relative;
    overflow: hidden;
    background: #000;
    display: flex;
    justify-content: center;
    align-items: center;
  }}

  .meme-visual {{
    width: 100%;
    height: 100%;
    object-fit: cover;
  }}

  /* Bottom Watermark Footer */
  .meme-footer {{
    background: #f8fafc;
    padding: 14px 36px;
    display: flex;
    align-items: center;
    justify-content: space-between;
    border-top: 2px solid #e2e8f0;
  }}

  .footer-text {{
    font-size: 17px;
    font-weight: 700;
    color: #475569;
    font-family: 'Yaldevi', sans-serif;
  }}

  .footer-sub {{
    font-family: 'Dosis', sans-serif;
    font-size: 16px;
    font-weight: 800;
    color: #005ad9;
    letter-spacing: 0.5px;
  }}
</style>
</head>
<body>
  <div class="meme-card">
    <div class="meme-header">
      <div class="brand-left">
        <img class="brand-logo" src="{logo_base64}" alt="Logo">
        <div class="brand-meta">
          <span class="brand-name">Uni Gang LK</span>
          <span class="brand-handle">@UniGangSL &bull; Sri Lankan Campus Community</span>
        </div>
      </div>
      <div class="meme-tag">🔥 CAMPUS MEME</div>
    </div>

    <div class="meme-caption">
      {caption_html}
    </div>

    <div class="meme-visual-box">
      <img class="meme-visual" src="{visual_base64}" alt="Meme Visual">
    </div>

    <div class="meme-footer">
      <span class="footer-text">Follow Uni Gang LK for daily Campus Hacks & Memes 🎓</span>
      <span class="footer-sub">www.facebook.com/UniGangSL</span>
    </div>
  </div>
</body>
</html>
"""

def render_campus_meme_card(
    caption_html: str,
    meme_img_path_or_url: str,
    output_path: str = "sample_campus_meme.png"
) -> str:
    """Renders a high quality 1080x1080 meme card."""
    logo_file = Path("assets/logo.png")
    if logo_file.exists():
        with open(logo_file, "rb") as f:
            logo_base64 = f"data:image/png;base64,{base64.b64encode(f.read()).decode('utf-8')}"
    else:
        logo_base64 = ""

    # Visual image handling
    if meme_img_path_or_url.startswith("http://") or meme_img_path_or_url.startswith("https://"):
        import requests
        resp = requests.get(meme_img_path_or_url, timeout=15)
        content_type = resp.headers.get("content-type", "image/jpeg")
        visual_base64 = f"data:{content_type};base64,{base64.b64encode(resp.content).decode('utf-8')}"
    else:
        with open(meme_img_path_or_url, "rb") as f:
            visual_base64 = f"data:image/jpeg;base64,{base64.b64encode(f.read()).decode('utf-8')}"

    html_content = HTML_MEME_TEMPLATE.format(
        logo_base64=logo_base64,
        caption_html=caption_html,
        visual_base64=visual_base64
    )

    with tempfile.NamedTemporaryFile("w", suffix=".html", encoding="utf-8", delete=False) as f:
        f.write(html_content)
        temp_html_path = f.name

    browser_bin = find_browser_executable()
    out_abs = os.path.abspath(output_path)

    cmd = [
        browser_bin,
        "--headless=new",
        "--disable-gpu",
        "--no-sandbox",
        "--hide-scrollbars",
        "--window-size=1080,1080",
        f"--screenshot={out_abs}",
        f"file:///{temp_html_path.replace(os.sep, '/')}"
    ]

    subprocess.run(cmd, check=True)
    try:
        os.remove(temp_html_path)
    except OSError:
        pass

    return out_abs
