"""
Lankan Diary AI Video Dubber (Lanka Buzz Style)
- Downloads TikTok / YouTube Shorts / IG / FB Reels via yt-dlp (watermark-free when available)
  OR accepts a local uploaded MP4 file.
- Supports custom Top/Bottom/Sides crop + Lanczos sharpening into 720x1280 (24fps, 1-thread Ultra-Cool Mode).
- Listens to source audio + inspects timestamped keyframes to write a chronological, non-duplicate
  Lanka Buzz style Sinhala dubbing script.
- Supports both Auto AI Voice and In-Browser Custom Human Voice Recording.
"""

import base64
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path
from typing import Any, Dict, List, Optional

import dotenv
import google.generativeai as genai
import imageio_ffmpeg
import yt_dlp

VIDEO_W = 720
VIDEO_H = 1280
FPS = 24

import wave


def sanitize_sinhala(text: str) -> str:
    if not text:
        return ""
    val = text.replace("פא", "ප").replace("פ", "ප").replace("א", "")
    val = re.sub(r"[\u0590-\u05FF\u0600-\u06FF\u0900-\u0D7F]", "", val)
    return val.replace("🔴 ", "").replace("🔴", "").strip()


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


def get_audio_duration(ffmpeg_exe: str, audio_path: Path) -> float:
    proc = subprocess.run(
        [ffmpeg_exe, "-i", str(audio_path)],
        capture_output=True, text=True, encoding="utf-8", errors="replace",
    )
    m = re.search(r"Duration:\s*(\d+):(\d+):(\d+(?:\.\d+)?)", proc.stderr or "")
    if m:
        return max(1.8, int(m.group(1)) * 3600 + int(m.group(2)) * 60 + float(m.group(3)))
    return 5.0


def synthesize_expressive_voice(text: str, emotion: str, out_audio_base: Path, api_key: str) -> Path:
    import requests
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
    raise RuntimeError("Gemini TTS failed to synthesize voice.")


def compute_scene_durations_from_master_audio(
    audio_path: Path,
    scenes: List[Dict[str, Any]],
    total_duration: float,
) -> List[float]:
    """Split continuous master narration across segments proportionally."""
    n = max(1, len(scenes))
    weights = [max(10, len(sc.get("narration", ""))) for sc in scenes]
    total_w = float(sum(weights)) or 1.0
    return [max(1.8, (w / total_w) * total_duration) for w in weights]

DUB_SCRIPT_SYSTEM_PROMPT = """ඔබ 'Lankan Diary' නම් ශ්‍රී ලාංකික Facebook Reels පිටුවේ ප්‍රධාන Sinhala Viral Storytelling & Dubbing Writer ය.

ඔබට ලබා දෙන video එක හොඳින් නරඹා, එහි පෙනෙන දේට 100% ගැලපෙන විදියට, **Lanka Buzz** style එකේ හදවතට දැනෙන, කුතුහලය දනවන, අතිශය ආකර්ෂණීය **සිංහල Dubbing Script** එකක් ලියන්න.

අනිවාර්ය නීති (AI Video Team: Retention + Fact-Check):
1. 🎙️ **Retention Architect & Engaging Storytelling:**
   - මුළු කතාව **කියවන්න පහසු, හොඳින් විස්තර කරන segments 5–7ක්** ලෙස බෙදන්න. එක් segment එකක් **වචන 18–26ක් (වාක්‍ය 2ක්)** විය යුතු අතර, එක් segment එකක් ඊළඟ segment එකට ස්වාභාවිකව සම්බන්ධ වෙලා **එකම කතාවක් ගලාගෙන යන flow එකක්** තියෙන්න ඕනේ (boring filler නැතුව!).
   - **වීඩියෝවේ දර්ශන අනුපිළිවෙළටම (Chronological Match):** පළමු segment එකෙන් වීඩියෝවේ මුලින්ම පෙනෙන දේ (Strong Hook), මැද segments වලින් කුතුහලය වැඩි වෙන විදිහට මැදදී සිදුවන දේ, සහ අවසාන segment එකට කලින් **මිනිසුන්ට ජීවිතයට ගත හැකි හොඳ ආදර්ශයක් හෝ වටිනා පණිවිඩයක් (Meaningful Takeaway)** ස්වාභාවික කතා කරන සිංහලෙන් ලස්සනට ගලාගෙන යන විදිහට කියන්න.
   - **Fact-Check Rule (100% Real Details):** Upload කරපු වීඩියෝවේ audio එකේ කියන සහ දර්ශනවල පෙනෙන **සැබෑ තොරතුරු, ස්ථාන, හා කරුණු පමණක්** භාවිතා කරන්න — කිසිම විටෙක අතින් බොරු කරුණු හදන්න එපා!
   - **අවසාන segment එක (Last Segment)** විදියට අනිවාර්යයෙන්ම සුහද Follow CTA segment එක (`"is_cta": true`) දාන්න: උදා: `'මේ වගේ අපූරු දේවල් දිනපතා බලන්න අපේ Lankan Diary පේජ් එක follow කරගෙනම යන්න'`. අනෙක් සියලුම segments වලට `"is_cta": false` දමන්න.
2. 📺 **Subtitle:** ඒ ඒ segment එකේ narration එකම තිරයේ පේළි 1–2කින් පැහැදිලිව පෙන්වීමට (උපරිම අකුරු 48ක්).
3. 📝 **Caption (කුතුහලය දනවන කෙටි විස්තරය):** Facebook Reel එක upload කරද්දී කියවන්න හිතෙන, මුලින්ම කුතුහලය දනවන කෙටි Hook මාතෘකාවකින් පටන් ගෙන පේළි 2–3කින් අවසන් වෙන කෙටි සිංහල විස්තරයක් දෙන්න (උදා: `'මේ දේ දැක්කම ඔයාටත් පුදුම හිතෙයි! 🥺👇\n\n...'`).
4. 🔤 100% පිරිසිදු සිංහල (හා අවශ්‍ය ඉංග්‍රීසි නම්) පමණයි. Double quotes (") වෙනුවට තනි උද්ධෘත ('...') පාවිච්චි කරන්න.

STRICT JSON OUTPUT ONLY:
{
  "overall_emotion": "warm, energetic, expressive Sri Lankan female dubbing announcer tone",
  "segments": [
    {
      "narration": "මේක දැක්කම ඔයාට හිතෙයි මේක නිකන්ම දෙයක් කියලා නේද?",
      "subtitle": "මේක දැක්කම ඔයාට හිතෙයි\nනිකන්ම දෙයක් කියලා නේද?"
    }
  ],
  "caption": "සම්පූර්ණ සිංහල Reel විස්තරය...",
  "hashtags": ["#LankanDiary", "#SinhalaReels", "#ViralVideo", "#SriLanka"]
}
"""


