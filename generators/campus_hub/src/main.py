import json
import logging
from pathlib import Path
from urllib.parse import urlparse
import requests

from src.config import config
from src.discover import fetch_student_candidates
from src.writer import generate_student_post
from src.designer_identical import render_unigang_post_card
from src.publisher import upload_photo_post, add_first_comment

logger = logging.getLogger("campus_fb_page")
logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s")

HISTORY_FILE = config.data_dir / "published_history.json"

# Dynamic, rich curated image pool categorized by student topics
TOPIC_IMAGE_POOLS = {
    "foreign_pathways": [
        "https://images.unsplash.com/photo-1506973035872-a4ec16b8e8d9?w=1080", # Sydney Australia & global careers
        "https://images.unsplash.com/photo-1576091160399-112ba8d25d1d?w=1080", # Global healthcare professionals & nursing
        "https://images.unsplash.com/photo-1467269204594-9661b134dd2b?w=1080", # Germany & European work opportunities
        "https://images.unsplash.com/photo-1493976040374-85c8e12f0c0e?w=1080", # Japan Tokyo skyline & SSW skilled work
        "https://images.unsplash.com/photo-1436491865332-7a61a109cc05?w=1080", # International flight & global departure
    ],
    "academic_research": [
        "https://images.unsplash.com/photo-1456513080510-7bf3a84b82f8?w=1080", # Library study & papers
        "https://images.unsplash.com/photo-1532094349884-543bc11b234d?w=1080", # Scientific research laboratory & notes
        "https://images.unsplash.com/photo-1507842229451-7f01be8610ce?w=1080", # Academic library & research books
        "https://images.unsplash.com/photo-1551288049-bebda4e38f71?w=1080", # Data science analytics & research graphs
        "https://images.unsplash.com/photo-1434030216411-0b793f4b4173?w=1080", # Scholar thesis writing desk
    ],
    "scholarship": [
        "https://images.unsplash.com/photo-1523240795612-9a054b0db644?w=1080", # Graduation students celebrating
        "https://images.unsplash.com/photo-1541339907198-e08756dedf3f?w=1080", # University campus quad & library
        "https://images.unsplash.com/photo-1523050854058-8df90110c9f1?w=1080", # Graduation cap & diploma
        "https://images.unsplash.com/photo-1528164344705-475426879c0d?w=1080", # Japan MEXT & Tokyo campus
        "https://images.unsplash.com/photo-1538485399081-7191377e8241?w=1080", # South Korea Seoul campus & GKS scholarship
        "https://images.unsplash.com/photo-1524231757912-21f4fe3a7200?w=1080", # Turkiye Istanbul & Turkiye Burslari
    ],
    "fellowship": [
        "https://images.unsplash.com/photo-1531482615713-2afd69097998?w=1080", # Young professionals in conference
        "https://images.unsplash.com/photo-1517245386807-bb43f82c33c4?w=1080", # Creative team brainstorming
        "https://images.unsplash.com/photo-1522071820081-009f0129c71c?w=1080", # Diverse young leaders collaborating
        "https://images.unsplash.com/photo-1573496359142-b8d87734a5a2?w=1080", # Young global professional presentation
    ],
    "coding_study": [
        "https://images.unsplash.com/photo-1555066931-4365d14bab8c?w=1080", # Modern coding on screen with glowing IDE
        "https://images.unsplash.com/photo-1517694712202-14dd9538aa97?w=1080", # Student programming on laptop
        "https://images.unsplash.com/photo-1531403009284-440f080d1e12?w=1080", # Software engineering & architecture plan
        "https://images.unsplash.com/photo-1498050108023-c5249f4df085?w=1080", # Modern developer desk with clean code
    ],
    "free_courses": [
        "https://images.unsplash.com/photo-1501504905252-473c47e087f8?w=1080", # Online learning & certificate study
        "https://images.unsplash.com/photo-1456513080510-7bf3a84b82f8?w=1080", # Library books & laptop desk
        "https://images.unsplash.com/photo-1434030216411-0b793f4b4173?w=1080", # Productivity student notebook
        "https://images.unsplash.com/photo-1516321318423-f06f85e504b3?w=1080", # Online digital learning platform
    ],
    "languages_study": [
        "https://images.unsplash.com/photo-1527866959252-deab85ef7d1b?w=1080", # European languages & study desk
        "https://images.unsplash.com/photo-1467269204594-9661b134dd2b?w=1080", # European travel & education
        "https://images.unsplash.com/photo-1434030216411-0b793f4b4173?w=1080", # Language preparation & grammar
        "https://images.unsplash.com/photo-1456513080510-7bf3a84b82f8?w=1080", # Library books & academic study
    ],
    "default": [
        "https://images.unsplash.com/photo-1522202176988-66273c2fd55f?w=1080", # University students studying together
        "https://images.unsplash.com/photo-1524178232363-1fb2b075b655?w=1080", # Modern campus discussion
        "https://images.unsplash.com/photo-1523240795612-9a054b0db644?w=1080", # Student collaboration
        "https://images.unsplash.com/photo-1519389950473-47ba0277781c?w=1080", # Digital youth tech team
    ]
}

