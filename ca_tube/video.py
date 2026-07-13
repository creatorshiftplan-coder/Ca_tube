"""Stage 5: assemble the reel with ffmpeg (system binary).

Each slide image is held for the duration of its voiceover clip (+ a short
pause), the clips are concatenated, and reel.mp4 lands in the day folder.
"""

import json
import subprocess

from . import config

PAUSE = 0.4  # seconds of breathing room after each voiceover clip


def _run(cmd: list[str]) -> None:
    result = subprocess.run(cmd, capture_output=True, text=True)
    if result.returncode != 0:
        raise SystemExit(f"Command failed: {' '.join(cmd)}\n{result.stderr[-2000:]}")


def _duration(path) -> float:
    result = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration",
         "-of", "csv=p=0", str(path)],
        capture_output=True, text=True,
    )
    if result.returncode != 0:
        raise SystemExit(f"ffprobe failed on {path}: {result.stderr}")
    return float(result.stdout.strip())


def run(date_str: str) -> None:
    day = config.day_dir(date_str)
    script = json.loads((day / "script.json").read_text(encoding="utf-8"))
    n = len(script["slides"])

    clips_dir = day / "clips"
    clips_dir.mkdir(exist_ok=True)
    concat_lines = []
    for i in range(n):
        image = day / "slides" / f"slide_{i:02d}.png"
        audio = day / "audio" / f"slide_{i:02d}.mp3"
        clip = clips_dir / f"clip_{i:02d}.mp4"
        for dep in (image, audio):
            if not dep.exists():
                raise SystemExit(f"{dep} missing — run the earlier stages first.")
        if not clip.exists():
            duration = _duration(audio) + PAUSE
            _run([
                "ffmpeg", "-y", "-loop", "1", "-i", str(image), "-i", str(audio),
                "-c:v", "libx264", "-tune", "stillimage", "-pix_fmt", "yuv420p",
                "-r", "30", "-c:a", "aac", "-b:a", "128k",
                "-af", f"apad=pad_dur={PAUSE}",
                "-t", f"{duration:.2f}",
                str(clip),
            ])
            print(f"[video] clip {i} ({duration:.1f}s)")
        concat_lines.append(f"file 'clips/clip_{i:02d}.mp4'")

    concat_file = day / "concat.txt"
    concat_file.write_text("\n".join(concat_lines) + "\n", encoding="utf-8")
    out = day / "reel.mp4"
    _run([
        "ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", str(concat_file),
        "-c", "copy", str(out),
    ])
    print(f"[video] reel ({_duration(out):.1f}s) -> {out}")