def download_video_url(url: str, out_mp4: Path) -> Path:
    """Download video from TikTok/YouTube/IG/FB using yt-dlp (prefers watermark-free)."""
    ydl_opts = {
        "outtmpl": str(out_mp4),
        "format": "b[ext=mp4]/bv*[ext=mp4]+ba[ext=m4a]/b",
        "merge_output_format": "mp4",
        "ffmpeg_location": imageio_ffmpeg.get_ffmpeg_exe(),
        "quiet": True,
        "no_warnings": True,
        "noplaylist": True,
        "max_filesize": 120 * 1024 * 1024,
    }
    with yt_dlp.YoutubeDL(ydl_opts) as ydl:
        ydl.download([url])

    if not out_mp4.exists():
        candidates = list(out_mp4.parent.glob(f"{out_mp4.stem}*"))
        if candidates:
            candidates[0].rename(out_mp4)
    if not out_mp4.exists():
        raise RuntimeError("Failed to download video from URL.")
    return out_mp4


def extract_video_keyframes(video_path: Path, max_frames: int = 6) -> List[Any]:
    """Extract evenly spaced keyframes rapidly using fast -ss seeking before -i."""
    from PIL import Image
    ffmpeg_exe = imageio_ffmpeg.get_ffmpeg_exe()
    dur = get_audio_duration(ffmpeg_exe, video_path)
    if dur <= 0:
        dur = 30.0
    frames: List[Any] = []
    with tempfile.TemporaryDirectory(prefix="dub_kf_") as kd:
        for idx in range(max_frames):
            ts = (dur * (idx + 0.5)) / max_frames
            out_jpg = Path(kd) / f"kf_{idx:02d}.jpg"
            subprocess.run(
                [
                    ffmpeg_exe, "-y",
                    "-ss", f"{ts:.2f}",
                    "-i", str(video_path),
                    "-frames:v", "1",
                    "-vf", "scale=480:-1",
                    "-q:v", "5",
                    str(out_jpg),
                ],
                capture_output=True,
                timeout=35,
            )
            if out_jpg.exists():
                try:
                    with Image.open(out_jpg) as im:
                        frames.append(im.convert("RGB"))
                except Exception:
                    pass
    return frames


def extract_video_audio_bytes(video_path: Path) -> Optional[bytes]:
    """Extract lightweight MP3 audio from source video so Gemini can listen to original narration."""
    ffmpeg_exe = imageio_ffmpeg.get_ffmpeg_exe()
    with tempfile.TemporaryDirectory(prefix="dub_aud_") as ad:
        out_mp3 = Path(ad) / "src_audio.mp3"
        res = subprocess.run(
            [
                ffmpeg_exe, "-y", "-i", str(video_path),
                "-vn", "-ac", "1", "-ar", "16000", "-b:a", "32k",
                "-t", "90",
                str(out_mp3),
            ],
            capture_output=True,
            timeout=25,
        )
        if res.returncode == 0 and out_mp3.exists() and out_mp3.stat().st_size > 2000:
            return out_mp3.read_bytes()
    return None


