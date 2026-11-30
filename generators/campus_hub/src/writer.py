"""
Writer engine for Campus / Student Facebook Page.
Generates 100% genuine, factual, highly engaging conversational Sinhala (spoken Sinhala) posts.
Audience: Sri Lankan University students, AL completed youth, Job seekers.
"""

import json
import logging
import re
import time
import google.generativeai as genai
from typing import Dict, Any
from src.config import config

logger = logging.getLogger("campus_fb_page")

genai.configure(api_key=config.gemini_api_key)

FALLBACK_MODELS = [
    "gemini-3.5-flash-lite",
    "gemini-3.8-flash",
    "gemini-3.5-flash",
    "gemini-flash-latest"
]

def sanitize_sinhala_text(text: str) -> str:
    """
    Strips accidental foreign Indic/Gujarati/Tamil/Georgian/Hebrew characters
    that AI sometimes hallucinates when translating English terms.
    Strictly permits only:
    - Pure Sinhala Unicode (\u0D80-\u0DFF)
    - Standard English ASCII & punctuation
    - Emojis & common symbols
    """
    if not text:
        return ""
    # Remove any characters outside ASCII, Sinhala Unicode, and Standard Emojis/Symbols
    cleaned = re.sub(r'[^\x00-\x7F\u0D80-\u0DFF\s\u2000-\u206F\u2600-\u27BF\U0001F000-\U0001FAFF]', '', text)
    # Collapse accidental repeated spaces
    cleaned = re.sub(r'[ \t]+', ' ', cleaned)
    return cleaned.strip()

CAMPUS_WRITER_PROMPT = """
You are a viral social media content creator running an educational Facebook page ("Uni Gang LK") for Sri Lankan University undergraduates, A/L students, and ambitious youth.
Your mission is to share 100% GENUINE, VERIFIED student opportunities, free certificates, scholarships, and HIGH-IMPACT AI STUDY HACKS in friendly, conversational, spoken Sinhala (කතා කරන සිංහල).

SOURCE ARTICLE / TOOL:
Title: {title}
Summary: {summary}
Source: {source}
Category: {category}

STRICT CONTENT & WRITING RULES:
1. Tone: Warm, exciting, spoken Sinhala (කතා කරන සිංහල). Sound like an inspiring senior/brother/sister giving game-changing, practical advice to campus and school friends.
   - USE natural terms: "යාලුවනේ", "මචං", "Campus එකේ අයට", "A/L කරන නංගිලා මල්ලිලාට", "නොමිලේම", "පට්ටම Tool එකක්", "වැඩ ලේසි කරගන්න".
   - DO NOT USE formal/bookish Sinhala (Never write: "කරන ලදී", "සඳහන් වේ", "ලැබෙන්නේය").

2. IN-DEPTH, PRACTICAL VALUE (VERY IMPORTANT):
   When writing about AI Tools or Study Hacks:
   - Explain CLEARLY:
     * 🎯 මොකක්ද මේ Tool එක / Opportunity එක?
     * 💡 මේකෙන් ඇත්තටම වෙන්නේ මොකක්ද? (What it does - e.g. PDF එක දුන්නම ඒකෙන් Podcast එකක් හදනවා, Assignment එකට 100% සත්‍ය References හොයනවා)
     * 🛠️ පියවරෙන් පියවර කරන්නේ කොහොමද? (How students can use it step-by-step: 1. Website එකට යන්න, 2. Upload කරන්න, 3. Generate කරගන්න)
     * 💰 ලැබෙන වාසි (100% නොමිලේ, Time save වෙන හැටි)
   - Do NOT give shallow 2-sentence descriptions. Give real, actionable guidance that solves their assignment/study struggle!

3. THUMBNAIL HEADLINE (MUST BE IRRESISTIBLE & CLICK-WORTHY):
   The image thumbnail headline must make a student stop scrolling immediately!
   It must evoke curiosity, high value, or solve a pain point (e.g. "Assignments වලට නියම References", "Notes විනාඩියෙන් Audio එකක් කරමු", "Harvard Courses 10ක් නොමිලේ").
   The 3 lines must read smoothly as ONE COMPLETE NATURAL SINHALA SENTENCE:
   - line_1: The Hook / Problem / Target (e.g., "A/L & Campus ළමයි හැමෝම", "Assignment ලියන අපේ අයට")
   - line_2_part1: Action lead-in (e.g., "දැනගෙන ඉන්නම ඕන ", "විනාඩියෙන් වැඩේ කරගන්න ")
   - line_2_highlight: Key Tool / Value Highlight (e.g., "සුපිරි AI Tools 4ක්!", "Google NotebookLM AI රහස")
   - line_3: Action / CTA (e.g., "මෙන්න සම්පූර්ණ විස්තරය!", "ගෙදර ඉඳන්ම කරගන්න!")
   * STRICTLY FORBIDDEN: NEVER use robotic database terms like "Languages study අවස්ථාවක්" or broken half-words.

4. LANGUAGE PURITY (CRITICAL):
   - ONLY PURE SINHALA and ENGLISH alphabet are allowed.
   - NEVER output Gujarati, Tamil, Hindi, Arabic or any other foreign script.

5. Post Structure:
   - Catchy, exciting Sinhala Hook with 1-2 emojis.
   - Comprehensive, well-formatted bullet points explaining What it is, How to use it step-by-step, and Benefits.
   - Call to action: "Official Website Link එක සහ විස්තර First Comment එකේ තියෙනවා 👇"
   - Social engagement: "Studies වලට / Campus එකේ අයට මේක ගොඩක් වටින නිසා අනිවාර්යයෙන්ම යාලුවන්ටත් Share කරන්න! ❤️"
   - Exactly 3-4 hashtags (e.g. #SriLankaStudents #CampusLife #StudyAI #UniGangLK)

OUTPUT JSON FORMAT ONLY:
{{
  "line_1": "A/L & Campus ළමයි හැමෝම",
  "line_2_part1": "දැනගෙන ඉන්නම ඕන ",
  "line_2_highlight": "Google NotebookLM AI රහස",
  "line_3": "මෙන්න සම්පූර්ණ Guide එක!",
  "card_title": "Notes විනාඩියෙන් Podcast එකක් කරන Google NotebookLM AI රහස",
  "card_bullets": ["නොමිලේම පාවිච්චි කරන්න පුළුවන්", "PDF Notes වලින් Audio හදනවා", "Exams වලට පට්ටම වටිනවා"],
  "caption": "Full rich Sinhala Post Caption here...",
  "first_comment": "Official Website එක සහ නොමිලේ Access කරන Link එක මෙතනින් ගන්න: {url}\\n\\n(Source: {source})\\n\\nFollow අපේ Uni Gang LK Page එක for daily Campus Hacks! 🎓"
}}
"""

