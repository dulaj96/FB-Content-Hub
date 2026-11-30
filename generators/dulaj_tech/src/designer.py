"""
Personal Brand Card Designer for Dulaj Mithun Tech Page.
Renders high-resolution 1080x1080 cards with:
- 100% Pure Google Yaldevi Bold Typography across English & Sinhala
- Dynamic vertical spacing with zero overlapping text lines
- Exact Lakshan Weerasinghe Dark Cyber Theme
- Dulaj Mithun | Software Engineer & Tech Insights branding footer
"""

import os
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont
import uharfbuzz as hb
import freetype
from src.config import config, FONTS_DIR, OUTPUT_DIR

CANVAS_SIZE = (1080, 1080)
W, H = CANVAS_SIZE

YALDEVI_PATH = str(FONTS_DIR / "Yaldevi-Bold-Static.ttf")
SEGOE_BOLD_PATH = str(FONTS_DIR / "SegoeUI-Bold.ttf")
SEGOE_REG_PATH = str(FONTS_DIR / "SegoeUI-Regular.ttf")

face_yal = freetype.Face(YALDEVI_PATH)
face_yal.set_char_size(46 * 64)
with open(YALDEVI_PATH, "rb") as f:
    font_yal_hb = hb.Font(hb.Face(hb.Blob(f.read())))
font_yal_hb.scale = (46 * 64, 46 * 64)

def render_yaldevi_word(word: str, color=(255, 255, 255)):
    buf = hb.Buffer()
    buf.add_str(word)
    buf.guess_segment_properties()
    hb.shape(font_yal_hb, buf)
    
    pad_h = 130
    baseline_y = 75
    total_w = sum(p.x_advance for p in buf.glyph_positions) // 64 + 30
    canvas = np.zeros((pad_h, total_w, 4), dtype=np.uint8)
    cur_x = 0
    for info, pos in zip(buf.glyph_infos, buf.glyph_positions):
        face_yal.load_glyph(info.codepoint, freetype.FT_LOAD_RENDER | freetype.FT_LOAD_TARGET_NORMAL)
        bitmap = face_yal.glyph.bitmap
        bx = cur_x + pos.x_offset // 64 + face_yal.glyph.bitmap_left
        by = baseline_y - pos.y_offset // 64 - face_yal.glyph.bitmap_top
        if bitmap.width > 0 and bitmap.rows > 0:
            bm = np.array(bitmap.buffer, dtype=np.uint8).reshape((bitmap.rows, bitmap.pitch))[:, :bitmap.width]
            ch, cw = bm.shape
            y1, y2 = max(0, by), min(pad_h, by + ch)
            x1, x2 = max(0, bx), min(total_w, bx + cw)
            if y2 > y1 and x2 > x1:
                for c in range(3):
                    canvas[y1:y2, x1:x2, c] = color[c]
                canvas[y1:y2, x1:x2, 3] = np.maximum(canvas[y1:y2, x1:x2, 3], bm[:y2-y1, :x2-x1])
        cur_x += pos.x_advance // 64
        
    alpha = canvas[:, :, 3]
    cols = np.where(alpha.any(axis=0))[0]
    rows = np.where(alpha.any(axis=1))[0]
    img = Image.fromarray(canvas, "RGBA")
    if len(cols) > 0 and len(rows) > 0:
        img = img.crop((0, rows[0], max(cur_x, cols[-1] + 1), rows[-1] + 1))
        base_off = baseline_y - rows[0]
    else:
        base_off = baseline_y
    return img, base_off

def render_yaldevi_line(items, spacing=14):
    """
    Renders a line of text using Yaldevi Bold.
    items can be:
      - a list of tuples: [("Text", (r, g, b)), ...]
      - or a single string: "Text to render" (defaults to white (255, 255, 255))
    """
    if isinstance(items, str):
        items = [(items, (255, 255, 255))]
    
    rendered = []
    for txt, color in items:
        for w in txt.split():
            img, b_off = render_yaldevi_word(w, color)
            rendered.append((img, b_off))
            
    if not rendered:
        return Image.new("RGBA", (1, 1), (0, 0, 0, 0))

    total_w = sum(r[0].width for r in rendered) + (len(rendered) - 1) * spacing
    max_h = max(r[0].height for r in rendered) + 20
    target_base = 50
    res = Image.new("RGBA", (total_w, max_h), (0, 0, 0, 0))
    cx = 0
    for w_img, b_off in rendered:
        top_y = target_base - b_off
        res.paste(w_img, (cx, top_y), w_img)
        cx += w_img.width + spacing
    bbox = res.getbbox()
    if bbox:
        res = res.crop(bbox)
    return res

