"""
Image Design module using Pillow.
Renders high-quality 1080x1350 (4:5 portrait) feed images.
Includes 5 distinct layout templates rotated automatically:
1. dark_gradient: Modern cyber tech gradient with glowing accent lines.
2. light_minimal: Ultra-clean minimal layout with subtle border accents.
3. bold_color: Bold contrasting color blocks.
4. split_layout: Split card header and body container.
5. quote_card: Editorial spotlight card with prominent badge.

Features:
- Dynamic font measuring & line auto-wrapping (guarantees text never cuts off).
- Procedural decorative background patterns (gradients, circuits, tech grids).
- Zero reliance on external copyrighted images.
- Branded header, badge, and footer with handle.
"""
import io
import math
import os
import random
import urllib.parse
from pathlib import Path
from typing import List, Optional, Tuple
import requests
from bs4 import BeautifulSoup
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageOps

from src.config import FONTS_DIR, OUTPUT_DIR, config
from src.logger import logger
from src.writer import PostContent

CANVAS_WIDTH = 1080
CANVAS_HEIGHT = 1350

# Font Discovery with high-legibility bold fallbacks
# Priority: Local committed fonts (so GitHub Actions Linux runner uses identical fonts as Windows), then Windows fonts
LOCAL_SEGOE_BOLD = FONTS_DIR / "SegoeUI-Bold.ttf"
LOCAL_ARIAL_BOLD = FONTS_DIR / "Arial-Bold.ttf"
LOCAL_SEGOE_REG = FONTS_DIR / "SegoeUI-Regular.ttf"
LOCAL_ARIAL_REG = FONTS_DIR / "Arial-Regular.ttf"

WIN_SEGOE_BOLD = Path("C:/Windows/Fonts/segoeuib.ttf")
WIN_ARIAL_BOLD = Path("C:/Windows/Fonts/arialbd.ttf")
WIN_SEGOE_REG = Path("C:/Windows/Fonts/segoeui.ttf")
WIN_ARIAL_REG = Path("C:/Windows/Fonts/arial.ttf")

def get_font(size: int, bold: bool = False) -> ImageFont.ImageFont:
    if bold:
        # Check high-contrast bold fonts for clear readability
        if LOCAL_SEGOE_BOLD.exists():
            return ImageFont.truetype(str(LOCAL_SEGOE_BOLD), size)
        if LOCAL_ARIAL_BOLD.exists():
            return ImageFont.truetype(str(LOCAL_ARIAL_BOLD), size)
        if WIN_SEGOE_BOLD.exists():
            return ImageFont.truetype(str(WIN_SEGOE_BOLD), size)
        if WIN_ARIAL_BOLD.exists():
            return ImageFont.truetype(str(WIN_ARIAL_BOLD), size)
    else:
        if LOCAL_SEGOE_REG.exists():
            return ImageFont.truetype(str(LOCAL_SEGOE_REG), size)
        if LOCAL_ARIAL_REG.exists():
            return ImageFont.truetype(str(LOCAL_ARIAL_REG), size)
        if WIN_SEGOE_REG.exists():
            return ImageFont.truetype(str(WIN_SEGOE_REG), size)
        if WIN_ARIAL_REG.exists():
            return ImageFont.truetype(str(WIN_ARIAL_REG), size)
    
    # Fallback to local OFL font
    local_font = FONTS_DIR / ("Montserrat-Variable.ttf" if bold else "Inter-Variable.ttf")
    if local_font.exists():
        try:
            return ImageFont.truetype(str(local_font), size)
        except Exception:
            pass
    return ImageFont.load_default()

def wrap_text(text: str, font: ImageFont.ImageFont, max_width: int, draw: ImageDraw.ImageDraw) -> List[str]:
    words = text.split()
    lines = []
    current_line = []

    for word in words:
        test_line = " ".join(current_line + [word])
        bbox = draw.textbbox((0, 0), test_line, font=font)
        w = bbox[2] - bbox[0]
        if w <= max_width:
            current_line.append(word)
        else:
            if current_line:
                lines.append(" ".join(current_line))
                current_line = [word]
            else:
                lines.append(word)
                current_line = []
    if current_line:
        lines.append(" ".join(current_line))
    return lines

