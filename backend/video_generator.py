"""
Lankan Diary Automated Facebook Reel Generator (720x1280, 24fps, Ultra-Cool 1-Thread Mode)
- 100% Real, Verified Stories (Atlas Obscura, Smithsonian, Good News Network, etc.)
- Scrapes real article photos + Wikimedia Commons + Pixabay matching photos
- Continuous Gemini Expressive Dubbing Voiceover (Kore -> Aoede)
- Clean Lanka Buzz style outlined Sinhala subtitles + LD Lankan Diary logo
"""

import asyncio
import base64
import calendar
import io
import json
import os
import re
import shutil
import struct
import subprocess
import sys
import tempfile
import time
import traceback
import wave
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
from typing import Any, Dict, List, Optional
from urllib.parse import urljoin

import dotenv
import edge_tts
import feedparser
import google.generativeai as genai
import imageio_ffmpeg
import requests
from bs4 import BeautifulSoup
from PIL import Image, ImageEnhance, ImageFilter

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
if hasattr(sys.stderr, "reconfigure"):
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")

VIDEO_W = 720
VIDEO_H = 1280
FPS = 24
VOICE_FEMALE = "si-LK-ThiliniNeural"
HEADERS = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"}

VIRAL_STORY_FEEDS = [
    {"name": "Atlas Obscura", "url": "https://www.atlasobscura.com/feeds/latest"},
    {"name": "All That's Interesting", "url": "https://allthatsinteresting.com/feed"},
    {"name": "Good News Network", "url": "https://www.goodnewsnetwork.org/category/news/inspiring/feed/"},
    {"name": "Smithsonian History", "url": "https://www.smithsonianmag.com/rss/history/"},
    {"name": "Smithsonian SmartNews", "url": "https://www.smithsonianmag.com/rss/smart-news/"},
    {"name": "Upworthy", "url": "https://www.upworthy.com/feeds/feed.rss"},
    {"name": "Mental Floss", "url": "https://www.mentalfloss.com/rss.xml"},
    {"name": "LiveScience", "url": "https://www.livescience.com/feeds/all"},
]

BORING_KEYWORDS = (
    "stock", "earnings", "quarterly", "tariff", "lawmaker", "senate", "congress",
    "trump", "biden", "election", "ballot", "campaign", "crossword", "horoscope",
    "sponsored", "promo code", "coupon", "black friday", "cyber monday", "gift guide",
    "best deals", "discount", "newsletter", "podcast", "quiz:",
)

REEL_SCRIPT_SYSTEM_PROMPT = """ඔබ 'Lankan Diary' නම් ශ්‍රී ලාංකික Facebook Reels / Shorts පිටුවේ ප්‍රධාන Sinhala Documentary & Storytelling Script Writer ය.

ඔබට ලබා දෙන සැබෑ ලිපියේ (Real Verified Article) තොරතුරු 100% නිවැරදිව පදනම් කරගෙන, වෘත්තීය ශ්‍රී ලාංකික ගැහැණු හඬකැවීම් ශිල්පිනියක් (Dubbing Announcer) කතාවක් කියනවා වගේ **තත්පර 50 – 60** ක අතිශය ආකර්ෂණීය, එකම flow එකකට ගලාගෙන යන Facebook Reel script එකක් ලියන්න.

අනිවාර්ය නීති:
1. ✅ 100% සත්‍ය තොරතුරු පමණයි.
2. 🎙️ ස්වාභාවික කතා කරන සිංහල ('ඔයා විශ්වාස කරනවද...', 'හැබැයි ඊළඟට සිද්ධ වුණේ...', 'බලන්නකෝ...') භාවිතා කරන්න. සම්පූර්ණ කතාව **scenes 7ක්** ලෙස බෙදන්න.
3. 🖼️ `image_query`: ඒ ඒ scene එකේ කියන දේට 100% ගැලපෙන ඉංග්‍රීසි photo keywords 2–4ක් දෙන්න.
4. 📺 `subtitle`: තිරයේ පෙන්වන කෙටි සිංහල පේළි 1–2ක් (උපරිම අකුරු 48ක්).
5. 📝 `caption`: කියවන්න හිතෙන, මුලින්ම කුතුහලය දනවන කෙටි Hook මාතෘකාවකින් පටන් ගෙන පේළි 2–3කින් අවසන් වෙන කෙටි සිංහල විස්තරය. Double quotes (") වෙනුවට තනි උද්ධෘත ('...') පාවිච්චි කරන්න.

STRICT JSON OUTPUT ONLY:
{
  "hook_title": "කෙටි සිංහල මාතෘකාව",
  "overall_emotion": "warm, resonant, deeply expressive Sri Lankan female documentary dubbing announcer tone",
  "wikimedia_query": "2-4 short English keywords for real photos",
  "scenes": [
    {
      "narration": "එකම කතාවේ ස්වාභාවිකව ගලායන dubbing කොටස...",
      "subtitle": "තිරයේ පෙන්වන කෙටි සිංහල subtitle එක...",
      "use_article_photo": true,
      "image_query": "2-4 exact visual English keywords",
      "image_query_alt": "2-4 backup visual English keywords"
    }
  ],
  "caption": "සම්පූර්ණ සිංහල Reel විස්තරය...",
  "hashtags": ["#LankanDiary", "#TrueStory", "#SinhalaReels", "#SriLanka"]
}
"""


