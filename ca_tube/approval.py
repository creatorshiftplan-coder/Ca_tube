"""Telegram approval gate — plain Bot API over HTTPS, no bot framework.

Sends the script (and later the rendered reel) to your chat with
Approve/Reject buttons and long-polls getUpdates until you answer.
"""

import json
import time

import requests

from . import config

API = "https://api.telegram.org/bot{token}/{method}"


def _call(method: str, *, http_timeout: int = 60, **params):
    token = config.require("TELEGRAM_BOT_TOKEN")
    resp = requests.post(API.format(token=token, method=method),
                         data=params, timeout=http_timeout)
    body = resp.json()
    if not body.get("ok"):
        raise SystemExit(f"Telegram {method} failed: {body}")
    return body["result"]


def _send_document(path, caption: str, keyboard: dict):
    token = config.require("TELEGRAM_BOT_TOKEN")
    with open(path, "rb") as fh:
        resp = requests.post(
            API.format(token=token, method="sendVideo"),
            data={
                "chat_id": config.require("TELEGRAM_CHAT_ID"),
                "caption": caption,
                "reply_markup": json.dumps(keyboard),
            },
            files={"video": fh},
            timeout=300,
        )
    body = resp.json()
    if not body.get("ok"):
        raise SystemExit(f"Telegram sendVideo failed: {body}")
    return body["result"]


def _keyboard(tag: str) -> dict:
    return {
        "inline_keyboard": [[
            {"text": "✅ Approve", "callback_data": f"{tag}:approve"},
            {"text": "❌ Reject", "callback_data": f"{tag}:reject"},
        ]]
    }


def _wait_for_answer(tag: str) -> bool:
    """Long-poll until a callback for this tag arrives. Returns approved?"""
    offset = 0
    print(f"[approval] waiting for your ✅/❌ in Telegram ({tag})…")
    while True:
        updates = _call("getUpdates", http_timeout=90,
                        offset=offset, timeout=60)
        for update in updates:
            offset = update["update_id"] + 1
            cb = update.get("callback_query")
            if not cb or not cb.get("data", "").startswith(f"{tag}:"):
                continue
            decision = cb["data"].split(":", 1)[1]
            _call("answerCallbackQuery", callback_query_id=cb["id"],
                  text=f"Recorded: {decision}")
            approved = decision == "approve"
            print(f"[approval] {tag}: {'approved ✅' if approved else 'rejected ❌'}")
            return approved
        time.sleep(1)


def _format_script(script: dict) -> str:
    lines = [f"📋 Script review — {script.get('yt_title', '')}", ""]
    for i, slide in enumerate(script["slides"]):
        lines.append(f"{i}. {slide['hi']}")
        lines.append(f"   {slide['en']}")
        lines.append(f"   🎙 {slide['voice_hi']}")
        if slide.get("source"):
            lines.append(f"   [{slide['source']}]")
        lines.append("")
    return "\n".join(lines)


def request_script_approval(date_str: str) -> bool:
    day = config.day_dir(date_str)
    script = json.loads((day / "script.json").read_text(encoding="utf-8"))
    tag = f"script-{date_str}"
    text = _format_script(script)
    # Telegram messages cap at 4096 chars; split if needed
    chat_id = config.require("TELEGRAM_CHAT_ID")
    chunks = [text[i:i + 3900] for i in range(0, len(text), 3900)]
    for chunk in chunks[:-1]:
        _call("sendMessage", chat_id=chat_id, text=chunk)
    _call("sendMessage", chat_id=chat_id, text=chunks[-1],
          reply_markup=json.dumps(_keyboard(tag)))
    return _wait_for_answer(tag)


def request_video_approval(date_str: str) -> bool:
    day = config.day_dir(date_str)
    reel = day / "reel.mp4"
    if not reel.exists():
        raise SystemExit(f"{reel} missing — run the 'render' stage first.")
    tag = f"video-{date_str}"
    if reel.stat().st_size > 49 * 1024 * 1024:
        # Bot API upload cap is 50MB; fall back to a text prompt
        _call("sendMessage", chat_id=config.require("TELEGRAM_CHAT_ID"),
              text=f"🎬 Reel for {date_str} is ready at {reel} "
                   "(too large to send here). Approve upload?",
              reply_markup=json.dumps(_keyboard(tag)))
    else:
        _send_document(reel, f"🎬 Reel for {date_str} — approve upload?",
                       _keyboard(tag))
    return _wait_for_answer(tag)