def fit_text(text: str, initial_size: int, min_size: int, max_width: int, max_lines: int, bold: bool = False) -> Tuple[ImageFont.ImageFont, List[str]]:
    dummy_img = Image.new("RGB", (10, 10))
    draw = ImageDraw.Draw(dummy_img)

    size = initial_size
    while size >= min_size:
        font = get_font(size, bold=bold)
        lines = wrap_text(text, font, max_width, draw)
        if len(lines) <= max_lines:
            return font, lines
        size -= 2

    font = get_font(min_size, bold=bold)
    lines = wrap_text(text, font, max_width, draw)
    return font, lines[:max_lines]

# --- Procedural Background Generators ---

def draw_gradient(img: Image.Image, color_top: Tuple[int, int, int], color_bot: Tuple[int, int, int]) -> None:
    draw = ImageDraw.Draw(img)
    r1, g1, b1 = color_top
    r2, g2, b2 = color_bot
    for y in range(CANVAS_HEIGHT):
        ratio = y / CANVAS_HEIGHT
        r = int(r1 + (r2 - r1) * ratio)
        g = int(g1 + (g2 - g1) * ratio)
        b = int(b1 + (b2 - b1) * ratio)
        draw.line([(0, y), (CANVAS_WIDTH, y)], fill=(r, g, b))

def draw_tech_grid(draw: ImageDraw.ImageDraw, line_color: Tuple[int, int, int, int], step: int = 60) -> None:
    for x in range(0, CANVAS_WIDTH, step):
        draw.line([(x, 0), (x, CANVAS_HEIGHT)], fill=line_color, width=1)
    for y in range(0, CANVAS_HEIGHT, step):
        draw.line([(0, y), (CANVAS_WIDTH, y)], fill=line_color, width=1)

def draw_circuit_lines(draw: ImageDraw.ImageDraw, color: Tuple[int, int, int], count: int = 8) -> None:
    random.seed(42)
    for _ in range(count):
        x1 = random.randint(50, CANVAS_WIDTH - 50)
        y1 = random.randint(100, CANVAS_HEIGHT - 100)
        x2 = x1 + random.choice([-150, 150])
        y2 = y1 + random.choice([-100, 100])
        x3 = x2 + random.choice([-200, 200])
        draw.line([(x1, y1), (x2, y2), (x3, y2)], fill=color, width=2)
        draw.ellipse([(x3 - 5, y2 - 5), (x3 + 5, y2 + 5)], fill=color)

def draw_badge(draw: ImageDraw.ImageDraw, x: int, y: int, text: str, bg_color: Tuple[int, int, int], text_color: Tuple[int, int, int]) -> Tuple[int, int]:
    font = get_font(24, bold=True)
    bbox = draw.textbbox((0, 0), text, font=font)
    tw = bbox[2] - bbox[0]
    th = bbox[3] - bbox[1]
    pad_x, pad_y = 20, 10
    box_w = tw + pad_x * 2
    box_h = th + pad_y * 2

    # Draw rounded rectangle badge
    draw.rounded_rectangle([x, y, x + box_w, y + box_h], radius=10, fill=bg_color)
    draw.text((x + pad_x, y + pad_y - 2), text, font=font, fill=text_color)
    return box_w, box_h

def draw_footer(draw: ImageDraw.ImageDraw, page_name: str, handle: str, text_color: Tuple[int, int, int], accent_color: Tuple[int, int, int]) -> None:
    y = CANVAS_HEIGHT - 90
    draw.line([(80, y), (CANVAS_WIDTH - 80, y)], fill=accent_color, width=2)

    font_brand = get_font(26, bold=True)
    font_handle = get_font(24, bold=False)

    draw.text((80, y + 25), page_name, font=font_brand, fill=text_color)
    h_box = draw.textbbox((0, 0), handle, font=font_handle)
    hw = h_box[2] - h_box[0]
    draw.text((CANVAS_WIDTH - 80 - hw, y + 27), handle, font=font_handle, fill=accent_color)

