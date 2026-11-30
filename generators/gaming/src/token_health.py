"""
Token Health Verification and Automated Alerting module.
Calls Facebook Graph API (/debug_token or /me) at the start of each run.
Alerts loudly and creates a GitHub Issue if token is invalid or expires within 7 days.
"""
import os
import sys
import time
from typing import Dict, Any, Tuple
import requests
from src.config import config
from src.logger import logger

def check_fb_token_health() -> Tuple[bool, str, Dict[str, Any]]:
    """
    Checks token validity and expiration.
    Returns: (is_healthy, message, debug_data)
    """
    token = config.fb_page_access_token
    app_id = config.fb_app_id
    app_secret = config.fb_app_secret

    if not token:
        return False, "FB_PAGE_ACCESS_TOKEN is missing or empty.", {}

    # If App ID & Secret are available, debug_token provides exact expiry details
    if app_id and app_secret:
        app_access_token = f"{app_id}|{app_secret}"
        url = f"https://graph.facebook.com/{config.fb_api_version}/debug_token"
        params = {
            "input_token": token,
            "access_token": app_access_token
        }
        try:
            resp = requests.get(url, params=params, timeout=10)
            data = resp.json()
            if "error" in data:
                err_msg = data["error"].get("message", "Unknown error")
                return False, f"Graph API debug_token error: {err_msg}", data

            token_data = data.get("data", {})
            is_valid = token_data.get("is_valid", False)
            if not is_valid:
                return False, f"Token marked invalid. Reason: {token_data.get('error', {}).get('message', 'Expired or revoked')}", token_data

            expires_at = token_data.get("data_access_expires_at", 0) or token_data.get("expires_at", 0)
            # 0 means never-expiring page token
            if expires_at != 0:
                seconds_left = expires_at - time.time()
                days_left = seconds_left / 86400.0
                if days_left < 7:
                    return False, f"CRITICAL: Token will expire in {days_left:.1f} days! (Threshold is 7 days)", token_data

            return True, f"Token is valid. Expires at: {'Never' if expires_at == 0 else f'in {days_left:.1f} days'}", token_data
        except Exception as e:
            logger.warning(f"Failed to query debug_token endpoint ({e}). Falling back to /me check.")

    # Fallback: check /me with page access token
    url = f"https://graph.facebook.com/{config.fb_api_version}/me"
    try:
        resp = requests.get(url, params={"access_token": token}, timeout=10)
        data = resp.json()
        if "error" in data:
            return False, f"Page Token /me failed: {data['error'].get('message')}", data
        return True, f"Token verified successfully for Page: {data.get('name')} (ID: {data.get('id')})", data
    except Exception as e:
        return False, f"Connection error checking FB token: {e}", {}

def trigger_github_alert(issue_title: str, issue_body: str) -> bool:
    """
    Creates an issue in the GitHub repository if running inside GitHub Actions.
    """
    token = config.github_token
    repo = config.github_repository
    if not token or not repo:
        logger.info("GitHub Token or Repository not set; skipping automated GitHub Issue creation.")
        return False

    url = f"https://api.github.com/repos/{repo}/issues"
    headers = {
        "Authorization": f"token {token}",
        "Accept": "application/vnd.github.v3+json"
    }
    payload = {
        "title": issue_title,
        "body": issue_body,
        "labels": ["urgent", "facebook-token"]
    }
    try:
        resp = requests.post(url, json=payload, headers=headers, timeout=10)
        if resp.status_code == 201:
            logger.info("Successfully opened GitHub Issue for token alert.")
            return True
        else:
            logger.error(f"Failed to create GitHub Issue: {resp.status_code} - {resp.text}")
            return False
    except Exception as e:
        logger.error(f"Error creating GitHub Issue: {e}")
        return False

def verify_and_alert_if_needed(dry_run: bool = False) -> bool:
    """
    Runs token health check. If in dry-run mode and credentials are placeholder, logs warning and passes.
    If real run and token unhealthy, raises alert and exits.
    """
    if dry_run and (not config.fb_page_access_token or "your_" in config.fb_page_access_token):
        logger.info("[Dry Run] Skipping real FB Token health check (placeholder token present).")
        return True

    healthy, msg, _ = check_fb_token_health()
    if healthy:
        logger.info(f"Facebook Token Health OK: {msg}")
        return True

    logger.error(f"FACEBOOK TOKEN HEALTH FAILURE: {msg}")
    title = "🚨 ACTION REQUIRED: Facebook Page Access Token Expired or Invalid"
    body = (
        f"**Automated Health Check Alert**\n\n"
        f"The Facebook Graph API token verification failed with message:\n\n"
        f"> `{msg}`\n\n"
        f"**Next Steps:**\n"
        f"1. Generate a new long-lived token via Graph API Explorer (see SETUP.md).\n"
        f"2. Update the `FB_PAGE_ACCESS_TOKEN` secret in GitHub Repository Secrets.\n"
        f"3. Re-run the automated workflow.\n"
    )
    trigger_github_alert(title, body)
    return False

if __name__ == "__main__":
    is_ok = verify_and_alert_if_needed(dry_run=False)
    if not is_ok:
        sys.exit(1)
