"""
Writer engine for Kitty's Vlog Facebook Page.
Generates heartwarming, emotional, high-engagement US kitten captions.
Inspired by viral US cat pages (emotional validation, adoption questions, cuddle choices).
"""

import json
import logging
import google.generativeai as genai
from typing import Dict, Any
from src.config import config

logger = logging.getLogger("kittys_vlog")

genai.configure(api_key=config.gemini_api_key)

CAT_WRITER_PROMPT = """
You are the voice of a beloved, heartwarming Facebook cat community called "Kitty's Vlog".
Your target audience is US cat lovers, pet moms/dads, and rescue animal supporters who adore cute, emotional, and wholesome kittens.
Your goal is to write a viral, high-engagement post for the following cute cat image/story.

IMAGE / STORY CONTEXT:
Title: {title}
Summary: {summary}
Category: {category}

VIRAL US HOOK STYLES (Pick the single best fit for this kitten):
1. 'EMOTIONAL_VALIDATION' (Like: "Someone told him he looks a little weird/small... Do you still think he's cute? Yes or No? 🥺💔")
2. 'WOULD_YOU_ADOPT' (Like: "This tiny little soul just wants a forever home. Would you open your heart and cuddle him? YES or NO? 🐾❤️")
3. 'CHOOSE_OR_CUDDLE' (Like: "Four little fluffballs just arrived to melt your afternoon! Which one are you cuddling first? 1, 2, 3 or all? Tell me below! 👇")
4. 'HEARTWARMING_BLESSING' (Like: "Sending you a gentle little purr and tiny toe beans to brighten your day. Drop a ❤️ if you needed this today!")

STRICT RULES:
- Word count: 40-75 words. Concise, emotional, warm, gentle.
- High interaction CTA: Must ask a simple, irresistibly easy question that prompts instant comments ("YES or NO?", "Which one?", "Drop a ❤️").
- Use 3-5 gentle emojis (🥺, ❤️, 🐾, ✨, 🐱).
- 4-5 relevant viral US cat hashtags: #KittensOfFacebook #CuteCats #WholesomeKittens #CatLovers #AdoptionStories
- Card Overlay Text: A short, cute question/phrase (max 5-8 words) for the image overlay (e.g., "Do you still think I'm cute? 🥺" or "Would you take me home? 🐾").

OUTPUT FORMAT: Only valid JSON:
{{
  "card_overlay_text": "Short cute phrase for image overlay",
  "caption": "Full emotional US caption with CTA and hashtags...",
  "first_comment": "Thank you for loving our rescue babies! 🐾 Follow Kitty's Vlog for daily smiles and endless purrs! ❤️✨"
}}
"""

def generate_cat_caption(article) -> Dict[str, Any]:
    prompt = CAT_WRITER_PROMPT.format(
        title=article.title,
        summary=getattr(article, "story_context", getattr(article, "summary", "")),
        category=getattr(article, "theme", getattr(article, "category", "wholesome_cats"))
    )

    model = genai.GenerativeModel(config.gemini_model)
    response = model.generate_content(
        prompt,
        generation_config={"response_mime_type": "application/json"}
    )

    data = json.loads(response.text)
    return data