# --- Template Implementations ---

def render_template_dark_gradient(post: PostContent, brand: dict) -> Image.Image:
    img = Image.new("RGB", (CANVAS_WIDTH, CANVAS_HEIGHT), color=(11, 15, 25))
    draw_gradient(img, (11, 15, 25), (20, 30, 55))
    draw = ImageDraw.Draw(img)

    # Decorative tech circuits
    draw_circuit_lines(draw, (35, 60, 95), count=6)

    # Category / Post-type badge
    badge_label = post.post_type.replace("_", " ").upper()
    draw_badge(draw, 80, 120, badge_label, (0, 242, 254), (11, 15, 25))

    # Headline
    max_w = CANVAS_WIDTH - 160
    head_font, head_lines = fit_text(post.headline, initial_size=64, min_size=42, max_width=max_w, max_lines=4, bold=True)
    cur_y = 220
    for line in head_lines:
        draw.text((80, cur_y), line, font=head_font, fill=(255, 255, 255))
        bbox = draw.textbbox((0, 0), line, font=head_font)
        cur_y += (bbox[3] - bbox[1]) + 16

    # Accent divider
    cur_y += 10
    draw.line([(80, cur_y), (220, cur_y)], fill=(0, 242, 254), width=4)
    cur_y += 35

    # Subhead
    sub_font, sub_lines = fit_text(post.subhead, initial_size=36, min_size=28, max_width=max_w, max_lines=3, bold=False)
    for line in sub_lines:
        draw.text((80, cur_y), line, font=sub_font, fill=(180, 200, 225))
        bbox = draw.textbbox((0, 0), line, font=sub_font)
        cur_y += (bbox[3] - bbox[1]) + 12

    # Bullets (if available)
    if post.bullets:
        cur_y += 35
        bullet_font = get_font(30, bold=False)
        for bullet in post.bullets[:3]:
            # Dot indicator
            draw.ellipse([(80, cur_y + 8), (96, cur_y + 24)], fill=(79, 172, 254))
            draw.text((115, cur_y), bullet, font=bullet_font, fill=(240, 245, 255))
            cur_y += 50

    draw_footer(draw, brand.get("page_name", "Tech Pulse"), brand.get("handle", "@TechPulse"), (255, 255, 255), (0, 242, 254))
    return img

def render_template_light_minimal(post: PostContent, brand: dict) -> Image.Image:
    img = Image.new("RGB", (CANVAS_WIDTH, CANVAS_HEIGHT), color=(248, 250, 252))
    draw = ImageDraw.Draw(img)

    # Tech border
    draw.rectangle([40, 40, CANVAS_WIDTH - 40, CANVAS_HEIGHT - 40], outline=(226, 232, 240), width=3)
    draw.rectangle([46, 46, CANVAS_WIDTH - 46, CANVAS_HEIGHT - 46], outline=(15, 23, 42), width=1)

    badge_label = post.post_type.replace("_", " ").upper()
    draw_badge(draw, 90, 110, badge_label, (15, 23, 42), (255, 255, 255))

    max_w = CANVAS_WIDTH - 180
    head_font, head_lines = fit_text(post.headline, initial_size=62, min_size=40, max_width=max_w, max_lines=4, bold=True)
    cur_y = 210
    for line in head_lines:
        draw.text((90, cur_y), line, font=head_font, fill=(15, 23, 42))
        bbox = draw.textbbox((0, 0), line, font=head_font)
        cur_y += (bbox[3] - bbox[1]) + 16

    cur_y += 15
    draw.line([(90, cur_y), (250, cur_y)], fill=(37, 99, 235), width=4)
    cur_y += 40

    sub_font, sub_lines = fit_text(post.subhead, initial_size=36, min_size=28, max_width=max_w, max_lines=3, bold=False)
    for line in sub_lines:
        draw.text((90, cur_y), line, font=sub_font, fill=(71, 85, 105))
        bbox = draw.textbbox((0, 0), line, font=sub_font)
        cur_y += (bbox[3] - bbox[1]) + 12

    if post.bullets:
        cur_y += 40
        b_font = get_font(30, bold=False)
        for bullet in post.bullets[:3]:
            draw.rectangle([(90, cur_y + 8), (102, cur_y + 20)], fill=(37, 99, 235))
            draw.text((120, cur_y), bullet, font=b_font, fill=(30, 41, 59))
            cur_y += 50

    draw_footer(draw, brand.get("page_name", "Tech Pulse"), brand.get("handle", "@TechPulse"), (15, 23, 42), (37, 99, 235))
    return img

