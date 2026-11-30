"""
Content generation module powered by Google Gemini API.
Outputs strictly validated structured JSON conforming to PostContent model.
"""
import json
import re
from typing import List, Optional
from pydantic import BaseModel, Field, field_validator
from tenacity import retry, stop_after_attempt, wait_exponential, retry_if_exception_type

try:
    # Modern SDK
    from google import genai
    from google.genai import types
    USE_MODERN_GENAI = True
except ImportError:
    USE_MODERN_GENAI = False
    import google.generativeai as genai

from src.config import config
from src.logger import logger

class PostContent(BaseModel):
    headline: str = Field(..., description="Short punchy headline for the image (max 70 chars)")
    subhead: str = Field(..., description="Contextual subhead for the image (max 110 chars)")
    bullets: List[str] = Field(default_factory=list, description="0 to 3 bullet points, max 60 chars each")
    caption: str = Field(..., description="Post body text, 80-220 words, engaging hook first line, ends with question")
    hashtags: List[str] = Field(..., min_length=3, max_length=5, description="3-5 relevant hashtags")
    source_name: str = Field(..., description="Name of the news source or publisher")
    source_url: str = Field(..., description="URL of the source article")
    image_keywords: List[str] = Field(default_factory=list, description="Keywords describing the visual theme")
    original_image_url: Optional[str] = Field(default=None, description="Direct URL of the article hero image if available")
    post_type: str = Field(..., description="Post type format")

    @field_validator("bullets")
    @classmethod
    def validate_bullets(cls, v: List[str]) -> List[str]:
        if len(v) > 3:
            v = v[:3]
        return [b[:60].strip() for b in v if b.strip()]

    @field_validator("hashtags")
    @classmethod
    def clean_hashtags(cls, v: List[str]) -> List[str]:
        cleaned = []
        for tag in v:
            tag = tag.strip()
            if not tag.startswith("#"):
                tag = f"#{tag}"
            cleaned.append(tag)
        return cleaned[:5]

POST_TYPE_GUIDELINES = {
    "game_news": "Format: Major gaming announcement, studio reveal, or game launch. Highlight platforms (PS5, Xbox, PC, Switch).",
    "trailer_drop": "Format: New teaser/trailer breakdown, gameplay reveal, graphics upgrades, release windows.",
    "leak_rumor": "Format: Credible insider reports or leaked details, labeled clearly as reports. Hype the community.",
    "game_review": "Format: Review recap, score highlights, gameplay pros/cons, and who should buy it.",
    "gamer_poll": "Format: Community debate (e.g., 'Remake vs Original?', 'Which franchise is better?').",
    "patch_update": "Format: Major game patch notes, season updates, weapon balance, or new map releases."
}

SYSTEM_INSTRUCTION = """You are a senior gaming editor at a premier gaming outlet (like IGN, GameSpot, or Kotaku) writing viral, hype-inducing Facebook posts for a passionate US gamer audience.

Goal: Write exciting, punchy, gamer-authentic captions that capture the energy of gaming culture, new releases, and community discussions.

STYLE & FORMAT RULES FOR CAPTION:
1. Hook (Line 1): High-energy, curiosity-driven opening sentence that immediately hooks gamers mid-scroll.
2. The Hype / Big Picture: In 2-3 fast-paced sentences, explain WHAT just happened in the gaming world.
3. Key Highlights (Breakdown with Emojis):
   Use clean bullet points with gaming emojis:
   • 🎮 The Details: Game name, studio, or release window
   • 🕹️ Platforms & Features: PS5, Xbox, PC, Steam, or Switch details
   • 💥 Why Gamers Care: The coolest gameplay mechanic, graphic boost, or story twist
4. Community Question (Final Line): End with an engaging gamer question that sparks active debates in the comments (e.g. 'Are you picking this up Day 1 or waiting for Game Pass?').
5. Tone: Hyped, authentic gamer voice, passionate, friendly. Never boring or corporate.
6. Length: 120-220 words total. Clean paragraph spacing.

FACTUALITY & RULES:
- Base STRICTLY on provided facts from the source article.
- Headline for image must be under 70 characters (bold, gaming poster style).
- Subhead under 110 characters.
- 3 short bullets for the image under 55 characters each.
- Output MUST be strictly valid JSON conforming to the schema.
"""

def get_generation_prompt(candidate: dict, post_type: str) -> str:
    guideline = POST_TYPE_GUIDELINES.get(post_type, POST_TYPE_GUIDELINES.get("game_news", "Major gaming news announcement"))
    return f"""Source Article Details:
Title: {candidate.get('title', '')}
Source: {candidate.get('source_name', 'Tech News')}
URL: {candidate.get('url', '')}
Summary/Content: {candidate.get('summary', '')}

Requested Post Type: {post_type}
Style Guideline: {guideline}

Generate a JSON object with EXACTLY these keys:
{{
  "headline": "Punchy title under 70 chars",
  "subhead": "Informative sub-headline under 110 chars",
  "bullets": ["Bullet 1 under 60 chars", "Bullet 2 under 60 chars", "Bullet 3 under 60 chars"],
  "caption": "Original 80-220 word engaging caption with hook and final question",
  "hashtags": ["#Tag1", "#Tag2", "#Tag3", "#Tag4"],
  "source_name": "{candidate.get('source_name', 'Tech News')}",
  "source_url": "{candidate.get('url', '')}",
  "image_keywords": ["ai", "chips", "innovation"],
  "post_type": "{post_type}"
}}
"""

@retry(
    stop=stop_after_attempt(3),
    wait=wait_exponential(multiplier=2, min=3, max=30),
    reraise=True
)
def call_gemini_api(prompt: str) -> str:
    if not config.gemini_api_key:
        raise ValueError("GEMINI_API_KEY is not set.")

    if USE_MODERN_GENAI:
        client = genai.Client(api_key=config.gemini_api_key)
        response = client.models.generate_content(
            model=config.gemini_model,
            contents=prompt,
            config=types.GenerateContentConfig(
                system_instruction=SYSTEM_INSTRUCTION,
                response_mime_type="application/json",
                temperature=0.4,
            ),
        )
        return response.text
    else:
        genai.configure(api_key=config.gemini_api_key)
        model = genai.GenerativeModel(
            model_name=config.gemini_model,
            system_instruction=SYSTEM_INSTRUCTION,
            generation_config={
                "response_mime_type": "application/json",
                "temperature": 0.4,
            }
        )
        response = model.generate_content(prompt)
        return response.text

def generate_post_content(candidate: dict, post_type: str) -> PostContent:
    """
    Invokes Gemini to create a post and parses into validated PostContent model.
    """
    logger.info(f"Generating content for '{candidate.get('title')}' with type '{post_type}' using model '{config.gemini_model}'")
    prompt = get_generation_prompt(candidate, post_type)
    raw_json_str = call_gemini_api(prompt)

    # Clean markdown codeblocks if returned
    cleaned_json = raw_json_str.strip()
    if cleaned_json.startswith("```json"):
        cleaned_json = cleaned_json[7:]
    if cleaned_json.startswith("```"):
        cleaned_json = cleaned_json[3:]
    if cleaned_json.endswith("```"):
        cleaned_json = cleaned_json[:-3]
    cleaned_json = cleaned_json.strip()

    data = json.loads(cleaned_json)
    # Ensure source_url and source_name match candidate
    data["source_url"] = candidate.get("url", "")
    if not data.get("source_name"):
        data["source_name"] = candidate.get("source_name", "Tech News")
    data["post_type"] = post_type
    data["original_image_url"] = candidate.get("image_url")

    post = PostContent(**data)
    return post
