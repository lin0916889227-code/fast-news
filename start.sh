#!/usr/bin/env bash
# БЫСТРЫЙ СБОРЩИК — одна команда: текст в папке → mp4 рядом с текстом (считает GitHub Actions, аккаунт lin).
#   bash start.sh "<папка темы на D:>" ["<шаблон голоса>"]
# В папке должен лежать ровно один .txt. Результат: <имя текста>.mp4 + лист + озвучка рядом.
set -euo pipefail
export GH_CONFIG_DIR="$HOME/.config/gh-lin"; REPO=lin0916889227-code/fast-news
PAPKA="$1"; SHABLON="${2:-ПЕРЕВОД с ДИПЛОМАТИЧЕСКОГО}"
TXT=$(find "$PAPKA" -maxdepth 1 -name '*.txt' | head -1); [ -n "$TXT" ] || { echo "в папке нет .txt"; exit 1; }
IMYA=$(basename "${TXT%.txt}")
TEKST=$(python3 - "$TXT" <<'PY'
import sys; raw=open(sys.argv[1],'rb').read()
for e in ('utf-8-sig','utf-8','cp1251'):
    try: print(raw.decode(e)); break
    except UnicodeDecodeError: pass
PY
)
gh workflow run sborka.yml -R $REPO -f shablon="$SHABLON" -f tekst="$TEKST"
sleep 12; RUN=$(gh run list -R $REPO --workflow sborka.yml -L1 --json databaseId -q '.[0].databaseId')
echo "прогон $RUN запущен $(date +%H:%M); жду…"
gh run watch "$RUN" -R $REPO --exit-status --interval 30 >/dev/null || { echo "прогон $RUN упал: https://github.com/$REPO/actions/runs/$RUN"; exit 2; }
TMP=$(mktemp -d); gh run download "$RUN" -R $REPO -n itog -D "$TMP"
mv "$TMP/itog.mp4" "$PAPKA/$IMYA.mp4"; mv "$TMP/list.jpg" "$PAPKA/$IMYA-лист.jpg"
mkdir -p "$PAPKA/озвучка"; mv "$TMP/tekst.mp3" "$PAPKA/озвучка/$IMYA.mp3"; mv "$TMP/tekst.srt" "$PAPKA/озвучка/$IMYA.srt"; rm -rf "$TMP"
echo "ГОТОВО: $PAPKA/$IMYA.mp4 ($(date +%H:%M))"
