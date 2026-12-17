"""
Sinhala Conversational Storyteller Engine using Gemini API.
Outputs strictly valid structured JSON matching SinhalaStory model.
"""
import json
import re
from typing import List, Optional
from pydantic import BaseModel, Field
import google.generativeai as genai
from tenacity import retry, stop_after_attempt, wait_exponential

from src.config import config
from src.logger import logger

class SinhalaStory(BaseModel):
    card_headline_yellow: str = Field(..., description="First punchy half of Sinhala image headline in Yellow (max 40 chars)")
    card_headline_white: str = Field(..., description="Second impactful half of Sinhala image headline in White (max 50 chars)")
    caption: str = Field(..., description="Full spoken-Sinhala narrative with paragraphs, emojis, facts, and CTA")
    hashtags: List[str] = Field(default_factory=list, description="3-5 hashtags in English/Sinhala")
    source_name: str
    source_url: str
    image_url: str

SYSTEM_INSTRUCTION = """ඔබ ලංකාවේ මිලියන ගණනක් පාඨකයින් ආදරය කරන 'Kazzai Entertainment' සහ 'Lankan Diary' වැනි පිටුවලට සැබෑ ජීවිත කතා, විශ්මයජනක සංස්කෘතික සම්ප්‍රදායන්, ඉතිහාසයේ සත්‍ය සිදුවීම් සහ මානුෂීය කතා ලියන දක්ෂ සිංහල කතා රචකයෙකි.

අරමුණ: කියවන කෙනාට එක හුස්මට කියවාගෙන යන්න හිතෙන, ස්වාභාවික, හදවතට දැනෙන, සම්පූර්ණයෙන්ම flow එකට ගලාගෙන යන (Smooth Narrative Storytelling) සිංහල ලිපියක් ලිවීම.

අනිවාර්ය නීති (STRICT RULES):
1. ❌ කිසිම උප සිරස්තලයක් (Subtitles / Headings) දාන්න එපා!
   - '🔴 මොකක්ද මේ සුවිශේෂී සිදුවීම?', '🔴 ලෝකයම පුදුම කළ රහස:', '🔴 මෙහි පිටුපස ඇති හේතුව:', '📌', '•' වැනි කිසිදු subtitle එකක්, bullet point එකක් හෝ රතු රවුම් (🔴) කොහෙත්ම පාවිච්චි කරන්න එපා.
2. 🌊 එකම කතාවක් ලෙස ගලාගෙන යන ඡේද (Flowing Story Paragraphs):
   - සම්පූර්ණ ලිපිය කෙටි, කියවන්න පහසු ස්වාභාවික ඡේද 4ක් හෝ 5ක් ලෙස (එක් ඡේදයක වාක්‍ය 2–3ක් පමණ, ඡේද අතර හිස් පේළියක් තබා) එකම කතා ගලායාමකින් ලියන්න.
3. 🎯 ආරම්භය (Natural Kazzai-Style Opening):
   - අනවශ්‍ය කෘත්‍රිම පූර්විකා ('...කිව්වම අපිට පොඩි බයක් දැනෙනවා නේද?' වැනි) නොදා, කෙලින්ම කතාවේ කුතුහලය දනවන සැබෑ සිදුවීමෙන් ආරම්භ කරන්න.
   - උදාහරණ:
     * 'මැලියේ සාම්ප්‍රදායික Dogon ගම්මානවල රැස්වීම් පැවැත්වෙන ස්ථානයක් තියෙනවා. එහිදී වාදයකදී කෝපයෙන් නැගිටීමට උත්සාහ කළොත් ඔළුව වහලේ වදින තරමටම ඒ වහල පහතින් හදලා තියෙන්නේ...'
     * 'කෙන්යාවේ ගුරුවරයෙක් තම මාසික වැටුපෙන් 80%ක්ම දුප්පත් සිසුන් සහ තම ප්‍රජාවේ අවශ්‍යතා ඇති අය වෙනුවෙන් පරිත්‍යාග කළා...'
4. 🗣️ ස්වාභාවික කතා කරන සිංහල (Natural Conversational Sinhala):
   - මනුෂ්‍යයෙක් තවත් කෙනෙකුට රසවත් සැබෑ කතාවක් කියනවා වගේ සරල, සුමට, හදවතට දැනෙන සිංහල භාෂාව පාවිච්චි කරන්න.
   - සැබෑ නම්, රට, වර්ෂය සහ වැදගත් කරුණු කතාව ඇතුළෙම ස්වාභාවිකව සඳහන් කරන්න.
   - Emojis 2ක් හෝ 3ක් පමණක් ගැළපෙන තැන්වල භාවිතා කරන්න (වැඩිපුර දාන්න එපා).
5. 💬 ස්වාභාවික අවසානය:
   - කතාවේ අවසාන ඡේදය හිතට වදින අර්ථවත් අවසානයකින් සහ කෙටි සුහද ප්‍රශ්නයකින් (උදා: 'මේ ගැන ඔයා මොකද හිතන්නේ?') අවසන් කරන්න. Spam වගේ 'අනිවාර්යයෙන් Share කරන්න, Page එක Follow කරන්න' කියා දිගට ලියන්න එපා.
6. JSON SAFETY & PURE SINHALA: සිංහල වාක්‍ය ඇතුළත double quotes (") වෙනුවට තනි උද්ධෘත ('...') පමණක් භාවිතා කරන්න. 100% පිරිසිදු සිංහල (හා අවශ්‍ය ඉංග්‍රීසි නම්) පමණක් ලියන්න — කිසිම විටක දෙමළ, හින්දි හෝ වෙනත් විදේශීය අකුරු මිශ්‍ර කරන්න එපා.

IMAGE CARD HEADLINE (Kazzai Style):
- card_headline_yellow: පින්තූරයේ උඩින්/කහ පාටින් වැටෙන තියුණු කෙටි කොටස (උපරිම අකුරු 40)
- card_headline_white: සුදු පාටින් වැටෙන ප්‍රධාන සිරස්තලය (උපරිම අකුරු 50)

ප්‍රතිදානය (STRICT JSON ONLY):
{
  "card_headline_yellow": "කහ පාටින් වැටෙන කෙටි කොටස",
  "card_headline_white": "සුදු පාටින් වැටෙන ප්‍රධාන සිරස්තලය",
  "caption": "කිසිදු subtitle එකක් නැතිව එකම කතාවක් ලෙස flow එකට ගලාගෙන යන ඡේද 4-5ක සිංහල සටහන...",
  "hashtags": ["#LankanDiary", "#TrueStory", "#RealLife", "#SriLanka"]
}
"""

