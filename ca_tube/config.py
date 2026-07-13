"""Configuration: .env loader + typed accessors. No external deps."""

import os
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
VIDEOS_DIR = ROOT / "videos"
FONTS_DIR = ROOT / "fonts"


def _load_dotenv(path: Path) -> None:
    if not path.exists():
        return
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, _, value = line.partition("=")
        key, value = key.strip(), value.strip().strip("'\"")
        if key and key not in os.environ:
            os.environ[key] = value


_load_dotenv(ROOT / ".env")


def get(name: str, default: str = "") -> str:
    return os.environ.get(name, default).strip()


def require(name: str) -> str:
    value = get(name)
    if not value:
        raise SystemExit(
            f"Missing required config {name!r}. Set it in {ROOT / '.env'} "
            "(see .env.example)."
        )
    return value


def get_int(name: str, default: int) -> int:
    raw = get(name)
    return int(raw) if raw else default


def day_dir(date_str: str) -> Path:
    d = VIDEOS_DIR / date_str
    d.mkdir(parents=True, exist_ok=True)
    return d