def render_personal_brand_card(card_data: dict, out_filename: str, photo_path: str = None) -> Path:
    """Render 100% Pure Yaldevi Bold Dark Cyber Card with dynamic article content."""
    canvas = Image.new("RGB", CANVAS_SIZE, color=(3, 7, 20))

    # 1. Top Article Illustration / Photo (520px height)
    if photo_path and Path(photo_path).exists():
        try:
            top_photo = Image.open(photo_path).convert("RGB")
            # Fit crop to (W, 520)
            target_w, target_h = W, 520
            scale = max(target_w / top_photo.width, target_h / top_photo.height)
            new_w, new_h = int(top_photo.width * scale), int(top_photo.height * scale)
            top_resized = top_photo.resize((new_w, new_h), Image.Resampling.LANCZOS)
            
            # Center crop
            left = (new_w - target_w) // 2
            top = (new_h - target_h) // 2
            cropped = top_resized.crop((left, top, left + target_w, top + target_h))

            # Bottom gradient fade
            mask = Image.new("L", (target_w, target_h), 255)
            m_draw = ImageDraw.Draw(mask)
            fade_d = 140
            for y in range(target_h - fade_d, target_h):
                val = int(255 * (1 - (y - (target_h - fade_d)) / fade_d))
                m_draw.line([(0, y), (target_w, y)], fill=val)
            canvas.paste(cropped, (0, 0), mask)
        except Exception as e:
            logger.warning(f"Could not load photo {photo_path}: {e}")
            draw_temp = ImageDraw.Draw(canvas)
            draw_temp.rectangle([0, 0, W, 520], fill=(15, 23, 42))
    else:
        draw_temp = ImageDraw.Draw(canvas)
        draw_temp.rectangle([0, 0, W, 520], fill=(15, 23, 42))

    draw = ImageDraw.Draw(canvas)

    # 2. Pill Badge
    tag_text = card_data.get("card_tag", "TECH UPDATE").upper()
    badge_y = 520
    f_badge = ImageFont.truetype(SEGOE_BOLD_PATH, 18)
    bbox_tag = draw.textbbox((0, 0), tag_text, font=f_badge)
    badge_w = max(150, (bbox_tag[2] - bbox_tag[0]) + 40)
    badge_h = 42
    bx = (W - badge_w) // 2
    draw.rounded_rectangle([bx, badge_y, bx + badge_w, badge_y + badge_h], radius=8, fill=(245, 178, 25))
    draw.text((W // 2, badge_y + badge_h // 2), tag_text, font=f_badge, fill=(0, 0, 0), anchor="mm")

    # 3. Dynamic 3 Lines of Pure Yaldevi Bold Headlines
    l1_text = card_data.get("headline_line1")
    l2_text = card_data.get("headline_line2")
    l3_text = card_data.get("headline_line3")

    if not l1_text:
        # Fallback to card_title or default
        title = card_data.get("card_title", "Tech Update නවතම තොරතුරු")
        words = title.split()
        third = max(1, len(words) // 3)
        l1_text = " ".join(words[:third])
        l2_text = " ".join(words[third:2*third])
        l3_text = " ".join(words[2*third:])

    line1 = render_yaldevi_line([(l1_text, (245, 178, 25))])
    line2 = render_yaldevi_line([(l2_text, (255, 255, 255))]) if l2_text else None
    line3 = render_yaldevi_line([(l3_text, (56, 189, 248))]) if l3_text else None

    # Vertical positioning with dynamic spacing
    lines_to_render = [l for l in [line1, line2, line3] if l is not None]
    if len(lines_to_render) == 3:
        y_positions = [620, 705, 790]
    elif len(lines_to_render) == 2:
        y_positions = [650, 745]
    else:
        y_positions = [690]

    for line_img, y_pos in zip(lines_to_render, y_positions):
        canvas.paste(line_img, ((W - line_img.width) // 2, y_pos), line_img)

    # 4. Source Tag
    f_src = ImageFont.truetype(SEGOE_REG_PATH, 20)
    src_domain = card_data.get("source_domain", "wabetainfo.com")
    src_text = f"Source : {src_domain}"
    draw.text((W // 2, 885), src_text, font=f_src, fill=(148, 163, 184), anchor="mm")
    draw.line([(W // 2 - 180, 885), (W // 2 - 120, 885)], fill=(14, 165, 233), width=2)
    draw.line([(W // 2 + 120, 885), (W // 2 + 180, 885)], fill=(14, 165, 233), width=2)

    # 5. Footer Branding Bar
    footer_y = 960
    f_brand_name = ImageFont.truetype(SEGOE_BOLD_PATH, 24)
    f_brand_sub = ImageFont.truetype(SEGOE_REG_PATH, 22)

    bn_text = config.creator_name
    bp_text = "  |  "
    bs_text = f"{config.creator_title} & Tech Insights"

    bn_w = draw.textbbox((0, 0), bn_text, font=f_brand_name)[2] - draw.textbbox((0, 0), bn_text, font=f_brand_name)[0]
    bp_w = draw.textbbox((0, 0), bp_text, font=f_brand_sub)[2] - draw.textbbox((0, 0), bp_text, font=f_brand_sub)[0]
    bs_w = draw.textbbox((0, 0), bs_text, font=f_brand_sub)[2] - draw.textbbox((0, 0), bs_text, font=f_brand_sub)[0]

    foot_total = bn_w + bp_w + bs_w
    fx = (W - foot_total) // 2

    draw.line([(80, footer_y - 25), (W - 80, footer_y - 25)], fill=(30, 41, 59), width=1)

    draw.text((fx, footer_y), bn_text, font=f_brand_name, fill=(255, 255, 255))
    draw.text((fx + bn_w, footer_y), bp_text, font=f_brand_sub, fill=(100, 116, 139))
    draw.text((fx + bn_w + bp_w, footer_y), bs_text, font=f_brand_sub, fill=(245, 178, 25))

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    out_path = OUTPUT_DIR / out_filename
    canvas.save(out_path, quality=98)
    return out_path
