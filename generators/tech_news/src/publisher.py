"""
Publisher module for Facebook Graph API.
Publishes image + caption to /{PAGE_ID}/photos and posts the source link as the first comment.
Includes retry logic with exponential backoff and comprehensive --dry-run support.
"""
from pathlib import Path
from typing import Dict, Any, Optional
import requests
from tenacity import retry, stop_after_attempt, wait_exponential, retry_if_exception_type

from src.config import config
from src.logger import logger
from src.writer import PostContent

class FacebookGraphAPIError(Exception):
    def __init__(self, message: str, code: Optional[int] = None, subcode: Optional[int] = None):
        super().__init__(message)
        self.code = code
        self.subcode = subcode

@retry(
    stop=stop_after_attempt(3),
    wait=wait_exponential(multiplier=2, min=2, max=20),
    retry=retry_if_exception_type((requests.RequestException, FacebookGraphAPIError)),
    reraise=True
)
def upload_photo_post(image_path: Path, caption: str) -> Dict[str, Any]:
    url = f"https://graph.facebook.com/{config.fb_api_version}/{config.fb_page_id}/photos"
    params = {
        "access_token": config.fb_page_access_token,
        "caption": caption
    }

    if not image_path.exists():
        raise FileNotFoundError(f"Image not found at {image_path}")

    with open(image_path, "rb") as img_file:
        files = {"source": img_file}
        resp = requests.post(url, params=params, files=files, timeout=30)

    data = resp.json()
    if "error" in data:
        err = data["error"]
        msg = err.get("message", "Unknown Graph API error")
        code = err.get("code")
        subcode = err.get("error_subcode")
        logger.error(f"Facebook Graph API Error ({code}:{subcode}): {msg}")
        raise FacebookGraphAPIError(msg, code=code, subcode=subcode)

    return data

@retry(
    stop=stop_after_attempt(3),
    wait=wait_exponential(multiplier=2, min=2, max=15),
    reraise=True
)
def add_first_comment(post_id: str, comment_text: str) -> Dict[str, Any]:
    url = f"https://graph.facebook.com/{config.fb_api_version}/{post_id}/comments"
    params = {
        "access_token": config.fb_page_access_token,
        "message": comment_text
    }
    resp = requests.post(url, params=params, timeout=15)
    data = resp.json()
    if "error" in data:
        err = data["error"]
        logger.warning(f"Could not post first comment to {post_id}: {err.get('message')}")
    return data

def format_caption_text(post: PostContent) -> str:
    # Ensure no duplicate hashtags if writer already appended them
    caption = post.caption.strip()
    tags = " ".join(post.hashtags)
    if any(tag in caption for tag in post.hashtags):
        return f"{caption}\n\nSource in the first comment."
    return f"{caption}\n\n{tags}\n\nSource in the first comment."

def format_first_comment(post: PostContent) -> str:
    return f"📖 Read the full story & official source here:\n👉 {post.source_url}\n\n(Reported via {post.source_name})\n\n🔔 Follow Tech News for daily breakthroughs in tech, AI & future innovation!"

def publish_to_facebook(post: PostContent, image_path: Path, dry_run: bool = False) -> Dict[str, Any]:
    """
    Handles publishing workflow:
    1. Dry-run verification if requested
    2. Upload image + full caption
    3. Post source link as first comment
    """
    full_caption = format_caption_text(post)
    comment_text = format_first_comment(post)

    if dry_run:
        logger.info("=" * 60)
        logger.info("[DRY RUN MODE] - Facebook API call skipped.")
        logger.info(f"Target Page ID: {config.fb_page_id or 'NOT_SET'}")
        logger.info(f"Image File: {image_path}")
        logger.info(f"Generated Caption:\n{full_caption}")
        logger.info(f"First Comment:\n{comment_text}")
        logger.info("=" * 60)
        return {
            "status": "dry_run_success",
            "post_id": f"dry_run_{int(Path(image_path).stat().st_mtime)}",
            "caption": full_caption,
            "comment": comment_text
        }

    logger.info(f"Publishing post to Facebook Page {config.fb_page_id}...")
    result = upload_photo_post(image_path, full_caption)
    post_id = result.get("post_id") or result.get("id")

    logger.info(f"Successfully published post! FB ID: {post_id}")

    # Add source credit first comment
    if post_id:
        logger.info("Posting source link in first comment...")
        comment_res = add_first_comment(post_id, comment_text)
        logger.info(f"Comment result: {comment_res.get('id', 'Done')}")

    return {
        "status": "published",
        "post_id": post_id,
        "raw_response": result
    }
