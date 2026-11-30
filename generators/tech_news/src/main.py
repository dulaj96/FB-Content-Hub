"""
Orchestrator and main CLI runner for the Facebook Page automation system.
Supports:
  --dry-run: simulate discovery, generation, and rendering without posting to Facebook
  --slot: morning | noon | evening (derives post_type automatically from niche.json)
  --type: override post_type (e.g. breaking_news, explainer, tool_of_the_day, etc.)
"""
import argparse
import sys
import time
from pathlib import Path

# Ensure project root is in sys.path when executed directly
PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.config import config
from src.logger import logger
from src.token_health import verify_and_alert_if_needed
from src.discover import discover_topics
from src.dedupe import is_duplicate, record_post
from src.writer import generate_post_content, PostContent
from src.validator import validate_post
from src.designer import design_post_image
from src.publisher import publish_to_facebook

def run_pipeline(dry_run: bool = False, slot: str = "morning", post_type_override: str = None) -> bool:
    logger.info("=" * 70)
    logger.info(f"Starting pipeline run. slot={slot}, dry_run={dry_run}, type_override={post_type_override}")
    logger.info("=" * 70)

    # 1. Kill Switch Check
    if config.paused:
        logger.warning("Pipeline is PAUSED via PAUSED=true environment flag. Exiting gracefully.")
        return True

    # 2. Token Health Check (stops early if FB token is failing or expiring)
    token_ok = verify_and_alert_if_needed(dry_run=dry_run)
    if not token_ok and not dry_run:
        logger.error("Token verification failed! Halting pipeline.")
        return False

    # 3. Determine Post Type
    post_type = post_type_override
    if not post_type:
        slot_conf = config.schedule_slots.get(slot, {})
        post_type = slot_conf.get("post_type", "breaking_news")

    logger.info(f"Target Post Type for this run: {post_type}")

    # 4. Discover Candidates
    candidates = discover_topics(max_candidates=25)
    if not candidates:
        logger.warning("No candidates found across all feeds. Exiting slot run.")
        return False

    # 5. Pick Non-Duplicate Candidate
    selected_candidate = None
    for cand in candidates:
        if not is_duplicate(cand):
            selected_candidate = cand
            break

    if not selected_candidate:
        logger.warning("All discovered candidates were filtered out by deduplication rules.")
        return False

    logger.info(f"Selected Candidate: '{selected_candidate['title']}' from {selected_candidate['source_name']}")

    # 6. Generate Content with Gemini & Validate (Max 3 attempts)
    valid_post: PostContent = None
    max_attempts = 3
    for attempt in range(1, max_attempts + 1):
        logger.info(f"Generation attempt {attempt}/{max_attempts}...")
        try:
            generated = generate_post_content(selected_candidate, post_type)
            is_valid, reason = validate_post(generated, selected_candidate)
            if is_valid:
                valid_post = generated
                logger.info("Generated content passed all quality & safety guardrails.")
                break
            else:
                logger.warning(f"Validation failed on attempt {attempt}: {reason}. Retrying...")
        except Exception as e:
            logger.error(f"Error during content generation attempt {attempt}: {e}")

    if not valid_post:
        logger.error(f"Failed to produce valid content after {max_attempts} attempts. Skipping slot.")
        return False

    # 7. Design Image
    img_filename = f"post_{int(time.time())}_{post_type}.png"
    image_path = design_post_image(valid_post, output_filename=img_filename)

    # 8. Publish to Facebook
    pub_result = publish_to_facebook(valid_post, image_path, dry_run=dry_run)

    # 9. Record to History
    # 7. Record to History Log
    post_record = valid_post.model_dump()
    fb_id = pub_result.get("post_id", "DRY_RUN")
    post_record["fb_post_id"] = fb_id
    record_post(post_record)

    # 8. Send Telegram Notification (if not dry run)
    if not dry_run and fb_id != "DRY_RUN":
        try:
            from src.notifier import send_telegram_post_notification
            fb_permalink = f"https://www.facebook.com/{fb_id}"
            send_telegram_post_notification(valid_post, image_path, fb_permalink)
        except Exception as e:
            logger.warning(f"Could not send Telegram notification: {e}")

    logger.info("Pipeline completed successfully!")
    return True

def main():
    parser = argparse.ArgumentParser(description="Fully Automated Facebook Page Content System")
    parser.add_argument("--dry-run", action="store_true", help="Run full pipeline without posting to Facebook")
    parser.add_argument("--slot", choices=["morning", "noon", "evening"], default="morning", help="Posting slot")
    parser.add_argument("--type", choices=["breaking_news", "explainer", "tool_of_the_day", "did_you_know", "poll_question", "tip_trick"], help="Override post type")

    args = parser.parse_args()
    success = run_pipeline(dry_run=args.dry_run, slot=args.slot, post_type_override=args.type)
    sys.exit(0 if success else 1)

if __name__ == "__main__":
    main()
