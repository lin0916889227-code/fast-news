#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""РЕНДЕР ffmpeg: каждая сцена — живой фон канала (или фото с наездом / клип персоны) +
карточка с выездом и проявлением; склейка без перекодировки; голос + тихая музыка + субтитры снизу.
    python3 render.py <work>
"""
import json, os, subprocess, sys
from concurrent.futures import ThreadPoolExecutor

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FON = os.path.join(ROOT, "media", "fon.mp4"); FON_DUR = 53.0
MUZ = os.path.join(ROOT, "media", "muzyka.mp3")
ENC = ["-r", "30", "-c:v", "libx264", "-preset", "veryfast", "-crf", "19", "-pix_fmt", "yuv420p", "-g", "30", "-an"]
OVL = "[c]format=rgba,fade=in:st=0:d=0.3:alpha=1[cf];[bg][cf]overlay=x='if(lt(t,0.35),-90*(1-t/0.35),0)':y=0:format=auto"


def run(cmd):
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode: raise SystemExit("ffmpeg упал:\n" + " ".join(cmd) + "\n" + r.stderr[-1500:])


def scena(s, work):
    dur = max(0.4, s["t1"] - s["t0"]); n = int(round(dur * 30)); out = os.path.join(work, "klipy", "%04d.mp4" % s["i"])
    card = os.path.join(work, "kart", "%04d.png" % s["i"])
    if s["tip"] == "foto":
        src = os.path.join(ROOT, s["media"]); z = "1.0+0.10*in/%d" % n
        pan = ["iw/2-(iw/zoom/2)", "ih/2-(ih/zoom/2)"] if s.get("var", 1) % 2 else ["(iw-iw/zoom)*in/%d" % n, "ih/2-(ih/zoom/2)"]
        vf = "[0:v]scale=2400:1350:force_original_aspect_ratio=increase,crop=2400:1350,zoompan=z='%s':x='%s':y='%s':d=1:s=1920x1080:fps=30[bg];[1:v]%s" % (z, pan[0], pan[1], OVL.replace("[c]", "", 1))
        cmd = ["ffmpeg", "-y", "-loop", "1", "-framerate", "30", "-t", "%.3f" % dur, "-i", src, "-loop", "1", "-framerate", "30", "-t", "%.3f" % dur, "-i", card, "-filter_complex", vf.replace("[1:v]format", "[1:v]format"), "-t", "%.3f" % dur] + ENC + [out]
    elif s["tip"] == "klip":
        src = os.path.join(ROOT, s["media"])
        vf = "[0:v]scale=1920:1080:force_original_aspect_ratio=increase,crop=1920:1080,fps=30[bg];[1:v]" + OVL.replace("[c]", "", 1)
        cmd = ["ffmpeg", "-y", "-ss", "1.0", "-t", "%.3f" % dur, "-i", src, "-loop", "1", "-framerate", "30", "-t", "%.3f" % dur, "-i", card, "-filter_complex", vf, "-t", "%.3f" % dur] + ENC + [out]
    else:
        off = (s["i"] * 7.31) % max(1.0, FON_DUR - dur - 1)
        vf = "[0:v]scale=1920:1080,fps=30[bg];[1:v]" + OVL.replace("[c]", "", 1)
        cmd = ["ffmpeg", "-y", "-ss", "%.2f" % off, "-t", "%.3f" % dur, "-i", FON, "-loop", "1", "-framerate", "30", "-t", "%.3f" % dur, "-i", card, "-filter_complex", vf, "-t", "%.3f" % dur] + ENC + [out]
    run(cmd); return out


def main():
    work = sys.argv[1]; sceny = json.load(open(os.path.join(work, "sceny.json"), encoding="utf-8"))
    os.makedirs(os.path.join(work, "klipy"), exist_ok=True)
    with ThreadPoolExecutor(3) as ex: files = list(ex.map(lambda s: scena(s, work), sceny))
    lst = os.path.join(work, "spisok.txt")
    open(lst, "w").write("".join("file '%s'\n" % os.path.abspath(f) for f in files))
    telo = os.path.join(work, "telo.mp4")
    run(["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", lst, "-c", "copy", telo])
    total = sceny[-1]["t1"]
    srt = os.path.join(work, "tekst.srt"); mp3 = os.path.join(work, "tekst.mp3")
    style = "FontName=Arimo,FontSize=19,Bold=1,Outline=2,Shadow=1,MarginV=28,PrimaryColour=&H00FFFFFF&,OutlineColour=&H00000000&"
    fc = ("[2:a]volume=0.09[m];[1:a]apad[g];[g][m]amix=inputs=2:duration=first:dropout_transition=0,volume=1.6[a];"
          "[0:v]subtitles='%s':fontsdir='%s':force_style='%s'[v]" % (srt.replace(":", "\\:"), os.path.join(ROOT, "fonts"), style))
    run(["ffmpeg", "-y", "-i", telo, "-i", mp3, "-stream_loop", "-1", "-i", MUZ, "-filter_complex", fc, "-map", "[v]", "-map", "[a]",
         "-t", "%.3f" % total, "-c:v", "libx264", "-preset", "veryfast", "-crf", "19", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k",
         "-movflags", "+faststart", os.path.join(work, "itog.mp4")])
    print("итог: %.1f с" % total)


if __name__ == "__main__":
    main()
