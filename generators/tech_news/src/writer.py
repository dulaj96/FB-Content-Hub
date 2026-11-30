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
    hashtags: List[str] = Field(..., min_length=2, max_length=5, description="2-4 relevant hashtags")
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

VARIANTS = ["quick_take", "specs_price", "versus", "explainer"]

SYSTEM_INSTRUCTION = """You write viral, authentic, high-retention Facebook posts for an American tech audience (US/UK/CA/AU).
Audience: Everyday tech-curious people, not engineers. Skeptical, smart, value-focused.

CORE PRINCIPLE: STRICT FACTUALITY & CONCRETE SPECIFICITY.
Use ONLY facts explicitly stated in the source title & summary.
NEVER invent product names, prices, dates, specs, or numbers.
If the source lists specific products, companies, features, prices, or dates, NAME AT LEAST 2-3 OF THEM directly in the caption. A caption with vague placeholders like 'six products' or 'certain devices' without actual names is STRICTLY FORBIDDEN.

WRITING RULES FOR US AUDIENCE:
1. Natural Conversational American Tone: Use everyday idioms ('Here's the deal', 'The catch?', 'What stands out').
2. ZERO Generic Filler Sentences: NEVER write filler commentary such as 'this is a frustrating reality check', 'it's always disappointing', 'helps consumers decide', or 'puts hardware through tests'. Every sentence must provide a tangible fact, name, or practical takeaway from the article.
3. NO Hype / Buzzwords: BANNED words: game-changing, revolutionary, mind-blowing, insane, must-have, powerhouse.
4. Hook (Line 1): Start with a specific, concrete observation or news claim. 
   - If the variant is 'explainer', the first two lines MUST actually explain what the concept means in plain English, never a vague hollow tease.
5. Structure (Rotate according to requested variant):
   - 'quick_take': Concrete hook naming the news -> 2 factual sentences naming specific items -> The catch/tradeoff -> Specific item choice question.
   - 'specs_price': Specific hook -> Explicit price / release date / specs -> Who it's actually for -> Value question.
   - 'versus': 'X vs Y' comparison hook -> 2 real differences with named specs -> Opinion choice question.
   - 'explainer': Clear 1-sentence definition of what X actually is -> Key breakdown of what changed -> Practical takeaway -> Specific choice question.
6. Length: 60 to 120 words max. Clean line breaks for mobile readability.
7. Emojis: At most 2-3 emojis in the ENTIRE post. NO bullet point emoji spam.
8. End Question: Must refer to a SPECIFIC named item from the post (e.g. 'Which of these three would you miss most?' or 'Would you pay $X for this, or stick with your current phone?'), NEVER a generic 'Are you surprised?'.
9. Do not put markdown links or hashtags in the caption body. Put 2-3 clean hashtags at the very end.
"""

def get_generation_prompt(candidate: dict, post_type: str, variant: str = "quick_take") -> str:
    return f"""Source Article Details:
Title: {candidate.get('title', '')}
Source: {candidate.get('source_name', 'Tech News')}
URL: {candidate.get('url', '')}
Summary/Content: {candidate.get('summary', '')}

Requested Variant: {variant}

Generate a JSON object with EXACTLY these keys:
{{
  "skip": false,
  "headline": "Ultra-punchy headline under 60 chars for image card",
  "subhead": "Concrete factual subhead under 90 chars",
  "bullets": ["Specific fact 1 under 50 chars", "Specific fact 2 under 50 chars", "Specific fact 3 under 50 chars"],
  "caption": "Natural 60-120 word conversational US caption ending with a choice question",
  "hashtags": ["#Tag1", "#Tag2"],
  "source_name": "{candidate.get('source_name', 'Tech News')}",
  "source_url": "{candidate.get('url', '')}",
  "image_keywords": ["tech", "gadget"],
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
    Invokes Gemini with rotating US variants and strict factual validation.
    """
    import random
    variant = random.choice(VARIANTS)
    logger.info(f"Generating content for '{candidate.get('title')}' with variant '{variant}' using model '{config.gemini_model}'")
    prompt = get_generation_prompt(candidate, post_type, variant=variant)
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
    if data.get("skip"):
        raise ValueError("Candidate article has thin/unverifiable content. Skipping.")
    # Ensure source_url and source_name match candidate
    data["source_url"] = candidate.get("url", "")
    if not data.get("source_name"):
        data["source_name"] = candidate.get("source_name", "Tech News")
    data["post_type"] = post_type
    data["original_image_url"] = candidate.get("image_url")

    post = PostContent(**data)
    return post
