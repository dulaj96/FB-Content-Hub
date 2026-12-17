"""
Campus & Student Hub Video Reel Generator (720x1280, 24fps, Ultra-Cool 1-Thread Mode)
- Picks a fresh AI Study Tool / Free Course / Student Hack from E:/campus-fb-page
- Generates a punchy Sinhala script + 3-4 custom Gemini 2.5 Flash Image visuals
- Renders the final 9:16 Reel with the user's own recorded microphone voice + ambient BGM
"""

import base64
import json
import os
import subprocess
import sys
import tempfile
import time
from pathlib import Path
from typing import Any, Dict, List, Optional

import dotenv
import google.generativeai as genai
import imageio_ffmpeg
import requests
from PIL import Image, ImageEnhance, ImageFilter

from video_dubber import (
    FPS,
    VIDEO_H,
    VIDEO_W,
    compute_scene_durations_from_master_audio,
    find_browser_executable,
    get_audio_duration,
    render_clean_outlined_subtitle_png,
    sanitize_sinhala,
)

CAMPUS_REEL_PROMPT = """ඔබ 'Uni Gang LK' නම් ශ්‍රී ලාංකික විශ්වවිද්‍යාල සහ A/L සිසුන් සඳහා වන Facebook Reels පිටුවේ Script Writer ය.

ඔබට ලබා දෙන AI Study Tool / Free Course / Student Hack තොරතුරු භාවිතා කර, තත්පර 25–35ක **පට්ටම කෙටි, ආකර්ෂණීය, ස්වාභාවික සිංහල Short Reel Script එකක්** ලියන්න.

අනිවාර්ය නීති (AI Video Team Workflow):
1. 🎯 **Packaging & Retention Architect (පළමු තත්පර 4 Hook + Beat-by-Beat Flow):**
   - **Segment 1 (Hook - තත්පර 0–4):** Title එකේ පොරොන්දුව ක්ෂණිකව ඔප්පු කරන, කුතුහලය දනවන ප්‍රශ්නයක් ('පිටු 100ක PDF එකක් විනාඩි 2න් Podcast එකක් කරන්න පුළුවන් කිව්වොත් විශ්වාස කරනවද?').
   - **Segment 2 (Stakes & What it is):** මේ Tool/Opportunity එක මොකක්ද සහ කාටද වැදගත් කියලා කෙටියෙන් කියන්න (boring filler නැතුව).
   - **Segment 3 (Proof & How to use):** Website එකට ගිහින් පියවරෙන් පියවර කරන්නේ කොහොමද කියලා ප්‍රායෝගිකව කියන්න.
   - **Segment 4 (Payoff & Follow CTA):** 'මේ වගේ සුපිරි Study Hacks හැමදාම දැනගන්න අපේ Uni Gang LK පේජ් එක Follow කරලා, යාලුවන්ටත් Share කරන්න!'
   - සම්පූර්ණ කතාව **හරියටම segments 4ක්** ලෙස බෙදන්න (එක් segment එකක් **වචන 14–22ක්** වන පරිදි කෙටියෙන් හා පැහැදිලිව ලියන්න).
   - **Fact-Check Rule:** කිසිම වෙලාවක බොරු statistics, Z-scores, deadlines හෝ fees හදන්න එපා.
2. 🖼️ `visual_prompt`: ඒ ඒ segment එකට ගැලපෙන clean, modern, photorealistic editorial image prompt එකක් ඉංග්‍රීසියෙන් (no text/words/letters in image).
3. 📺 `subtitle`: තිරයේ පෙන්වන කෙටි සිංහල පේළි 1–2ක් (උපරිම අකුරු 48ක්).
4. 📝 `caption`: කුතුහලය දනවන කෙටි Hook මාතෘකාවකින් පටන් ගෙන පේළි 2–3කින් අවසන් වෙන සිංහල විස්තරය.

STRICT JSON OUTPUT ONLY:
{
  "segments": [
    {
      "narration": "Campus යන ඔයා තාම මේ Free AI Tool එක දන්නේ නැද්ද?",
      "subtitle": "Campus යන ඔයා තාම මේ\nFree AI Tool එක දන්නේ නැද්ද?",
      "visual_prompt": "modern university student using laptop in sunlit library, clean editorial photography"
    }
  ],
  "caption": "කුතුහලය දනවන කෙටි Hook මාතෘකාව...\n\nවිස්තරය...",
  "hashtags": ["#CampusHubSL", "#AIForStudents", "#FreeCourses", "#SriLanka"]
}
"""


