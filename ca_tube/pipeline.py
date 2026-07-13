"""Orchestrator: runs the stages in order with folder-based state.

Each day gets videos/YYYY-MM-DD/ holding every stage's artifact plus
state.json recording which stages completed. Stages are idempotent — rerunning
`run` resumes from the first incomplete stage, and you can rerun any single
stage after hand-editing its input (e.g. fix script.json, then rerun from tts).
"""

import json
from datetime import date

from . import approval, config, script, sheet, slides, tts, upload, video

STAGES = ["fetch", "script", "approve_script", "tts", "slides", "render",
          "approve_video", "upload"]


def _state_path(date_str: str):
    return config.day_dir(date_str) / "state.json"


def load_state(date_str: str) -> dict:
    path = _state_path(date_str)
    if path.exists():
        return json.loads(path.read_text(encoding="utf-8"))
    return {"done": [], "rejected": []}


def _save_state(date_str: str, state: dict) -> None:
    _state_path(date_str).write_text(json.dumps(state, indent=2), encoding="utf-8")


def _mark(date_str: str, state: dict, stage: str) -> None:
    if stage not in state["done"]:
        state["done"].append(stage)
    _save_state(date_str, state)


def run_stage(stage: str, date_str: str, state: dict) -> None:
    if stage == "fetch":
        sheet.run(date_str)
    elif stage == "script":
        script.run(date_str)
    elif stage == "approve_script":
        if not approval.request_script_approval(date_str):
            state["rejected"].append(stage)
            _save_state(date_str, state)
            raise SystemExit(
                "Script rejected. Edit videos/{d}/script.json by hand, then rerun:\n"
                "  python -m ca_tube run --from tts --date {d}   (skips re-approval)\n"
                "or regenerate: python -m ca_tube run --from script --date {d}"
                .format(d=date_str)
            )
    elif stage == "tts":
        tts.run(date_str)
    elif stage == "slides":
        slides.run(date_str)
    elif stage == "render":
        video.run(date_str)
    elif stage == "approve_video":
        if not approval.request_video_approval(date_str):
            state["rejected"].append(stage)
            _save_state(date_str, state)
            raise SystemExit(
                f"Video rejected — nothing uploaded. Fix and rerun from the "
                f"relevant stage for {date_str}."
            )
    elif stage == "upload":
        upload.run(date_str)
    else:
        raise SystemExit(f"Unknown stage {stage!r}. Stages: {', '.join(STAGES)}")


def run(date_str: str | None = None, start_from: str | None = None,
        stop_after: str | None = None) -> None:
    date_str = date_str or date.today().isoformat()
    state = load_state(date_str)

    if start_from and start_from not in STAGES:
        raise SystemExit(f"Unknown stage {start_from!r}. Stages: {', '.join(STAGES)}")
    if stop_after and stop_after not in STAGES:
        raise SystemExit(f"Unknown stage {stop_after!r}. Stages: {', '.join(STAGES)}")

    started = start_from is None
    for stage in STAGES:
        if not started:
            started = stage == start_from
            if not started:
                continue
        if start_from is None and stage in state["done"]:
            print(f"[pipeline] {stage}: already done, skipping")
            continue
        print(f"[pipeline] === {stage} ===")
        run_stage(stage, date_str, state)
        _mark(date_str, state, stage)
        if stop_after == stage:
            print(f"[pipeline] stopped after {stage} as requested")
            return
    print(f"[pipeline] all stages complete for {date_str} 🎉")


def status(date_str: str | None = None) -> None:
    date_str = date_str or date.today().isoformat()
    state = load_state(date_str)
    print(f"Pipeline status for {date_str}:")
    for stage in STAGES:
        mark = "✅" if stage in state["done"] else "⬜"
        if stage in state.get("rejected", []) and stage not in state["done"]:
            mark = "❌"
        print(f"  {mark} {stage}")