def analyze_video_and_write_dub_script(video_path: Path, api_key: str) -> Dict[str, Any]:
    """Listen to source audio (if any) + inspect timestamped keyframes to write a fresh Sinhala dubbing script."""
    genai.configure(api_key=api_key)
    frames = extract_video_keyframes(video_path, max_frames=6)
    if not frames:
        raise RuntimeError("Could not extract any frames from the video.")

    audio_bytes = extract_video_audio_bytes(video_path)
    model = genai.GenerativeModel(
        model_name="gemini-3.5-flash-lite",
        system_instruction=DUB_SCRIPT_SYSTEM_PROMPT,
        generation_config={"response_mime_type": "application/json", "temperature": 0.45},
    )
    prompt_parts: List[Any] = []
    dur = get_audio_duration(imageio_ffmpeg.get_ffmpeg_exe(), video_path) or 30.0
    for idx, fr in enumerate(frames):
        ts = (dur * (idx + 0.5)) / len(frames)
        prompt_parts.append(f"Keyframe {idx + 1} (at {ts:.1f}s):")
        prompt_parts.append(fr)
    if audio_bytes:
        prompt_parts.append({"mime_type": "audio/mp3", "data": audio_bytes})
        prompt_parts.append(
            "Listen carefully to EVERY fact and detail spoken in the original audio/dubbing AND look at the timestamped keyframes. "
            "Keep 100% of the same real story/facts/meaning, but NEVER copy the same wording — rewrite it completely "
            "into fresh, unique, engaging Lanka Buzz style spoken Sinhala with smooth chronological flow. Return strict JSON."
        )
    else:
        prompt_parts.append(
            "This video has NO spoken audio. Look carefully at these timestamped keyframes in exact chronological order, "
            "identify the real-world place, event, technique, or phenomenon shown, and include 100% REAL, VERIFIED, "
            "fascinating facts about it (never invent fake facts) while writing ONE smooth, captivating Lanka Buzz style "
            "spoken Sinhala script where each segment matches what is happening (beginning -> middle -> end). Return strict JSON."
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
    segs = data.get("segments", [])
    if not segs:
        raise ValueError("No dubbing segments generated.")

    clean_segs = []
    for s in segs[:20]:
        narr = sanitize_sinhala(s.get("narration", ""))
        sub = sanitize_sinhala(s.get("subtitle", "") or narr)
        is_cta = bool(s.get("is_cta", False)) or ("follow" in narr.lower() and "lankan diary" in narr.lower())
        if narr:
            clean_segs.append({"narration": narr, "subtitle": sub, "is_cta": is_cta})
    if not clean_segs:
        raise ValueError("Empty dubbing segments.")

    data["segments"] = clean_segs
    data["caption"] = sanitize_sinhala(data.get("caption", ""))
    data["overall_emotion"] = str(data.get("overall_emotion", "warm, energetic, expressive Sri Lankan female dubbing announcer tone")).strip()
    return data


def render_cta_card_png(browser_bin: str, nirmala_b64: str, out_png: Path, tmp_dir: Path, page_id: str = "sinhala-stories"):
    """Render a sleek full-screen Follow CTA card for Lankan Diary or Dulaj Mithun."""
    is_dulaj = page_id == "dulaj-tech"
    brand_name = "Dulaj Mithun" if is_dulaj else "Lankan Diary"
    ring_col = "#38bdf8" if is_dulaj else "#facc15"
    font_css = ""
    if nirmala_b64:
        font_css = f"""
        @font-face {{
          font-family: 'NirmalaBold';
          src: url('data:font/ttf;base64,{nirmala_b64}') format('truetype');
          font-weight: 700;
        }}
        """
    logo_file = Path(r"E:\fb-content-hub\backend\assets\dulaj_mithun_logo.png" if is_dulaj else r"E:\fb-content-hub\backend\assets\lankan_diary_logo.png")
    logo_img = f'<img src="{logo_file.as_uri()}" style="width:160px;height:160px;border-radius:50%;border:4px solid {ring_col};box-shadow:0 12px 32px rgba(0,0,0,0.5);object-fit:cover;" />' if logo_file.exists() else ""

    if is_dulaj:
            html = f"""<!DOCTYPE html>
<html>
<head><meta charset="utf-8" />
<style>
  {font_css}
  * {{ box-sizing: border-box; margin: 0; padding: 0; }}
  html, body {{
    width: {VIDEO_W}px; height: {VIDEO_H}px; overflow: hidden;
    font-family: 'NirmalaBold', 'Nirmala UI', sans-serif;
    background: radial-gradient(circle at 50% 28%, #1e1b4b 0%, #090d16 58%, #020617 100%);
    display: flex; flex-direction: column; align-items: center; justify-content: center;
    text-align: center; padding: 48px;
  }}
  .dm-card {{
    width: 90%; padding: 46px 34px; border-radius: 32px;
    background: linear-gradient(155deg, rgba(15, 23, 42, 0.90), rgba(30, 27, 75, 0.85));
    border: 2px solid rgba(56, 189, 248, 0.55);
    box-shadow: 0 24px 60px rgba(0, 0, 0, 0.75), 0 0 40px rgba(56, 189, 248, 0.25);
    display: flex; flex-direction: column; align-items: center; gap: 22px;
  }}
  .dm-badge {{
    padding: 8px 22px; border-radius: 999px;
    background: linear-gradient(90deg, #38bdf8, #818cf8);
    color: #020617; font-size: 20px; font-weight: 700; letter-spacing: 1.4px;
  }}
  .dm-title {{
    color: #f8fafc; font-size: 38px; font-weight: 700; line-height: 1.38;
    text-shadow: 0 4px 16px rgba(0,0,0,0.6);
  }}
  .dm-btn {{
    background: linear-gradient(90deg, #06b6d4, #6366f1); color: #ffffff;
    font-size: 28px; font-weight: 700; padding: 16px 38px; border-radius: 999px;
    box-shadow: 0 10px 28px rgba(99, 102, 241, 0.5); width: 100%;
  }}
</style>
</head>
<body>
  <div class="dm-card">
    <div class="dm-badge">⚡ DULAJ MITHUN</div>
    {logo_img}
    <div class="dm-title">මේ වගේ සුපිරි Tech &amp; Life Hacks දිනපතා බලන්න!</div>
    <div class="dm-btn">👍 Follow Dulaj Mithun</div>
  </div>
</body>
</html>"""
    else:
            html = f"""<!DOCTYPE html>
<html>
<head>
<meta charset="utf-8" />
<style>
  {font_css}
  * {{ box-sizing: border-box; margin: 0; padding: 0; }}
  html, body {{
    width: {VIDEO_W}px; height: {VIDEO_H}px;
    background: radial-gradient(circle at center, #1e1b4b 0%, #090d16 75%);
    display: flex; flex-direction: column; align-items: center; justify-content: center;
    gap: 26px; font-family: 'NirmalaBold', 'Nirmala UI', sans-serif; color: #fff; text-align: center;
  }}
  .title {{ font-size: 38px; font-weight: 700; color: #fde047; padding: 0 40px; line-height: 1.35; }}
  .btn {{
    background: linear-gradient(90deg, #2563eb, #3b82f6);
    color: #fff; font-size: 32px; font-weight: 700; padding: 16px 42px;
    border-radius: 999px; box-shadow: 0 10px 28px rgba(37,99,235,0.55);
  }}
</style>
</head>
<body>
  {logo_img}
  <div class="title">මේ වගේ අපූරු දේවල් දිනපතා බලන්න</div>
  <div class="btn">👍 Follow {brand_name}</div>
</body>
</html>"""
    html_file = tmp_dir / "cta_card.html"
    html_file.write_text(html, encoding="utf-8")
    chrome_profile = tmp_dir / "chrome_cta"
    subprocess.run(
        [
            browser_bin, "--headless=new", "--disable-gpu", "--no-first-run",
            "--no-default-browser-check", f"--user-data-dir={chrome_profile}",
            "--hide-scrollbars", f"--window-size={VIDEO_W},{VIDEO_H}",
            f"--screenshot={out_png}", html_file.as_uri(),
        ],
        capture_output=True, timeout=35, check=True,
    )


def render_clean_outlined_subtitle_png(
    browser_bin: str,
    nirmala_b64: str,
    subtitle_text: str,
    seg_idx: int,
    out_png: Path,
    tmp_dir: Path,
):
    """Render Lanka Buzz style clean white outlined subtitles (NO dark boxes)."""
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
    sub_size = int(54 * VIDEO_W / 1080)
    bottom_px = int(260 * VIDEO_H / 1920)

    html = f"""<!DOCTYPE html>
<html>
<head>
<meta charset="utf-8" />
<style>
  {font_css}
  * {{ box-sizing: border-box; margin: 0; padding: 0; }}
  html, body {{
    width: {VIDEO_W}px;
    height: {VIDEO_H}px;
    background: transparent !important;
    overflow: hidden;
    font-family: 'NirmalaBold', 'Nirmala UI', sans-serif;
  }}
  .sub-wrap {{
    position: absolute;
    bottom: {bottom_px}px;
    left: 36px;
    right: 36px;
    display: flex;
    justify-content: center;
    text-align: center;
  }}
  .sub-text {{
    color: #ffffff;
    font-size: {sub_size}px;
    font-weight: 700;
    line-height: 1.38;
    -webkit-text-stroke: 2.5px #000000;
    paint-order: stroke fill;
    text-shadow:
      0 3px 10px rgba(0, 0, 0, 0.95),
      0 0 14px rgba(0, 0, 0, 0.75);
    max-width: {VIDEO_W - 72}px;
  }}
</style>
</head>
<body>
  <div class="sub-wrap">
    <div class="sub-text">{esc_sub}</div>
  </div>
</body>
</html>"""

    html_file = tmp_dir / f"dub_sub_{seg_idx}.html"
    html_file.write_text(html, encoding="utf-8")

    chrome_profile = tmp_dir / f"chrome_dub_{seg_idx}"
    cmd = [
        browser_bin,
        "--headless=new",
        "--disable-gpu",
        "--no-first-run",
        "--no-default-browser-check",
        f"--user-data-dir={chrome_profile}",
        "--hide-scrollbars",
        "--default-background-color=00000000",
        f"--window-size={VIDEO_W},{VIDEO_H}",
        f"--screenshot={out_png}",
        html_file.as_uri(),
    ]
    subprocess.run(cmd, capture_output=True, timeout=45, check=True)


def build_crop_scale_filter(crop_top: float = 0.0, crop_bottom: float = 0.0, crop_sides: float = 0.05) -> str:
    """Build FFmpeg crop + 9:16 Reel scale filter with Lanczos sharpening (zero blur)."""
    ct = max(0.0, min(0.65, float(crop_top)))
    cb = max(0.0, min(0.65, float(crop_bottom)))
    cs = max(0.0, min(0.35, float(crop_sides)))
    w_frac = max(0.20, 1.0 - 2.0 * cs)
    h_frac = max(0.20, 1.0 - ct - cb)
    return (
        f"crop=iw*{w_frac:.3f}:ih*{h_frac:.3f}:iw*{cs:.3f}:ih*{ct:.3f},"
        f"scale={VIDEO_W}:{VIDEO_H}:force_original_aspect_ratio=increase:flags=lanczos,"
        f"crop={VIDEO_W}:{VIDEO_H},unsharp=5:5:0.8:3:3:0.4,fps={FPS},format=yuv420p"
    )


def run_dub_video(
    video_url: Optional[str] = None,
    local_video_path: Optional[Path] = None,
    crop_top: float = 0.0,
    crop_bottom: float = 0.0,
    crop_sides: float = 0.05,
    voice_vol: float = 1.5,
    bgm_vol: float = 0.15,
    progress_cb=None,
) -> Dict[str, Any]:
    """Dub a viral video URL or local MP4 into a Lanka Buzz style Sinhala Reel."""
    def report(pct: int, stage: str):
        if progress_cb:
            try:
                progress_cb(pct, stage)
            except Exception:
                pass

    report(5, "Preparing dubbing environment...")
    proj_dir = Path(r"E:\sinhala-stories-fb")
    env_file = proj_dir / ".env"
    if env_file.exists():
        dotenv.load_dotenv(env_file, override=True)
    api_key = os.getenv("GEMINI_API_KEY", "").strip()
    if not api_key:
        raise RuntimeError("GEMINI_API_KEY not found.")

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
    out_mp4 = output_dir / f"lankan_diary_dub_{int(time.time())}.mp4"

    with tempfile.TemporaryDirectory(prefix="lankan_dub_") as td:
        tmp_dir = Path(td)
        if local_video_path and local_video_path.exists():
            report(15, "Loading uploaded MP4 video...")
            src_mp4 = local_video_path
        elif video_url:
            report(12, "Downloading video (removing watermark)...")
            src_mp4 = download_video_url(video_url, tmp_dir / "source.mp4")
        else:
            raise RuntimeError("Provide either video_url or local_video_path.")

        report(30, "AI watching video & writing Sinhala dubbing script...")
        script = analyze_video_and_write_dub_script(src_mp4, api_key)
        segments = script["segments"]

        report(55, "Recording Sinhala Female Studio Dubbing Voice...")
        full_narration = "\n\n".join(s["narration"] for s in segments)
        master_audio_path = synthesize_expressive_voice(
            full_narration,
            script["overall_emotion"],
            tmp_dir / "master_dub",
            api_key,
        )
        total_duration = (get_audio_duration(ffmpeg_exe, master_audio_path) / 1.06) + 0.35
        seg_durations = compute_scene_durations_from_master_audio(master_audio_path, segments, total_duration)

        report(75, "Rendering clean Sinhala subtitles...")
        overlay_inputs: List[str] = []
        logo_path = Path(r"E:\fb-content-hub\backend\assets\lankan_diary_logo.png")
        in_counter = 1
        crop_filter = build_crop_scale_filter(crop_top, crop_bottom, crop_sides)
        blur_h = int(420 * VIDEO_H / 1920)
        blur_y = int(1360 * VIDEO_H / 1920)
        if logo_path.exists():
            overlay_inputs.extend(["-i", str(logo_path)])
            filter_parts: List[str] = [
                f"[0:v]{crop_filter},split=2[vmain][vforblur];"
                f"[vforblur]crop={VIDEO_W}:{blur_h}:0:{blur_y},boxblur=25:2[vblur];"
                f"[vmain][vblur]overlay=0:{blur_y}[vbase];"
                f"[vbase][{in_counter}:v]overlay=W-w-32:44[v0]"
            ]
            in_counter += 1
        else:
            filter_parts = [
                f"[0:v]{crop_filter},split=2[vmain][vforblur];"
                f"[vforblur]crop={VIDEO_W}:{blur_h}:0:{blur_y},boxblur=25:2[vblur];"
                f"[vmain][vblur]overlay=0:{blur_y}[v0]"
            ]

        cur_t = 0.0
        prev_lbl = "v0"
        cta_png_path = None
        # Extract 2 real freeze-frame photos from the source video itself (100% exact match) for segments 1 & 5
        freeze_jpgs: Dict[int, Path] = {}
        try:
            from PIL import Image, ImageEnhance, ImageFilter
            kf_list = extract_video_keyframes(src_mp4, max_frames=2)
            for idx_k, seg_target in enumerate((1, 5)):
                if idx_k < len(kf_list) and seg_target < len(segments) and not segments[seg_target].get("is_cta"):
                    im = kf_list[idx_k]
                    # Apply the user's exact crop_top/crop_bottom/crop_sides so reaction faces/logos are never shown
                    iw, ih = im.size
                    x0 = int(iw * max(0.0, min(0.35, float(crop_sides))))
                    x1 = int(iw * (1.0 - max(0.0, min(0.35, float(crop_sides)))))
                    y0 = int(ih * max(0.0, min(0.65, float(crop_top))))
                    y1 = int(ih * (1.0 - max(0.0, min(0.65, float(crop_bottom)))))
                    if x1 > x0 + 40 and y1 > y0 + 40:
                        im = im.crop((x0, y0, x1, y1))
                    bg = im.resize((VIDEO_W, VIDEO_H), Image.Resampling.LANCZOS).filter(ImageFilter.GaussianBlur(radius=20))
                    bg = ImageEnhance.Brightness(bg).enhance(0.35)
                    fw = int(VIDEO_W * 0.88)
                    fh = int(fw * im.height / max(1, im.width))
                    if fh > int(VIDEO_H * 0.52):
                        fh = int(VIDEO_H * 0.52)
                        fw = int(fh * im.width / max(1, im.height))
                    fg = im.resize((fw, fh), Image.Resampling.LANCZOS)
                    framed = Image.new("RGB", (fw + 8, fh + 8), (245, 200, 75))
                    framed.paste(fg, (4, 4))
                    bg.paste(framed, ((VIDEO_W - framed.width) // 2, (VIDEO_H - framed.height) // 2 - 40))
                    fj = tmp_dir / f"freeze_{seg_target}.jpg"
                    bg.save(fj, "JPEG", quality=90)
                    freeze_jpgs[seg_target] = fj
        except Exception:
            pass

        for i, seg in enumerate(segments):
            dur = seg_durations[i]
            end_t = cur_t + dur
            if i in freeze_jpgs:
                fr_dur = min(dur, 3.0)
                overlay_inputs.extend(["-loop", "1", "-t", f"{fr_dur:.2f}", "-i", str(freeze_jpgs[i])])
                next_lbl = f"vfr{i}"
                filter_parts.append(
                    f"[{prev_lbl}][{in_counter}:v]overlay=0:0:enable='between(t,{cur_t:.2f},{cur_t + fr_dur:.2f})'[{next_lbl}]"
                )
                prev_lbl = next_lbl
                in_counter += 1
            if seg.get("is_cta"):
                if cta_png_path is None:
                    cta_png_path = tmp_dir / "cta_card.png"
                    render_cta_card_png(browser_bin, nirmala_b64, cta_png_path, tmp_dir, page_id=page_id)
                overlay_inputs.extend(["-i", str(cta_png_path)])
                next_lbl = f"vcta{i}"
                cta_start = max(cur_t, end_t - 4.0)
                filter_parts.append(
                    f"[{prev_lbl}][{in_counter}:v]overlay=0:0:enable='between(t,{cta_start:.2f},{end_t:.2f})'[{next_lbl}]"
                )
                prev_lbl = next_lbl
                in_counter += 1
            sub_png = tmp_dir / f"dub_sub_{i}.png"
            render_clean_outlined_subtitle_png(
                browser_bin, nirmala_b64, seg["subtitle"], i, sub_png, tmp_dir
            )
            overlay_inputs.extend(["-i", str(sub_png)])
            next_lbl = f"vs{i}"
            filter_parts.append(
                f"[{prev_lbl}][{in_counter}:v]overlay=0:0:enable='between(t,{cur_t:.2f},{end_t:.2f})'[{next_lbl}]"
            )
            prev_lbl = next_lbl
            in_counter += 1
            cur_t = end_t

        final_v_lbl = prev_lbl
        audio_idx = in_counter
        from bgm_picker import pick_next_bgm
        bgm_path = pick_next_bgm()
        fade_out_start = max(0.5, total_duration - 0.35)
        voice_filter = (
            "atempo=1.06,"
            f"volume={max(0.3, min(3.0, float(voice_vol))):.2f},"
            "highpass=f=90,"
            "lowpass=f=7500,"
            "equalizer=f=240:t=q:w=1.2:g=2.5,"
            "equalizer=f=3000:t=q:w=1.5:g=1.4,"
            "acompressor=threshold=-18dB:ratio=2.5:attack=15:release=180:makeup=2dB,"
            f"afade=t=in:st=0:d=0.10,afade=t=out:st={fade_out_start:.2f}:d=0.30"
        )
        if bgm_path.exists() and float(bgm_vol) > 0.001:
            bgm_idx = audio_idx + 1
            filter_parts.append(
                f"[{audio_idx}:a:0]{voice_filter}[v_aud];"
                f"[{bgm_idx}:a:0]volume={max(0.0, min(0.6, float(bgm_vol))):.2f},afade=t=in:st=0:d=0.5,afade=t=out:st={fade_out_start:.2f}:d=0.4[bgm_aud];"
                f"[v_aud][bgm_aud]amix=inputs=2:duration=first:dropout_transition=2:normalize=0[aout]"
            )
            cmd = [
                ffmpeg_exe, "-y",
                "-stream_loop", "-1",
                "-i", str(src_mp4),
                *overlay_inputs,
                "-i", str(master_audio_path),
                "-stream_loop", "-1",
                "-i", str(bgm_path),
                "-filter_complex", ";".join(filter_parts),
                "-map", f"[{final_v_lbl}]",
                "-map", "[aout]",
                "-c:v", "libx264", "-threads", "1",
                "-preset", "ultrafast",
                "-crf", "22",
                "-crf", "18",
                "-c:a", "aac",
                "-b:a", "192k",
                "-ar", "44100",
                "-ac", "2",
                "-t", f"{total_duration:.2f}",
                "-movflags", "+faststart",
                str(out_mp4),
            ]
        else:
            cmd = [
                ffmpeg_exe, "-y",
                "-stream_loop", "-1",
                "-i", str(src_mp4),
                *overlay_inputs,
                "-i", str(master_audio_path),
                "-filter_complex", ";".join(filter_parts),
                "-map", f"[{final_v_lbl}]",
                "-map", f"{audio_idx}:a:0",
                "-af", voice_filter,
                "-c:v", "libx264", "-threads", "1",
                "-preset", "ultrafast",
                "-crf", "22",
                "-crf", "18",
                "-c:a", "aac",
                "-b:a", "192k",
                "-ar", "44100",
                "-ac", "2",
                "-t", f"{total_duration:.2f}",
                "-movflags", "+faststart",
                str(out_mp4),
            ]
        proc = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=180)
        if proc.returncode != 0:
            raise RuntimeError(f"FFmpeg dubbing failed: {proc.stderr[-400:]}")

    tags = " ".join(script.get("hashtags") or ["#LankanDiary", "#SinhalaReels", "#SriLanka"])
    full_caption = f"{script.get('caption', '')}\n\n{tags}".strip()
    return {
        "caption": full_caption,
        "first_comment": f"📌 Original Video: {video_url}" if video_url else "",
        "video_path": str(out_mp4),
        "duration_sec": round(total_duration, 1),
        "source_title": "Sinhala Dubbed Reel",
        "source_url": video_url or "",
    }


def prepare_dub_script(
    video_url: Optional[str] = None,
    local_video_path: Optional[Path] = None,
    session_dir: Optional[Path] = None,
) -> Dict[str, Any]:
    """Download/save source video into session_dir and generate Sinhala dubbing script for user voice recording."""
    proj_dir = Path(r"E:\sinhala-stories-fb")
    env_file = proj_dir / ".env"
    if env_file.exists():
        dotenv.load_dotenv(env_file, override=True)
    api_key = os.getenv("GEMINI_API_KEY", "").strip()
    if not api_key:
        raise RuntimeError("GEMINI_API_KEY not found.")

    if session_dir is None:
        session_dir = Path(tempfile.mkdtemp(prefix="dub_sess_"))
    session_dir.mkdir(parents=True, exist_ok=True)
    src_mp4 = session_dir / "source.mp4"

    if local_video_path and local_video_path.exists():
        shutil.copy2(local_video_path, src_mp4)
    elif video_url:
        download_video_url(video_url, src_mp4)
    else:
        raise RuntimeError("Provide either video_url or local_video_path.")

    script = analyze_video_and_write_dub_script(src_mp4, api_key)
    return {
        "session_dir": str(session_dir),
        "source_video": str(src_mp4),
        "segments": script["segments"],
        "caption": script.get("caption", ""),
        "hashtags": script.get("hashtags", ["#LankanDiary", "#SinhalaReels", "#SriLanka"]),
        "video_url": video_url or "",
    }


def _apply_cut_ranges(segments: List[Dict[str, Any]], cut_ranges: Optional[List[Dict[str, Any]]]) -> List[Dict[str, Any]]:
    """Subtract user-specified cut time ranges from segments, splitting or dropping as needed."""
    if not cut_ranges:
        return segments
    cuts = []
    for c in cut_ranges:
        try:
            cs, ce = float(c.get("start", 0)), float(c.get("end", 0))
            if ce > cs:
                cuts.append((cs, ce))
        except (TypeError, ValueError):
            continue
    if not cuts:
        return segments

    result = []
    for seg in segments:
        s0 = float(seg.get("start", 0))
        e0 = float(seg.get("end", s0))
        intervals = [(s0, e0)]
        for cs, ce in cuts:
            next_intervals = []
            for a, b in intervals:
                if ce <= a or cs >= b:
                    next_intervals.append((a, b))
                else:
                    if cs > a:
                        next_intervals.append((a, cs))
                    if ce < b:
                        next_intervals.append((ce, b))
            intervals = next_intervals
        for a, b in intervals:
            if b - a >= 0.25:
                new_seg = dict(seg)
                new_seg["start"] = round(a, 2)
                new_seg["end"] = round(b, 2)
                result.append(new_seg)
    return result or segments


def render_dub_with_custom_audio(
    session_dir: Path,
    custom_audio_path: Path,
    segments: List[Dict[str, Any]],
    caption: str = "",
    hashtags: Optional[List[str]] = None,
    video_url: str = "",
    crop_top: float = 0.0,
    crop_bottom: float = 0.0,
    crop_sides: float = 0.05,
    voice_vol: float = 1.5,
    bgm_vol: float = 0.15,
    cut_ranges: Optional[List[Dict[str, Any]]] = None,
    wm_blur: Optional[Dict[str, Any]] = None,
    page_id: str = "sinhala-stories",
    progress_cb=None,
) -> Dict[str, Any]:
    """Render dubbed Reel using the user's own recorded microphone voiceover."""
    segments = _apply_cut_ranges(segments, cut_ranges)
    def report(pct: int, stage: str):
        if progress_cb:
            try:
                progress_cb(pct, stage)
            except Exception:
                pass

    report(15, "Processing your recorded voice...")
    src_mp4 = session_dir / "source.mp4"
    if not src_mp4.exists():
        raise RuntimeError("Session source video expired. Please generate script again.")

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
    out_mp4 = output_dir / f"lankan_diary_dub_{int(time.time())}.mp4"

    with tempfile.TemporaryDirectory(prefix="lankan_custom_dub_") as td:
        tmp_dir = Path(td)
        master_wav = tmp_dir / "user_voice.wav"
        conv = subprocess.run(
            [ffmpeg_exe, "-y", "-i", str(custom_audio_path), "-ac", "1", "-ar", "24000", str(master_wav)],
            capture_output=True, text=True, timeout=60,
        )
        if conv.returncode != 0 or not master_wav.exists():
            raise RuntimeError("Could not decode recorded audio.")

        total_duration = get_audio_duration(ffmpeg_exe, master_wav) + 0.35
        seg_durations = compute_scene_durations_from_master_audio(master_wav, segments, total_duration)

        report(50, "Rendering clean Sinhala subtitles & logo...")
        overlay_inputs: List[str] = []
        is_dulaj = page_id == "dulaj-tech"
        logo_path = Path(r"E:\fb-content-hub\backend\assets\dulaj_mithun_logo.png" if is_dulaj else r"E:\fb-content-hub\backend\assets\lankan_diary_logo.png")
        wm_text = "DULAJ MITHUN" if is_dulaj else "LANKAN DIARY"
        in_counter = 1
        crop_filter_c = build_crop_scale_filter(crop_top, crop_bottom, crop_sides)
        blur_h = int(420 * VIDEO_H / 1920)
        blur_y = int(1360 * VIDEO_H / 1920)
        draw_wm = f"drawtext=fontfile='E\\:/sinhala-stories-fb/assets/fonts/Nirmala-Bold.ttf':text='{wm_text}':fontsize=46:fontcolor=white@0.25:x=(w-text_w)/2:y=(h-text_h)/2:shadowcolor=black@0.30:shadowx=2:shadowy=2"
        blur_chain = ""
        if wm_blur and isinstance(wm_blur, dict):
            try:
                bx = max(0, min(VIDEO_W - 20, int(VIDEO_W * float(wm_blur.get("x", 0)) / 100.0)))
                by = max(0, min(VIDEO_H - 20, int(VIDEO_H * float(wm_blur.get("y", 0)) / 100.0)))
                bw = max(20, min(VIDEO_W - bx, int(VIDEO_W * float(wm_blur.get("w", 25)) / 100.0)))
                bh = max(20, min(VIDEO_H - by, int(VIDEO_H * float(wm_blur.get("h", 10)) / 100.0)))
                rad = max(2, min(10, min(bw, bh) // 6))
                blur_chain = f"[v0_pre];[v0_pre]split=2[vwm_m][vwm_s];[vwm_s]crop={bw}:{bh}:{bx}:{by},boxblur={rad}:1[vwm_b];[vwm_m][vwm_b]overlay={bx}:{by},"
            except Exception:
                pass
        wm_filter = f"{blur_chain}{draw_wm}" if blur_chain else f",{draw_wm}"
        if logo_path.exists():
            overlay_inputs.extend(["-i", str(logo_path)])
            filter_parts: List[str] = [
                f"[0:v]{crop_filter_c},split=2[vmain][vforblur];"
                f"[vforblur]crop={VIDEO_W}:{blur_h}:0:{blur_y},boxblur=25:2[vblur];"
                f"[vmain][vblur]overlay=0:{blur_y}[vbase];"
                f"[vbase][{in_counter}:v]overlay=W-w-32:44{wm_filter}[v0]"
            ]
            in_counter += 1
        else:
            filter_parts = [
                f"[0:v]{crop_filter_c},split=2[vmain][vforblur];"
                f"[vforblur]crop={VIDEO_W}:{blur_h}:0:{blur_y},boxblur=25:2[vblur];"
                f"[vmain][vblur]overlay=0:{blur_y}{wm_filter}[v0]"
            ]

        cur_t = 0.0
        prev_lbl = "v0"
        cta_png_path = None
        # Extract 2 real freeze-frame photos from the source video itself (100% exact match) for segments 1 & 5
        freeze_jpgs: Dict[int, Path] = {}
        try:
            from PIL import Image, ImageEnhance, ImageFilter
            kf_list = extract_video_keyframes(src_mp4, max_frames=2)
            for idx_k, seg_target in enumerate((1, 5)):
                if idx_k < len(kf_list) and seg_target < len(segments) and not segments[seg_target].get("is_cta"):
                    im = kf_list[idx_k]
                    # Apply the user's exact crop_top/crop_bottom/crop_sides so reaction faces/logos are never shown
                    iw, ih = im.size
                    x0 = int(iw * max(0.0, min(0.35, float(crop_sides))))
                    x1 = int(iw * (1.0 - max(0.0, min(0.35, float(crop_sides)))))
                    y0 = int(ih * max(0.0, min(0.65, float(crop_top))))
                    y1 = int(ih * (1.0 - max(0.0, min(0.65, float(crop_bottom)))))
                    if x1 > x0 + 40 and y1 > y0 + 40:
                        im = im.crop((x0, y0, x1, y1))
                    bg = im.resize((VIDEO_W, VIDEO_H), Image.Resampling.LANCZOS).filter(ImageFilter.GaussianBlur(radius=20))
                    bg = ImageEnhance.Brightness(bg).enhance(0.35)
                    fw = int(VIDEO_W * 0.88)
                    fh = int(fw * im.height / max(1, im.width))
                    if fh > int(VIDEO_H * 0.52):
                        fh = int(VIDEO_H * 0.52)
                        fw = int(fh * im.width / max(1, im.height))
                    fg = im.resize((fw, fh), Image.Resampling.LANCZOS)
                    framed = Image.new("RGB", (fw + 8, fh + 8), (245, 200, 75))
                    framed.paste(fg, (4, 4))
                    bg.paste(framed, ((VIDEO_W - framed.width) // 2, (VIDEO_H - framed.height) // 2 - 40))
                    fj = tmp_dir / f"freeze_{seg_target}.jpg"
                    bg.save(fj, "JPEG", quality=90)
                    freeze_jpgs[seg_target] = fj
        except Exception:
            pass

        for i, seg in enumerate(segments):
            dur = seg_durations[i]
            end_t = cur_t + dur
            if i in freeze_jpgs:
                fr_dur = min(dur, 3.0)
                overlay_inputs.extend(["-loop", "1", "-t", f"{fr_dur:.2f}", "-i", str(freeze_jpgs[i])])
                next_lbl = f"vfr{i}"
                filter_parts.append(
                    f"[{prev_lbl}][{in_counter}:v]overlay=0:0:enable='between(t,{cur_t:.2f},{cur_t + fr_dur:.2f})'[{next_lbl}]"
                )
                prev_lbl = next_lbl
                in_counter += 1
            if seg.get("is_cta"):
                if cta_png_path is None:
                    cta_png_path = tmp_dir / "cta_card.png"
                    render_cta_card_png(browser_bin, nirmala_b64, cta_png_path, tmp_dir, page_id=page_id)
                overlay_inputs.extend(["-i", str(cta_png_path)])
                next_lbl = f"vcta{i}"
                cta_start = max(cur_t, end_t - 4.0)
                filter_parts.append(
                    f"[{prev_lbl}][{in_counter}:v]overlay=0:0:enable='between(t,{cta_start:.2f},{end_t:.2f})'[{next_lbl}]"
                )
                prev_lbl = next_lbl
                in_counter += 1
            sub_png = tmp_dir / f"dub_sub_{i}.png"
            render_clean_outlined_subtitle_png(
                browser_bin, nirmala_b64, seg.get("subtitle", seg.get("narration", "")), i, sub_png, tmp_dir
            )
            overlay_inputs.extend(["-i", str(sub_png)])
            next_lbl = f"vs{i}"
            filter_parts.append(
                f"[{prev_lbl}][{in_counter}:v]overlay=0:0:enable='between(t,{cur_t:.2f},{end_t:.2f})'[{next_lbl}]"
            )
            prev_lbl = next_lbl
            in_counter += 1
            cur_t = end_t

        report(80, "Mastering your voice & rendering final MP4...")
        final_v_lbl = prev_lbl
        audio_idx = in_counter
        from bgm_picker import pick_next_bgm
        bgm_path = pick_next_bgm()
        fade_out_start = max(0.5, total_duration - 0.35)
        voice_filter_c = (
            "highpass=f=85,lowpass=f=10000,"
            "equalizer=f=180:t=q:w=1.2:g=3.0,equalizer=f=3200:t=q:w=1.4:g=3.5,equalizer=f=6500:t=q:w=1.8:g=2.0,"
            "acompressor=threshold=-20dB:ratio=3.5:attack=8:release=120:makeup=4dB,"
            f"volume={max(0.3, min(3.0, float(voice_vol))):.2f},"
            f"afade=t=in:st=0:d=0.10,afade=t=out:st={fade_out_start:.2f}:d=0.30"
        )
        if bgm_path.exists() and float(bgm_vol) > 0.001:
            bgm_idx = audio_idx + 1
            filter_parts.append(
                f"[{audio_idx}:a:0]{voice_filter_c}[v_aud];"
                f"[{bgm_idx}:a:0]volume={max(0.0, min(0.6, float(bgm_vol))):.2f},afade=t=in:st=0:d=0.5,afade=t=out:st={fade_out_start:.2f}:d=0.4[bgm_aud];"
                f"[v_aud][bgm_aud]amix=inputs=2:duration=first:dropout_transition=2:normalize=0[aout]"
            )
            cmd = [
                ffmpeg_exe, "-y",
                "-stream_loop", "-1",
                "-i", str(src_mp4),
                *overlay_inputs,
                "-i", str(master_wav),
                "-stream_loop", "-1",
                "-i", str(bgm_path),
                "-filter_complex", ";".join(filter_parts),
                "-map", f"[{final_v_lbl}]",
                "-map", "[aout]",
                "-c:v", "libx264", "-threads", "1",
                "-preset", "ultrafast",
                "-crf", "22",
                "-crf", "18",
                "-c:a", "aac",
                "-b:a", "192k",
                "-ar", "44100",
                "-ac", "2",
                "-t", f"{total_duration:.2f}",
                str(out_mp4),
            ]
        else:
            cmd = [
                ffmpeg_exe, "-y",
                "-stream_loop", "-1",
                "-i", str(src_mp4),
                *overlay_inputs,
                "-i", str(master_wav),
                "-filter_complex", ";".join(filter_parts),
                "-map", f"[{final_v_lbl}]",
                "-map", f"{audio_idx}:a:0",
                "-af", voice_filter_c,
                "-c:v", "libx264", "-threads", "1",
                "-preset", "ultrafast",
                "-crf", "22",
                "-crf", "18",
                "-c:a", "aac",
                "-b:a", "192k",
                "-ar", "44100",
                "-ac", "2",
                "-t", f"{total_duration:.2f}",
                str(out_mp4),
            ]
        proc = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=180)
        if proc.returncode != 0:
            raise RuntimeError(f"FFmpeg custom dub failed: {proc.stderr[-600:]}")

    tags = " ".join(hashtags or ["#LankanDiary", "#SinhalaReels", "#SriLanka"])
    full_caption = f"{caption}\n\n{tags}".strip()
    return {
        "caption": full_caption,
        "first_comment": f"📌 Original Video: {video_url}" if video_url else "",
        "video_path": str(out_mp4),
        "duration_sec": round(total_duration, 1),
        "source_title": "Sinhala Dubbed Reel (Human Voice)",
        "source_url": video_url or "",
    }


def generate_reel_cover(mp4_path: Path, hook_text: str, brand: str = "lankan-diary") -> Path:
    """Extract a crisp frame from the Reel MP4 and render a high-CTR 9:16 Cover Thumbnail PNG."""
    if not mp4_path.exists():
        raise RuntimeError("Video file not found for cover generation.")
    ffmpeg_exe = imageio_ffmpeg.get_ffmpeg_exe()
    browser_bin = find_browser_executable()
    if not browser_bin:
        raise RuntimeError("Chrome or Edge browser not found.")

    nirmala_b64 = ""
    nirmala_path = Path(r"E:\sinhala-stories-fb\assets\fonts\Nirmala-Bold.ttf")
    if nirmala_path.exists():
        nirmala_b64 = base64.b64encode(nirmala_path.read_bytes()).decode("utf-8")

    out_png = mp4_path.parent / f"cover_{mp4_path.stem}_{int(time.time())}.png"
    with tempfile.TemporaryDirectory(prefix="reel_cov_") as td:
        tmp_dir = Path(td)
        frame_jpg = tmp_dir / "frame.jpg"
        got_ai_bg = False
        api_key = os.getenv("GEMINI_API_KEY", "").strip()
        if not api_key:
            import dotenv
            for env_p in (Path(r"E:\sinhala-stories-fb\.env"), Path(r"E:\campus-fb-page\.env")):
                if env_p.exists():
                    api_key = (dotenv.dotenv_values(env_p).get("GEMINI_API_KEY") or "").strip()
                    if api_key:
                        break
        if api_key:
            import requests
            try:
                bg_prompt = (
                    f"Create a stunning, photorealistic 9:16 vertical split-scene documentary collage "
                    f"(strictly NO text, NO words, NO letters, NO watermarks) visually telling this story: {hook_text}. "
                    f"Top half: dramatic close-up of the key action or cause; Bottom half: wide cinematic view of the result or scene, "
                    f"smoothly blended together with soft mist and golden-hour sunlight, rich vibrant colors, ultra-sharp 8k editorial photography."
                )
                for img_m in ("gemini-2.5-flash-image", "gemini-3.1-flash-image", "gemini-2.0-flash-exp-image-generation"):
                    r = requests.post(
                        f"https://generativelanguage.googleapis.com/v1beta/models/{img_m}:generateContent?key={api_key}",
                        json={"contents": [{"parts": [{"text": bg_prompt}]}]},
                        timeout=30,
                    )
                    if r.status_code == 200:
                        parts = r.json().get("candidates", [{}])[0].get("content", {}).get("parts", [])
                        for pt in parts:
                            inline = pt.get("inlineData")
                            if inline and inline.get("data"):
                                b = base64.b64decode(inline["data"])
                                if len(b) > 10000:
                                    frame_jpg.write_bytes(b)
                                    got_ai_bg = True
                                    break
                    else:
                        print(f"Cover Gemini {img_m} HTTP {r.status_code}: {r.text[:150]}")
                    if got_ai_bg:
                        break
            except Exception as e:
                print(f"Cover Gemini failed: {e}")
        if not got_ai_bg:
            dur = get_audio_duration(ffmpeg_exe, mp4_path) or 15.0
            subprocess.run(
                [ffmpeg_exe, "-y", "-ss", f"{dur * 0.25:.2f}", "-i", str(mp4_path), "-frames:v", "1", "-q:v", "2", str(frame_jpg)],
                capture_output=True, timeout=25, check=True,
            )
        font_css = f"@font-face {{ font-family: 'NirmalaBold'; src: url('data:font/ttf;base64,{nirmala_b64}') format('truetype'); font-weight: 700; }}" if nirmala_b64 else ""
        is_campus = brand == "campus-hub"
        is_dulaj = brand == "dulaj-tech"
        is_alevel = brand == "a-level-lk"
        brand_label = "UNI GANG LK" if is_campus else ("DULAJ MITHUN" if is_dulaj else ("A LEVEL LK" if is_alevel else "LANKAN DIARY"))
        sub_label = "CAMPUS • STUDY HACKS" if is_campus else ("TECH • TIPS" if is_dulaj else ("A/L • EXAM TIPS" if is_alevel else "STORY • FACTS"))
        accent_1 = "#10b981" if is_campus else ("#38bdf8" if is_dulaj else ("#f43f5e" if is_alevel else "#facc15"))
        accent_2 = "#06b6d4" if is_campus else ("#818cf8" if is_dulaj else ("#f59e0b" if is_alevel else "#f97316"))
        glow_rgba = "rgba(16,185,129,0.55)" if is_campus else ("rgba(56,189,248,0.55)" if is_dulaj else ("rgba(244,63,94,0.55)" if is_alevel else "rgba(250,204,21,0.55)"))
        dot_color = "#10b981" if is_campus else ("#38bdf8" if is_dulaj else ("#f43f5e" if is_alevel else "#ef4444"))
        logo_file = Path(
            r"E:\fb-content-hub\backend\assets\unigang_logo.png" if is_campus
            else (r"E:\fb-content-hub\backend\assets\dulaj_mithun_logo.png" if is_dulaj else (r"E:\fb-content-hub\backend\assets\unigang_logo.png" if is_alevel else r"E:\fb-content-hub\backend\assets\lankan_diary_logo.png"))
        )
        logo_img = (
            f'<img src="{logo_file.as_uri()}" '
            f'style="width:76px;height:76px;border-radius:50%;border:3px solid {accent_1};'
            f'box-shadow:0 0 24px {glow_rgba};object-fit:cover;" />'
            if logo_file.exists() else ""
        )
        esc_hook = (hook_text or "මේක දැක්කම පුදුම හිතෙයි!").replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")

        html = f"""<!DOCTYPE html>
<html>
<head><meta charset="utf-8" />
<style>
  {font_css}
  * {{ box-sizing: border-box; margin: 0; padding: 0; }}
  html, body {{
    width: {VIDEO_W}px; height: {VIDEO_H}px; overflow: hidden;
    font-family: 'NirmalaBold', 'Nirmala UI', sans-serif;
    background: #05070e;
    position: relative;
  }}
  .bg-frame {{
    position: absolute; inset: 0;
    background: url('{frame_jpg.as_uri()}') center/cover no-repeat;
    filter: contrast(1.10) saturate(1.18);
  }}
  .bottom-fade {{
    position: absolute; inset: 0;
    background: linear-gradient(180deg, rgba(5,7,14,0.28) 0%, rgba(5,7,14,0) 20%, rgba(5,7,14,0) 52%, rgba(5,7,14,0.88) 78%, #05070e 100%);
  }}
  .gold-frame {{
    position: absolute; inset: 16px;
    border: 2px solid {accent_1};
    border-radius: 24px;
    box-shadow: inset 0 0 24px {glow_rgba}, 0 0 18px {glow_rgba};
    pointer-events: none;
    z-index: 15;
  }}
  .top-logo {{
    position: absolute; top: 34px; left: 34px; z-index: 20;
  }}
  .bottom-wrap {{
    position: absolute; bottom: 38px; left: 36px; right: 36px;
    text-align: center; z-index: 20;
    display: flex; flex-direction: column; align-items: center; gap: 16px;
  }}
  .title {{
    color: {accent_1}; font-size: 46px; font-weight: 700; line-height: 1.28;
    text-shadow: 0 5px 0 #000, 0 10px 26px rgba(0,0,0,0.98);
    word-break: break-word;
  }}
  .sub-pill {{
    display: inline-block;
    background: linear-gradient(90deg, {accent_1}, {accent_2});
    color: #05070e; font-size: 22px; font-weight: 700;
    padding: 8px 28px; border-radius: 8px;
    transform: skewX(-8deg);
    box-shadow: 0 8px 22px {glow_rgba};
  }}
  .footer-tag {{
    color: #e2e8f0; font-size: 18px; font-weight: 700; letter-spacing: 1.6px;
    text-shadow: 0 2px 8px #000;
  }}
</style></head>
<body>
  <div class="bg-frame"></div>
  <div class="bottom-fade"></div>
  <div class="gold-frame"></div>
  <div class="top-logo">{logo_img}</div>
  <div class="bottom-wrap">
    <div class="title">{esc_hook}</div>
    <div class="sub-pill">අපි නොදන්නා රහස මෙන්න 😱</div>
    <div class="footer-tag">• {sub_label} • {brand_label} •</div>
  </div>
</body></html>"""
        html_file = tmp_dir / "cover.html"
        html_file.write_text(html, encoding="utf-8")
        chrome_profile = tmp_dir / "chrome_cov"
        subprocess.run(
            [
                browser_bin, "--headless=new", "--disable-gpu", "--no-first-run",
                "--no-default-browser-check", f"--user-data-dir={chrome_profile}",
                "--hide-scrollbars", f"--window-size={VIDEO_W},{VIDEO_H}",
                f"--screenshot={out_png}", html_file.as_uri(),
            ],
            capture_output=True, timeout=35, check=True,
        )
    return out_png