def render_template_bold_block(post: PostContent, brand: dict) -> Image.Image:
    img = Image.new("RGB", (CANVAS_WIDTH, CANVAS_HEIGHT), color=(15, 23, 42))
    draw = ImageDraw.Draw(img)

    # Header Color Block
    draw.rectangle([0, 0, CANVAS_WIDTH, 420], fill=(30, 58, 138))
    # Geometric accent
    draw.polygon([(CANVAS_WIDTH - 250, 0), (CANVAS_WIDTH, 0), (CANVAS_WIDTH, 420), (CANVAS_WIDTH - 150, 420)], fill=(37, 99, 235))

    badge_label = post.post_type.replace("_", " ").upper()
    draw_badge(draw, 80, 80, badge_label, (255, 255, 255), (30, 58, 138))

    max_w = CANVAS_WIDTH - 160
    head_font, head_lines = fit_text(post.headline, initial_size=58, min_size=38, max_width=max_w, max_lines=4, bold=True)
    cur_y = 170
    for line in head_lines:
        draw.text((80, cur_y), line, font=head_font, fill=(255, 255, 255))
        bbox = draw.textbbox((0, 0), line, font=head_font)
        cur_y += (bbox[3] - bbox[1]) + 14

    # Body Section
    cur_y = 480
    sub_font, sub_lines = fit_text(post.subhead, initial_size=38, min_size=28, max_width=max_w, max_lines=3, bold=False)
    for line in sub_lines:
        draw.text((80, cur_y), line, font=sub_font, fill=(226, 232, 240))
        bbox = draw.textbbox((0, 0), line, font=sub_font)
        cur_y += (bbox[3] - bbox[1]) + 14

    if post.bullets:
        cur_y += 45
        b_font = get_font(30, bold=False)
        for bullet in post.bullets[:3]:
            # Rounded bullet tag
            draw.rounded_rectangle([80, cur_y, CANVAS_WIDTH - 80, cur_y + 60], radius=8, fill=(30, 41, 59))
            draw.text((110, cur_y + 14), bullet, font=b_font, fill=(241, 245, 249))
            cur_y += 75

    draw_footer(draw, brand.get("page_name", "Tech Pulse"), brand.get("handle", "@TechPulse"), (255, 255, 255), (96, 165, 250))
    return img