def _generate_gemini_image(prompt: str, api_key: str, out_jpg: Path) -> bool:
    try:
        url = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-2.5-flash-image:generateContent?key={api_key}"
        r = requests.post(
            url,
            json={"contents": [{"parts": [{"text": f"{prompt}. No text, no letters, no watermarks, crisp lighting."}]}]},
            timeout=30,
        )
        if r.status_code == 200:
            parts = r.json().get("candidates", [{}])[0].get("content", {}).get("parts", [])
            for pt in parts:
                inline = pt.get("inlineData")
                if inline and inline.get("data"):
                    raw = base64.b64decode(inline["data"])
                    if len(raw) > 10000:
                        out_jpg.write_bytes(raw)
                        return True
    except Exception:
        pass
    return False


def _fit_vertical_slide(src_img: Path, out_jpg: Path):
    from PIL import ImageOps
    with Image.open(src_img) as im:
        im = im.convert("RGB")
        # Full-screen blurred backdrop + crisp uncropped foreground so nothing is ever cut off
        bg = ImageOps.fit(im, (VIDEO_W, VIDEO_H), method=Image.Resampling.LANCZOS)
        bg = bg.filter(ImageFilter.GaussianBlur(radius=24))
        bg = ImageEnhance.Brightness(bg).enhance(0.35)
        fg = ImageOps.contain(im, (int(VIDEO_W * 0.94), int(VIDEO_H * 0.62)), method=Image.Resampling.LANCZOS)
        bg.paste(fg, ((VIDEO_W - fg.width) // 2, int(VIDEO_H * 0.14) + (int(VIDEO_H * 0.62) - fg.height) // 2))
        bg.save(out_jpg, "JPEG", quality=92)


def _capture_website_screenshots(url: str, sess_dir: Path, count: int = 4) -> List[Path]:
    """Capture real desktop screenshots of the actual AI tool / course website via Headless Chrome."""
    browser_bin = find_browser_executable()
    if not browser_bin or not url or not url.startswith("http"):
        return []
    saved: List[Path] = []
    chrome_prof = sess_dir / "chrome_ss"
    try:
        raw_png = sess_dir / "site_raw_0.png"
        subprocess.run(
            [
                browser_bin, "--headless=new", "--disable-gpu", "--no-first-run",
                "--no-default-browser-check", f"--user-data-dir={chrome_prof}",
                "--hide-scrollbars", "--window-size=1280,1600",
                f"--screenshot={raw_png}", url,
            ],
            capture_output=True, timeout=25,
        )
        if raw_png.exists() and raw_png.stat().st_size > 15000:
            with Image.open(raw_png) as full_im:
                full_im = full_im.convert("RGB")
                w, h = full_im.size
                # Slice top hero + scrolled sections into crisp 1280x800 views
                offsets = [0, min(400, max(0, h - 800)), min(750, max(0, h - 800)), 0]
                for idx in range(count):
                    y0 = offsets[idx % len(offsets)]
                    crop_im = full_im.crop((0, y0, w, min(h, y0 + 800)))
                    crop_p = sess_dir / f"site_crop_{idx}.jpg"
                    crop_im.save(crop_p, "JPEG", quality=92)
                    slide_p = sess_dir / f"slide_{idx}.jpg"
                    _fit_vertical_slide(crop_p, slide_p)
                    saved.append(slide_p)
    except Exception:
        pass
    return saved


def _fetch_wikimedia_real_photo(query: str, out_raw: Path) -> bool:
    """Fetch a real photograph from Wikipedia/Wikimedia Commons for real campuses & landmarks."""
    q_lower = (query or "").lower()
    known_campuses = [
        ("peradeniya", "University of Peradeniya"),
        ("moratuwa", "University of Moratuwa"),
        ("colombo", "University of Colombo"),
        ("jayewardenepura", "University of Sri Jayewardenepura"),
        ("mit", "Massachusetts Institute of Technology"),
        ("oxford", "University of Oxford"),
        ("cambridge", "University of Cambridge"),
        ("harvard", "Harvard University"),
        ("stanford", "Stanford University"),
    ]
    search_q = next((full for key, full in known_campuses if key in q_lower), " ".join(query.split()[:5]))
    try:
        r = requests.get(
            "https://en.wikipedia.org/w/api.php",
            params={
                "action": "query",
                "generator": "search",
                "gsrsearch": search_q,
                "gsrlimit": 5,
                "prop": "pageimages",
                "piprop": "thumbnail|original",
                "pithumbsize": 1280,
                "format": "json",
            },
            headers={"User-Agent": "UniGangLK/1.0"},
            timeout=12,
        )
        if r.status_code != 200:
            return False
        pages = (r.json().get("query") or {}).get("pages") or {}
        for p in pages.values():
            img_url = (p.get("thumbnail") or {}).get("source") or (p.get("original") or {}).get("source")
            if not img_url or img_url.lower().endswith(".svg"):
                continue
            ir = requests.get(img_url, headers={"User-Agent": "UniGangLK/1.0"}, timeout=15)
            if ir.status_code == 200 and len(ir.content) > 15000:
                out_raw.write_bytes(ir.content)
                return True
    except Exception:
        pass
    return False


def prepare_campus_reel_script() -> Dict[str, Any]:
    campus_dir = Path(r"E:\campus-fb-page")
    env_file = campus_dir / ".env"
    if env_file.exists():
        dotenv.load_dotenv(env_file, override=True)
    api_key = os.getenv("GEMINI_API_KEY", "").strip()
    if not api_key:
        raise RuntimeError("GEMINI_API_KEY not found.")

    if str(campus_dir) not in sys.path:
        sys.path.insert(0, str(campus_dir))
    from src.discover import fetch_student_candidates

    cands = fetch_student_candidates()
    if not cands:
        raise RuntimeError("No Campus topics found.")
    idx_file = Path(r"E:\fb-content-hub\backend\assets\.campus_reel_idx")
    c_idx = 0
    try:
        if idx_file.exists():
            c_idx = int(idx_file.read_text(encoding="utf-8").strip() or "0")
    except Exception:
        c_idx = 0
    chosen = cands[c_idx % len(cands)]
    try:
        idx_file.write_text(str((c_idx + 1) % len(cands)), encoding="utf-8")
    except Exception:
        pass

    genai.configure(api_key=api_key)
    model = genai.GenerativeModel(
        model_name="gemini-3.5-flash-lite",
        system_instruction=CAMPUS_REEL_PROMPT,
        generation_config={"response_mime_type": "application/json", "temperature": 0.45},
    )
    resp = model.generate_content(f"Topic: {chosen.title}\nCategory: {chosen.category}\nDetails: {chosen.summary}")
    raw = (resp.text or "").strip()
    if raw.startswith("```json"):
        raw = raw[7:]
    if raw.startswith("```"):
        raw = raw[3:]
    if raw.endswith("```"):
        raw = raw[:-3]
    data = json.loads(raw.strip(), strict=False)
    segs = data.get("segments", [])[:6]
    clean_segs = []
    for s in segs:
        narr = sanitize_sinhala(s.get("narration", ""))
        sub = sanitize_sinhala(s.get("subtitle", "") or narr)
        vp = str(s.get("visual_prompt", "") or chosen.title).strip()
        if narr:
            clean_segs.append({"narration": narr, "subtitle": sub, "visual_prompt": vp})

    sess_dir = Path(tempfile.mkdtemp(prefix="campus_reel_"))
    if chosen.category != "campus_rankings":
        _capture_website_screenshots(chosen.url, sess_dir, count=min(2, len(clean_segs)))
    for i, seg in enumerate(clean_segs):
        slide_p = sess_dir / f"slide_{i}.jpg"
        if slide_p.exists():
            continue
        raw_p = sess_dir / f"raw_{i}.png"
        got_real = False
        if chosen.category == "campus_rankings":
            got_real = _fetch_wikimedia_real_photo(seg["visual_prompt"], raw_p)
        if got_real or _generate_gemini_image(seg["visual_prompt"], api_key, raw_p) or _fetch_wikimedia_real_photo(seg["visual_prompt"], raw_p):
            _fit_vertical_slide(raw_p, slide_p)
        else:
            existing = sorted(sess_dir.glob("slide_*.jpg"))
            if existing:
                slide_p.write_bytes(existing[0].read_bytes())
            else:
                # Never leave a blank blue screen: fetch a real university/study photo
                fallback_urls = [
                    "https://images.unsplash.com/photo-1523050854058-8df90110c9f1?w=1080",
                    "https://images.unsplash.com/photo-1541339907198-e08756dedf3f?w=1080",
                    "https://images.unsplash.com/photo-1516321318423-f06f85e504b3?w=1080",
                    "https://images.unsplash.com/photo-1434030216411-0b793f4b4173?w=1080",
                ]
                saved_fb = False
                try:
                    fb_r = requests.get(fallback_urls[i % len(fallback_urls)], timeout=12)
                    if fb_r.status_code == 200 and len(fb_r.content) > 15000:
                        raw_p.write_bytes(fb_r.content)
                        _fit_vertical_slide(raw_p, slide_p)
                        saved_fb = True
                except Exception:
                    pass
                if not saved_fb:
                    Image.new("RGB", (VIDEO_W, VIDEO_H), (15, 23, 42)).save(slide_p, "JPEG", quality=90)

    group_invite = (
        "\n\n🎓 අපේ Campus ගැන්සියත් එක්ක එකතු වෙන්න Groups වලට Join වෙන්න:\n"
        "👉 The Uni Gang - කැම්පස් ගැන්සිය: https://web.facebook.com/share/g/18yVyCTF6L/\n"
        "👉 Uni Gang of Singles - තනිකඩයින්ගේ කැම්පස් ගැන්සිය: https://web.facebook.com/share/g/195PMfK95A/"
    )
    return {
        "session_dir": str(sess_dir),
        "source_title": chosen.title,
        "source_url": chosen.url,
        "segments": clean_segs,
        "caption": sanitize_sinhala(data.get("caption", "")) + group_invite,
        "hashtags": data.get("hashtags", ["#CampusHubSL", "#AIForStudents", "#SriLanka"]),
    }


def prepare_campus_reel_from_screenshots(
    image_paths: List[Path],
    topic_hint: str = "",
) -> Dict[str, Any]:
    """Analyze user-uploaded screenshots in order, write a matching Uni Gang LK Sinhala script, and prepare slides."""
    campus_dir = Path(r"E:\campus-fb-page")
    env_file = campus_dir / ".env"
    if env_file.exists():
        dotenv.load_dotenv(env_file, override=True)
    api_key = os.getenv("GEMINI_API_KEY", "").strip()
    if not api_key:
        raise RuntimeError("GEMINI_API_KEY not found.")

    if not image_paths:
        raise RuntimeError("Please upload at least 1 screenshot.")

    sess_dir = Path(tempfile.mkdtemp(prefix="campus_ss_"))
    pil_imgs: List[Image.Image] = []
    for idx, p in enumerate(image_paths[:8]):
        slide_p = sess_dir / f"slide_{idx}.jpg"
        _fit_vertical_slide(p, slide_p)
        with Image.open(p) as im:
            pil_imgs.append(im.convert("RGB"))

    genai.configure(api_key=api_key)
    model = genai.GenerativeModel(
        model_name="gemini-3.5-flash-lite",
        system_instruction=CAMPUS_REEL_PROMPT,
        generation_config={"response_mime_type": "application/json", "temperature": 0.4},
    )
    prompt_parts: List[Any] = []
    for idx, im in enumerate(pil_imgs):
        prompt_parts.append(f"Screenshot {idx + 1}:")
        prompt_parts.append(im)
    prompt_parts.append(
        f"Topic hint: {topic_hint or 'AI Study Tool / Student Tutorial'}. "
        f"Write EXACTLY {len(pil_imgs)} detailed segments (22–32 Sinhala words per segment, 2–3 clear sentences each — DO NOT make them too short!) — one thorough, beginner-friendly STEP-BY-STEP Sinhala narration & subtitle per screenshot in order. "
        f"CRITICAL: Segment 1 MUST first clearly explain WHAT this tool/website is and WHY it helps students (assuming the viewer has never heard of it before!) + Step 1 ('පළවෙනියටම...'). "
        f"Middle segments must explain the exact steps on each screenshot ('ඊළඟට...', 'දැන් මෙතන...') so ANYONE can follow easily. "
        f"Last segment must show the final benefit + Uni Gang LK Follow CTA. Return strict JSON."
    )
    resp = model.generate_content(prompt_parts)
    raw = (resp.text or "").strip()
    if raw.startswith("```json"):
        raw = raw[7:]
    if raw.startswith("```"):
        raw = raw[3:]
    if raw.endswith("```"):
        raw = raw[:-3]
    data = json.loads(raw.strip(), strict=False)
    segs = data.get("segments", [])[:len(pil_imgs)]
    clean_segs = []
    for s in segs:
        narr = sanitize_sinhala(s.get("narration", ""))
        sub = sanitize_sinhala(s.get("subtitle", "") or narr)
        if narr:
            clean_segs.append({"narration": narr, "subtitle": sub, "visual_prompt": ""})
    if not clean_segs:
        raise ValueError("Could not generate script from screenshots.")

    return {
        "session_dir": str(sess_dir),
        "source_title": topic_hint or "Uni Gang LK Tutorial Reel",
        "source_url": "",
        "segments": clean_segs,
        "caption": sanitize_sinhala(data.get("caption", "")),
        "hashtags": data.get("hashtags", ["#UniGangLK", "#AIForStudents", "#SriLanka"]),
    }


def _render_unigang_cta_slide(browser_bin: str, nirmala_b64: str, out_jpg: Path, tmp_dir: Path):
    """Render a sleek 9:16 Uni Gang LK Follow & Share CTA card for the final segment."""
    font_css = (
        f"@font-face {{ font-family: 'NirmalaBold'; src: url('data:font/ttf;base64,{nirmala_b64}') format('truetype'); font-weight: 700; }}"
        if nirmala_b64 else ""
    )
    logo_file = Path(r"E:\fb-content-hub\backend\assets\unigang_logo.png")
    logo_html = (
        f'<img src="{logo_file.as_uri()}" '
        'style="width:140px;height:140px;border-radius:28px;object-fit:cover;'
        'border:3px solid rgba(52,211,153,0.75);box-shadow:0 12px 30px rgba(0,0,0,0.6);margin:0 auto 22px auto;display:block;" />'
        if logo_file.exists() else ""
    )
    html = f"""<!DOCTYPE html>
<html><head><meta charset="utf-8" />
<style>
  {font_css}
  * {{ box-sizing: border-box; margin: 0; padding: 0; }}
  html, body {{
    width: {VIDEO_W}px; height: {VIDEO_H}px; overflow: hidden;
    font-family: 'NirmalaBold', 'Nirmala UI', sans-serif;
    background: radial-gradient(circle at 50% 35%, #064e3b 0%, #020617 75%);
    display: flex; align-items: center; justify-content: center;
  }}
  .card {{
    width: 86%; padding: 54px 38px; border-radius: 32px; text-align: center;
    background: rgba(15, 23, 42, 0.85);
    border: 2px solid rgba(52, 211, 153, 0.55);
    box-shadow: 0 24px 60px rgba(0, 0, 0, 0.75);
  }}
  .badge {{
    display: inline-block; padding: 10px 26px; border-radius: 999px;
    background: linear-gradient(90deg, #10b981, #06b6d4);
    color: #020617; font-size: 24px; font-weight: 700; letter-spacing: 1.5px;
    margin-bottom: 28px;
  }}
  .headline {{
    color: #f8fafc; font-size: 40px; font-weight: 700; line-height: 1.4;
    margin-bottom: 34px;
  }}
  .btn-row {{
    display: flex; flex-direction: column; gap: 16px; align-items: center;
  }}
  .btn-follow {{
    background: #10b981; color: #020617; font-size: 28px; font-weight: 700;
    padding: 16px 40px; border-radius: 999px; width: 100%;
  }}
  .btn-share {{
    background: rgba(255,255,255,0.1); color: #fde047; font-size: 24px; font-weight: 700;
    padding: 14px 32px; border-radius: 999px; border: 1px solid rgba(250,204,21,0.45); width: 100%;
  }}
</style></head>
<body>
  <div class="card">
    {logo_html}
    <div class="badge">🎓 UNI GANG LK</div>
    <div class="headline">මේ වගේ සුපිරි Study Hacks<br/>හැමදාම දැනගන්න!</div>
    <div class="btn-row">
      <div class="btn-follow">👍 Follow Uni Gang LK</div>
      <div class="btn-share">❤️ යාලුවන්ටත් Share කරන්න!</div>
    </div>
  </div>
</body></html>"""
    html_file = tmp_dir / "unigang_cta.html"
    html_file.write_text(html, encoding="utf-8")
    png_tmp = tmp_dir / "unigang_cta.png"
    subprocess.run(
        [
            browser_bin, "--headless=new", "--disable-gpu", "--no-first-run",
            "--no-default-browser-check", f"--user-data-dir={tmp_dir / 'chrome_cta'}",
            "--hide-scrollbars", f"--window-size={VIDEO_W},{VIDEO_H}",
            f"--screenshot={png_tmp}", html_file.as_uri(),
        ],
        capture_output=True, timeout=30, check=True,
    )
    Image.open(png_tmp).convert("RGB").save(out_jpg, "JPEG", quality=92)


def render_campus_reel_with_voice(
    session_dir: Path,
    custom_audio_path: Path,
    segments: List[Dict[str, Any]],
    caption: str = "",
    hashtags: Optional[List[str]] = None,
    source_title: str = "",
    source_url: str = "",
    voice_vol: float = 1.5,
    bgm_vol: float = 0.15,
) -> Dict[str, Any]:
    ffmpeg_exe = imageio_ffmpeg.get_ffmpeg_exe()
    browser_bin = find_browser_executable()
    if not browser_bin:
        raise RuntimeError("Chrome or Edge browser not found.")

    nirmala_b64 = ""
    nirmala_path = Path(r"E:\sinhala-stories-fb\assets\fonts\Nirmala-Bold.ttf")
    if nirmala_path.exists():
        nirmala_b64 = base64.b64encode(nirmala_path.read_bytes()).decode("utf-8")

    output_dir = Path(r"E:\fb-content-hub\backend\static\outputs")
    output_dir.mkdir(parents=True, exist_ok=True)
    out_mp4 = output_dir / f"campus_reel_{int(time.time())}.mp4"

    with tempfile.TemporaryDirectory(prefix="campus_rend_") as td:
        tmp_dir = Path(td)
        master_wav = tmp_dir / "campus_voice.wav"
        conv = subprocess.run(
            [ffmpeg_exe, "-y", "-i", str(custom_audio_path), "-ac", "1", "-ar", "24000", str(master_wav)],
            capture_output=True, text=True, timeout=60,
        )
        if conv.returncode != 0 or not master_wav.exists():
            raise RuntimeError("Could not decode recorded audio.")

        total_duration = get_audio_duration(ffmpeg_exe, master_wav) + 0.35
        seg_durations = compute_scene_durations_from_master_audio(master_wav, segments, total_duration)

        scene_mp4s: List[Path] = []
        for i, seg in enumerate(segments):
            dur = seg_durations[i]
            frames = max(24, int(round(dur * FPS)))
            slide_jpg = session_dir / f"slide_{i}.jpg"
            has_custom_ss = any(session_dir.glob(f"raw_up_{i}.*"))
            if i == len(segments) - 1 and not has_custom_ss:
                try:
                    cta_jpg = tmp_dir / f"cta_{i}.jpg"
                    _render_unigang_cta_slide(browser_bin, nirmala_b64, cta_jpg, tmp_dir)
                    slide_jpg = cta_jpg
                except Exception:
                    pass
            if not slide_jpg.exists():
                slide_jpg = session_dir / "slide_0.jpg"
            sub_png = tmp_dir / f"csub_{i}.png"
            render_clean_outlined_subtitle_png(browser_bin, nirmala_b64, seg.get("subtitle", seg["narration"]), i, sub_png, tmp_dir)

            zoom_expr = f"1+0.06*(on/{frames})" if i % 2 == 0 else f"1.06-0.06*(on/{frames})"
            fc = (
                f"[0:v]zoompan=z='{zoom_expr}':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)'"
                f":d={frames}:s={VIDEO_W}x{VIDEO_H}:fps={FPS},format=yuv420p[bg];"
                f"[bg][1:v]overlay=0:0:shortest=1,format=yuv420p[v]"
            )
            sc_mp4 = tmp_dir / f"sc_{i}.mp4"
            proc = subprocess.run(
                [
                    ffmpeg_exe, "-y", "-i", str(slide_jpg), "-loop", "1", "-i", str(sub_png),
                    "-filter_complex", fc, "-map", "[v]", "-an",
                    "-c:v", "libx264", "-threads", "1", "-preset", "ultrafast", "-crf", "22",
                    "-t", f"{dur:.3f}", str(sc_mp4),
                ],
                capture_output=True, text=True, timeout=90,
            )
            if proc.returncode != 0:
                raise RuntimeError(f"FFmpeg campus scene {i} failed: {proc.stderr[-300:]}")
            scene_mp4s.append(sc_mp4)

        concat_txt = tmp_dir / "concat.txt"
        concat_txt.write_text("\n".join(f"file '{p.as_posix()}'" for p in scene_mp4s), encoding="utf-8")
        from bgm_picker import pick_next_bgm
        bgm_path = pick_next_bgm()
        fade_out = max(0.5, total_duration - 0.35)
        vf = (
            "highpass=f=85,lowpass=f=10000,afftdn=nf=-28,"
            "equalizer=f=180:t=q:w=1.2:g=3.0,equalizer=f=3200:t=q:w=1.4:g=3.5,equalizer=f=6500:t=q:w=1.8:g=2.0,"
            "acompressor=threshold=-20dB:ratio=3.5:attack=8:release=120:makeup=4dB,"
            "alimiter=limit=0.95:attack=5:release=50,"
            f"volume={max(0.3, min(3.0, float(voice_vol))):.2f},"
            f"afade=t=in:st=0:d=0.10,afade=t=out:st={fade_out:.2f}:d=0.30"
        )

        if bgm_path.exists() and float(bgm_vol) > 0.001:
            fc_mux = (
                f"[1:a:0]{vf}[v_aud];"
                f"[2:a:0]volume={max(0.0, min(0.6, float(bgm_vol))):.2f},afade=t=in:st=0:d=0.5,afade=t=out:st={fade_out:.2f}:d=0.4[bgm_aud];"
                f"[v_aud][bgm_aud]amix=inputs=2:duration=first:dropout_transition=2:normalize=0[aout]"
            )
            mux_cmd = [
                ffmpeg_exe, "-y", "-f", "concat", "-safe", "0", "-i", str(concat_txt),
                "-i", str(master_wav), "-stream_loop", "-1", "-i", str(bgm_path),
                "-filter_complex", fc_mux, "-map", "0:v:0", "-map", "[aout]",
                "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-ar", "44100", "-ac", "2",
                "-t", f"{total_duration:.2f}", str(out_mp4),
            ]
        else:
            mux_cmd = [
                ffmpeg_exe, "-y", "-f", "concat", "-safe", "0", "-i", str(concat_txt),
                "-i", str(master_wav), "-map", "0:v:0", "-map", "1:a:0",
                "-c:v", "copy", "-af", vf, "-c:a", "aac", "-b:a", "192k", "-ar", "44100", "-ac", "2",
                "-shortest", str(out_mp4),
            ]
        proc = subprocess.run(mux_cmd, capture_output=True, text=True, timeout=90)
        if proc.returncode != 0:
            raise RuntimeError("FFmpeg campus mux failed")

    tags = " ".join(hashtags or ["#CampusHubSL", "#AIForStudents", "#SriLanka"])
    return {
        "caption": f"{caption}\n\n{tags}".strip(),
        "first_comment": f"📌 Link: {source_url}" if source_url else "",
        "video_path": str(out_mp4),
        "duration_sec": round(total_duration, 1),
        "source_title": source_title or "Campus Reel",
        "source_url": source_url,
    }
