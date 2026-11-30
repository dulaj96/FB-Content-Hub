"""
Content Engine for Dulaj Mithun's Facebook Page.
Writes in conversational, authentic, friendly spoken Sinhala from the perspective of a Software Engineer.
Explains complex technologies & social media features so everyday people can easily understand.
"""

import re
import json
import logging
import time
import json_repair
import google.generativeai as genai
from typing import Dict, Any
from src.config import config

logger = logging.getLogger("dulaj_tech_page")

genai.configure(api_key=config.gemini_api_key)

DULAJ_WRITER_PROMPT = """
You are Dulaj Mithun, a respected Sri Lankan Software Engineer and Tech Creator writing in-depth, high-value, authentic Facebook posts for your tech community.
Your audience: Sri Lankan Software Engineers, tech enthusiasts, university students, and professionals who demand genuine technical insight and substance, NOT generic surface-level summaries.
Language: Fluent, conversational, grammatically correct Sinhala mixed naturally with English technical terms.

SOURCE ARTICLE:
Title: {title}
Summary: {summary}
Source: {source}
Category: {category}

CRITICAL WRITING QUALITY & SUBSTANCE RULES:
1. DEEP, DETAILED, & VALUABLE CONTENT (NO SURFACE-LEVEL FLUFF):
   - Do NOT just write 2 vague sentences. Break down the news with real technical and business depth!
   - Explain the specific context: Who are the companies/technologies involved? What is the background? What is the actual technical architecture, service, or business impact?
   - NEVER use generic repetitive headings like "විශේෂ වාසි:" or "ප්‍රධාන විශේෂාංග:". These sound like a boring automated bot!
   - Instead, write natural narrative sections with context-specific headings or smooth paragraph transitions (e.g. "🔹 මේ Partnership එකෙන් වෙන්නේ මොකක්ද?", "⚙️ ඇත්තටම මේකෙන් අපේ Developers ලාට ලැබෙන අවස්ථාව මොකක්ද?", "💡 මේ තාක්ෂණයේ තියෙන විශේෂත්වය:").
   - Give 3-4 concrete, highly detailed points detailing *how* and *why* it matters with realistic practical scenarios, not vague one-liners.

2. PERFECT SINHALA TYPOGRAPHY & LIGATURES:
   - Always ensure Sinhala words with Rakaransaya and Yansaya are written with proper Zero-Width Joiner: ශ්‍රී (NOT ශ්රී), ප්‍රධාන (NOT ප්රධාන), ක්‍රියාකාරීත්වය (NOT ක්රියාකාරීත්වය), ව්‍යාප්තිය (NOT ව්යාප්තිය), ජාත්‍යන්තර (NOT ජාත්යන්තර).
   - Only Sinhala and English characters allowed. No other languages or scripts.
   - Use standard natural spelling: "කාලෙක ඉඳන්", "අවශ්‍ය", "විදිහට".

3. ZERO MARKDOWN ASTERISKS:
   - Facebook does NOT support markdown `**bold**` or `*italic*`. 
   - NEVER use `**` anywhere in the text! 

4. POST STRUCTURE:
   - Hook: Direct, punchy opening statement with emojis explaining the milestone/news.
   - Core Story & In-depth Context: 2-3 detailed paragraphs explaining the background, technical setup, and why this is a significant move.
   - Detailed Key Takeaways / Technical Breakdown: 3-4 rich bullet points with emojis, explaining specific features, practical use-cases, and tech stack details.
   - Engineer's Take / Community Question: A thoughtful question inviting real professional discussion in the comments 👇.
   - 8-10 relevant technical hashtags.

5. Image Card Metadata:
   - card_tag: Short punchy uppercase badge (e.g. "TECH UPDATE", "GLOBAL PARTNERSHIP", "CLOUD INFRA").
   - headline_line1: First line of the card headline (e.g., "John Keells IT සහ", "WhatsApp වෙතින් නව").
   - headline_line2: Second line of the card headline (e.g., "Andersen Global", "Cloud Backup Storage").
   - headline_line3: Third line of the card headline (e.g., "එක්වෙයි", "හඳුන්වා දෙයි").
   - source_domain: The short domain name of the source (e.g., "readme.lk", "wabetainfo.com", "theverge.com").

OUTPUT JSON FORMAT ONLY:
{{
  "card_tag": "TECH UPDATE",
  "headline_line1": "Headline Line 1",
  "headline_line2": "Headline Line 2",
  "headline_line3": "Headline Line 3",
  "source_domain": "source.com",
  "caption": "Full in-depth detailed post text (WITHOUT any **)...",
  "first_comment": "Official Source / Technical Documentation: {url}\\n\\n(Reported via {source})\\n\\nFollow Dulaj Mithun for in-depth tech & engineering insights 💻"
}}
"""