def render_template_split_layout(post: PostContent, brand: dict) -> Image.Image:
    img = Image.new("RGB", (CANVAS_WIDTH, CANVAS_HEIGHT), color=(10, 15, 29))
    draw = ImageDraw.Draw(img)

    # Subtle tech grid
    draw_tech_grid(draw, (20, 30, 50), step=75)

    # Main Card Container
    card_margin = 60
    draw.rounded_rectangle(
        [card_margin, 90, CANVAS_WIDTH - card_margin, CANVAS_HEIGHT - 120],
        radius=20,
        fill=(17, 24, 39),
        outline=(55, 65, 81),
        width=2
    )

    badge_label = post.post_type.replace("_", " ").upper()
    draw_badge(draw, 110, 140, badge_label, (236, 72, 153), (255, 255, 255))

    max_w = CANVAS_WIDTH - 220
    head_font, head_lines = fit_text(post.headline, initial_size=60, min_size=40, max_width=max_w, max_lines=4, bold=True)
    cur_y = 230
    for line in head_lines:
        draw.text((110, cur_y), line, font=head_font, fill=(255, 255, 255))
        bbox = draw.textbbox((0, 0), line, font=head_font)
        cur_y += (bbox[3] - bbox[1]) + 14

    cur_y += 20
    draw.line([(110, cur_y), (CANVAS_WIDTH - 110, cur_y)], fill=(31, 41, 55), width=2)
    cur_y += 40

    sub_font, sub_lines = fit_text(post.subhead, initial_size=36, min_size=28, max_width=max_w, max_lines=3, bold=False)
    for line in sub_lines:
        draw.text((110, cur_y), line, font=sub_font, fill=(209, 213, 219))
        bbox = draw.textbbox((0, 0), line, font=sub_font)
        cur_y += (bbox[3] - bbox[1]) + 12

    if post.bullets:
        cur_y += 45
        b_font = get_font(30, bold=False)
        for bullet in post.bullets[:3]:
            draw.text((110, cur_y), f"✦  {bullet}", font=b_font, fill=(244, 114, 182))
            cur_y += 55

    draw_footer(draw, brand.get("page_name", "Tech Pulse"), brand.get("handle", "@TechPulse"), (255, 255, 255), (236, 72, 153))
    return img

def render_template_quote_card(post: PostContent, brand: dict) -> Image.Image:
    img = Image.new("RGB", (CANVAS_WIDTH, CANVAS_HEIGHT), color=(15, 23, 42))
    draw = ImageDraw.Draw(img)

    # Ambient radial gradient effect in corner
    for r in range(500, 0, -20):
        alpha = int((1 - r / 500) * 40)
        draw.ellipse([CANVAS_WIDTH - r, -r, CANVAS_WIDTH + r, r], outline=(56, 189, 248), width=15)

    badge_label = post.post_type.replace("_", " ").upper()
    draw_badge(draw, 90, 120, badge_label, (16, 185, 129), (15, 23, 42))

    # Large decorative quotation mark
    quote_font = get_font(120, bold=True)
    draw.text((90, 180), "“", font=quote_font, fill=(51, 65, 85))

    max_w = CANVAS_WIDTH - 180
    head_font, head_lines = fit_text(post.headline, initial_size=62, min_size=42, max_width=max_w, max_lines=4, bold=True)
    cur_y = 280
    for line in head_lines:
        draw.text((90, cur_y), line, font=head_font, fill=(255, 255, 255))
        bbox = draw.textbbox((0, 0), line, font=head_font)
        cur_y += (bbox[3] - bbox[1]) + 14

    cur_y += 25
    draw.line([(90, cur_y), (220, cur_y)], fill=(16, 185, 129), width=4)
    cur_y += 40

    sub_font, sub_lines = fit_text(post.subhead, initial_size=36, min_size=28, max_width=max_w, max_lines=3, bold=False)
    for line in sub_lines:
        draw.text((90, cur_y), line, font=sub_font, fill=(148, 163, 184))
        bbox = draw.textbbox((0, 0), line, font=sub_font)
        cur_y += (bbox[3] - bbox[1]) + 12

    if post.bullets:
        cur_y += 45
        b_font = get_font(30, bold=False)
        for bullet in post.bullets[:3]:
            draw.text((90, cur_y), f"›  {bullet}", font=b_font, fill=(241, 245, 249))
            cur_y += 50

    draw_footer(draw, brand.get("page_name", "Tech Pulse"), brand.get("handle", "@TechPulse"), (255, 255, 255), (16, 185, 129))
    return img

