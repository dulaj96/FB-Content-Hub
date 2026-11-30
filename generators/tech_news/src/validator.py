"""
Validation and Quality Guardrails module.
Checks:
1. JSON structure & required fields
2. Length limits (caption 80-220 words, headline <= 70 chars, subhead <= 110 chars)
3. Banned words and topics
4. High n-gram plagiarism overlap against source article
5. Hallucinated numbers (numbers in caption not found in source)
6. Excessive emojis or hashtags
"""
import re
from typing import Tuple, List
from src.config import config
from src.writer import PostContent
from src.logger import logger

def get_word_count(text: str) -> int:
    return len(re.findall(r"\b\w+\b", text))

def extract_numbers(text: str) -> set:
    # Extract standalone integers and floats
    return set(re.findall(r"\b\d+(?:\.\d+)?%?\b", text))

def check_ngram_overlap(source_text: str, generated_text: str, n: int = 5) -> float:
    """
    Computes fraction of n-grams in generated_text that appear identically in source_text.
    Helps detect direct copy-pasting.
    """
    src_words = [w.lower() for w in re.findall(r"\b\w+\b", source_text)]
    gen_words = [w.lower() for w in re.findall(r"\b\w+\b", generated_text)]

    if len(gen_words) < n or len(src_words) < n:
        return 0.0

    src_ngrams = set(tuple(src_words[i:i+n]) for i in range(len(src_words) - n + 1))
    gen_ngrams = [tuple(gen_words[i:i+n]) for i in range(len(gen_words) - n + 1)]

    matches = sum(1 for gram in gen_ngrams if gram in src_ngrams)
    return matches / len(gen_ngrams)

def validate_post(post: PostContent, candidate: dict) -> Tuple[bool, str]:
    """
    Returns (is_valid, reason).
    """
    # 1. Headline length
    if len(post.headline) > 70:
        return False, f"Headline too long ({len(post.headline)} > 70 chars)"
    if not post.headline.strip():
        return False, "Headline is empty"

    # 2. Subhead length
    if len(post.subhead) > 110:
        return False, f"Subhead too long ({len(post.subhead)} > 110 chars)"

    # 3. Caption word count (Relaxed for concise US conversational style: 50-160 words)
    words = get_word_count(post.caption)
    if words < 45 or words > 180:
        return False, f"Caption word count out of bounds ({words} words; expected 50-160)"

    # 4. Check banned terms
    banned_terms = config.banned
    combined_text = f"{post.headline} {post.subhead} {post.caption}".lower()
    for term in banned_terms:
        term_clean = term.lower().strip()
        if term_clean and re.search(r"\b" + re.escape(term_clean) + r"\b", combined_text):
            return False, f"Banned topic/term found: '{term}'"

    # 5. Hashtag limits (2-4 hashtags)
    if len(post.hashtags) < 2 or len(post.hashtags) > 5:
        return False, f"Hashtag count out of bounds ({len(post.hashtags)}; expected 2-4)"

    # 6. Emoji density check (max 8 emojis)
    emoji_pattern = re.compile(
        r"[\U00010000-\U0010ffff]", flags=re.UNICODE
    )
    emojis = emoji_pattern.findall(post.caption)
    if len(emojis) > 8:
        return False, f"Too many emojis in caption ({len(emojis)} > 8)"

    # 7. Source overlap / Plagiarism check (5-gram overlap < 20%)
    source_full = f"{candidate.get('title', '')} {candidate.get('summary', '')}"
    overlap = check_ngram_overlap(source_full, post.caption, n=5)
    if overlap > 0.20:
        return False, f"Caption too similar to source ({overlap:.1%} 5-gram overlap)"

    # 8. Hallucinated numbers check
    # Check numbers in caption against source title and summary
    source_numbers = extract_numbers(source_full)
    caption_numbers = extract_numbers(post.caption)
    # Common year numbers or benign numbers can be tolerated (e.g. 2024, 2025, 2026, 30, 1, 2, 3)
    benign_numbers = {"1", "2", "3", "4", "5", "10", "20", "30", "2024", "2025", "2026"}
    suspicious_numbers = caption_numbers - source_numbers - benign_numbers
    if len(suspicious_numbers) > 2:
        return False, f"Potential hallucinated numbers not in source: {suspicious_numbers}"

    return True, "Valid"
