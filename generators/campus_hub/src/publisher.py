"""
Facebook Graph API Publisher for Uni Gang LK.
Publishes image + caption to /{PAGE_ID}/photos and posts the source link as the first comment.
"""
import logging
from pathlib import Path
from typing import Dict, Any, Optional
import requests
from src.config import config

logger = logging.getLogger("campus_fb_page")

class FacebookGraphAPIError(Exception):
    def __init__(self, message: str, code: Optional[int] = None, subcode: Optional[int] = None):
        super().__init__(message)
        self.code = code
        self.subcode = subcode

def upload_photo_post(image_path: Path, caption: str) -> Dict[str, Any]:
    url = f"https://graph.facebook.com/v21.0/{config.fb_page_id}/photos"
    params = {
        "access_token": config.fb_page_access_token,
        "caption": caption
    }

    if not image_path.exists():
        raise FileNotFoundError(f"Image not found at {image_path}")

    with open(image_path, "rb") as img_file:
        files = {"source": img_file}
        resp = requests.post(url, params=params, files=files, timeout=40)

    data = resp.json()
    if "error" in data:
        err = data["error"]
        msg = err.get("message", "Unknown Graph API error")
        logger.error(f"Facebook Graph API Error: {msg}")
        raise FacebookGraphAPIError(msg, code=err.get("code"))

    return data

def add_first_comment(post_id: str, comment_text: str) -> Dict[str, Any]:
    url = f"https://graph.facebook.com/v21.0/{post_id}/comments"
    params = {
        "access_token": config.fb_page_access_token,
        "message": comment_text
    }
    resp = requests.post(url, params=params, timeout=20)
    data = resp.json()
    if "error" in data:
        logger.warning(f"Could not post first comment: {data['error'].get('message')}")
    return data
