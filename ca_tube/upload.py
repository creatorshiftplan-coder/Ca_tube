"""Stage 7: upload the approved reel to YouTube.

Uses the raw Data API v3 resumable-upload REST flow with an OAuth refresh
token, so the only dependency is `requests` (Termux-friendly, no Google SDK).
See README for the one-time refresh-token setup.
"""

import json

import requests

from . import config

TOKEN_URL = "https://oauth2.googleapis.com/token"
UPLOAD_URL = (
    "https://www.googleapis.com/upload/youtube/v3/videos"
    "?uploadType=resumable&part=snippet,status"
)


def _access_token() -> str:
    resp = requests.post(
        TOKEN_URL,
        data={
            "client_id": config.require("YT_CLIENT_ID"),
            "client_secret": config.require("YT_CLIENT_SECRET"),
            "refresh_token": config.require("YT_REFRESH_TOKEN"),
            "grant_type": "refresh_token",
        },
        timeout=60,
    )
    resp.raise_for_status()
    return resp.json()["access_token"]


def run(date_str: str) -> None:
    day = config.day_dir(date_str)
    reel = day / "reel.mp4"
    script = json.loads((day / "script.json").read_text(encoding="utf-8"))
    if not reel.exists():
        raise SystemExit(f"{reel} missing — run the 'render' stage first.")

    metadata = {
        "snippet": {
            "title": script.get("yt_title", f"Daily Current Affairs {date_str}"),
            "description": script.get("yt_description", ""),
            "tags": script.get("yt_tags", []),
            "categoryId": "27",  # Education
            "defaultLanguage": "hi",
        },
        "status": {
            "privacyStatus": config.get("YT_PRIVACY", "unlisted"),
            "selfDeclaredMadeForKids": False,
        },
    }

    token = _access_token()
    start = requests.post(
        UPLOAD_URL,
        headers={
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json; charset=UTF-8",
            "X-Upload-Content-Type": "video/mp4",
            "X-Upload-Content-Length": str(reel.stat().st_size),
        },
        json=metadata,
        timeout=60,
    )
    if start.status_code != 200:
        raise SystemExit(f"Upload init failed ({start.status_code}): {start.text}")
    session_url = start.headers["Location"]

    with open(reel, "rb") as fh:
        put = requests.put(
            session_url,
            headers={"Authorization": f"Bearer {token}",
                     "Content-Type": "video/mp4"},
            data=fh,
            timeout=1800,
        )
    if put.status_code not in (200, 201):
        raise SystemExit(f"Upload failed ({put.status_code}): {put.text[:2000]}")

    video_id = put.json()["id"]
    result = {"video_id": video_id, "url": f"https://youtu.be/{video_id}",
              "privacy": metadata["status"]["privacyStatus"]}
    (day / "upload.json").write_text(json.dumps(result, indent=2), encoding="utf-8")
    print(f"[upload] done -> {result['url']} ({result['privacy']})")
