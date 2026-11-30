"""
Movie Review Writer Engine for Inside Films.
Generates gripping, high-retention, authentic movie reviews in:
- Pure Conversational Spoken Sinhala (කතා කරන සිංහල) with standard English film terms.
- STRICT RULE: NEVER include foreign non-Sinhala/non-English characters (NO Chinese/Japanese/Korean/Tamil script).
- Detailed, deep storytelling without spoilers.
"""

import json
import re
import time
import logging
import google.generativeai as genai
from typing import Dict, Any
from src.config import config

logger = logging.getLogger("inside_films")

genai.configure(api_key=config.gemini_api_key)

FILM_REVIEW_PROMPT = """
You are an expert film critic and master storyteller running the beloved cinema page "Inside Films".
Your target audience is Sri Lankan movie lovers who crave in-depth, captivating, high-retention Sinhala cinema reviews.

MOVIE DATA (100% Factual & Verified):
Title: {title} ({year})
Rating: {rating}
Genres: {genres}
Director: {director}
Cast: {cast}
Official Synopsis: {synopsis}
Theme: {theme}
Target Language: {language}

CRITICAL LANGUAGE & SCRIPT RULES:
1. THE REVIEW STORY AND PROSE MUST BE 100% IN CONVERSATIONAL SPOKEN SINHALA (කතා කරන සුමට, රසවත් සිංහල).
2. ONLY movie title, actor names, and standard cinema terms (e.g., Suspense, Cinematography, Masterpiece, Plot Twist) may be in English.
3. NEVER dump raw English synopsis sentences into the review body! Everything about the plot and story must be eloquently translated and narrated in spoken Sinhala.
4. ABSOLUTELY NEVER output Chinese, Japanese, Korean, Tamil, Arabic, Hindi script, or garbled unicode characters under any circumstance!
5. NEVER use archaic official written Sinhala (Never write "කරන ලදී", "සඳහන් වේ", "ලැබෙන්නේය").
6. The audience loves reading long, detailed, deep story reviews! Provide a substantial, immersive 3-4 long paragraphs of storytelling premise without revealing the ending.
7. STRICTLY NO BULLET POINTS / NO LIST FORMAT! (Never use "✨", "👉", "-", "•" bullet lists in the review body).
8. STRICTLY NO SPOILERS! Stop right at the crisis turning point. Leave the audience desperate to watch the film.

POST STRUCTURE:
1. Catchy Hook: Emotional/Exciting recommendation (e.g. "ඔයා Mind-bending / Thriller movies වලට ආස නම්, අද රෑට අනිවාර්යයෙන්ම බලන්න ඕන Masterpiece එකක්! 🧠🔥")
2. Scorecard:
   🎬 Movie: {title} ({year})
   ⭐ IMDb Rating: {rating}
   🎭 Genre: {genres}
   👤 Director: {director}
3. The Deep Premise (කතාවේ ආරම්භය සහ කුතුහලය - 100% SINHALA, 3-4 DETAILED PARAGRAPHS):
   - Richly introduce the world, the protagonist's struggle, the historical/social setting, and the inciting incident that turns their world upside down.
   - Describe the tension, danger, psychological depth, and unanswered questions that hook the viewer.
4. Cinematic Experience & Impact (සිනමාත්මක අත්දැකීම - NO BULLET POINTS, PURE FLOWING PARAGRAPH):
   - Seamlessly blend the acting performance, visual mastery, background music/sound design, and director's craft into a rich, emotional, beautifully written paragraph.
5. Engagement Call-to-Action:
   - "ඔයා මේ Movie එක කලින් බලලා තියෙනවද? ඔයා මේකට දෙන Rating එක පහළින් කමෙන්ට් කරන්න 👇"
   - "Weekend එකේ බලන්න Save කරලා තියාගන්න! 📌"
6. Relevant hashtags: #InsideFilms #MovieReview #CinemaMasterpiece #FilmRecommendation

OUTPUT ONLY A VALID JSON OBJECT (no markdown outside the json):
{{
  "card_tag": "MASTERPIECE RECOMMENDATION",
  "card_rating": "{rating}",
  "caption": "Full movie review caption formatted with linebreaks and emojis...",
  "first_comment": "🎬 Watchlist එකට Save කරගෙන, හොඳ Movie එකක් හොයන ඔයාගේ Cinema-loving යාලුවන්ටත් Share කරන්න! ❤️🍿\\n\\nFollow 'Inside Films' for daily cinema masterpieces & reviews! ✨"
}}
"""

