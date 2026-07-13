# Ca_tube — Daily Current-Affairs Reel Pipeline

Zero-cost, Termux/Mac-friendly pipeline that turns ca-bot's Google Sheet into a
bilingual (Hindi/English) YouTube reel, with a Telegram approval gate before
anything is rendered or uploaded. Strategy lives in
[CONTENT_STRATEGY.md](CONTENT_STRATEGY.md).

## Pipeline

```
Google Sheet (ca-bot facts)
        │  fetch          → videos/DATE/facts.json
        ▼
Free-tier LLM chain (Groq → Gemini → OpenRouter)
        │  script         → videos/DATE/script.json  (slides + YT metadata)
        ▼
Telegram ✅/❌            approve_script
        ▼
edge-tts Hindi voiceover  tts       → videos/DATE/audio/slide_NN.mp3
Pillow slide images       slides    → videos/DATE/slides/slide_NN.png
ffmpeg assembly           render    → videos/DATE/reel.mp4
        ▼
Telegram ✅/❌ (video preview)       approve_video
        ▼
YouTube resumable upload  upload    → videos/DATE/upload.json
```

Every day gets its own folder under `videos/` holding every intermediate
artifact, and `state.json` tracks completed stages — the pipeline is resumable
and each stage is idempotent.

## Setup

### Termux (Android)

```sh
pkg install python ffmpeg python-pillow git
pip install requests edge-tts
sh scripts/fetch_fonts.sh
cp .env.example .env   # then fill it in
```

### Mac

```sh
brew install ffmpeg
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
sh scripts/fetch_fonts.sh
cp .env.example .env   # then fill it in
```

### Credentials (all free-tier)

1. **Google Sheet** — share ca-bot's sheet as "Anyone with the link: Viewer",
   put its ID in `SHEET_ID`. No Google API key needed (CSV export).
2. **LLM** — at least one of `GROQ_API_KEY` (console.groq.com),
   `GEMINI_API_KEY` (aistudio.google.com), `OPENROUTER_API_KEY`
   (openrouter.ai). They're tried in that order with automatic fallback.
3. **Telegram** — create a bot with @BotFather → `TELEGRAM_BOT_TOKEN`; get your
   chat id from @userinfobot → `TELEGRAM_CHAT_ID`. Send your bot `/start` once.
4. **YouTube** — one-time OAuth setup:
   - In Google Cloud Console create a project, enable *YouTube Data API v3*,
     create an OAuth client (type: *TV and Limited Input devices* or *Desktop*).
   - Get a refresh token with the `https://www.googleapis.com/auth/youtube.upload`
     scope (easiest: Google's OAuth Playground with your own client id/secret).
   - Fill `YT_CLIENT_ID`, `YT_CLIENT_SECRET`, `YT_REFRESH_TOKEN`.
   - Uploads default to **unlisted** (`YT_PRIVACY`) while the pipeline earns
     trust; flip to `public` later per the rollout plan.

## Daily usage

```sh
python -m ca_tube run              # runs all remaining stages for today
python -m ca_tube status           # ✅/⬜/❌ per stage
python -m ca_tube run --until render         # preview without uploading
python -m ca_tube run --from tts             # resume after hand-editing script.json
python -m ca_tube run --date 2026-07-12      # backfill a specific day
```

The run blocks twice waiting for you to tap ✅/❌ in Telegram: once on the
script (text review, catches LLM summarization/translation mistakes) and once
on the rendered reel (sent as a video preview). A rejection stops the pipeline
and tells you how to resume after fixing.

### Scheduling (Termux)

```sh
pkg install cron
crontab -e   # e.g. 30 18 * * *  cd ~/Ca_tube && python -m ca_tube run >> run.log 2>&1
```

Termux needs the session kept alive (`termux-wake-lock`) for cron to fire.

## Manual-edit escape hatches (rollout phase 1)

- **Bad script?** Reject in Telegram, edit `videos/DATE/script.json`, rerun
  with `--from tts` (skips regeneration and re-approval of the script).
- **Bad slide/audio?** Delete the offending `slides/slide_NN.png` /
  `audio/slide_NN.mp3` and rerun `--from slides` or `--from tts` — only
  missing files are regenerated.
- **Re-render only:** delete `videos/DATE/clips/` and `reel.mp4`, rerun
  `--from render`.

## Roadmap (per CONTENT_STRATEGY.md)

- [ ] Daily long-form video (all 30–60 facts, chaptered) alongside the reel
- [ ] Myth-busting/data-shock long-form scripts from JobsTrackr data
- [ ] Railway/SSC/Police-weighted fact selection tuning
- [ ] Full automation once the approval gate stops catching errors