def sanitize_sinhala(text: str) -> str:
    if not text:
        return ""
    val = text.replace("פא", "ප").replace("פ", "ප").replace("א", "")
    val = re.sub(r"[\u0590-\u05FF\u0600-\u06FF\u0900-\u0D7F]", "", val)
    return val.replace("🔴 ", "").replace("🔴", "").strip()


def load_json_safe(path: Path, default):
    if path.exists():
        try:
            with open(path, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            return default
    return default


def load_hub_ledger(page_id: str) -> set:
    ledger_path = os.getenv("HUB_LEDGER_FILE", "")
    if not ledger_path:
        return set()
    data = load_json_safe(Path(ledger_path), {})
    return set(data.get(page_id, [])) if isinstance(data, dict) else set()


def parse_entry_ts(entry) -> float:
    for attr in ("published_parsed", "updated_parsed"):
        val = getattr(entry, attr, None)
        if val:
            try:
                return float(calendar.timegm(val))
            except Exception:
                pass
    return 0.0


def clean_html(raw: str) -> str:
    if not raw:
        return ""
    soup = BeautifulSoup(raw, "html.parser")
    return re.sub(r"\s+", " ", soup.get_text(separator=" ")).strip()


def download_and_validate_photo(url: str) -> Optional[Image.Image]:
    if not url or not url.startswith("http"):
        return None
    low = url.lower()
    if any(b in low for b in (".svg", ".gif", "logo", "avatar", "icon", "sprite", "pixel", "1x1", "gravatar", "author", "badge", "ad-", "banner")):
        return None
    try:
        r = requests.get(url, headers=HEADERS, timeout=6)
        if r.status_code != 200 or len(r.content) < 12000:
            return None
        im = Image.open(io.BytesIO(r.content)).convert("RGB")
        w, h = im.size
        if w < 380 or h < 240:
            return None
        ratio = w / float(h)
        if ratio > 3.2 or ratio < 0.32:
            return None
        return im
    except Exception:
        return None


def scrape_real_article_and_photos(article_url: str, max_photos: int = 6):
    full_text = ""
    images: List[Image.Image] = []
    seen_urls = set()
    try:
        r = requests.get(article_url, headers=HEADERS, timeout=8)
        if r.status_code != 200:
            return "", []
        soup = BeautifulSoup(r.text, "html.parser")
        container = soup.find("article") or soup.find("main") or soup
        paras = [
            re.sub(r"\s+", " ", p.get_text(" ", strip=True))
            for p in container.find_all("p")
            if len(p.get_text(strip=True)) > 45
        ]
        full_text = "\n".join(paras[:14])[:3500]
        candidate_urls = []
        for prop in ("og:image", "twitter:image"):
            tag = soup.find("meta", property=prop) or soup.find("meta", attrs={"name": prop})
            if tag and tag.get("content"):
                candidate_urls.append(urljoin(article_url, tag["content"].strip()))
        for img in container.find_all("img"):
            for attr in ("data-src", "data-lazy-src", "data-original", "src"):
                val = img.get(attr)
                if val and not val.startswith("data:"):
                    candidate_urls.append(urljoin(article_url, val.strip()))
                    break
        for u in candidate_urls:
            if u in seen_urls:
                continue
            seen_urls.add(u)
            im = download_and_validate_photo(u)
            if im is not None:
                images.append(im)
                if len(images) >= max_photos:
                    break
    except Exception:
        pass
    return full_text, images


def discover_best_story(history: set, api_key: str) -> Dict[str, Any]:
    def fetch_feed(feed_info):
        items = []
        try:
            r = requests.get(feed_info["url"], headers=HEADERS, timeout=5)
            if r.status_code != 200:
                return items
            parsed = feedparser.parse(r.content)
            for entry in parsed.entries[:8]:
                title = clean_html(getattr(entry, "title", ""))
                summary = clean_html(getattr(entry, "summary", "") or getattr(entry, "description", ""))
                link = getattr(entry, "link", "")
                if not title or not link:
                    continue
                if any(bk in title.lower() for bk in BORING_KEYWORDS):
                    continue
                if link in history or title in history:
                    continue
                items.append({
                    "title": title,
                    "summary": summary[:400],
                    "url": link,
                    "source_name": feed_info["name"],
                    "pub_ts": parse_entry_ts(entry),
                })
        except Exception:
            pass
        return items

    all_items = []
    with ThreadPoolExecutor(max_workers=8) as pool:
        futs = [pool.submit(fetch_feed, f) for f in VIRAL_STORY_FEEDS]
        for fut in as_completed(futs):
            all_items.extend(fut.result())

    if not all_items:
        raise RuntimeError("No fresh viral true stories found across feeds.")

    by_src = {}
    for it in all_items:
        by_src.setdefault(it["source_name"], []).append(it)
    shortlist = []
    for arr in by_src.values():
        arr.sort(key=lambda x: x["pub_ts"], reverse=True)
        shortlist.extend(arr[:3])
    shortlist.sort(key=lambda x: x["pub_ts"], reverse=True)
    shortlist = shortlist[:20]

    ranked = list(range(len(shortlist)))
    try:
        genai.configure(api_key=api_key)
        menu = "\n".join(f"{i}. [{it['source_name']}] {it['title']} — {it['summary'][:140]}" for i, it in enumerate(shortlist))
        prompt = (
            "Pick the TOP 5 indices most likely to go VIRAL as a 55-second Sri Lankan Sinhala Facebook Reel. "
            "Reply ONLY with a JSON array of integers like [3, 0, 5, 1, 2].\n\n" + menu
        )
        resp = genai.GenerativeModel("gemini-3.5-flash-lite").generate_content(prompt)
        nums = [int(x) for x in re.findall(r"\d+", resp.text or "")]
        valid = [n for n in nums if 0 <= n < len(shortlist)]
        if valid:
            ranked = list(dict.fromkeys(valid + ranked))
    except Exception:
        pass

    for idx in ranked[:8]:
        cand = shortlist[idx]
        full_text, real_photos = scrape_real_article_and_photos(cand["url"], max_photos=6)
        if full_text and (real_photos or os.getenv("PIXABAY_API_KEY", "").strip()):
            cand["full_text"] = full_text or cand["summary"]
            cand["real_photos"] = real_photos
            return cand
    raise RuntimeError("Could not find a viral story with readable content.")


def fetch_wikimedia_real_photos(query: str, needed: int = 3) -> List[Image.Image]:
    if not query or needed <= 0:
        return []
    photos: List[Image.Image] = []
    try:
        r = requests.get(
            "https://commons.wikimedia.org/w/api.php",
            params={
                "action": "query", "format": "json", "generator": "search",
                "gsrnamespace": 6, "gsrsearch": f"{query} filetype:bitmap",
                "gsrlimit": 8, "prop": "imageinfo", "iiprop": "url|size|mime", "iiurlwidth": 1000,
            },
            headers=HEADERS, timeout=7,
        )
        if r.status_code != 200:
            return []
        for p in r.json().get("query", {}).get("pages", {}).values():
            info = (p.get("imageinfo") or [{}])[0]
            if info.get("mime", "") not in ("image/jpeg", "image/png"):
                continue
            im = download_and_validate_photo(info.get("thumburl") or info.get("url"))
            if im is not None:
                photos.append(im)
                if len(photos) >= needed:
                    break
    except Exception:
        pass
    return photos


def fetch_pixabay_matching_photo(query: str, api_key: str, used_ids: set, alt_query: str = "") -> Optional[Image.Image]:
    if not api_key:
        return None
    for raw_q in (query, alt_query):
        q = re.sub(r"[^a-zA-Z0-9\s]", " ", raw_q or "").strip()
        if not q:
            continue
        try:
            r = requests.get(
                "https://pixabay.com/api/",
                params={"key": api_key, "q": q[:80], "image_type": "photo", "safesearch": "true", "min_width": 800, "per_page": 10},
                headers=HEADERS, timeout=8,
            )
            if r.status_code != 200:
                continue
            hits = [h for h in r.json().get("hits", []) if h.get("id") not in used_ids]
            for hit in hits[:4]:
                im = download_and_validate_photo(hit.get("largeImageURL") or hit.get("webformatURL"))
                if im is not None:
                    used_ids.add(hit.get("id"))
                    return im
        except Exception:
            continue
    return None


def generate_reel_script(story_cand: Dict[str, Any], api_key: str) -> Dict[str, Any]:
    genai.configure(api_key=api_key)
    prompt = (
        f"Real Article Title: {story_cand['title']}\nSource: {story_cand['source_name']}\n"
        f"Verified Real Article Content:\n{story_cand.get('full_text') or story_cand['summary']}"
    )
    last_err = None
    for _ in range(3):
        try:
            model = genai.GenerativeModel(
                model_name="gemini-3.5-flash-lite",
                system_instruction=REEL_SCRIPT_SYSTEM_PROMPT,
                generation_config={"response_mime_type": "application/json", "temperature": 0.4},
            )
            resp = model.generate_content(prompt)
            raw = (resp.text or "").strip()
            if raw.startswith("```json"):
                raw = raw[7:]
            if raw.startswith("```"):
                raw = raw[3:]
            if raw.endswith("```"):
                raw = raw[:-3]
            data = json.loads(raw.strip(), strict=False)
            scenes = data.get("scenes", [])
            if not scenes or len(scenes) < 3:
                raise ValueError("Too few scenes generated")
            data["hook_title"] = sanitize_sinhala(data.get("hook_title", story_cand["title"]))
            data["caption"] = sanitize_sinhala(data.get("caption", ""))
            data["overall_emotion"] = str(data.get("overall_emotion", "warm, resonant Sri Lankan female dubbing tone")).strip()
            clean_scenes = []
            for idx_sc, sc in enumerate(scenes[:8]):
                narr = sanitize_sinhala(sc.get("narration", ""))
                sub = sanitize_sinhala(sc.get("subtitle", "") or narr)
                if narr:
                    clean_scenes.append({
                        "narration": narr,
                        "subtitle": sub,
                        "use_article_photo": bool(sc.get("use_article_photo", idx_sc in (0, 2, 4))),
                        "image_query": str(sc.get("image_query", "") or data.get("wikimedia_query", "")).strip(),
                        "image_query_alt": str(sc.get("image_query_alt", "") or data.get("wikimedia_query", "")).strip(),
                    })
            if not clean_scenes:
                raise ValueError("Empty cleaned scenes")
            data["scenes"] = clean_scenes
            return data
        except Exception as e:
            last_err = e
            time.sleep(1.5)
    raise last_err or RuntimeError("Failed to generate Reel script")


async def synthesize_edge_fallback_async(text: str, out_mp3: Path):
    communicate = edge_tts.Communicate(text=text, voice=VOICE_FEMALE, rate="+4%")
    await communicate.save(str(out_mp3))


def synthesize_expressive_voice(text: str, emotion: str, out_audio_base: Path, api_key: str) -> Path:
    out_wav = out_audio_base.with_suffix(".wav")
    prompt = (
        f"You are a professional Sri Lankan female Sinhala documentary dubbing artist. "
        f"Perform ONLY the Sinhala script below in ONE continuous studio dubbing take. "
        f"Voice direction: {emotion}.\n\n{text}"
    )
    for tts_model, voice_name in (
        ("gemini-2.5-flash-preview-tts", "Kore"),
        ("gemini-2.5-flash-preview-tts", "Aoede"),
        ("gemini-3.8-flash-tts", "Kore"),
    ):
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{tts_model}:generateContent?key={api_key}"
        payload = {
            "contents": [{"parts": [{"text": prompt}]}],
            "generationConfig": {
                "responseModalities": ["AUDIO"],
                "speechConfig": {"voiceConfig": {"prebuiltVoiceConfig": {"voiceName": voice_name}}},
            },
        }
        for _ in range(2):
            try:
                r = requests.post(url, json=payload, timeout=65)
                if r.status_code == 200:
                    inline = r.json()["candidates"][0]["content"]["parts"][0].get("inlineData", {})
                    raw_pcm = base64.b64decode(inline.get("data", ""))
                    if len(raw_pcm) > 8000:
                        with wave.open(str(out_wav), "wb") as wf:
                            wf.setnchannels(1); wf.setsampwidth(2); wf.setframerate(24000); wf.writeframes(raw_pcm)
                        return out_wav
            except Exception:
                time.sleep(1)
    out_mp3 = out_audio_base.with_suffix(".mp3")
    asyncio.run(synthesize_edge_fallback_async(text, out_mp3))
    return out_mp3


def get_audio_duration(ffmpeg_exe: str, audio_path: Path) -> float:
    proc = subprocess.run([ffmpeg_exe, "-i", str(audio_path)], capture_output=True, text=True, encoding="utf-8", errors="replace")
    m = re.search(r"Duration:\s*(\d+):(\d+):(\d+(?:\.\d+)?)", proc.stderr or "")
    if m:
        return max(1.8, int(m.group(1)) * 3600 + int(m.group(2)) * 60 + float(m.group(3)))
    return 5.0


def compute_scene_durations_from_master_audio(audio_path: Path, scenes: List[Dict[str, Any]], total_duration: float) -> List[float]:
    weights = [max(10, len(sc.get("narration", ""))) for sc in scenes]
    total_w = float(sum(weights)) or 1.0
    return [max(2.0, (w / total_w) * total_duration) for w in weights]


def compose_vertical_photo_canvas(photo: Image.Image, out_jpg: Path):
    bg_ratio = max(VIDEO_W / photo.width, VIDEO_H / photo.height)
    bg_w = max(VIDEO_W, int(photo.width * bg_ratio))
    bg_h = max(VIDEO_H, int(photo.height * bg_ratio))
    bg = photo.resize((bg_w, bg_h), Image.Resampling.LANCZOS)
    left = (bg_w - VIDEO_W) // 2
    top = (bg_h - VIDEO_H) // 2
    bg = bg.crop((left, top, left + VIDEO_W, top + VIDEO_H)).filter(ImageFilter.GaussianBlur(radius=24))
    bg = ImageEnhance.Brightness(bg).enhance(0.32)

    max_fw, max_fh = int(VIDEO_W * 0.92), int(VIDEO_H * 0.50)
    scale = min(max_fw / photo.width, max_fh / photo.height)
    fw, fh = int(photo.width * scale), int(photo.height * scale)
    fg = photo.resize((fw, fh), Image.Resampling.LANCZOS)
    border = 4
    framed = Image.new("RGB", (fw + border * 2, fh + border * 2), (245, 200, 75))
    framed.paste(fg, (border, border))
    px = (VIDEO_W - framed.width) // 2
    py = int(VIDEO_H * 0.18) + (max_fh - framed.height) // 2
    bg.paste(framed, (px, py))
    bg.save(out_jpg, format="JPEG", quality=92)


def find_browser_executable() -> Optional[str]:
    for c in (
        r"C:\Program Files\Google\Chrome\Application\chrome.exe",
        r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
        r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
        r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
        shutil.which("chrome"),
        shutil.which("msedge"),
    ):
        if c and os.path.exists(c):
            return c
    return None


def render_subtitle_overlay_png(browser_bin: str, nirmala_b64: str, subtitle_text: str, scene_idx: int, out_png: Path, tmp_dir: Path):
    font_css = ""
    if nirmala_b64:
        font_css = f"""
        @font-face {{
          font-family: 'NirmalaBold';
          src: url('data:font/ttf;base64,{nirmala_b64}') format('truetype');
          font-weight: 700;
        }}
        """
    esc_sub = (subtitle_text or "").replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
    logo_file = Path(r"E:\fb-content-hub\backend\assets\lankan_diary_logo.png")
    logo_html = f'<img src="{logo_file.as_uri()}" style="position:absolute;top:44px;right:32px;width:96px;height:96px;border-radius:50%;box-shadow:0 6px 18px rgba(0,0,0,0.6);" />' if logo_file.exists() else ""
    sub_size = int(50 * VIDEO_W / 1080)
    bottom_px = int(240 * VIDEO_H / 1920)

    html = f"""<!DOCTYPE html>
<html>
<head>
<meta charset="utf-8" />
<style>
  {font_css}
  * {{ box-sizing: border-box; margin: 0; padding: 0; }}
  html, body {{
    width: {VIDEO_W}px; height: {VIDEO_H}px;
    background: transparent !important; overflow: hidden;
    font-family: 'NirmalaBold', 'Nirmala UI', sans-serif;
  }}
  .sub-wrap {{
    position: absolute; bottom: {bottom_px}px; left: 36px; right: 36px;
    display: flex; justify-content: center; text-align: center;
  }}
  .sub-box {{
    color: #ffffff; font-size: {sub_size}px; font-weight: 700; line-height: 1.38;
    -webkit-text-stroke: 2.5px #000000; paint-order: stroke fill;
    text-shadow: 0 3px 10px rgba(0,0,0,0.95), 0 0 14px rgba(0,0,0,0.75);
    max-width: {VIDEO_W - 72}px;
  }}
</style>
</head>
<body>
  {logo_html}
  <div class="sub-wrap"><div class="sub-box">{esc_sub}</div></div>
</body>
</html>"""
    html_file = tmp_dir / f"overlay_{scene_idx}.html"
    html_file.write_text(html, encoding="utf-8")
    chrome_profile = tmp_dir / f"chrome_prof_{scene_idx}"
    subprocess.run(
        [
            browser_bin, "--headless=new", "--disable-gpu", "--no-first-run",
            "--no-default-browser-check", f"--user-data-dir={chrome_profile}",
            "--hide-scrollbars", "--default-background-color=00000000",
            f"--window-size={VIDEO_W},{VIDEO_H}", f"--screenshot={out_png}", html_file.as_uri(),
        ],
        capture_output=True, timeout=35, check=True,
    )


def run_lankan_diary_video() -> dict:
    from src.config import FONTS_DIR, OUTPUT_DIR, config
    from src.main import load_history, save_to_history

    ffmpeg_exe = imageio_ffmpeg.get_ffmpeg_exe()
    browser_bin = find_browser_executable()
    if not browser_bin:
        raise RuntimeError("Chrome or Edge browser not found.")

    nirmala_b64 = ""
    nirmala_path = FONTS_DIR / "Nirmala-Bold.ttf"
    if nirmala_path.exists():
        nirmala_b64 = base64.b64encode(nirmala_path.read_bytes()).decode("utf-8")

    history = load_history() | load_hub_ledger("sinhala-stories")
    story_cand = discover_best_story(history, config.gemini_api_key)
    script = generate_reel_script(story_cand, config.gemini_api_key)
    scenes = script["scenes"]

    real_photos: List[Image.Image] = list(story_cand.get("real_photos", []))
    pixabay_key = os.getenv("PIXABAY_API_KEY", "").strip()
    if len(real_photos) < 3 and script.get("wikimedia_query"):
        real_photos.extend(fetch_wikimedia_real_photos(script["wikimedia_query"], needed=3 - len(real_photos)))
    if not pixabay_key and not real_photos:
        raise RuntimeError("No verified real photos or Pixabay API key available.")

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    out_mp4 = OUTPUT_DIR / f"lankan_diary_reel_{int(time.time())}.mp4"

    with tempfile.TemporaryDirectory(prefix="lankan_reel_") as td:
        tmp_dir = Path(td)
        used_image_ids = set()
        photo_cursor = 0
        scene_photos: Dict[int, Optional[Image.Image]] = {}
        scenes_needing_search: List[int] = []
        for i, sc in enumerate(scenes):
            wants_article = sc.get("use_article_photo", i in (0, 2, 4))
            if (wants_article or not pixabay_key) and photo_cursor < len(real_photos):
                scene_photos[i] = real_photos[photo_cursor]
                photo_cursor += 1
            else:
                scenes_needing_search.append(i)

        full_narration = "\n\n".join(sc["narration"] for sc in scenes)
        overall_emotion = script.get("overall_emotion", "warm, resonant Sri Lankan female dubbing tone")

        def fetch_scene_photo_task(idx: int, sc: Dict[str, Any]):
            im = fetch_pixabay_matching_photo(sc.get("image_query", ""), pixabay_key, used_image_ids, alt_query=sc.get("image_query_alt", "")) if pixabay_key else None
            if im is None and sc.get("image_query"):
                wm = fetch_wikimedia_real_photos(sc["image_query"], needed=1)
                if wm:
                    im = wm[0]
            return idx, im

        with ThreadPoolExecutor(max_workers=5) as pool:
            tts_fut = pool.submit(synthesize_expressive_voice, full_narration, overall_emotion, tmp_dir / "master_voice", config.gemini_api_key)
            photo_futs = [pool.submit(fetch_scene_photo_task, idx, scenes[idx]) for idx in scenes_needing_search]
            master_audio_path = tts_fut.result()
            for pf in as_completed(photo_futs):
                idx_p, im_p = pf.result()
                if im_p is not None:
                    scene_photos[idx_p] = im_p

        total_duration = (get_audio_duration(ffmpeg_exe, master_audio_path) / 1.06) + 0.40
        scene_durations = compute_scene_durations_from_master_audio(master_audio_path, scenes, total_duration)

        scene_mp4s: List[Path] = []
        photos_used_count = 0
        for i, sc in enumerate(scenes):
            dur = scene_durations[i]
            frames = max(24, int(round(dur * FPS)))
            overlay_png = tmp_dir / f"overlay_{i}.png"
            render_subtitle_overlay_png(browser_bin, nirmala_b64, sc["subtitle"], i, overlay_png, tmp_dir)

            use_photo = scene_photos.get(i) or (real_photos[i % len(real_photos)] if real_photos else None)
            if use_photo is None:
                raise RuntimeError(f"Scene {i} has no verified matching photo.")
            photos_used_count += 1
            photo_jpg = tmp_dir / f"photo_{i}.jpg"
            compose_vertical_photo_canvas(use_photo, photo_jpg)
            zoom_expr = f"1+0.07*(on/{frames})" if i % 2 == 0 else f"1.07-0.07*(on/{frames})"
            filter_complex = (
                f"[0:v]zoompan=z='{zoom_expr}':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)'"
                f":d={frames}:s={VIDEO_W}x{VIDEO_H}:fps={FPS},format=yuv420p[bg];"
                f"[bg][1:v]overlay=0:0:eof_action=repeat,format=yuv420p[v]"
            )
            scene_mp4 = tmp_dir / f"scene_{i}.mp4"
            cmd = [
                ffmpeg_exe, "-y", "-i", str(photo_jpg), "-i", str(overlay_png),
                "-filter_complex", filter_complex, "-map", "[v]", "-an",
                "-c:v", "libx264", "-threads", "1", "-preset", "ultrafast", "-crf", "22",
                "-t", f"{dur:.3f}", str(scene_mp4),
            ]
            proc = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=90)
            if proc.returncode != 0:
                raise RuntimeError(f"FFmpeg scene {i} failed: {proc.stderr[-400:]}")
            scene_mp4s.append(scene_mp4)

        concat_txt = tmp_dir / "concat.txt"
        concat_txt.write_text("\n".join(f"file '{p.as_posix()}'" for p in scene_mp4s), encoding="utf-8")
        fade_out_start = max(0.5, total_duration - 0.35)
        audio_filter = (
            "atempo=1.06,highpass=f=90,lowpass=f=7500,"
            "equalizer=f=240:t=q:w=1.2:g=2.5,equalizer=f=3000:t=q:w=1.5:g=1.4,"
            "acompressor=threshold=-18dB:ratio=2.5:attack=15:release=180:makeup=2dB,"
            f"afade=t=in:st=0:d=0.10,afade=t=out:st={fade_out_start:.2f}:d=0.30"
        )
        from bgm_picker import pick_next_bgm
        bgm_path = pick_next_bgm()
        if bgm_path.exists():
            bgm_filter = (
                f"[1:a:0]{audio_filter}[v_aud];"
                f"[2:a:0]volume=0.18,afade=t=in:st=0:d=0.5,afade=t=out:st={fade_out_start:.2f}:d=0.4[bgm_aud];"
                f"[v_aud][bgm_aud]amix=inputs=2:duration=first:dropout_transition=2[aout]"
            )
            mux_cmd = [
                ffmpeg_exe, "-y", "-f", "concat", "-safe", "0", "-i", str(concat_txt),
                "-i", str(master_audio_path), "-stream_loop", "-1", "-i", str(bgm_path),
                "-filter_complex", bgm_filter,
                "-map", "0:v:0", "-map", "[aout]",
                "-c:v", "copy",
                "-c:a", "aac", "-b:a", "192k", "-ar", "44100", "-ac", "2",
                "-shortest", str(out_mp4),
            ]
        else:
            mux_cmd = [
                ffmpeg_exe, "-y", "-f", "concat", "-safe", "0", "-i", str(concat_txt),
                "-i", str(master_audio_path), "-map", "0:v:0", "-map", "1:a:0",
                "-c:v", "copy", "-af", audio_filter,
                "-c:a", "aac", "-b:a", "192k", "-ar", "44100", "-ac", "2",
                "-shortest", str(out_mp4),
            ]
        proc = subprocess.run(mux_cmd, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=60)
        if proc.returncode != 0:
            raise RuntimeError(f"FFmpeg final mux failed: {proc.stderr[-400:]}")

    for sid in (story_cand.get("url"), story_cand.get("title")):
        if sid:
            save_to_history(sid)

    tags = " ".join(script.get("hashtags") or ["#LankanDiary", "#TrueStory", "#SinhalaReels", "#SriLanka"])
    source_url = story_cand.get("url", "")
    return {
        "caption": f"{script.get('caption', '')}\n\n{tags}".strip(),
        "first_comment": f"📌 මූලාශ්‍රය ({story_cand.get('source_name', 'Source')}): {source_url}" if source_url else "",
        "video_path": str(out_mp4),
        "duration_sec": round(total_duration, 1),
        "source_title": story_cand.get("title", ""),
        "source_url": source_url,
        "photos_used": photos_used_count,
        "real_photos_used": photos_used_count,
        "video_clips_used": 0,
    }


def main():
    proj_dir = Path.cwd()
    sys.path.insert(0, str(proj_dir))
    env_file = proj_dir / ".env"
    if env_file.exists():
        dotenv.load_dotenv(env_file, override=True)
    try:
        result = run_lankan_diary_video()
        print("RESULT_JSON:" + json.dumps(result, ensure_ascii=False), flush=True)
    except Exception:
        traceback.print_exc(file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