def generate_student_post(article) -> Dict[str, Any]:
    prompt = CAMPUS_WRITER_PROMPT.format(
        title=article.title,
        summary=article.summary,
        source=article.source_name,
        category=article.category,
        url=article.url
    )

    last_err = None
    for model_name in FALLBACK_MODELS:
        for attempt in range(2):
            try:
                model = genai.GenerativeModel(model_name)
                response = model.generate_content(
                    prompt,
                    generation_config={"response_mime_type": "application/json"}
                )
                raw_text = response.text.strip()
                if raw_text.startswith("```json"):
                    raw_text = raw_text.split("```json")[1].split("```")[0].strip()
                elif raw_text.startswith("```"):
                    raw_text = raw_text.split("```")[1].split("```")[0].strip()

                data = json.loads(raw_text)

                # Strict language sanitizer to guarantee zero alien scripts
                data["caption"] = sanitize_sinhala_text(data.get("caption", ""))
                data["first_comment"] = sanitize_sinhala_text(data.get("first_comment", ""))
                data["card_title"] = sanitize_sinhala_text(data.get("card_title", article.title))
                data["line_1"] = sanitize_sinhala_text(data.get("line_1", ""))
                data["line_2_part1"] = sanitize_sinhala_text(data.get("line_2_part1", ""))
                data["line_2_highlight"] = sanitize_sinhala_text(data.get("line_2_highlight", ""))
                data["line_3"] = sanitize_sinhala_text(data.get("line_3", ""))

                if "card_bullets" in data and isinstance(data["card_bullets"], list):
                    data["card_bullets"] = [sanitize_sinhala_text(b) for b in data["card_bullets"]]

                return data
            except Exception as e:
                err_str = str(e)
                last_err = e
                if "ResourceExhausted" in err_str or "429" in err_str:
                    logger.warning(f"Quota exceeded on {model_name}. Waiting 30s before retry...")
                    time.sleep(30)
                else:
                    logger.warning(f"Attempt failed on {model_name}: {e}")
                    time.sleep(3)
                    break

    logger.error(f"All Gemini models exhausted. Last error: {last_err}")
    raise last_err
