#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""СЛАЙД-ШОУ ИЗ МЕДИАТЕКИ (облако). work/plan.json + work/lib/<файлы> + tekst.mp3/srt → itog.mp4.
Фото — наезд/панорама на весь кадр; портретные и вырезанные — на подложке «клетка»; видео — кусок со смещением.
Наложения редкие: число, плашка персоны, штамп «перевод», призыв, карта. Субтитр одной строкой.
    python3 slaydshou.py <work>
"""
import json, os, sys
from concurrent.futures import ThreadPoolExecutor
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from PIL import Image, ImageDraw
import kartochki as K
from render import run, ENC, OVL, FON, FON_DUR, MUZ, ROOT

W, H = 1920, 1080
KANAL = os.environ.get("KANAL", "")


def kanal_file(name, default):
    p = os.path.join(ROOT, "media", "kanaly", KANAL, name)
    return p if KANAL and os.path.exists(p) else default


def shtamp(s, im, d):
    x = K.tag(d, 60, 60, "ПЕРЕВОД", fill=K.KR); K.tag(d, x + 12, 60, "С ДИПЛОМАТИЧЕСКОГО", fill=K.SIN)


def card(s, work):
    ov = s.get("overlay")
    if not ov and s.get("kind") != "karta": return None
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    if s.get("kind") == "karta": K.karta(s, im, d)
    elif ov == "chislo": K.chislo(s, im, d)
    elif ov == "plashka": K.plashka(s, im, d)
    elif ov == "shtamp": shtamp(s, im, d)
    elif ov == "cta": K.cta(s, im, d)
    elif ov == "final": K.final(s, im, d)
    p = os.path.join(work, "kart", "%04d.png" % s["i"]); im.save(p); return p


def scena(s, work):
    dur = max(0.4, s["t1"] - s["t0"]); n = int(round(dur * 30)); out = os.path.join(work, "klipy", "%04d.mp4" % s["i"])
    cp = card(s, work); kind = s.get("kind"); src = os.path.join(work, "lib", s["media"]) if s.get("media") else None
    ovl = ("[1:v]" + OVL.replace("[c]", "", 1)) if cp else "[bg]null"
    if kind == "foto":
        z = "1.0+0.12*in/%d" % n
        pan = ["iw/2-(iw/zoom/2)", "ih/2-(ih/zoom/2)"] if s["i"] % 2 else ["(iw-iw/zoom)*in/%d" % n, "ih/2-(ih/zoom/2)"]
        vf = "[0:v]scale=2400:1350:force_original_aspect_ratio=increase,crop=2400:1350,zoompan=z='%s':x='%s':y='%s':d=1:s=1920x1080:fps=30[bg];%s" % (z, pan[0], pan[1], ovl)
        cmd = ["ffmpeg", "-y", "-loop", "1", "-framerate", "30", "-t", "%.3f" % dur, "-i", src] + (["-loop", "1", "-framerate", "30", "-t", "%.3f" % dur, "-i", cp] if cp else []) + ["-filter_complex", vf, "-t", "%.3f" % dur] + ENC + [out]
    elif kind == "foto_fit":
        off = (s["i"] * 7.31) % max(1.0, FON_DUR - dur - 1)
        vf = ("[0:v]scale=1920:1080,fps=30[f];[1:v]format=rgba,scale=-2:1000:flags=lanczos[p];"
              "[f][p]overlay=x='(W-w)/2+25*sin(t/2)':y='(H-h)/2':format=auto[bg];%s" % ovl.replace("[1:v]", "[2:v]"))
        cmd = ["ffmpeg", "-y", "-ss", "%.2f" % off, "-t", "%.3f" % dur, "-i", FON, "-loop", "1", "-framerate", "30", "-t", "%.3f" % dur, "-i", src] + (["-loop", "1", "-framerate", "30", "-t", "%.3f" % dur, "-i", cp] if cp else []) + ["-filter_complex", vf, "-t", "%.3f" % dur] + ENC + [out]
    elif kind == "video":
        vf = "[0:v]scale=1920:1080:force_original_aspect_ratio=increase,crop=1920:1080,fps=30,setsar=1[bg];%s" % ovl
        cmd = ["ffmpeg", "-y", "-ss", "%.2f" % s.get("offset", 0.0), "-t", "%.3f" % dur, "-i", src] + (["-loop", "1", "-framerate", "30", "-t", "%.3f" % dur, "-i", cp] if cp else []) + ["-filter_complex", vf, "-t", "%.3f" % dur] + ENC + [out]
    else:   # karta / final — карточка на подложке
        off = (s["i"] * 7.31) % max(1.0, FON_DUR - dur - 1)
        vf = "[0:v]scale=1920:1080,fps=30[bg];" + ovl
        cmd = ["ffmpeg", "-y", "-ss", "%.2f" % off, "-t", "%.3f" % dur, "-i", FON, "-loop", "1", "-framerate", "30", "-t", "%.3f" % dur, "-i", cp, "-filter_complex", vf, "-t", "%.3f" % dur] + ENC + [out]
    try:
        run(cmd)
    except SystemExit as e:   # битый файл медиатеки — не валим прогон, подставляем подложку
        print("сцена %d: %s — подложка" % (s["i"], str(e)[-200:]))
        off = (s["i"] * 7.31) % max(1.0, FON_DUR - dur - 1)
        run(["ffmpeg", "-y", "-ss", "%.2f" % off, "-t", "%.3f" % dur, "-i", FON, "-vf", "scale=1920:1080,fps=30", "-t", "%.3f" % dur] + ENC + [out])
    return out


def main():
    work = sys.argv[1]; plan = json.load(open(os.path.join(work, "plan.json"), encoding="utf-8"))
    for d in ("klipy", "kart"): os.makedirs(os.path.join(work, d), exist_ok=True)
    with ThreadPoolExecutor(4) as ex: files = list(ex.map(lambda s: scena(s, work), plan))
    lst = os.path.join(work, "spisok_klipov.txt")
    open(lst, "w").write("".join("file '%s'\n" % os.path.abspath(f) for f in files))
    telo = os.path.join(work, "telo.mp4"); run(["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", lst, "-c", "copy", telo])
    total = plan[-1]["t1"]; srt = os.path.join(work, "tekst.srt"); mp3 = os.path.join(work, "tekst.mp3")
    style = "FontName=Arimo,FontSize=13,Bold=1,Outline=2,Shadow=1,MarginV=30,PrimaryColour=&H00FFFFFF&,OutlineColour=&H00000000&"
    fc = ("[2:a]volume=0.054[m];[1:a]apad,volume=1.1[g];[g][m]amix=inputs=2:duration=first:dropout_transition=0,volume=1.6[a];"   # его слово 25.12: музыка 60%, голос 110% от v3
          "[0:v]subtitles='%s':fontsdir='%s':force_style='%s'[vs];[3:v]scale=230:-1[lg];[vs][lg]overlay=W-w-24:H-h-20[v]" % (srt, os.path.join(ROOT, "fonts"), style))
    run(["ffmpeg", "-y", "-i", telo, "-i", mp3, "-stream_loop", "-1", "-i", kanal_file("muzyka.mp3", MUZ), "-i", kanal_file("logo.png", os.path.join(ROOT, "media", "logo_ugol.png")), "-filter_complex", fc, "-map", "[v]", "-map", "[a]",
         "-t", "%.3f" % total, "-c:v", "libx264", "-preset", "veryfast", "-crf", "19", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k",
         "-movflags", "+faststart", os.path.join(work, "itog.mp4")])
    for k, sec in enumerate((20, 150, 400)):   # кадры из ГОТОВОГО файла — проверить субтитр и логотип глазами
        run(["ffmpeg", "-y", "-ss", str(sec), "-i", os.path.join(work, "itog.mp4"), "-frames:v", "1", os.path.join(work, "kadr%d.jpg" % k)])
    # контактный лист из реальных кадров (середина каждой сцены)
    th = []
    for s in plan:
        p = os.path.join(work, "kart", "t%04d.jpg" % s["i"])
        run(["ffmpeg", "-y", "-ss", "%.2f" % ((s["t1"] - s["t0"]) / 2), "-i", os.path.join(work, "klipy", "%04d.mp4" % s["i"]), "-frames:v", "1", "-vf", "scale=320:180", p])
        im = Image.open(p).convert("RGB"); ImageDraw.Draw(im).text((6, 4), "%d %.0fs %s" % (s["i"], s["t0"], s.get("kind", "")), fill=(0, 255, 0)); th.append(im)
    cols = 6; rows = (len(th) + cols - 1) // cols; sheet = Image.new("RGB", (cols * 324, rows * 184))
    for k, t in enumerate(th): sheet.paste(t, ((k % cols) * 324, (k // cols) * 184))
    sheet.save(os.path.join(work, "list.jpg"), quality=80)
    print("итог: %.1f с, сцен %d" % (total, len(plan)))


if __name__ == "__main__":
    main()
