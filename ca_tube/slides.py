"""Stage 4: render 1080x1920 slide images with Pillow.

Reads script.json, writes slides/slide_NN.png. Needs Devanagari-capable fonts
in fonts/ (run scripts/fetch_fonts.sh once); falls back to PIL's default font
with a warning, which will NOT render Hindi correctly.
"""

import json
from datetime import datetime

from . import config

W, H = 1080, 1920
BG = (16, 18, 28)
ACCENT = (255, 179, 0)
HI_COLOR = (245, 245, 245)
EN_COLOR = (170, 178, 195)
MUTED = (120, 128, 145)

FONT_DEVANAGARI = "NotoSansDevanagari-Bold.ttf"
FONT_LATIN = "NotoSans-Regular.ttf"


def _font(name: str, size: int):
    from PIL import ImageFont  # lazy: keeps status/stages usable pre-install

    path = config.FONTS_DIR / name
    if path.exists():
        return ImageFont.truetype(str(path), size)
    print(f"[slides] WARNING: {path} missing — run scripts/fetch_fonts.sh; "
          "Hindi text will render as boxes with the fallback font.")
    return ImageFont.load_default(size)


def _wrap(draw, text: str, font, max_width: int) -> list[str]:
    lines, line = [], ""
    for word in text.split():
        candidate = f"{line} {word}".strip()
        if draw.textlength(candidate, font=font) <= max_width or not line:
            line = candidate
        else:
            lines.append(line)
            line = word
    if line:
        lines.append(line)
    return lines


def _draw_block(draw, text, font, y, fill, line_gap=14, max_width=W - 160):
    for line in _wrap(draw, text, font, max_width):
        width = draw.textlength(line, font=font)
        draw.text(((W - width) / 2, y), line, font=font, fill=fill)
        y += font.size + line_gap
    return y


def render_slide(slide: dict, index: int, total: int, date_label: str, out_path) -> None:
    from PIL import Image, ImageDraw

    img = Image.new("RGB", (W, H), BG)
    draw = ImageDraw.Draw(img)

    header_font = _font(FONT_DEVANAGARI, 44)
    hi_font = _font(FONT_DEVANAGARI, 72)
    en_font = _font(FONT_LATIN, 46)
    small_font = _font(FONT_LATIN, 36)

    # header
    draw.rectangle([0, 0, W, 8], fill=ACCENT)
    _draw_block(draw, "आज का करेंट अफेयर्स", header_font, 90, ACCENT)
    _draw_block(draw, date_label, small_font, 160, MUTED)

    # slide counter (skip hook/CTA slides)
    if 0 < index < total - 1:
        counter = f"{index}/{total - 2}"
        draw.text((W - 60 - draw.textlength(counter, font=small_font), 100),
                  counter, font=small_font, fill=MUTED)

    # body: Hindi big, English below
    y = _draw_block(draw, slide["hi"], hi_font, 620, HI_COLOR, line_gap=20)
    _draw_block(draw, slide["en"], en_font, y + 60, EN_COLOR)

    # footer: source + channel handle
    if slide.get("source"):
        _draw_block(draw, f"Source: {slide['source']}", small_font, H - 260, MUTED)
    _draw_block(draw, config.get("CHANNEL_HANDLE", ""), small_font, H - 180, ACCENT)
    draw.rectangle([0, H - 8, W, H], fill=ACCENT)

    img.save(out_path)


def run(date_str: str) -> None:
    day = config.day_dir(date_str)
    script_path = day / "script.json"
    if not script_path.exists():
        raise SystemExit(f"{script_path} missing — run the 'script' stage first.")
    script = json.loads(script_path.read_text(encoding="utf-8"))
    slides = script["slides"]

    slides_dir = day / "slides"
    slides_dir.mkdir(exist_ok=True)
    date_label = datetime.strptime(date_str, "%Y-%m-%d").strftime("%d %B %Y")
    for i, slide in enumerate(slides):
        out = slides_dir / f"slide_{i:02d}.png"
        render_slide(slide, i, len(slides), date_label, out)
    print(f"[slides] {len(slides)} images in {slides_dir}")
