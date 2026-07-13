"""Stage 3: Hindi voiceover per slide via edge-tts (free, no API key).

Reads script.json, writes audio/slide_NN.mp3 for each slide.
"""

import asyncio
import json

from . import config


async def _synth_all(slides: list[dict], audio_dir) -> None:
    import edge_tts  # imported lazily so other stages work without it

    voice = config.get("TTS_VOICE", "hi-IN-SwaraNeural")
    for i, slide in enumerate(slides):
        out = audio_dir / f"slide_{i:02d}.mp3"
        if out.exists() and out.stat().st_size > 0:
            continue
        try:
            communicate = edge_tts.Communicate(slide["voice_hi"], voice)
            await communicate.save(str(out))
        except BaseException:
            out.unlink(missing_ok=True)  # don't leave a partial file behind
            raise
        print(f"[tts] slide {i} -> {out.name}")


def run(date_str: str) -> None:
    day = config.day_dir(date_str)
    script_path = day / "script.json"
    if not script_path.exists():
        raise SystemExit(f"{script_path} missing — run the 'script' stage first.")
    script = json.loads(script_path.read_text(encoding="utf-8"))

    audio_dir = day / "audio"
    audio_dir.mkdir(exist_ok=True)
    asyncio.run(_synth_all(script["slides"], audio_dir))
    print(f"[tts] {len(script['slides'])} voiceover clips in {audio_dir}")
