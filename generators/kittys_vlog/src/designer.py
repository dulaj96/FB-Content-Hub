"""
Image card designer for Kitty's Vlog.
Downloads the cute cat photo and renders a 1080x1350 vertical high-resolution Facebook card with:
- Warm beige/cream border (matching the viral US aesthetic in screenshots)
- Subtle top/bottom text overlay with drop-shadow or aesthetic banner
- Page brand watermark ('Kitty's Vlog')
"""

import io
import re
import requests
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageOps
from src.config import config, FONTS_DIR, OUTPUT_DIR

CANVAS_WIDTH = 1080
CANVAS_HEIGHT = 1350

SEGOE_BOLD = FONTS_DIR / "SegoeUI-Bold.ttf"
ARIAL_BOLD = FONTS_DIR / "Arial-Bold.ttf"

def strip_emojis(text: str) -> str:
    """Strip emojis from text so standard TTF fonts don't render missing character boxes (tofu)."""
    if not text:
        return ""
    pattern = re.compile(
        r'[\U00010000-\U0010ffff]'
        r'|[\u2600-\u27BF]'
        r'|[\uD800-\uDBFF][\uDC00-\uDFFF]'
        r'|[\u200d]'
        r'|[\ufe0e\ufe0f]',
        flags=re.UNICODE
    )
    clean = pattern.sub('', text)
    return ' '.join(clean.split()).strip()

def get_bold_font(size: int):
    if SEGOE_BOLD.exists():
        return ImageFont.truetype(str(SEGOE_BOLD), size)
    elif ARIAL_BOLD.exists():
        return ImageFont.truetype(str(ARIAL_BOLD), size)
    return ImageFont.load_default()

def download_and_fit_image(img_url: str) -> Image.Image:
    headers = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"}
    resp = requests.get(img_url, headers=headers, timeout=15)
    img = Image.open(io.BytesIO(resp.content)).convert("RGB")
    return img

def render_cat_card(img_url: str, overlay_text: str, out_filename: str) -> Path:
    # Warm wholesome cream background (viral US aesthetic)
    bg_color = (235, 226, 215)
    canvas = Image.new("RGB", (CANVAS_WIDTH, CANVAS_HEIGHT), color=bg_color)
    draw = ImageDraw.Draw(canvas)

    try:
        cat_img = download_and_fit_image(img_url)
    except Exception as e:
        cat_img = Image.new("RGB", (960, 1140), color=(200, 190, 180))

    # Large prominent photo frame
    frame_w, frame_h = 960, 1140

    # Fit cat image directly into the large frame cleanly and prominently
    # Uses Lanczos high-res resampling centered at (0.5, 0.45) so the whole face and body are clearly visible
    fitted_cat = ImageOps.fit(cat_img, (frame_w, frame_h), method=Image.Resampling.LANCZOS, centering=(0.5, 0.45))

    frame_x = (CANVAS_WIDTH - frame_w) // 2
    frame_y = 100
    canvas.paste(fitted_cat, (frame_x, frame_y))

    # Subtle elegant border around the photo
    draw.rectangle([frame_x, frame_y, frame_x + frame_w, frame_y + frame_h], outline=(210, 195, 180), width=2)

    # Top Brand / Header
    brand_font = get_bold_font(34)
    brand_text = "KITTY'S VLOG"
    b_box = draw.textbbox((0, 0), brand_text, font=brand_font)
    b_w = b_box[2] - b_box[0]
    draw.text(((CANVAS_WIDTH - b_w) // 2, 40), brand_text, font=brand_font, fill=(75, 55, 45))

    # Footer note
    footer_font = get_bold_font(24)
    footer_text = "Like & Share to brighten someone's day"
    f_box = draw.textbbox((0, 0), footer_text, font=footer_font)
    f_w = f_box[2] - f_box[0]
    draw.text(((CANVAS_WIDTH - f_w) // 2, CANVAS_HEIGHT - 60), footer_text, font=footer_font, fill=(120, 100, 90))

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    out_path = OUTPUT_DIR / out_filename
    canvas.save(out_path, quality=95)
    return out_path
