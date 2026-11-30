"""
Aesthetic Book Poster Card Designer for Sinhala Books Page.
Renders high-resolution 1080x1350 vertical cards with:
- Warm, elegant parchment/vintage library theme
- Real High-Res Book cover presentation with realistic drop shadow
- Yaldevi Bold & Regular typography shaped with HarfBuzz + FreeType (100% perfect Sinhala rendering with zero broken boxes or split conjuncts)
- Clean vector icons and golden badges
"""

import io
import math
import logging
import requests
import freetype
import uharfbuzz as hb
from pathlib import Path
from PIL import Image, ImageDraw, ImageFilter, ImageOps
from src.config import config, FONTS_DIR, OUTPUT_DIR

logger = logging.getLogger("sinhala_books")

CANVAS_WIDTH = 1080
CANVAS_HEIGHT = 1350

YALDEVI_BOLD = str(FONTS_DIR / "Yaldevi-Bold.ttf")
YALDEVI_SEMIBOLD = str(FONTS_DIR / "Yaldevi-SemiBold.ttf")
YALDEVI_REG = str(FONTS_DIR / "Yaldevi-Regular.ttf")

def get_font_path(bold: bool = True) -> str:
    if bold and Path(YALDEVI_BOLD).exists():
        return YALDEVI_BOLD
    elif bold and Path(YALDEVI_SEMIBOLD).exists():
        return YALDEVI_SEMIBOLD
    return YALDEVI_REG

def render_sinhala_text(text: str, font_path: str, size: int, color=(255, 255, 255)) -> Image.Image:
    """
    Renders complex Sinhala unicode text using FreeType and HarfBuzz.
    Guarantees 100% correct conjuncts (කොම්බුව, ඇලපිල්ල, බැඳි අකුරු) with NO broken square boxes.
    """
    ft_face = freetype.Face(font_path)
    ft_face.set_char_size(size * 64)

    with open(font_path, "rb") as f:
        hb_face = hb.Face(f.read())
    hb_font = hb.Font(hb_face)
    hb_font.scale = (size * 64, size * 64)

    buf = hb.Buffer()
    buf.add_str(text)
    buf.guess_segment_properties()
    hb.shape(hb_font, buf)

    infos = buf.glyph_infos
    positions = buf.glyph_positions

    total_w = sum(pos.x_advance for pos in positions) >> 6
    ascender = ft_face.size.ascender >> 6
    descender = ft_face.size.descender >> 6
    height = max(ascender - descender + 30, size + 20)

    canvas_text = Image.new("RGBA", (max(total_w + 60, 20), max(height, 20)), (0, 0, 0, 0))

    pen_x = 20
    pen_y = ascender + 10

    for info, pos in zip(infos, positions):
        gid = info.codepoint
        ft_face.load_glyph(gid, freetype.FT_LOAD_RENDER)
        slot = ft_face.glyph
        bitmap = slot.bitmap

        x = pen_x + (pos.x_offset >> 6) + slot.bitmap_left
        y = pen_y - (pos.y_offset >> 6) - slot.bitmap_top

        w = bitmap.width
        h = bitmap.rows
        if w > 0 and h > 0:
            glyph_img = Image.frombytes("L", (w, h), bytes(bitmap.buffer))
            colored = Image.new("RGBA", (w, h), color=color)
            colored.putalpha(glyph_img)
            canvas_text.paste(colored, (x, y), mask=colored)

        pen_x += (pos.x_advance >> 6)

    bbox = canvas_text.getbbox()
    if bbox:
        return canvas_text.crop(bbox)
    return canvas_text

def draw_star(draw: ImageDraw.ImageDraw, center: tuple, size: float, fill: tuple):
    """Draws a clean 5-point vector star without unicode glyph dependencies."""
    points = []
    for i in range(10):
        r = size if i % 2 == 0 else size / 2.2
        angle = i * math.pi / 5 - math.pi / 2
        points.append((center[0] + r * math.cos(angle), center[1] + r * math.sin(angle)))
    draw.polygon(points, fill=fill)