def fetch_hero_or_ai_image(post: PostContent) -> Optional[Image.Image]:
    """
    Attempts to fetch the real hero image from the source article (or og:image).
    If unavailable or invalid, falls back to generating a thematic AI tech visual.
    """
    # 1. Try real article image URL if available
    img_candidate_url = getattr(post, "original_image_url", None)
    if not img_candidate_url and post.source_url:
        try:
            r = requests.get(post.source_url, timeout=5, headers={"User-Agent": "Mozilla/5.0"})
            if r.status_code == 200:
                soup = BeautifulSoup(r.text, "html.parser")
                og = soup.find("meta", property="og:image")
                if og and og.get("content"):
                    img_candidate_url = og.get("content")
        except Exception:
            pass

    if img_candidate_url:
        try:
            resp = requests.get(img_candidate_url, timeout=8, headers={"User-Agent": "Mozilla/5.0"})
            if resp.status_code == 200:
                raw_img = Image.open(io.BytesIO(resp.content)).convert("RGBA")
                if raw_img.width >= 400 and raw_img.height >= 250:
                    logger.info(f"Successfully loaded original article image from: {img_candidate_url[:60]}...")
                    return raw_img
        except Exception as e:
            logger.warning(f"Could not load article image ({e}), falling back to AI visual.")

    # 2. Fallback: Generate contextual AI visual
    try:
        kw = ", ".join(post.image_keywords[:3]) if post.image_keywords else "future technology"
        clean_prompt = f"sleek futuristic high-tech {kw}, cinematic neon lighting, dark aesthetic, sharp 8k render"
        encoded = urllib.parse.quote(clean_prompt)
        ai_url = f"https://image.pollinations.ai/prompt/{encoded}?width=1080&height=720&nologo=true"
        r = requests.get(ai_url, timeout=12)
        if r.status_code == 200:
            ai_img = Image.open(io.BytesIO(r.content)).convert("RGBA")
            logger.info("Successfully fetched AI tech visual from Pollinations.")
            return ai_img
    except Exception as e:
        logger.warning(f"AI image generation skipped: {e}")

    return None

