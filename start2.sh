#!/usr/bin/env bash
# СЛАЙД-ШОУ ИЗ МЕДИАТЕКИ — одна команда (ПК: подбор по папкам, тар, выгрузка; счёт — GitHub Actions, аккаунт lin).
#   bash start2.sh "<папка темы на D:>"      # в папке: <имя>.txt + <имя>.mp3 + <имя>.srt (озвучка уже есть)
set -euo pipefail
export GH_CONFIG_DIR="$HOME/.config/gh-lin"; REPO=lin0916889227-code/fast-news; LIB="${MEDIA_LIBRARY_DIR:-/mnt/i/media-library}"
K="$(cd "$(dirname "$0")" && pwd)/kod"; PAPKA="$1"; SRT=$(find "$PAPKA/озвучка" "$PAPKA" -maxdepth 1 -name '*.srt' 2>/dev/null | head -1); IMYA=$(basename "${SRT%.srt}"); OZV=$(dirname "$SRT")
TAG="t$(date +%m%d-%H%M)"; PL="$PAPKA/_plan"
python3 "$K/segodnya.py"
python3 "$K/podbor.py" "$PAPKA" "$PL"
cp "$OZV/$IMYA.mp3" "$PL/tekst.mp3"; cp "$SRT" "$PL/tekst.srt"
( cd "$PL" && tar cf paket.tar plan.json tekst.mp3 tekst.srt && tar rf paket.tar -C "$LIB" --transform 's|^|lib/|' -T spisok.txt && split -b 1900m -d paket.tar paket.tar. && rm paket.tar )
gh release create "$TAG" -R $REPO --notes "$IMYA" "$PL"/paket.tar.* >/dev/null && rm -f "$PL"/paket.tar.*
gh workflow run slaydshou.yml -R $REPO -f tag="$TAG"; sleep 12
RUN=$(gh run list -R $REPO --workflow slaydshou.yml -L1 --json databaseId -q '.[0].databaseId'); echo "прогон $RUN ($TAG) запущен $(date +%H:%M)"
gh run watch "$RUN" -R $REPO --exit-status --interval 30 >/dev/null || { echo "прогон упал: https://github.com/$REPO/actions/runs/$RUN"; exit 2; }
TMP=$(mktemp -d); gh run download "$RUN" -R $REPO -n itog -D "$TMP"
mv "$TMP/itog.mp4" "$PAPKA/$IMYA.mp4"; mv "$TMP/list.jpg" "$PAPKA/$IMYA-лист.jpg"; rm -rf "$TMP"
echo "ГОТОВО: $PAPKA/$IMYA.mp4 ($(date +%H:%M))"
