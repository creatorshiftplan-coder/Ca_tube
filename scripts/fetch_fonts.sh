#!/bin/sh
# One-time: download OFL-licensed Noto fonts for slide rendering.
# Works on Termux and Mac (needs curl).
set -e
cd "$(dirname "$0")/.."
mkdir -p fonts

BASE="https://github.com/notofonts/notofonts.github.io/raw/main/fonts"
curl -fsSL -o fonts/NotoSansDevanagari-Bold.ttf \
  "$BASE/NotoSansDevanagari/hinted/ttf/NotoSansDevanagari-Bold.ttf"
curl -fsSL -o fonts/NotoSans-Regular.ttf \
  "$BASE/NotoSans/hinted/ttf/NotoSans-Regular.ttf"

echo "Fonts downloaded to fonts/:"
ls -la fonts/