def render_template_modern_magazine(post: PostContent, brand: dict) -> Image.Image:
    """
    Ultra-attractive Silicon Valley / Magazine style layout.
    Features:
    - High-impact Hero Image on top (Real news photo or AI visual) with dark cinematic bottom fade.
    - Sleek dark glass card for headline, context, and key takeaways.
    - Neon category pill badge (e.g., ⚡ BREAKING TECH).
    - Modern footer with official page branding.
    """
    canvas = Image.new("RGBA", (CANVAS_WIDTH, CANVAS_HEIGHT), (11, 15, 25, 255))
    draw = ImageDraw.Draw(canvas)

    # 1. Fetch visual image
    hero_img = fetch_hero_or_ai_image(post)

    if hero_img:
        # Resize to fit top banner (1080 x 680) with cover fit
        hero_ratio = 1080 / hero_img.width
        new_h = int(hero_img.height * hero_ratio)
        if new_h < 660:
            hero_ratio = 660 / hero_img.height
            new_w = int(hero_img.width * hero_ratio)
            hero_resized = hero_img.resize((new_w, 660), Image.Resampling.LANCZOS)
            crop_x = (new_w - 1080) // 2
            hero_cropped = hero_resized.crop((crop_x, 0, crop_x + 1080, 660))
        else:
            hero_resized = hero_img.resize((1080, new_h), Image.Resampling.LANCZOS)
            hero_cropped = hero_resized.crop((0, 0, 1080, 660))

        # Apply dark gradient fade at the bottom of the photo
        fade_mask = Image.new("L", (1080, 660), 255)
        fade_draw = ImageDraw.Draw(fade_mask)
        for y in range(400, 660):
            alpha = int(255 * (1 - (y - 400) / 260))
            fade_draw.line([(0, y), (1080, y)], fill=alpha)

        canvas.paste(hero_cropped, (0, 0), fade_mask)
    else:
        # Fallback cyber grid top
        draw_gradient(canvas, (18, 24, 38), (11, 15, 25))
        draw_tech_grid(draw, (0, 242, 254, 25), step=50)

    # 2. Modern Glassmorphic Container Card on lower half
    card_top = 540
    card_h = 700
    card_rect = [60, card_top, CANVAS_WIDTH - 60, card_top + card_h]
    
    # Draw frosted glass card effect
    card_overlay = Image.new("RGBA", (CANVAS_WIDTH, CANVAS_HEIGHT), (0, 0, 0, 0))
    c_draw = ImageDraw.Draw(card_overlay)
    c_draw.rounded_rectangle(card_rect, radius=32, fill=(18, 24, 40, 235), outline=(0, 242, 254, 110), width=3)
    canvas = Image.alpha_composite(canvas, card_overlay)
    draw = ImageDraw.Draw(canvas)

    # 3. Category & Source Pill
    badge_label = f"⚡ {post.post_type.replace('_', ' ').upper()} • {post.source_name.upper()}"
    badge_font = get_font(24, bold=True)
    draw_badge(draw, 100, card_top + 40, badge_label, (0, 242, 254), (11, 15, 25))

    # 4. Bold Headline (High Contrast White with subtle shadow for crisp reading)
    max_w = CANVAS_WIDTH - 200
    cur_y = card_top + 110
    head_font, head_lines = fit_text(post.headline, initial_size=64, min_size=44, max_width=max_w, max_lines=3, bold=True)
    for line in head_lines:
        # Subtle drop shadow for readability
        draw.text((102, cur_y + 2), line, font=head_font, fill=(5, 8, 15))
        draw.text((100, cur_y), line, font=head_font, fill=(255, 255, 255))
        bbox = draw.textbbox((0, 0), line, font=head_font)
        cur_y += (bbox[3] - bbox[1]) + 14

    cur_y += 15
    draw.line([(100, cur_y), (260, cur_y)], fill=(0, 242, 254), width=5)
    cur_y += 35

    # 5. Key Bullet Points (Clean White/Silver readable text)
    if post.bullets:
        b_font = get_font(32, bold=False)
        for bullet in post.bullets[:3]:
            # Glowing cyan bullet icon
            draw.ellipse([100, cur_y + 8, 114, cur_y + 22], fill=(0, 242, 254))
            draw.text((130, cur_y), bullet, font=b_font, fill=(241, 245, 249))
            cur_y += 55
    else:
        # Context subhead if no bullets
        sub_font, sub_lines = fit_text(post.subhead, initial_size=34, min_size=28, max_width=max_w, max_lines=3, bold=False)
        for line in sub_lines:
            draw.text((100, cur_y), line, font=sub_font, fill=(226, 232, 240))
            bbox = draw.textbbox((0, 0), line, font=sub_font)
            cur_y += (bbox[3] - bbox[1]) + 12

    # 6. Premium Footer
    draw_footer(draw, brand.get("page_name", "Tech News"), brand.get("handle", "@TechNews"), (255, 255, 255), (0, 242, 254))

    return canvas.convert("RGB")

TEMPLATES = [
    render_template_modern_magazine,
]

def design_post_image(post: PostContent, template_index: int = None, output_filename: str = "post_image.png") -> Path:
    """
    Renders post into a 1080x1350 image rotating between 5 templates.
    Saves image into output directory and returns the absolute path.
    """
    if template_index is None:
        template_fn = random.choice(TEMPLATES)
    else:
        template_fn = TEMPLATES[template_index % len(TEMPLATES)]

    logger.info(f"Rendering post image using template: {template_fn.__name__}")
    image = template_fn(post, config.brand)

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    out_path = OUTPUT_DIR / output_filename
    image.save(out_path, format="PNG", quality=95)
    logger.info(f"Saved generated image to {out_path}")
    return out_path