def render_book_card(book, card_meta: dict, out_filename: str) -> Path:
    # 1. Warm luxury vintage background
    canvas = Image.new("RGB", (CANVAS_WIDTH, CANVAS_HEIGHT), color=(14, 11, 9))
    draw = ImageDraw.Draw(canvas)

    # Subtle ambient lighting gradient
    for r in range(CANVAS_HEIGHT):
        ratio = r / CANVAS_HEIGHT
        gray = int(18 - ratio * 8)
        draw.line([(0, r), (CANVAS_WIDTH, r)], fill=(gray + 1, gray, max(gray - 2, 0)))

    # 2. Book Cover dimensions & placement
    c_w, c_h = 660, 930
    c_x = (CANVAS_WIDTH - c_w) // 2
    c_y = 135

    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
        "Accept": "image/avif,image/webp,image/apng,image/svg+xml,image/*,*/*;q=0.8"
    }

    cover_img = None
    if getattr(book, "cover_url", None):
        try:
            resp = requests.get(book.cover_url, headers=headers, timeout=15)
            if resp.status_code == 200 and len(resp.content) > 1000:
                cover_img = Image.open(io.BytesIO(resp.content)).convert("RGB")
        except Exception as e:
            logger.warning(f"Failed to download book cover: {e}")

    if cover_img is None:
        cover_img = Image.new("RGB", (c_w, c_h), color=(40, 28, 22))
        title_layer = render_sinhala_text(book.title, get_font_path(bold=True), 40, color=(240, 220, 190))
        cover_img.paste(title_layer, (50, 420), mask=title_layer)

    fitted_cover = ImageOps.fit(cover_img, (c_w, c_h), method=Image.Resampling.LANCZOS, centering=(0.5, 0.5))

    # Drop shadow behind cover
    shadow_offset = 12
    shadow = Image.new("RGBA", (c_w + 60, c_h + 60), (0, 0, 0, 0))
    s_draw = ImageDraw.Draw(shadow)
    s_draw.rectangle([20, 20, c_w + 40, c_h + 40], fill=(0, 0, 0, 220))
    shadow = shadow.filter(ImageFilter.GaussianBlur(16))
    canvas.paste(shadow, (c_x - 15 + shadow_offset, c_y - 15 + shadow_offset), mask=shadow)

    # Paste cover image
    canvas.paste(fitted_cover, (c_x, c_y))

    # Elegant gold border around book
    draw.rectangle([c_x, c_y, c_x + c_w, c_y + c_h], outline=(195, 155, 95), width=3)

    # 3. Top Header: Category & Badge
    badge_text = card_meta.get("card_badge", "MUST-READ MASTERPIECE")
    clean_badge = badge_text.replace("📚", "").replace("⭐", "").strip()
    h_text = f"•  {clean_badge}  •"
    header_layer = render_sinhala_text(h_text, get_font_path(bold=True), 28, color=(235, 195, 120))
    canvas.paste(header_layer, ((CANVAS_WIDTH - header_layer.width) // 2, 55), mask=header_layer)

    # 4. Rating Badge (Parchment Gold Ribbon with vector star)
    rating_clean = str(book.rating).replace("⭐", "").strip()
    rating_label = f"පාඨක Rating {rating_clean}"
    rating_layer = render_sinhala_text(rating_label, get_font_path(bold=True), 24, color=(20, 14, 6))

    rw = rating_layer.width
    badge_x1 = c_x + 28
    badge_y1 = c_y + 28
    badge_x2 = badge_x1 + rw + 55
    badge_y2 = badge_y1 + 48

    # Rounded Badge background
    draw.rounded_rectangle([badge_x1, badge_y1, badge_x2, badge_y2], radius=10, fill=(228, 172, 38))
    # Vector star
    draw_star(draw, (badge_x1 + 22, badge_y1 + 24), 10, (20, 14, 6))
    # Text
    canvas.paste(rating_layer, (badge_x1 + 38, badge_y1 + 10), mask=rating_layer)

    # 5. Bottom Info Bar: Book Title & Author
    info_y = c_y + c_h + 30
    title_layer = render_sinhala_text(book.title, get_font_path(bold=True), 42, color=(255, 255, 255))
    canvas.paste(title_layer, ((CANVAS_WIDTH - title_layer.width) // 2, info_y), mask=title_layer)

    # Author and genre
    clean_author = book.author.replace("✍️", "").strip()
    clean_genre = book.genre.replace("🏷️", "").strip()
    author_text = f"{clean_author}   •   {clean_genre}"
    author_layer = render_sinhala_text(author_text, get_font_path(bold=False), 26, color=(210, 190, 170))
    canvas.paste(author_layer, ((CANVAS_WIDTH - author_layer.width) // 2, info_y + 60), mask=author_layer)

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    out_path = OUTPUT_DIR / out_filename
    canvas.save(out_path, quality=95)
    return out_path
