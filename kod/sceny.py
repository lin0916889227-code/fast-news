#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""СЦЕНЫ ПО ПРАВИЛАМ, БЕЗ НЕЙРОСЕТИ. SRT озвучки → sceny.json.
Первая минута: смена картинки каждые ≤2,5 с; дальше ≤5 с. Каждому отрезку —
вид карточки по словам фразы: персона (фото/клип из базы ≤2 раз), число,
карта (страна ≤1 раз, всего ≤5), источник, цитата, досье, «перевод», призыв,
иначе — тезис с акцентным словом.
    python3 sceny.py <work>   (ждёт work/tekst.srt)
"""
import json, math, os, re, sys

PERSONY = {
    "зеленск":  {"imya": "Владимир Зеленский", "rol": "президент Украины",
                 "media": ["media/persony/zelensky_clip.mp4"], "cut": "media/persony/zelensky_cut.png"},
    "трамп":    {"imya": "Дональд Трамп", "rol": "президент США",
                 "media": ["media/persony/trump_oval.jpg"], "cut": "media/persony/trump_cut.png"},
    "уиткофф":  {"imya": "Стив Уиткофф", "rol": "спецпосланник президента США",
                 "media": ["media/persony/witkoff.jpg"], "cut": None},
    "кушнер":   {"imya": "Джаред Кушнер", "rol": "советник и зять Трампа",
                 "media": ["media/persony/kushner.jpg"], "cut": None},
    "кобахидзе":{"imya": "Ираклий Кобахидзе", "rol": "премьер-министр Грузии", "media": [], "cut": None},
    "кервинск": {"imya": "Марчин Кервинский", "rol": "министр внутренних дел Польши", "media": [], "cut": None},
    "уайт":     {"imya": "Билл Уайт", "rol": "посол США в Бельгии", "media": [], "cut": None},
}
ISTOCHNIKI = {"axios": "Axios", "foreign policy": "Foreign Policy", "financial times": "Financial Times",
              "yle": "Yle", "helsingin sanomat": "Helsingin Sanomat", "еврокомисси": "Еврокомиссия"}
GEO = {"финлянд": "Finland", "хельсинки": "Finland", "пихтипудас": "Finland", "польш": "Poland", "варшав": "Poland",
       "груз": "Georgia", "тбилиси": "Georgia", "бельги": "Belgium", "брюссел": "Belgium", "зебрюгге": "Belgium",
       "калининград": "Russia", "ленинградск": "Russia", "москв": "Russia", "кремл": "Russia", "росси": "Russia",
       "киев": "Ukraine", "украин": "Ukraine", "беларус": "Belarus", "молдов": "Moldova", "европ": "EU"}
GEO_RU = {"Finland": "Финляндия", "Poland": "Польша", "Georgia": "Грузия", "Belgium": "Бельгия", "Russia": "Россия",
          "Ukraine": "Украина", "Belarus": "Беларусь", "Moldova": "Молдова", "EU": "Европейский союз"}
PINY = {"москв": ("Москва", 37.62, 55.75), "кремл": ("Москва", 37.62, 55.75), "киев": ("Киев", 30.52, 50.45),
        "брюссел": ("Брюссель", 4.35, 50.85), "зебрюгге": ("Зебрюгге", 3.20, 51.33), "хельсинки": ("Хельсинки", 24.94, 60.17),
        "пихтипудас": ("Пихтипудас", 25.57, 63.37), "варшав": ("Варшава", 21.01, 52.23), "тбилиси": ("Тбилиси", 44.80, 41.72),
        "калининград": ("Калининград", 20.51, 54.71), "ленинградск": ("Ленинградская область", 31.0, 59.9)}

TOCHNO = {"сто": 100, "ста": 100, "два": 2, "две": 2, "двух": 2, "двум": 2, "двумя": 2, "три": 3, "трёх": 3, "трех": 3, "трём": 3,
          "тремя": 3, "четыре": 4, "четырёх": 4, "четырех": 4, "пять": 5, "пяти": 5, "пятью": 5, "шесть": 6, "шести": 6, "семь": 7,
          "семи": 7, "восемь": 8, "восьми": 8, "девять": 9, "девяти": 9, "десять": 10, "десяти": 10, "один": 1, "одна": 1, "одно": 1,
          "одного": 1, "одной": 1}
CHISLA = [("девятнадцат", 19), ("восемнадцат", 18), ("семнадцат", 17), ("шестнадцат", 16), ("пятнадцат", 15),
          ("четырнадцат", 14), ("тринадцат", 13), ("двенадцат", 12), ("одиннадцат", 11), ("двадцат", 20), ("тридцат", 30),
          ("сорок", 40), ("пятьдесят", 50), ("пятидесят", 50), ("шестьдесят", 60), ("шестидесят", 60), ("семьдесят", 70),
          ("семидесят", 70), ("восемьдесят", 80), ("восьмидесят", 80), ("девяност", 90), ("двести", 200), ("двухсот", 200),
          ("триста", 300), ("трёхсот", 300), ("четыреста", 400), ("четырёхсот", 400), ("пятьсот", 500), ("пятисот", 500),
          ("шестьсот", 600), ("семьсот", 700), ("восемьсот", 800), ("девятьсот", 900)]
MNOZH = {"тысяч": 1000, "миллион": 10**6, "миллиард": 10**9}
EDIN = {"процент": "%", "доллар": "$", "евро": "€", "злотых": "злотых", "лет": "лет", "год": "лет", "месяц": "месяцев",
        "танкер": "танкеров", "стран": "стран", "единиц": ""}


def chislo_slovo(w):
    if w in TOCHNO: return TOCHNO[w]
    for stem, v in CHISLA:
        if w.startswith(stem):
            return v
    return None


def nayti_chislo(text):
    """Первое число словами → (строка для карточки, подпись). None, если нечего показывать."""
    toks = [re.sub(r"[^\wё]", "", t.lower()) for t in text.split()]
    i = 0
    while i < len(toks):
        if chislo_slovo(toks[i]) is None:
            i += 1; continue
        j, cur, total, mult, half = i, 0, 0, None, False
        while j < len(toks):
            t = toks[j]
            if t in ("с",) and j + 1 < len(toks) and toks[j + 1].startswith("половин"):
                half = True; j += 2; continue
            m = [v for k, v in MNOZH.items() if t.startswith(k)]
            if m:
                mult = m[0]; total += (cur or 1) * mult; cur = 0; j += 1; continue
            v = chislo_slovo(t)
            if v is None:
                break
            cur += v; j += 1
        val = total + cur
        if half: val += 0.5 * (mult or 1)
        edin = ""
        for t in toks[j:j + 3]:
            for k, e in EDIN.items():
                if t.startswith(k):
                    edin = e; break
            if edin: break
        if val >= 10 or mult or edin == "%":
            if mult and mult >= 10**9: s = "%g млрд" % (val / 10**9)
            elif mult and mult >= 10**6: s = "%g млн" % (val / 10**6)
            elif mult: s = "%g тыс." % (val / 1000)
            else: s = "%g" % val
            s = s.replace(".", ",")
            if edin == "$": s = "$" + s
            elif edin == "€": s = s + " €"
            elif edin: s = s + " " + edin
            return s, " ".join(text.split()[i:j + 3])
        i = j
    return None


def srt(path):
    raw = open(path, encoding="utf-8-sig").read()
    out = []
    for blk in re.split(r"\n\s*\n", raw.strip()):
        ls = [l for l in blk.splitlines() if l.strip()]
        if len(ls) < 2: continue
        m = re.search(r"(\d+):(\d+):(\d+)[,.](\d+)\s*-->\s*(\d+):(\d+):(\d+)[,.](\d+)", ls[1] if "-->" in ls[1] else ls[0])
        if not m: continue
        a = [int(x) for x in m.groups()]
        t0 = a[0] * 3600 + a[1] * 60 + a[2] + a[3] / 1000.0
        t1 = a[4] * 3600 + a[5] * 60 + a[6] + a[7] / 1000.0
        txt = " ".join(ls[2:] if "-->" in ls[1] else ls[1:])
        out.append([t0, t1, txt])
    for k in range(len(out) - 1):      # без дыр: сцена длится до начала следующей фразы
        out[k][1] = max(out[k][1], out[k + 1][0])
    return out


def kuski(text, n):
    w = text.split()
    if n <= 1: return [text]
    k = math.ceil(len(w) / n)
    return [" ".join(w[i * k:(i + 1) * k]) or w[-1] for i in range(n)]


def korotko(text, maxw=14):
    w = text.split()
    return " ".join(w[:maxw]) + ("…" if len(w) > maxw else "")


def main():
    work = sys.argv[1]
    frazy = srt(os.path.join(work, "tekst.srt"))
    sceny, used, maps_used, geo_used, dosye_used = [], {}, 0, set(), set()
    citata_cut_used = {}
    n_tezis = 0
    for (t0, t1, text) in frazy:
        low = text.lower()
        maxlen = 4.0 if t0 < 60 else 6.0
        n = max(1, math.ceil((t1 - t0) / maxlen))
        fr = kuski(text, n)
        for j in range(n):
            a = t0 + (t1 - t0) * j / n
            b = t0 + (t1 - t0) * (j + 1) / n
            sc = {"t0": round(a, 3), "t1": round(b, 3), "fraza": text, "tekst": korotko(fr[j])}
            tip = None
            if j == 0:
                for stem, p in PERSONY.items():
                    if stem in low:
                        if p["media"] and used.get(stem, 0) < 2:
                            used[stem] = used.get(stem, 0) + 1
                            m = p["media"][used[stem] % len(p["media"]) - 1]
                            tip = "klip" if m.endswith(".mp4") else "foto"
                            sc.update(tip=tip, media=m, imya=p["imya"], rol=p["rol"], var=used[stem])
                        elif stem not in dosye_used and not p["media"]:
                            dosye_used.add(stem)
                            sc.update(tip="dosye", imya=p["imya"], rol=p["rol"], cut=p["cut"])
                            tip = "dosye"
                        break
            if not tip:
                ch = nayti_chislo(fr[j])
                if ch:
                    sc.update(tip="chislo", chislo=ch[0], podpis=korotko(fr[j], 12)); tip = "chislo"
            if not tip and j == 0:
                for k, name in ISTOCHNIKI.items():
                    if k in low:
                        sc.update(tip="istochnik", istochnik=name, tekst=korotko(text, 22)); tip = "istochnik"; break
            if not tip and maps_used < 5:
                for stem, g in GEO.items():
                    if stem in fr[j].lower() and g not in geo_used:
                        geo_used.add(g); maps_used += 1
                        pin = next((PINY[s] for s in PINY if s in fr[j].lower()), None)
                        sc.update(tip="karta", strana=g, nazvanie=GEO_RU[g], pin=pin); tip = "karta"; break
            if not tip and re.search(r"заяви|сказал|по словам|назвал|уверяет|говорит, что|пишет", fr[j].lower()):
                who = next((p for s, p in PERSONY.items() if s in low), None)
                cut = who["cut"] if who and who["cut"] and citata_cut_used.get(who["imya"], 0) < 2 else None
                if cut: citata_cut_used[who["imya"]] = citata_cut_used.get(who["imya"], 0) + 1
                sc.update(tip="citata", tekst=korotko(fr[j], 18), imya=who["imya"] if who else "", rol=who["rol"] if who else "", cut=cut)
                tip = "citata"
            if not tip and re.search(r"перевод|на обычном языке|на дипломатическом", fr[j].lower()):
                sc.update(tip="perevod", tekst=korotko(fr[j], 16)); tip = "perevod"
            if not tip and re.search(r"подпиш|подписывайтесь|лайк|комментари", fr[j].lower()):
                sc.update(tip="cta", tekst=korotko(fr[j], 12)); tip = "cta"
            if not tip:
                sc.update(tip="tezis", var=n_tezis % 3); n_tezis += 1
            sceny.append(sc)
    konec = frazy[-1][1]
    sceny.append({"t0": round(konec, 3), "t1": round(konec + 2.5, 3), "fraza": "", "tekst": "ПЕРЕВОД с ДИПЛОМАТИЧЕСКОГО", "tip": "final"})
    for i, s in enumerate(sceny): s["i"] = i
    json.dump(sceny, open(os.path.join(work, "sceny.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    from collections import Counter
    c = Counter(s["tip"] for s in sceny)
    print("сцен: %d, длина %.1f с; виды: %s" % (len(sceny), sceny[-1]["t1"], dict(c)))


if __name__ == "__main__":
    main()
