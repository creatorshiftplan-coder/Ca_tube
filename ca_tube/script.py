"""Stage 2: turn the day's facts into a bilingual reel script via the LLM.

Reads facts.json, writes script.json:
{
  "title_en": ..., "title_hi": ...,
  "yt_title": ..., "yt_description": ..., "yt_tags": [...],
  "slides": [
    {"hi": "on-screen Hindi", "en": "on-screen English",
     "voice_hi": "spoken Hindi narration", "source": "PIB"},
    ...
  ]
}
"""

import json
from datetime import datetime

from . import config, llm

SYSTEM = """You write scripts for a Hindi/English current-affairs YouTube reel
for Indian government job aspirants (SSC, Railway RRB, State Police, Banking, UPSC).
Style rules:
- Data-backed and factual. Never invent numbers, names, or dates; use only the
  facts provided. Keep sources.
- Prefer facts relevant to Railway/SSC/Police exams (largest audience), then
  Banking, then UPSC.
- Punchy exam-oriented framing ("परीक्षा में पूछा जा सकता है" style), no
  motivational fluff.
- On-screen Hindi text: max ~20 words per slide. English: a shorter one-line
  version. voice_hi: natural spoken Hindi (Hinglish for technical terms is fine),
  1-2 sentences per slide.
Reply with ONLY a JSON object, no markdown."""

PROMPT = """Date: {date}
Here are today's current-affairs facts from our tracker (JSON):

{facts}

Pick the {count} facts that are most likely to appear in SSC/Railway/Police/Banking
exams or have data-shock value, and write a reel script.

Reply with ONLY this JSON structure:
{{
  "title_en": "...", "title_hi": "...",
  "yt_title": "catchy YouTube Shorts title with date, mixed Hindi/English, <=90 chars",
  "yt_description": "2-3 lines + relevant hashtags",
  "yt_tags": ["tag1", "tag2", "..."],
  "slides": [
    {{"hi": "...", "en": "...", "voice_hi": "...", "source": "..."}}
  ]
}}
The first slide must be a hook (intro) and the last a CTA to follow the channel
{handle}; the fact slides go in between."""


def run(date_str: str) -> None:
    day = config.day_dir(date_str)
    facts_path = day / "facts.json"
    if not facts_path.exists():
        raise SystemExit(f"{facts_path} missing — run the 'fetch' stage first.")
    facts = json.loads(facts_path.read_text(encoding="utf-8"))

    nice_date = datetime.strptime(date_str, "%Y-%m-%d").strftime("%d %B %Y")
    prompt = PROMPT.format(
        date=nice_date,
        facts=json.dumps(facts, ensure_ascii=False, indent=1),
        count=config.get_int("REEL_FACT_COUNT", 8),
        handle=config.get("CHANNEL_HANDLE", "@channel"),
    )
    script = llm.complete_json(SYSTEM, prompt)

    slides = script.get("slides") or []
    if len(slides) < 3:
        raise SystemExit(f"LLM returned only {len(slides)} slides; rerun the stage.")
    for i, slide in enumerate(slides):
        for field in ("hi", "en", "voice_hi"):
            if not (slide.get(field) or "").strip():
                raise SystemExit(f"Slide {i} is missing {field!r}; rerun the stage.")

    out = day / "script.json"
    out.write_text(json.dumps(script, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"[script] {len(slides)} slides -> {out}")