def clean_foreign_characters(text: str) -> str:
    """Removes any accidental non-Sinhala, non-English, non-ASCII script (e.g., CJK characters)."""
    # Allowed: Sinhala Unicode (\u0D80-\u0DFF), Basic Latin / English, standard punctuation, numbers, and common emojis
    # Remove CJK / Han / Hangul / Devanagari / Tamil / Arabic
    cleaned = re.sub(r'[\u4e00-\u9fff\u3040-\u30ff\uac00-\ud7af\u0900-\u097f\u0b80-\u0bff\u0600-\u06ff]', '', text)
    return cleaned

def generate_movie_review(movie) -> Dict[str, Any]:
    prompt = FILM_REVIEW_PROMPT.format(
        title=movie.title,
        year=movie.year,
        rating=movie.rating,
        genres=movie.genres,
        director=movie.director,
        cast=movie.cast,
        synopsis=movie.synopsis,
        theme=movie.theme,
        language=config.content_language
    )

    # Retry up to 3 times with exponential backoff on network/deadline errors
    last_err = None
    for attempt in range(1, 4):
        try:
            logger.info(f"Generating review using {config.gemini_model} (attempt {attempt}/3)...")
            model = genai.GenerativeModel(config.gemini_model)
            response = model.generate_content(
                prompt,
                generation_config={"response_mime_type": "application/json"},
                request_options={"timeout": 60.0}
            )

            data = json.loads(response.text)
            
            # Filter out any stray foreign characters
            if "caption" in data:
                data["caption"] = clean_foreign_characters(data["caption"])
            if "first_comment" in data:
                data["first_comment"] = clean_foreign_characters(data["first_comment"])

            logger.info("Successfully generated review from Gemini AI!")
            return data
        except Exception as e:
            last_err = e
            logger.warning(f"Gemini API attempt {attempt} failed: {e}")
            if attempt < 3:
                time.sleep(3 * attempt)

    # High-quality fallback template if Gemini API completely times out
    logger.error(f"All 3 Gemini generation attempts failed ({last_err}). Using graceful cinema template fallback.")
    clean_synopsis = movie.synopsis.strip()
    fallback_caption = f"""ඔයා Cinema Masterpieces සහ හොඳ Movies හොයන කෙනෙක් නම්, අනිවාර්යයෙන්ම බලන්න ඕන චිත්‍රපටයක්! 🎬🔥

🎬 Movie: {movie.title} ({movie.year})
⭐ IMDb Rating: {movie.rating}
🎭 Genre: {movie.genres}
👤 Director: {movie.director}

{clean_synopsis}

ප්‍රේක්ෂකයා එක මොහොතකටවත් තිරයෙන් ඉවතට නොගන්නා ආකාරයේ කුතුහලයක් සහ විශිෂ්ට සිනමාත්මක ගොඩනැගීමක් මේ නිර්මාණය පුරාවටම දකින්න ලැබෙනවා. නළු නිළියන්ගේ ප්‍රබල රංගනය සහ පසුබිම් සංගීතය මේ චිත්‍රපටය වෙනස්ම මට්ටමකට ඔසවා තබනවා.

ඔයා මේ Movie එක කලින් බලලා තියෙනවද? ඔයා මේකට දෙන Rating එක පහළින් කමෙන්ට් කරන්න 👇
Weekend එකේ බලන්න Save කරලා තියාගන්න! 📌

#InsideFilms #MovieReview #CinemaMasterpiece #FilmRecommendation"""

    return {
        "card_tag": "MASTERPIECE RECOMMENDATION",
        "card_rating": movie.rating,
        "caption": clean_foreign_characters(fallback_caption),
        "first_comment": "🎬 Watchlist එකට Save කරගෙන, හොඳ Movie එකක් හොයන ඔයාගේ Cinema-loving යාලුවන්ටත් Share කරන්න! ❤️🍿\n\nFollow 'Inside Films' for daily cinema masterpieces & reviews! ✨"
    }

