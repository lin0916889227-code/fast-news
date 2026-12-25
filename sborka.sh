#!/usr/bin/env bash
# БЫСТРЫЙ СБОРЩИК — ОДНА КОМАНДА: текст в папке → озвучка (облако) → подбор из медиатеки (ПК, только чтение) → слайд-шоу (облако) → mp4 рядом.
#   bash sborka.sh "<папка темы на D:>" ["<шаблон голоса>"]
# В папке ровно один .txt. Итог: <имя>.mp4 + <имя>-лист.jpg; озвучка в подпапке «озвучка». Любая ошибка печатает «УПАЛ: <шаг>».
set -euo pipefail
export GH_CONFIG_DIR="$HOME/.config/gh-lin"; REPO=lin0916889227-code/fast-news; LIB="${MEDIA_LIBRARY_DIR:-/mnt/i/media-library}"
K="$(cd "$(dirname "$0")" && pwd)/kod"; PAPKA="$1"; SHAG="старт"
KANAL=$(python3 -c 'import sys,re; m=re.search(r"/НОВОСТИ/([^/]+)/", sys.argv[1]); print(m.group(1) if m else "")' "$PAPKA/")
GOLOS=$(python3 -c 'import json,sys; print(json.load(open(sys.argv[1],encoding="utf-8")).get(sys.argv[2],{}).get("golos",""))' "$K/../kanaly.json" "$KANAL")
SHABLON="${2:-${GOLOS:-ПЕРЕВОД с ДИПЛОМАТИЧЕСКОГО}}"; echo "канал: ${KANAL:-?}, голос: $SHABLON"
trap 'echo "[$(date +%H:%M)] УПАЛ: $SHAG"' ERR
T0=$(date +%s); t() { echo "[$(date +%H:%M)] $1 ($(( ($(date +%s)-T0)/60 )) мин)"; }
TXT=$(find "$PAPKA" -maxdepth 1 -name '*.txt' | head -1); [ -n "$TXT" ] || { echo "УПАЛ: в папке нет .txt"; exit 1; }
IMYA=$(basename "${TXT%.txt}"); OZV="$PAPKA/озвучка"; PL="$PAPKA/_plan"; mkdir -p "$OZV" "$PL"
zhdat() { gh run watch "$1" -R $REPO --exit-status --interval 20 >/dev/null; }
posledniy() { sleep 12; gh run list -R $REPO --workflow "$1" -L1 --json databaseId -q '.[0].databaseId'; }

if [ ! -s "$OZV/$IMYA.srt" ]; then
  SHAG="озвучка"; t "озвучка: отправка текста"
  TEKST=$(python3 -c 'import sys;raw=open(sys.argv[1],"rb").read()
for e in ("utf-8-sig","utf-8","cp1251"):
    try: print(raw.decode(e)); break
    except UnicodeDecodeError: pass' "$TXT")
  gh workflow run ozvuchka.yml -R $REPO -f shablon="$SHABLON" -f tekst="$TEKST"; RUN=$(posledniy ozvuchka.yml); zhdat "$RUN"
  rm -rf "$PL/_ozv"; gh run download "$RUN" -R $REPO -n ozvuchka -D "$PL/_ozv"; mv -f "$PL/_ozv/tekst.mp3" "$OZV/$IMYA.mp3"; mv -f "$PL/_ozv/tekst.srt" "$OZV/$IMYA.srt"; rm -rf "$PL/_ozv"
  t "озвучка готова"
else t "озвучка уже есть, пропускаю"; fi

SHAG="папки «на сегодня»"; python3 "$K/segodnya.py"
SHAG="подбор из медиатеки"; python3 "$K/podbor.py" "$PAPKA" "$PL"; t "подбор готов"
SHAG="пакет"; cp "$OZV/$IMYA.mp3" "$PL/tekst.mp3"; cp "$OZV/$IMYA.srt" "$PL/tekst.srt"
( cd "$PL" && rm -f paket.tar* && tar cf paket.tar plan.json tekst.mp3 tekst.srt && tar rf paket.tar -C "$LIB" --transform 's|^|lib/|' -T spisok.txt && split -b 1900m -d paket.tar paket.tar. && rm paket.tar )
SHAG="выгрузка"; TAG="t$(date +%m%d-%H%M%S)"; gh release create "$TAG" -R $REPO --notes "$IMYA" "$PL"/paket.tar.* >/dev/null; rm -f "$PL"/paket.tar.*; t "пакет выгружен ($TAG)"
SHAG="рендер"; gh workflow run slaydshou.yml -R $REPO -f tag="$TAG" -f kanal="$KANAL"; RUN=$(posledniy slaydshou.yml); echo "прогон https://github.com/$REPO/actions/runs/$RUN"; zhdat "$RUN"
SHAG="скачивание"; TMP="$PL/_itog"; rm -rf "$TMP"; gh run download "$RUN" -R $REPO -n itog -D "$TMP"
mv -f "$TMP/itog.mp4" "$PAPKA/$IMYA.mp4"; mv -f "$TMP/list.jpg" "$PAPKA/$IMYA-лист.jpg"; mkdir -p "$PAPKA/проверка"; mv -f "$TMP"/kadr*.jpg "$PAPKA/проверка/" 2>/dev/null || true; rm -rf "$PL"
gh release delete "$TAG" -R $REPO -y --cleanup-tag >/dev/null 2>&1 || true
t "ГОТОВО: $PAPKA/$IMYA.mp4"