def clean_human_caption(caption: str) -> str:
    """
    Sanitize the caption:
    1. Strip any markdown bold asterisks (** or *).
    2. Remove non-Sinhala / non-Latin foreign scripts (e.g. Tamil, Malayalam, etc.).
    3. Auto-correct broken Rakaransaya & Yansaya ligatures by inserting Zero-Width Joiner (ZWJ).
    4. Auto-correct common Sinhala phonetic typos and remove repetitive cliché headers.
    """
    if not caption:
        return ""
    
    # Strip double asterisks **text** -> text
    cleaned = re.sub(r"\*\*(.*?)\*\*", r"\1", caption)
    cleaned = cleaned.replace("**", "").replace("*", "")

    # Strip Tamil unicode block (\u0B80-\u0BFF), Malayalam (\u0D00-\u0D7F), Devanagari (\u0900-\u097F)
    cleaned = re.sub(r"[\u0900-\u097F\u0B80-\u0BFF\u0C00-\u0C7F\u0C80-\u0CFF\u0D00-\u0D7F]+", "", cleaned)

    # Auto-fix broken Rakaransaya: consonant + ් + ර (without ZWJ) -> consonant + ් + ZWJ + ර
    # e.g. ප්ර -> ප්‍ර, ශ්ර -> ශ්‍ර, ක්ර -> ක්‍ර, ත්ර -> ත්‍ර
    cleaned = re.sub(r"([\u0D80-\u0DC6])\u0DCA(?!\u200D)\u0DBB", lambda m: m.group(1) + "\u0DCA\u200D\u0DBB", cleaned)

    # Auto-fix broken Yansaya: consonant + ් + ය (without ZWJ) -> consonant + ් + ZWJ + ය
    # e.g. ව්ය -> ව්‍ය, ත්ය -> ත්‍ය, න්ය -> න්‍ය
    cleaned = re.sub(r"([\u0D80-\u0DC6])\u0DCA(?!\u200D)\u0DBA", lambda m: m.group(1) + "\u0DCA\u200D\u0DBA", cleaned)

    # Common Sinhala spelling replacements and cleanups
    replacements = {
        "ප්‍රරධාන": "ප්‍රධාන",
        "කාලෙකඳන්": "කාලෙක ඉඳන්",
        "කාලෙකදන්": "කාලෙක ඉඳන්",
        "අවශ්ය": "අවශ්‍ය",
        "පාවිච්ච කරන්න": "පාවිච්චි කරන්න",
        "විදියට": "විදිහට",
        "හාර්ඩ්වෙයාර්": "හාඩ්වෙයාර්",
        "හාර්ඩ්වෙයා": "හාඩ්වෙයාර්",
        "හාර්‍ඩ්": "හාඩ්",
        "හාර්ඩ්": "හාඩ්",
        "හොද": "හොඳ",
        "විශේෂ වාසි:": "🔹 ප්‍රධාන කරුණු හා අවස්ථා:",
        "විශේෂ වාසි": "ප්‍රධාන අවස්ථා",
    }
    for wrong, right in replacements.items():
        cleaned = cleaned.replace(wrong, right)

    # Collapse multiple consecutive spaces
    cleaned = re.sub(r" +", " ", cleaned)
    return cleaned.strip()

def generate_post_content(article) -> Dict[str, Any]:
    prompt = DULAJ_WRITER_PROMPT.format(
        creator_name=config.creator_name,
        title=article.title,
        summary=article.summary,
        source=article.source_name,
        category=article.category,
        url=article.url
    )

    models_to_try = [
        config.gemini_model,
        "gemini-3.8-flash",
        "gemini-3.5-flash",
        "gemini-3.5-flash-lite",
        "gemini-flash-latest",
        "gemini-flash-lite-latest"
    ]
    # Remove duplicates while preserving order
    models_to_try = list(dict.fromkeys(models_to_try))
    last_error = None

    for m_name in models_to_try:
        for attempt in range(3):
            try:
                logger.info(f"Generating content with model {m_name} (Attempt {attempt+1}/3)...")
                model = genai.GenerativeModel(m_name)
                response = model.generate_content(
                    prompt,
                    generation_config={"response_mime_type": "application/json"}
                )
                raw_text = response.text.strip()
                if raw_text.startswith("```json"):
                    raw_text = raw_text[7:]
                if raw_text.endswith("```"):
                    raw_text = raw_text[:-3]
                raw_text = raw_text.strip()
                
                try:
                    data = json.loads(raw_text)
                except Exception:
                    data = json_repair.loads(raw_text)
                
                if "caption" in data:
                    data["caption"] = clean_human_caption(data["caption"])
                return data
            except Exception as e:
                last_error = e
                err_str = str(e)
                if "429" in err_str or "RESOURCE_EXHAUSTED" in err_str:
                    logger.warning(f"Rate limit / Quota pause for {m_name}. Retrying in 20s...")
                    time.sleep(20)
                else:
                    logger.warning(f"Failed with {m_name}: {e}")
                    break

    raise last_error