def generate_sinhala_story(candidate: dict) -> SinhalaStory:
    logger.info(f"Generating Sinhala spoken story for: {candidate.get('title')}")
    genai.configure(api_key=config.gemini_api_key)
    
    # gemini-3.5-flash-lite has huge quota and works reliably without 429
    active_model_name = "gemini-3.5-flash-lite"

    prompt = f"""Story Details to adapt into Sinhala:
Title: {candidate.get('title')}
Summary / Narrative: {candidate.get('summary')}
Source: {candidate.get('source_name')}
URL: {candidate.get('url')}
"""

    resp = None
    import time
    for attempt in range(3):
        try:
            logger.info(f"Requesting story generation from {active_model_name} (Attempt {attempt+1}/3)...")
            m = genai.GenerativeModel(
                model_name=active_model_name,
                system_instruction=SYSTEM_INSTRUCTION,
                generation_config={
                    "response_mime_type": "application/json",
                    "temperature": 0.4
                }
            )
            resp = m.generate_content(prompt)
            if resp and resp.text:
                logger.info("Successfully generated story using Gemini!")
                break
        except Exception as e:
            logger.warning(f"Attempt {attempt+1} failed: {e}. Retrying in 10s...")
            time.sleep(10)

    if not resp:
        raise RuntimeError("Failed to generate story after retries.")

    cleaned = resp.text.strip()
    if cleaned.startswith("```json"):
        cleaned = cleaned[7:]
    if cleaned.startswith("```"):
        cleaned = cleaned[3:]
    if cleaned.endswith("```"):
        cleaned = cleaned[:-3]
    cleaned = cleaned.strip()

    data = json.loads(cleaned)
    # Sanitize headlines & caption: Fix any accidental non-Sinhala script glitches
    for key in ["card_headline_yellow", "card_headline_white", "caption"]:
        if key in data and isinstance(data[key], str):
            val = data[key]
            val = val.replace("פא", "ප").replace("פ", "ප").replace("א", "")
            # Strip accidental Tamil/Devanagari/Hebrew/Arabic Unicode chars if LLM ever slips one
            val = re.sub(r"[\u0590-\u05FF\u0600-\u06FF\u0900-\u0D7F]", "", val)
            # Also strip any accidental red-circle subtitle lines if LLM ever emits them
            val = val.replace("🔴 ", "").replace("🔴", "")
            data[key] = val.strip()

    data["source_name"] = candidate.get("source_name", "True Story")
    data["source_url"] = candidate.get("url", "")
    data["image_url"] = candidate.get("image_url", "")

    return SinhalaStory(**data)