def resolve_hero_image(chosen_art) -> str:
    """Selects an authentic source image, or picks a unique high-res topic visual to prevent repetition."""
    if chosen_art.image_url and len(chosen_art.image_url) > 15:
        return chosen_art.image_url

    cat = chosen_art.category.lower()
    pool = TOPIC_IMAGE_POOLS.get("default")
    for key, images in TOPIC_IMAGE_POOLS.items():
        if key in cat or cat in key:
            pool = images
            break

    # Pick uniquely using article title hash so each unique article gets a unique photo
    import hashlib
    h = int(hashlib.md5(chosen_art.title.encode("utf-8")).hexdigest(), 16)
    return pool[h % len(pool)]

def load_history():
    if HISTORY_FILE.exists():
        try:
            with open(HISTORY_FILE, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            return []
    return []

def save_history(history):
    config.data_dir.mkdir(parents=True, exist_ok=True)
    with open(HISTORY_FILE, "w", encoding="utf-8") as f:
        json.dump(history, f, indent=2, ensure_ascii=False)

def execute_daily_posting():
    logger.info("=== Starting Uni Gang LK Automated Post Cycle ===")
    history = load_history()
    published_urls = set(item.get("url") for item in history)

    candidates = fetch_student_candidates()
    logger.info(f"Discovered {len(candidates)} candidate articles.")

    chosen_art = None
    for art in candidates:
        if art.url not in published_urls:
            chosen_art = art
            break

    if not chosen_art:
        logger.warning("No new unpublished articles found! Exiting cycle.")
        return False

    logger.info(f"Selected Opportunity: {chosen_art.title}")
    logger.info(f"URL: {chosen_art.url}")

    # 1. AI Content Generation
    post_data = generate_student_post(chosen_art)
    caption = post_data["caption"]
    first_comment_text = post_data["first_comment"]
    card_title = post_data.get("card_title", chosen_art.title)

    domain = urlparse(chosen_art.url).netloc.replace("www.", "")

    # Clean headline lines provided directly by AI for 100% natural Sinhala flow
    line_1 = post_data.get("line_1", "").strip()
    line_2_part1 = post_data.get("line_2_part1", "").strip()
    line_2_hl = post_data.get("line_2_highlight", "").strip()
    line_3 = post_data.get("line_3", "").strip()

    # Fallback to intelligent split if AI didn't provide complete lines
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

    cat_low = chosen_art.category.lower()
    badge_label = "GOVT PATHWAY 🌏" if "foreign" in cat_low else (
        "RESEARCH GUIDE 🔬" if ("research" in cat_low or "academic" in cat_low) else (
            "CAMPUS HACK 🎓" if "coding" in cat_low or "hack" in cat_low else (
                "SCHOLARSHIP ✈️" if "scholarship" in cat_low else "OPPORTUNITY 🚀"
            )
        )
    )

    # 2. Render Card with Yaldevi + Dosis + Logo
    hero_path = resolve_hero_image(chosen_art)
    out_img = render_unigang_post_card(
        hero_img_path_or_url=hero_path,
        badge_text=badge_label,
        line_1=line_1,
        line_2_part1=line_2_part1,
        line_2_highlight=line_2_hl,
        line_3=line_3,
        source_name=domain,
        badge_color="#005ad9",
        output_filename="unigang_scheduled_post.png"
    )

    logger.info(f"Image Card Rendered: {out_img}")

    # 3. Publish Photo Post
    if config.dry_run:
        logger.info("[DRY_RUN] Would upload photo post and first comment.")
        return True

    pub_res = upload_photo_post(out_img, caption)
    photo_id = pub_res.get("id")
    post_id = pub_res.get("post_id", photo_id)
    logger.info(f"Published Photo Post ID: {post_id}")

    # 4. Post First Comment with Official Source Link
    if post_id:
        comm_res = add_first_comment(post_id, first_comment_text)
        logger.info(f"First Comment Posted: {comm_res.get('id')}")

    # 5. Record to history to avoid duplicate posts
    history.append({
        "title": chosen_art.title,
        "url": chosen_art.url,
        "post_id": post_id,
        "published_at": str(Path(__file__).stat().st_mtime)
    })
    save_history(history)
    logger.info("Successfully recorded to history.")
    return True

if __name__ == "__main__":
    execute_daily_posting()
