"""
Cinematic Poster Card Designer for Inside Films.
Renders ultra high-resolution 1080x1350 vertical cards with:
- Dark cinematic ambient theme with high contrast
- High-res movie poster integration
- Official High-Contrast IMDb Rating Badge (Bold black on yellow)
- High-contrast, prominent Header & Watermark
- Bold cinematic movie title typography (Impact / Arial Bold)
"""

import io
import math
import logging
import requests
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont, ImageOps
from src.config import config, FONTS_DIR, OUTPUT_DIR

logger = logging.getLogger("inside_films")

CANVAS_WIDTH = 1080
CANVAS_HEIGHT = 1350

IMPACT = FONTS_DIR / "Impact.ttf"
ARIAL_BOLD = FONTS_DIR / "Arial-Bold.ttf"
ARIAL_REG = FONTS_DIR / "Arial-Regular.ttf"
SEGOE_BOLD = FONTS_DIR / "SegoeUI-Bold.ttf"
SEGOE_REG = FONTS_DIR / "SegoeUI-Regular.ttf"

def get_font(size: int, font_type: str = "bold"):
    if font_type == "impact" and IMPACT.exists():
        try:
            return ImageFont.truetype(str(IMPACT), size)
        except Exception:
            pass
    if font_type in ["bold", "impact"]:
        for f in [ARIAL_BOLD, SEGOE_BOLD]:
            if f.exists():
                try:
                    return ImageFont.truetype(str(f), size)
                except Exception:
                    pass
    for f in [ARIAL_REG, SEGOE_REG]:
        if f.exists():
            try:
                return ImageFont.truetype(str(f), size)
            except Exception:
                pass
    return ImageFont.load_default()

def draw_vector_star(draw: ImageDraw.Draw, cx: float, cy: float, r_out: float, r_in: float, fill: tuple):
    points = []
    for i in range(10):
        r = r_out if i % 2 == 0 else r_in
        angle = i * math.pi / 5 - math.pi / 2
        points.append((cx + r * math.cos(angle), cy + r * math.sin(angle)))
    draw.polygon(points, fill=fill)

def download_poster(url: str) -> Image.Image:
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
        "Accept": "image/avif,image/webp,image/apng,image/svg+xml,image/*,*/*;q=0.8"
    }
    for attempt in range(3):
        try:
            resp = requests.get(url, headers=headers, timeout=20)
            if resp.status_code == 200 and len(resp.content) > 5000:
                img = Image.open(io.BytesIO(resp.content)).convert("RGB")
                logger.info(f"Successfully downloaded poster ({img.size[0]}x{img.size[1]}) on attempt {attempt+1}")
                return img
        except Exception as e:
            logger.warning(f"Poster download attempt {attempt+1} failed: {e}")
    
    logger.error("Failed to download poster after 3 attempts. Creating fallback image.")
    fallback = Image.new("RGB", (880, 1000), color=(25, 30, 42))
    fdraw = ImageDraw.Draw(fallback)
    fdraw.rectangle([20, 20, 860, 980], outline=(60, 75, 100), width=4)
    return fallback

def render_movie_card(movie, out_filename: str) -> Path:
    # 1. Dark Cinematic Deep Background
    canvas = Image.new("RGB", (CANVAS_WIDTH, CANVAS_HEIGHT), color=(11, 13, 18))
    draw = ImageDraw.Draw(canvas)

    # 2. Download and fit movie poster
    poster_img = download_poster(movie.poster_url)

    # Target poster dimension inside canvas (880 x 1000)
    p_w, p_h = 880, 1000
    fitted_poster = ImageOps.fit(poster_img, (p_w, p_h), method=Image.Resampling.LANCZOS, centering=(0.5, 0.5))

    p_x = (CANVAS_WIDTH - p_w) // 2
    p_y = 115
    canvas.paste(fitted_poster, (p_x, p_y))

    # Clean border frame around poster
    draw.rectangle([p_x, p_y, p_x + p_w, p_y + p_h], outline=(55, 65, 85), width=3)

    # 3. Top Header: 'INSIDE FILMS' Brand (High contrast, clearly visible)
    header_tag = "INSIDE FILMS"
    header_sub = "CINEMA REVIEW"
    brand_font = get_font(30, "bold")
    sub_font = get_font(24, "bold")

    # Vibrant Gold Brand Title
    draw.text((p_x, 48), header_tag, font=brand_font, fill=(255, 200, 30))
    
    # White Bullet Separator
    draw.ellipse([p_x + 232, 62, p_x + 242, 72], fill=(220, 225, 235))
    # Bright Crisp Subtitle
    draw.text((p_x + 258, 51), header_sub, font=sub_font, fill=(240, 245, 255))

    # Right side brand watermark (High contrast white-gray)
    badge_right = "EXCLUSIVE RECOMMENDATION"
    br_font = get_font(21, "bold")
    br_box = draw.textbbox((0, 0), badge_right, font=br_font)
    draw.text((p_x + p_w - (br_box[2] - br_box[0]), 53), badge_right, font=br_font, fill=(220, 230, 245))

    # 4. IMDb Rating Badge (High contrast solid black on bright golden yellow)
    badge_h = 58
    badge_font = get_font(30, "bold")
    badge_label = f"IMDb  {movie.rating}"
    lbl_box = draw.textbbox((0, 0), badge_label, font=badge_font)
    lbl_w = lbl_box[2] - lbl_box[0]
    
    star_size = 15
    star_margin = 20
    badge_w = star_margin + (star_size * 2) + 14 + lbl_w + 24
    
    bx = p_x + 25
    by = p_y + 25
    
    # Yellow badge with thin dark border
    draw.rounded_rectangle([bx, by, bx + badge_w, by + badge_h], radius=10, fill=(245, 197, 24), outline=(0, 0, 0), width=1)
    
    # Vector Star icon (Solid Black)
    star_cx = bx + star_margin + star_size
    star_cy = by + (badge_h // 2)
    draw_vector_star(draw, star_cx, star_cy, r_out=star_size, r_in=7, fill=(0, 0, 0))
    
    # Text next to star (Pure Solid Black for maximum readability)
    text_x = star_cx + star_size + 10
    text_y = by + ((badge_h - (lbl_box[3] - lbl_box[1])) // 2) - 2
    draw.text((text_x, text_y), badge_label, font=badge_font, fill=(0, 0, 0))

    # 5. Bottom Info Bar: Movie Title & Genre Details (Bold Cinematic Typography)
    info_y = p_y + p_h + 30
    title_font = get_font(56, "impact")
    full_title = f"{movie.title.upper()} ({movie.year})"
    t_box = draw.textbbox((0, 0), full_title, font=title_font)
    draw.text(((CANVAS_WIDTH - (t_box[2] - t_box[0])) // 2, info_y), full_title, font=title_font, fill=(255, 255, 255))

    genre_font = get_font(28, "bold")
    g_text = f"{movie.genres}   •   Dir. {movie.director}"
    g_box = draw.textbbox((0, 0), g_text, font=genre_font)
    draw.text(((CANVAS_WIDTH - (g_box[2] - g_box[0])) // 2, info_y + 75), g_text, font=genre_font, fill=(185, 200, 225))

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    out_path = OUTPUT_DIR / out_filename
    canvas.save(out_path, quality=95)
    logger.info(f"Rendered cinematic card to {out_path}")
    return out_path


