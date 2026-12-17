"""
Isolated Live Generator Runner for FB Content Hub.
Executed as a subprocess with cwd=<project_dir> so each of the 8 projects
loads its own .env, src.* modules, assets, and history cleanly without
sys.modules collisions.

Outputs a final line prefixed with RESULT_JSON: containing:
  {"caption": ..., "first_comment": ..., "image_path": ..., "source_title": ..., "source_url": ...}
"""

import json
import os
import random
import sys
import time
import traceback
from pathlib import Path
from urllib.parse import urlparse

import dotenv

# Ensure UTF-8 stdout/stderr on Windows
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
if hasattr(sys.stderr, "reconfigure"):
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")


def load_json_safe(path: Path, default):
    if path.exists():
        try:
            with open(path, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            return default
    return default


def save_json_safe(path: Path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)


def load_hub_ledger(page_id: str) -> set:
    """Load permanent lightweight URL/title ledger so deleted posts are NEVER regenerated."""
    ledger_path_str = os.getenv("HUB_LEDGER_FILE", "")
    if not ledger_path_str:
        return set()
    data = load_json_safe(Path(ledger_path_str), {})
    if isinstance(data, dict):
        return set(data.get(page_id, []))
    return set()


def run_tech_or_gaming(page_id: str) -> dict:
    from src.discover import discover_topics
    from src.dedupe import is_duplicate, record_post
    from src.writer import generate_post_content
    from src.designer import design_post_image

    ledger = load_hub_ledger(page_id)
    candidates = discover_topics(max_candidates=25)
    if not candidates:
        raise RuntimeError(f"No live candidates discovered for {page_id}")

    fresh = [
        c for c in candidates
        if not is_duplicate(c)
        and c.get("url", "") not in ledger
        and c.get("title", "") not in ledger
    ]
    selected = fresh[0] if fresh else random.choice(candidates)

    post_type = random.choice(["breaking_news", "explainer", "tool_of_the_day", "did_you_know", "tip_trick"])
    content = generate_post_content(selected, post_type)

    out_file = f"{page_id}_{int(time.time())}_{post_type}.png"
    img_path = design_post_image(content, output_filename=out_file)

    # Record to project's history so next run picks a different article
    try:
        post_record = content.model_dump()
        post_record["fb_post_id"] = "HUB_GENERATED"
        record_post(post_record)
    except Exception:
        pass

    tags = " ".join(content.hashtags) if getattr(content, "hashtags", None) else ""
    full_caption = f"{content.caption}\n\n{tags}".strip()
    source_url = getattr(content, "source_url", "") or selected.get("url", "")
    source_name = getattr(content, "source_name", "") or selected.get("source_name", "")
    first_comment = f"📌 Source ({source_name}): {source_url}" if source_url else ""

    return {
        "caption": full_caption,
        "first_comment": first_comment,
        "image_path": str(img_path),
        "source_title": selected.get("title", ""),
        "source_url": source_url,
    }


def run_kittys_vlog() -> dict:
    from src.config import config
    from src.discover import fetch_cat_candidates
    from src.writer import generate_cat_caption
    from src.designer import render_cat_card

    candidates = fetch_cat_candidates()
    if not candidates:
        raise RuntimeError("No cat candidates discovered")

    history = load_json_safe(config.history_file, {"posted_urls": []})
    posted = set(history.get("posted_urls", [])) | load_hub_ledger("kittys-vlog")

    fresh = [c for c in candidates if c.image_url not in posted]
    selected = random.choice(fresh[:5]) if fresh else random.choice(candidates)

    content = generate_cat_caption(selected)
    out_file = f"kitty_{int(time.time())}.png"
    overlay = content.get("card_overlay_text", "")
    img_path = render_cat_card(selected.image_url, overlay, out_file)

    posted.add(selected.image_url)
    history["posted_urls"] = list(posted)[-500:]
    save_json_safe(config.history_file, history)

    return {
        "caption": content["caption"],
        "first_comment": content.get("first_comment", ""),
        "image_path": str(img_path),
        "source_title": selected.title,
        "source_url": selected.image_url,
    }


def run_inside_films() -> dict:
    from src.config import config
    from src.discover import fetch_movie_candidates
    from src.writer import generate_movie_review
    from src.designer import render_movie_card

    movies = fetch_movie_candidates()
    if not movies:
        raise RuntimeError("No movie candidates discovered")

    history = load_json_safe(config.history_file, {"posted_movies": []})
    posted = set(history.get("posted_movies", [])) | load_hub_ledger("inside-films")

    fresh = [
        m for m in movies
        if f"{m.title}_{m.year}" not in posted and f"{m.title} ({m.year})" not in posted
    ]
    selected = fresh[0] if fresh else random.choice(movies)

    content = generate_movie_review(selected)
    out_file = f"film_{int(time.time())}.png"
    img_path = render_movie_card(selected, out_file)

    posted.add(f"{selected.title}_{selected.year}")
    history["posted_movies"] = list(posted)[-500:]
    save_json_safe(config.history_file, history)

    return {
        "caption": content["caption"],
        "first_comment": content.get("first_comment", ""),
        "image_path": str(img_path),
        "source_title": f"{selected.title} ({selected.year})",
        "source_url": "",
    }


def run_sinhala_books() -> dict:
    from src.config import config
    from src.discover import fetch_book_candidates
    from src.writer import generate_book_review
    from src.designer import render_book_card

    books = fetch_book_candidates()
    if not books:
        raise RuntimeError("No book candidates discovered")

    history = load_json_safe(config.history_file, {"posted_books": []})
    posted = set(history.get("posted_books", [])) | load_hub_ledger("sinhala-books")

    fresh = [b for b in books if b.title not in posted]
    selected = fresh[0] if fresh else random.choice(books)

    content = generate_book_review(selected)
    out_file = f"book_{int(time.time())}.png"
    img_path = render_book_card(selected, content, out_file)

    posted.add(selected.title)
    history["posted_books"] = list(posted)[-500:]
    save_json_safe(config.history_file, history)

    return {
        "caption": content["caption"],
        "first_comment": content.get("first_comment", ""),
        "image_path": str(img_path),
        "source_title": selected.title,
        "source_url": "",
    }


def run_dulaj_tech() -> dict:
    import requests
    from src.config import config
    from src.discover import fetch_tech_candidates, extract_article_og_image
    from src.writer import generate_post_content
    from src.designer import render_personal_brand_card

    candidates = fetch_tech_candidates()
    if not candidates:
        raise RuntimeError("No tech candidates discovered for Dulaj Tech")

    history = load_json_safe(config.history_file, {"posted_urls": []})
    posted = set(history.get("posted_urls", [])) | load_hub_ledger("dulaj-tech")

    fresh = [c for c in candidates if c.url not in posted and c.title not in posted]
    selected = fresh[0] if fresh else random.choice(candidates)

    image_url = selected.image_url or extract_article_og_image(selected.url)
    photo_path = None
    if image_url:
        try:
            headers = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"}
            resp = requests.get(image_url, headers=headers, timeout=12)
            if resp.status_code == 200:
                config.data_dir.mkdir(parents=True, exist_ok=True)
                tmp_img = config.data_dir / f"topic_{int(time.time())}.jpg"
                with open(tmp_img, "wb") as f_img:
                    f_img.write(resp.content)
                photo_path = str(tmp_img)
        except Exception:
            pass

    content = generate_post_content(selected)
    out_file = f"dulaj_{int(time.time())}.png"
    img_path = render_personal_brand_card(content, out_file, photo_path=photo_path)

    posted.add(selected.url)
    history["posted_urls"] = list(posted)[-500:]
    save_json_safe(config.history_file, history)

    return {
        "caption": content["caption"],
        "first_comment": content.get("first_comment", ""),
        "image_path": str(img_path),
        "source_title": selected.title,
        "source_url": selected.url,
    }


def run_campus_hub() -> dict:
    from src.config import config
    from src.discover import fetch_student_candidates
    from src.writer import generate_student_post
    from src.designer_identical import render_unigang_post_card
    from src.main import resolve_hero_image, load_history, save_history

    history = load_history()
    published_urls = {item.get("url") for item in history} | load_hub_ledger("campus-hub")

    candidates = fetch_student_candidates()
    if not candidates:
        raise RuntimeError("No student candidates discovered")

    fresh = [a for a in candidates if a.url not in published_urls and a.title not in published_urls]
    # Strongly prioritize AI study tools & free courses for campus students
    ai_and_course_fresh = [
        a for a in fresh
        if any(k in (a.category or "").lower() for k in ("ai_study", "free_courses", "coding_study", "student_hacks", "academic_research"))
    ]
    if ai_and_course_fresh:
        # Rotate fairly between AI tools and free courses
        ai_tools = [a for a in ai_and_course_fresh if "ai" in (a.category or "").lower()]
        courses = [a for a in ai_and_course_fresh if "course" in (a.category or "").lower() or "coding" in (a.category or "").lower()]
        buckets = [b for b in (ai_tools, courses) if b]
        chosen_bucket = random.choice(buckets) if buckets else ai_and_course_fresh
        chosen_art = random.choice(chosen_bucket[:6])
    elif fresh:
        chosen_art = fresh[0]
    else:
        chosen_art = random.choice(candidates)

    post_data = generate_student_post(chosen_art)
    caption = post_data["caption"]
    first_comment = post_data.get("first_comment", "")
    card_title = post_data.get("card_title", chosen_art.title)
    domain = urlparse(chosen_art.url).netloc.replace("www.", "")

    line_1 = post_data.get("line_1", "").strip()
    line_2_part1 = post_data.get("line_2_part1", "").strip()
    line_2_hl = post_data.get("line_2_highlight", "").strip()
    line_3 = post_data.get("line_3", "").strip()

    if not (line_1 and line_2_hl and line_3):
        words = card_title.split()
        if len(words) >= 6:
            split_idx = len(words) // 2
            line_1 = " ".join(words[:split_idx])
            line_2_part1 = "නොමිලේම "
            line_2_hl = "අගනා අවස්ථාවක්"
            line_3 = " ".join(words[split_idx:])
        else:
            line_1 = card_title
            line_2_part1 = "නොමිලේම "
            line_2_hl = "අගනා අවස්ථාවක්"
            line_3 = "මෙන්න සම්පූර්ණ විස්තරය!"

    cat_low = (chosen_art.category or "").lower()
    badge_label = "AI STUDY TOOL 🤖" if "ai" in cat_low else (
        "FREE COURSE 🎓" if "course" in cat_low else (
            "CODING & TECH 💻" if "coding" in cat_low else (
                "RESEARCH GUIDE 🔬" if ("research" in cat_low or "academic" in cat_low) else "CAMPUS HACK 🚀"
            )
        )
    )

    hero_path = resolve_hero_image(chosen_art)
    out_file = f"campus_{int(time.time())}.png"
    img_path = render_unigang_post_card(
        hero_img_path_or_url=hero_path,
        badge_text=badge_label,
        line_1=line_1,
        line_2_part1=line_2_part1,
        line_2_highlight=line_2_hl,
        line_3=line_3,
        source_name=domain,
        badge_color="#005ad9",
        output_filename=out_file,
    )

    history.append({
        "title": chosen_art.title,
        "url": chosen_art.url,
        "post_id": "HUB_GENERATED",
        "published_at": str(int(time.time())),
    })
    save_history(history[-500:])

    return {
        "caption": caption,
        "first_comment": first_comment,
        "image_path": str(img_path),
        "source_title": chosen_art.title,
        "source_url": chosen_art.url,
    }


def run_sinhala_stories() -> dict:
    import calendar
    import re
    from concurrent.futures import ThreadPoolExecutor, as_completed
    import feedparser
    import google.generativeai as genai
    import requests
    from bs4 import BeautifulSoup
    from src.config import DATA_DIR, config
    from src.discover import clean_html, extract_image_url
    from src.writer import generate_sinhala_story
    from src.designer import render_sinhala_card
    from src.main import load_history, save_to_history

    history = load_history() | load_hub_ledger("sinhala-stories")
    headers = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"}

    # High-engagement viral true-story, inspiring human heroes, & fascinating real-world fact feeds
    # (Kazzai Entertainment / අපූරු ලෝකය style — real verified events & cultures people LOVE reading!)
    VIRAL_STORY_FEEDS = [
        {"name": "Atlas Obscura", "url": "https://www.atlasobscura.com/feeds/latest", "category": "fascinating_world"},
        {"name": "All That's Interesting", "url": "https://allthatsinteresting.com/feed", "category": "true_history"},
        {"name": "Good News Network", "url": "https://www.goodnewsnetwork.org/category/news/inspiring/feed/", "category": "inspiring_human"},
        {"name": "Smithsonian History", "url": "https://www.smithsonianmag.com/rss/history/", "category": "true_history"},
        {"name": "Smithsonian SmartNews", "url": "https://www.smithsonianmag.com/rss/smart-news/", "category": "fascinating_world"},
        {"name": "Upworthy", "url": "https://www.upworthy.com/feeds/feed.rss", "category": "inspiring_human"},
        {"name": "Mental Floss", "url": "https://www.mentalfloss.com/rss.xml", "category": "fascinating_world"},
        {"name": "Bored Panda", "url": "https://www.boredpanda.com/feed/", "category": "inspiring_human"},
        {"name": "LiveScience", "url": "https://www.livescience.com/feeds/all", "category": "science_mystery"},
    ]

    BORING_KEYWORDS = (
        "stock", "earnings", "quarterly", "tariff", "lawmaker", "senate", "congress",
        "trump", "biden", "election", "ballot", "campaign", "crossword", "horoscope",
        "sponsored", "promo code", "coupon", "black friday", "cyber monday", "gift guide",
        "best deals", "discount", "newsletter", "podcast", "quiz:"
    )

    def parse_entry_ts(entry) -> float:
        for attr in ("published_parsed", "updated_parsed"):
            val = getattr(entry, attr, None)
            if val:
                try:
                    return float(calendar.timegm(val))
                except Exception:
                    pass
        return 0.0

    def fetch_one_feed(feed_info):
        items = []
        try:
            resp = requests.get(feed_info["url"], headers=headers, timeout=4)
            if resp.status_code != 200:
                return items
            parsed = feedparser.parse(resp.content)
            for entry in parsed.entries[:8]:
                title = clean_html(getattr(entry, "title", ""))
                summary = clean_html(getattr(entry, "summary", "") or getattr(entry, "description", ""))
                link = getattr(entry, "link", "")
                if not title or not link:
                    continue
                low_title = title.lower()
                if any(bk in low_title for bk in BORING_KEYWORDS):
                    continue
                if link in history or title in history:
                    continue
                pub_ts = parse_entry_ts(entry)
                img_url = extract_image_url(entry, getattr(entry, "summary", ""))
                items.append({
                    "title": title,
                    "summary": summary[:450],
                    "url": link,
                    "image_url": img_url,
                    "source_name": feed_info["name"],
                    "category": feed_info["category"],
                    "pub_ts": pub_ts,
                })
        except Exception:
            pass
        return items

    all_items = []
    with ThreadPoolExecutor(max_workers=9) as pool:
        futures = [pool.submit(fetch_one_feed, f) for f in VIRAL_STORY_FEEDS]
        for fut in as_completed(futures):
            all_items.extend(fut.result())

    if not all_items:
        raise RuntimeError("No fresh viral true-story candidates found across feeds.")

    # Group by source so every source gets fair representation in the freshest pool
    by_source = {}
    for item in all_items:
        by_source.setdefault(item["source_name"], []).append(item)

    shortlist = []
    for src_items in by_source.values():
        src_items.sort(key=lambda x: x["pub_ts"], reverse=True)
        shortlist.extend(src_items[:3])

    shortlist.sort(key=lambda x: x["pub_ts"], reverse=True)
    shortlist = shortlist[:22]

    # Use Gemini as a Viral Editor to pick the top 4 most clickable, emotional, or mind-blowing
    # real true stories / fascinating cultural & historical facts for Sri Lankan Facebook users
    ranked_indices = list(range(len(shortlist)))
    try:
        genai.configure(api_key=config.gemini_api_key)
        menu = "\n".join(
            f"{i}. [{it['source_name']}] {it['title']} — {it['summary'][:160]}"
            for i, it in enumerate(shortlist)
        )
        pick_prompt = (
            "You are the viral content editor for a mega-popular Sri Lankan Sinhala Facebook page "
            "(like Kazzai Entertainment / අපූරු ලෝකය). Your audience LOVES:\n"
            "1) Heartwarming real human stories of kindness, sacrifice, or real-life heroes (e.g. a teacher donating 80% of salary to poor students)\n"
            "2) Mind-blowing real-world cultural traditions, strange architecture, ancient mysteries, or unbelievable verified historical/scientific events (e.g. a village building a low roof so angry men can't stand up during arguments).\n"
            "Avoid dry politics, product reviews, shopping lists, or boring academic trivia.\n\n"
            "From the list below, pick the TOP 5 indices most likely to go VIRAL in Sri Lanka (best first).\n"
            "Reply ONLY with a JSON array of integers, e.g. [4, 1, 9, 0, 2].\n\n"
            f"{menu}"
        )
        selector = genai.GenerativeModel("gemini-3.5-flash-lite")
        pick_resp = selector.generate_content(pick_prompt)
        nums = [int(x) for x in re.findall(r"\d+", pick_resp.text or "")]
        valid_picks = []
        for n in nums:
            if 0 <= n < len(shortlist) and n not in valid_picks:
                valid_picks.append(n)
        if valid_picks:
            ranked_indices = valid_picks + [i for i in range(len(shortlist)) if i not in valid_picks]
    except Exception:
        pass

    def verify_image(url: str) -> bool:
        if not url or not url.startswith("http"):
            return False
        if any(bad in url.lower() for bad in (".svg", "logo", "avatar", "placeholder", "1x1")):
            return False
        try:
            with requests.get(url, headers=headers, timeout=4, stream=True) as r:
                ctype = (r.headers.get("content-type") or "").lower()
                if r.status_code != 200 or "image" not in ctype:
                    return False
                chunk = r.raw.read(8192)
                return len(chunk) >= 2000
        except Exception:
            return False

    selected = None
    for idx in ranked_indices[:8]:
        item = shortlist[idx]
        img_url = item.get("image_url")
        if not verify_image(img_url):
            img_url = None
            try:
                art_resp = requests.get(item["url"], headers=headers, timeout=4)
                if art_resp.status_code == 200:
                    s = BeautifulSoup(art_resp.text, "html.parser")
                    for prop in ("og:image", "twitter:image"):
                        tag = s.find("meta", property=prop) or s.find("meta", attrs={"name": prop})
                        if tag and tag.get("content") and verify_image(tag.get("content")):
                            img_url = tag.get("content")
                            break
            except Exception:
                pass
        if img_url:
            item["image_url"] = img_url
            item["timestamp"] = item["pub_ts"] or time.time()
            selected = item
            break

    if not selected:
        raise RuntimeError("Could not find a viral true story with a verified high-res image.")

    story = None
    last_err = None
    for _ in range(3):
        try:
            story = generate_sinhala_story(selected)
            break
        except Exception as e:
            last_err = e
            time.sleep(1)
    if story is None:
        raise last_err or RuntimeError("Failed to generate Sinhala story JSON")
    out_img = f"sinhala_story_{int(time.time())}.png"
    card_path = render_sinhala_card(story, output_filename=out_img)

    # Record both URL and title in project history
    for sid in (selected.get("url"), selected.get("title")):
        if sid:
            save_to_history(sid)

    tags_str = " ".join(story.hashtags or config.hashtags_pool[:4])
    full_caption = f"{story.caption}\n\n{tags_str}".strip()
    source_url = selected.get("url", "")
    first_comment = f"📌 මූලාශ්‍රය ({selected.get('source_name', 'Source')}): {source_url}" if source_url else ""

    pub_ts = selected.get("pub_ts") or 0
    pub_display = time.strftime("%Y-%m-%d %I:%M %p", time.localtime(pub_ts)) if pub_ts > 0 else ""

    return {
        "caption": full_caption,
        "first_comment": first_comment,
        "image_path": str(card_path),
        "source_title": selected.get("title", ""),
        "source_url": source_url,
        "published_at": pub_display,
    }


def main():
    if len(sys.argv) < 2:
        print("Usage: live_generator.py <page_id>", file=sys.stderr)
        sys.exit(2)

    page_id = sys.argv[1]
    proj_dir = Path.cwd()

    # Make sure current project root is first on sys.path and its .env is loaded
    sys.path.insert(0, str(proj_dir))
    env_file = proj_dir / ".env"
    if env_file.exists():
        dotenv.load_dotenv(env_file, override=True)

    try:
        if page_id in ("tech-news", "gaming"):
            result = run_tech_or_gaming(page_id)
        elif page_id == "kittys-vlog":
            result = run_kittys_vlog()
        elif page_id == "inside-films":
            result = run_inside_films()
        elif page_id == "sinhala-books":
            result = run_sinhala_books()
        elif page_id == "dulaj-tech":
            result = run_dulaj_tech()
        elif page_id == "campus-hub":
            result = run_campus_hub()
        elif page_id == "sinhala-stories":
            result = run_sinhala_stories()
        else:
            raise ValueError(f"Unsupported page_id: {page_id}")

        print("RESULT_JSON:" + json.dumps(result, ensure_ascii=False), flush=True)
    except Exception as e:
        traceback.print_exc(file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
