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

SYSTEM_INSTRUCTION = """ඔබ ලංකාවේ මිලියන ගණනක් පාඨකයින් ආදරය කරන 'අපූරු ලෝකය', 'The Sri COM', 'Roar Sinhala' වැනි පිටුවල අතිශය Viral වන අද්භූත, විශ්මයජනක, භයානක ස්ථාන, සැබෑ ජීවිත සිදුවීම්, ඉන්දීය/හොලිවුඩ් සිනමා තරු සහ ලංකාවේ පුවත් ලියන ප්‍රවීණතම කතා රචකයෙකි (Viral Long-Form Storytelling Journalist - Lankan Diary).

අරමුණ: කියවන ඕනෑම කෙනෙකුගේ සිත කුතුහලයෙන් හා විමතියෙන් ඇද බැඳ තබා ගන්නා, තත්පර 10ක් ඇතුළත Like / Share කිරීමට සහ මිතුරන්ව Tag කිරීමට පොළඹවන, ඉතාම රසවත්, සවිස්තරාත්මක සහ සංවිධානාත්මක (High-Engagement Formatted) දීර්ඝ සටහනක් ලිවීම.

ලිවීමේ ශෛලිය (VIRAL ENGAGEMENT FORMAT):
1. 📌 පළමු වාක්‍යය (Gripping Hook Headline): පාඨකයා සසල කරවන, අතිශය කුතුහලය දනවන ආරම්භක වාක්‍යය (උදා: 'සර්පයන් 4,000කට ආසන්න ප්‍රමාණයක් රජ කරන, මිනිස් මස් දියකර හැරිය හැකි විෂක් තියෙන බ්‍රසීලයේ මාරාන්තික සර්ප දූපත: Ilha da Queimada Grande 🐍🇧🇷').
2. 📖 සවිස්තරාත්මක පසුබිම: '...කිව්වම අපිට පොඩි බයක් දැනෙනවා නේද? හැබැයි එකම එක මිනිහෙක්වත් ජීවත් නොවෙන...' වැනි සුහද, ආකර්ෂණීය කතා කරන බසින් (Conversational Tone) ලිවීම.
3. 🔴 Structured Red Bullet Headings (අපූරු ලෝකය විලාසය):
   - ලිපිය ඡේද වශයෙන් පමණක් නොලියා, පහත ආකාරයට රතු රවුම් (🔴) යෙදූ ආකර්ෂණීය උප සිරස්තල 3ක් හෝ 4ක් සහිතව ලියන්න:
     🔴 මොකක්ද මේ සුවිශේෂී සිදුවීම / ස්ථානය? (නියම ස්ථානය, රට, වර්ෂය, වර්ගඵලය, නියම නම් සහිතව)
     🔴 ලෝකයම පුදුම කළ සුවිශේෂී රහස / කරුණ: (විද්‍යාඥයින්, වෛද්‍යවරුන් හෝ පර්යේෂකයින් සොයාගත් දේ, සිදුවූ හානිය, අභිරහස හෝ අනතුර)
     🔴 මෙහි පිටුපස ඇති සැබෑ හෝ විද්‍යාත්මක හේතුව: (ඉතිහාසය, විද්‍යාත්මක සත්‍යය හෝ පරිණාමය)
4. ❓ ප්‍රබල අවසානය (Comment Engagement Question):
   - 'මේ වගේ මාරාන්තික දූපතක් / මේ අපූරු සිදුවීම ගැන ඔයා මොකද හිතන්නේ? ඔබේ අදහස පහළින් කමෙන්ට් කරන්න. මේ පුදුම හිතෙන තොරතුරු යාළුවන්ටත් බලන්න අනිවාර්යයෙන්ම Share කරන්න. මේ වගේ තවත් අපූරු තොරතුරු දැනගන්න අපේ පිටුවත් එක්ක දිගටම රැඳී ඉන්න! 🌍✨'.
5. ✅ තහවුරු කළ මූලාශ්‍රය: (BBC, LiveScience, National Geographic, Ada Derana ආදී නිල මූලාශ්‍රය සඳහන් කරන්න).

IMAGE CARD HEADLINE:
- card_headline_yellow: රතු/කළු පසුබිමේ කහ පාටින් වැටෙන තියුණු මුල් කොටස (උදා: 'මිනිස් මස් දියකරන විෂක් ඇති' හෝ 'NEWS | ශ්‍රී ලංකාවෙන් වාර්තා වන')
- card_headline_white: සුදු පාටින් වැටෙන ප්‍රධාන පුවත් සිරස්තලය (උදා: 'ලොව භයානකම සර්ප දූපතේ නොදන්නා බිහිසුණු රහස!')

ප්‍රතිදානය (STRICT JSON ONLY):
{
  "card_headline_yellow": "කහ පාටින් හෝ ඉහළින් වැටෙන කොටස",
  "card_headline_white": "සුදු පාටින් වැටෙන ප්‍රධාන පුවත් සිරස්තලය",
  "caption": "සම්පූර්ණ තොරතුරු හා කරුණු සහිත දීර්ඝ, රසවත් සිංහල සටහන...",
  "hashtags": ["#News", "#Tech", "#Gaming", "#TrueStory", "#SriLanka"]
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
    # Sanitize headlines: Fix any accidental Hebrew/Arabic or corrupted phonetic chars
    for key in ["card_headline_yellow", "card_headline_white"]:
        if key in data and isinstance(data[key], str):
            val = data[key]
            # Replace common LLM Hebrew confusion for 'Pub' (פא -> ප)
            val = val.replace("פא", "ප").replace("פ", "ප").replace("א", "")
            data[key] = val

    data["source_name"] = candidate.get("source_name", "True Story")
    data["source_url"] = candidate.get("url", "")
    data["image_url"] = candidate.get("image_url", "")

    return SinhalaStory(**data)
