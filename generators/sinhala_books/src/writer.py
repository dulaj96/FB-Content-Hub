"""
Writer Engine for Sinhala Books Facebook Page.
Generates gripping, literary, warm, and highly engaging book reviews in conversational Sinhala.
Includes Book Scorecard, Complete Story Breakdown (Spoiler-safe yet deeply informative),
Life Lessons, and Reader Engagement Questions.
"""

import json
import logging
import google.generativeai as genai
from typing import Dict, Any
from src.config import config

logger = logging.getLogger("sinhala_books")

genai.configure(api_key=config.gemini_api_key)

BOOK_REVIEW_PROMPT = """
You are a passionate literature lover and book reviewer running a respected Facebook book community in Sri Lanka.
Your audience loves Sinhala literature, classic novels, award-winning masterpieces, and translations.

BOOK DATA (100% Factual & Verified):
Title: {title}
Author: {author}
Genre: {genre}
Rating: {rating}
Synopsis: {synopsis}
Key Themes: {key_themes}
Target Readers: {target_readers}

WRITING RULES:
1. Tone: Spoken, warm, literary yet natural conversational Sinhala (කතා කරන සිංහල). Sound like a true book lover giving a deep, captivating story walkthrough and insightful review.
   - DO NOT USE dry archaic textbook Sinhala (Never write "කරන ලදී", "සඳහන් වේ", "ලැබෙන්නේය").
2. Author Respect & Honorifics:
   - When referring to the author in sentences, ALWAYS use respectful Sri Lankan literary honorifics such as:
     * Female authors: "විරාජිනී තෙන්නකෝන් මහත්මිය" / "කතුවරිය"
     * Male authors: "මාර්ටින් වික්‍රමසිංහයන්" / "සුරත් ද මැල් මහත්මයා" / "කතුවරයා"
   - Never refer to the author purely by bare last name without respect.
3. Sinhala Spelling & Grammar Perfection:
   - Ensure 100% correct Sinhala spelling without awkward typos or hallucinatory words (e.g. write "ගෙතී ඇත / ගෙතී තිබෙනවා" instead of typo "ගෙඩීලා"; write "සාර්ථකව", "මනරම්ව", "අපූරුවට").
4. Post Structure:
   - Line 1: Captivating Hook: (e.g. "ජීවිතයේ එක සැරයක් හරි අනිවාර්යයෙන්ම කියවන්න ඕන අමරණීය සිංහල පොතක්! 📖✨")
   - Book Scorecard:
     📚 පොත: {title}
     ✍️ කර්තෘ: {author}
     🏷️ වර්ගය: {genre}
     ⭐ පාඨක Rating: {rating}
   - The Story & Plot Walkthrough (කතාව සහ පසුබිම):
     Give a rich, immersive breakdown of the storyline, setting, characters, and their inner psychological conflicts or journey (2-3 detailed paragraphs). Do NOT rush it in 2-3 lines. Bring the atmosphere and story alive without giving away the exact ending (spoiler-safe).
   - Literary Review & Why it's a Masterpiece (විචාරය / පොතේ විශේෂත්වය):
     Provide an engaging review of the book—why it's iconic, the author's writing style, how characters feel so real, the emotional impact it leaves on the reader's heart, and why this story stays in mind forever.
   - IMPORTANT: DO NOT include bullet-point lists like "ජීවිතයට ගත හැකි පාඩම්:" or "කාටද මේ පොත වටින්නේ?". Instead, integrate all that value directly into the story narration and review paragraphs!
   - CTA:
     "ඔයා මේ පොත කලින් කියවලා තියෙනවද? පොත ගැන ඔයාට දැනුණු දේ පහළින් කමෙන්ට් කරන්න 👇"
     "පොත් කියවන්න ආස ඔයාගේ යාලුවන්ටත් දැනගන්න Share කරලා Save කරලා තියාගන්න! 📌"
   - 4-5 relevant hashtags: #SinhalaBooks #PothKiyawamu #SriLankanLiterature #BookReviewLK #SinhalaNovels
3. Card Overlay Details:
   - card_badge: e.g. "MUST-READ MASTERPIECE"
   - card_title: Bold Sinhala headline for banner (e.g. "ජීවිතය වෙනස් කරන අමරණීය නවකතාවක්")

OUTPUT ONLY VALID JSON:
{{
  "card_badge": "MUST-READ MASTERPIECE",
  "card_title": "ජීවිතය වෙනස් කරන අමරණීය නවකතාවක්",
  "caption": "Full rich book review caption...",
  "first_comment": "📖 කියවන්න ආස ඔයාගේ යාලුවන්ටත් Share කරලා, ඔයාගේ Reading List එකට Save කරලා තියාගන්න! ❤️✨\\n\\nFollow අපේ Page එක for daily book reviews & literature insights! 📚"
}}
"""

def generate_book_review(book) -> Dict[str, Any]:
    prompt = BOOK_REVIEW_PROMPT.format(
        title=book.title,
        author=book.author,
        genre=book.genre,
        rating=book.rating,
        synopsis=book.synopsis,
        key_themes=book.key_themes,
        target_readers=book.target_readers
    )

    model = genai.GenerativeModel(config.gemini_model)
    response = model.generate_content(
        prompt,
        generation_config={"response_mime_type": "application/json"}
    )

    data = json.loads(response.text)
    return data
