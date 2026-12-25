#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""КАРТОЧКИ КОДОМ (PIL). sceny.json → work/kart/NNNN.png (1920x1080 RGBA, фон прозрачный —
под ним живой фон-видео канала) + контактный лист work/list.jpg.
    python3 kartochki.py <work>
"""
import json, math, os, sys
from PIL import Image, ImageDraw, ImageFont, ImageFilter

W, H = 1920, 1080
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MONT, ARIMO, TINOS, OSW, RC = "Montserrat-Bold.ttf", "Arimo-Bold.ttf", "Tinos-Bold.ttf", "Oswald-Bold.ttf", "RobotoCondensed-Bold.ttf"
ZH = (255, 204, 0, 255); BEL = (255, 255, 255, 255); SER = (200, 206, 220, 255)
TEMN = (10, 16, 30, 225); KR = (214, 40, 40, 255); SIN = (30, 60, 120, 255)
NIZ = 850   # ниже — зона субтитров, туда не лезем
_fc = {}


def F(name, size):
    k = (name, size)
    if k not in _fc: _fc[k] = ImageFont.truetype(os.path.join(ROOT, "fonts", name), size)
    return _fc[k]


def wrap(d, text, font, maxw):
    lines, cur = [], ""
    for w in text.split():
        t = (cur + " " + w).strip()
        if not cur or d.textlength(t, font=font) <= maxw: cur = t
        else: lines.append(cur); cur = w
    if cur: lines.append(cur)
    return lines


def fit(d, text, fname, maxw, maxh, start, minsize=34):
    size = start
    while size >= minsize:
        f = F(fname, size); lines = wrap(d, text, f, maxw); lh = int(size * 1.16)
        if len(lines) * lh <= maxh and all(d.textlength(l, font=f) <= maxw for l in lines): return f, lines, lh
        size -= 4
    f = F(fname, minsize); return f, wrap(d, text, f, maxw), int(minsize * 1.16)


def panel(im, box, fill=TEMN, r=28, shadow=True):
    x0, y0, x1, y1 = box
    if shadow:
        sh = Image.new("RGBA", im.size, (0, 0, 0, 0)); ImageDraw.Draw(sh).rounded_rectangle((x0 + 10, y0 + 14, x1 + 10, y1 + 14), r, fill=(0, 0, 0, 150))
        im.alpha_composite(sh.filter(ImageFilter.GaussianBlur(14)))
    ImageDraw.Draw(im).rounded_rectangle(box, r, fill=fill)


def text_lines(d, lines, x, y, f, lh, color=BEL, accent=None, align="left", maxw=None):
    for l in lines:
        cx = x if align == "left" else x + (maxw - d.textlength(l, font=f)) / 2
        for w in l.split(" "):
            col = ZH if accent and w.strip(",.!?:;«»").lower() == accent else color
            d.text((cx, y), w, font=f, fill=col); cx += d.textlength(w + " ", font=f)
        y += lh
    return y


def akcent(text):
    ws = [w.strip(",.!?:;«»…").lower() for w in text.split()]
    ws = [w for w in ws if len(w) >= 6]
    return max(ws, key=len) if ws else None


def tag(d, x, y, txt, fill=KR, fnt=None):
    f = fnt or F(OSW, 34); tw = d.textlength(txt, font=f)
    d.rounded_rectangle((x, y, x + tw + 40, y + 54), 10, fill=fill); d.text((x + 20, y + 6), txt, font=f, fill=BEL)
    return x + tw + 40


def paste_cut(im, path, box_h, right=True):
    if not path or not os.path.exists(os.path.join(ROOT, path)): return
    c = Image.open(os.path.join(ROOT, path)).convert("RGBA")
    k = box_h / c.height; c = c.resize((int(c.width * k), box_h), Image.LANCZOS)
    sh = Image.new("RGBA", im.size, (0, 0, 0, 0)); x = W - c.width - 120 if right else 120; y = NIZ - box_h
    sh.alpha_composite(Image.new("RGBA", c.size, (0, 0, 0, 140)), (x + 12, y + 12)); im.alpha_composite(sh.filter(ImageFilter.GaussianBlur(16)))
    im.alpha_composite(c, (x, y))


# ---------- виды карточек ----------
def tezis(s, im, d):
    var = s.get("var", 0); t = s["tekst"]; acc = akcent(t)
    if var == 0:
        f, lines, lh = fit(d, t, MONT, 1300, 520, 92)
        h = len(lines) * lh + 80; y0 = max(120, (NIZ - h) // 2)
        panel(im, (120, y0, 160 + 1300 + 80, y0 + h)); d.rectangle((120, y0, 134, y0 + h), fill=ZH)
        text_lines(d, lines, 200, y0 + 36, f, lh, accent=acc)
    elif var == 1:
        f, lines, lh = fit(d, t, RC, 1500, 480, 100)
        h = len(lines) * lh + 90; y0 = max(120, (NIZ - h) // 2)
        panel(im, (210, y0, 1710, y0 + h), fill=(255, 255, 255, 235))
        text_lines(d, lines, 210, y0 + 40, f, lh, color=(15, 20, 35, 255), accent=acc, align="center", maxw=1500)
        d.rectangle((210, y0 + h - 12, 1710, y0 + h), fill=KR)
    else:
        f, lines, lh = fit(d, t, OSW, 1200, 360, 96)
        h = len(lines) * lh + 70; y0 = NIZ - h - 30
        panel(im, (600, y0, 1860, y0 + h), fill=(214, 40, 40, 235))
        text_lines(d, lines, 640, y0 + 30, f, lh, color=BEL)


def chislo(s, im, d):
    panel(im, (100, 150, 1180, NIZ - 20))
    d.rectangle((100, 150, 1180, 166), fill=ZH)
    f = F(MONT, 230); num = s["chislo"]
    while d.textlength(num, font=f) > 1000 and f.size > 90: f = F(MONT, f.size - 10)
    d.text((150, 230), num, font=f, fill=ZH)
    f2, lines, lh = fit(d, s["podpis"], ARIMO, 980, 280, 56)
    text_lines(d, lines, 150, 230 + f.size + 60, f2, lh, color=BEL)


def istochnik(s, im, d):
    panel(im, (160, 130, 1760, NIZ - 20), fill=(245, 243, 236, 240))
    x = tag(d, 200, 170, s["istochnik"].upper(), fill=(15, 20, 35, 255))
    d.text((x + 24, 178), "ИСТОЧНИК", font=F(OSW, 30), fill=(120, 120, 120, 255))
    f, lines, lh = fit(d, "«" + s["tekst"] + "»", TINOS, 1480, 520, 74)
    text_lines(d, lines, 200, 260, f, lh, color=(15, 20, 35, 255))


def citata(s, im, d):
    cut = s.get("cut"); right = 1180 if cut else 1760
    panel(im, (120, 150, right, NIZ - 20))
    d.text((150, 120), "«", font=F(TINOS, 260), fill=ZH)
    f, lines, lh = fit(d, s["tekst"], TINOS, right - 120 - 220, 440, 72)
    y = text_lines(d, lines, 300, 230, f, lh)
    if s.get("imya"):
        d.rectangle((300, y + 30, 420, y + 36), fill=ZH)
        d.text((300, y + 50), s["imya"], font=F(OSW, 48), fill=ZH)
        d.text((300, y + 110), s["rol"], font=F(ARIMO, 34), fill=SER)
    paste_cut(im, cut, 620)


def dosye(s, im, d):
    cut = s.get("cut")
    panel(im, (120, 200, 1300, NIZ - 60))
    tag(d, 160, 240, "КТО ЭТО")
    f, lines, lh = fit(d, s["imya"], MONT, 1080, 240, 110)
    y = text_lines(d, lines, 160, 320, f, lh, color=ZH)
    f2, l2, lh2 = fit(d, s["rol"], ARIMO, 1080, 160, 56)
    text_lines(d, l2, 160, y + 20, f2, lh2)
    paste_cut(im, cut, 600)


def plashka(s, im, d):
    """Нижняя треть под фото/клип персоны: имя и роль."""
    f = F(OSW, 60); tw = max(d.textlength(s["imya"], font=f), d.textlength(s["rol"], font=F(ARIMO, 36))) + 90
    y0 = NIZ - 160
    panel(im, (120, y0, 120 + tw, y0 + 150)); d.rectangle((120, y0, 134, y0 + 150), fill=ZH)
    d.text((170, y0 + 22), s["imya"], font=f, fill=BEL); d.text((170, y0 + 96), s["rol"], font=F(ARIMO, 36), fill=SER)


def perevod(s, im, d):
    panel(im, (140, 160, 1780, NIZ - 20), fill=(15, 20, 35, 240))
    x = tag(d, 180, 200, "ПЕРЕВОД", fill=KR); tag(d, x + 16, 200, "С ДИПЛОМАТИЧЕСКОГО", fill=SIN)
    f, lines, lh = fit(d, s["tekst"], MONT, 1480, 480, 84)
    text_lines(d, lines, 180, 300, f, lh, accent=akcent(s["tekst"]))


def cta(s, im, d):
    logo = os.path.join(ROOT, "media", "logo.png")
    if os.path.exists(logo):
        l = Image.open(logo).convert("RGBA"); l = l.resize((W, H), Image.LANCZOS)
        bbox = l.getbbox()
        if bbox:
            l = l.crop(bbox); k = min(900 / l.width, 420 / l.height); l = l.resize((int(l.width * k), int(l.height * k)), Image.LANCZOS)
            im.alpha_composite(l, ((W - l.width) // 2, 120))
    panel(im, (360, 600, 1560, NIZ - 20), fill=KR)
    f, lines, lh = fit(d, s["tekst"], OSW, 1120, 200, 64)
    text_lines(d, lines, 360, 630, f, lh, align="center", maxw=1200)


def final(s, im, d):
    cta({"tekst": "Подпишитесь, чтобы не пропустить следующий перевод"}, im, d)


# ---------- карта ----------
_geo = None
LON0, LON1, LAT0, LAT1 = -12.0, 62.0, 34.0, 72.0
EU = {"Austria", "Belgium", "Bulgaria", "Croatia", "Cyprus", "Czech Republic", "Denmark", "Estonia", "Finland", "France", "Germany",
      "Greece", "Hungary", "Ireland", "Italy", "Latvia", "Lithuania", "Luxembourg", "Malta", "Netherlands", "Poland", "Portugal",
      "Romania", "Slovakia", "Slovenia", "Spain", "Sweden"}


def merc(lat): return math.log(math.tan(math.pi / 4 + math.radians(lat) / 2))


def proj(lon, lat, S):
    x = (lon - LON0) / (LON1 - LON0) * W * S
    y = (merc(LAT1) - merc(lat)) / (merc(LAT1) - merc(LAT0)) * H * S
    return x, y


def karta(s, im, d):
    global _geo
    if _geo is None:
        _geo = json.load(open(os.path.join(ROOT, "media", "strany.geo.json"), encoding="utf-8"))
    S = 2
    big = Image.new("RGBA", (W * S, H * S), (12, 20, 38, 255)); bd = ImageDraw.Draw(big)
    hi = EU if s["strana"] == "EU" else {s["strana"]}
    for ft in _geo["features"]:
        name = ft["properties"].get("name"); g = ft["geometry"]
        polys = g["coordinates"] if g["type"] == "Polygon" else [p for mp in g["coordinates"] for p in mp]
        fill = (255, 204, 0, 255) if name in hi else (40, 52, 80, 255)
        for ring in polys:
            pts = [proj(x, y, S) for x, y in ring]
            if len(pts) > 2: bd.polygon(pts, fill=fill, outline=(90, 104, 140, 255), width=2)
    big = big.resize((W, H), Image.LANCZOS)
    im.alpha_composite(big)
    if s.get("pin"):
        nm, lon, lat = s["pin"]; x, y = proj(lon, lat, 1)
        d.ellipse((x - 26, y - 26, x + 26, y + 26), fill=(214, 40, 40, 120)); d.ellipse((x - 11, y - 11, x + 11, y + 11), fill=KR, outline=BEL, width=3)
        f = F(OSW, 44); tw = d.textlength(nm, font=f)
        d.rounded_rectangle((x + 30, y - 32, x + 30 + tw + 30, y + 30), 8, fill=TEMN); d.text((x + 45, y - 28), nm, font=f, fill=BEL)
    tag(d, 120, 120, s["nazvanie"].upper(), fill=KR, fnt=F(OSW, 56)) if False else None
    f = F(MONT, 96); d.rounded_rectangle((100, 100, 140 + d.textlength(s["nazvanie"].upper(), font=f), 230), 16, fill=TEMN)
    d.text((120, 108), s["nazvanie"].upper(), font=f, fill=ZH)
    f2, lines, lh = fit(d, s["tekst"], ARIMO, 1000, 220, 48)
    y0 = NIZ - len(lines) * lh - 60
    panel(im, (100, y0, 1180, NIZ - 20)); text_lines(d, lines, 140, y0 + 20, f2, lh)


RIS = {"tezis": tezis, "chislo": chislo, "istochnik": istochnik, "citata": citata, "dosye": dosye, "foto": plashka,
       "klip": plashka, "perevod": perevod, "cta": cta, "final": final, "karta": karta}


def main():
    work = sys.argv[1]; sceny = json.load(open(os.path.join(work, "sceny.json"), encoding="utf-8"))
    out = os.path.join(work, "kart"); os.makedirs(out, exist_ok=True)
    thumbs = []
    for s in sceny:
        im = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
        RIS[s["tip"]](s, im, d)
        im.save(os.path.join(out, "%04d.png" % s["i"]))
        th = Image.new("RGB", (W, H), (30, 30, 30)); th.paste(im, (0, 0), im); th = th.resize((320, 180))
        ImageDraw.Draw(th).text((6, 4), "%d %s %.0fs" % (s["i"], s["tip"], s["t0"]), font=F(ARIMO, 20), fill=(0, 255, 0))
        thumbs.append(th)
    cols = 6; rows = math.ceil(len(thumbs) / cols)
    sheet = Image.new("RGB", (cols * 324, rows * 184), (0, 0, 0))
    for k, t in enumerate(thumbs): sheet.paste(t, ((k % cols) * 324, (k // cols) * 184))
    sheet.save(os.path.join(work, "list.jpg"), quality=80)
    print("карточек: %d" % len(sceny))


if __name__ == "__main__":
    main()
