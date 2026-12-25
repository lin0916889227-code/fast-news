#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""ПАПКИ «НА СЕГОДНЯ» (его механизм 25.12.2026): он кладёт свежие портреты/кадры в ПОЛИТИКА/1-NA SEGODNIA (или 2-НА СЕГОДНЯ);
сборщик ПЕРЕД подбором раскладывает их по папкам-тегам по имени файла (грузия (1).jpg → ПОЛИТИКА/ГРУЗИЯ, зеленский2.jpg →
ПОЛИТИКА/ЗЕЛЕНСКИЙ, неизвестное слово → новая папка ПОЛИТИКА/<СЛОВО>), а podbor.py берёт свежие файлы (моложе 3 суток) первыми.
    python3 segodnya.py            # разложить (печатает, что куда)
"""
import os, re, shutil, sys, time

LIB = os.environ.get("MEDIA_LIBRARY_DIR") or "/mnt/i/media-library"
SEGODNYA = ["ПОЛИТИКА/1-NA SEGODNIA", "ПОЛИТИКА/2-НА СЕГОДНЯ"]
KUDA = {"грузи": "ПОЛИТИКА/ГРУЗИЯ", "кобахидзе": "ПОЛИТИКА/ГРУЗИЯ", "тбилиси": "ПОЛИТИКА/ГРУЗИЯ",
        "зеленск": "ПОЛИТИКА/ЗЕЛЕНСКИЙ", "зеля": "ПОЛИТИКА/ЗЕЛЕНСКИЙ", "трамп": "ПОЛИТИКА/TRAMP", "путин": "ПОЛИТИКА/ПУТИН",
        "уиткофф": "ПОЛИТИКА/ВИТКОФФ-КУШНЕР", "виткофф": "ПОЛИТИКА/ВИТКОФФ-КУШНЕР", "кушнер": "ПОЛИТИКА/ВИТКОФФ-КУШНЕР",
        "лавров": "ПОЛИТИКА/ЛАВРОВ", "мерц": "ПОЛИТИКА/МЕРЦ", "макрон": "БАЗА/ПЕРСОНЫ/МАКРОН", "рютте": "БАЗА/ПЕРСОНЫ/РЮТТЕ",
        "польш": "ПОЛИТИКА/ПОЛЬША", "финлянд": "ПОЛИТИКА/ФИНЛЯНДИЯ", "украин": "ПОЛИТИКА/УКРАИНА", "росси": "ПОЛИТИКА/РОССИЯ",
        "европ": "ПОЛИТИКА/ЕВРОПА", "нато": "ПОЛИТИКА/НАТО", "сша": "ПОЛИТИКА/США", "дрон": "ПОЛИТИКА/ДРОНЫ",
        "нефт": "ПОЛИТИКА/НЕФТЬ", "газ": "ПОЛИТИКА/ГАЗ", "санкци": "ПОЛИТИКА/SANKCII"}
EXT = (".jpg", ".jpeg", ".png", ".webp", ".mp4", ".mov")


def slovo(name):
    base = os.path.splitext(name)[0].lower()
    base = re.sub(r"[\(\)\[\]_\-\d]+", " ", base).strip()
    return base.split()[0] if base.split() else ""


def main():
    moved = 0
    for sd in SEGODNYA:
        d = os.path.join(LIB, sd)
        if not os.path.isdir(d): continue
        for f in sorted(os.listdir(d)):
            p = os.path.join(d, f)
            if not os.path.isfile(p) or not f.lower().endswith(EXT): continue
            w = slovo(f); kuda = next((v for k, v in KUDA.items() if w.startswith(k)), None)
            if not kuda:
                if not w: print("пропуск (нет слова в имени):", f); continue
                kuda = "ПОЛИТИКА/" + w.upper()
            dst = os.path.join(LIB, kuda); os.makedirs(dst, exist_ok=True)
            q = os.path.join(dst, f); n = 1
            while os.path.exists(q): q = os.path.join(dst, "%s-%d%s" % (os.path.splitext(f)[0], n, os.path.splitext(f)[1])); n += 1
            shutil.move(p, q); os.utime(q, None)   # свежая метка — podbor возьмёт первыми
            print("%s → %s" % (f, kuda)); moved += 1
    print("разложено: %d" % moved)


if __name__ == "__main__":
    main()
