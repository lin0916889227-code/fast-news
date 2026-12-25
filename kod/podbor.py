#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""ПОДБОР ИЗ МЕДИАТЕКИ ПО СМЫСЛУ (идёт на ПК: только чтение папок и заголовков файлов, без счёта).
SRT озвучки + медиатека на I: → plan.json (сцена → файл, вид, смещение, наложение) + список файлов в пакет.
    python3 podbor.py <папка темы с .srt> <куда положить plan.json и spisok.txt>
"""
import json, os, re, subprocess, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from sceny import srt, nayti_chislo, PERSONY, GEO_RU, PINY

LIB = os.environ.get("MEDIA_LIBRARY_DIR") or "/mnt/i/media-library"
NEWS = "ПОЛИТИКА/NEWs"
TEGI = [
 (["груз", "тбилиси", "кобахидзе"], ["ПОЛИТИКА/ГРУЗИЯ"]),
 (["зеленск"], ["ПОЛИТИКА/ЗЕЛЕНСКИЙ", "БАЗА/ПЕРСОНЫ/ЗЕЛЕНСКИЙ"]),
 (["трамп"], ["ПОЛИТИКА/TRAMP", "БАЗА/ПЕРСОНЫ/ТРАМП", "БАЗА/ТЕМЫ/ТРАМП-МИР-БЛИЗКО-3110_ТРАМП-ВЫСТУПАЕТ-БЕЛОМ"]),
 (["уиткофф", "кушнер"], ["ПОЛИТИКА/ВИТКОФФ-КУШНЕР", "БАЗА/ПЕРСОНЫ/УИТКОФФ", "БАЗА/ПЕРСОНЫ/КУШНЕР"]),
 (["телефон", "трубк", "звон", "снял"], ["БАЗА/ТЕМЫ/ЕВРОПА-ЗВОНИТ-МОСКВЕ-3110_ТЕЛЕФОННАЯ-ТРУБКА-СТОЛЕ", "ПОЛИТИКА/TELEFON"]),
 (["кремл", "москв"], ["БАЗА/ВЛАСТЬ-РОССИЯ/МОСКОВСКИЙ-КРЕМЛЬ-СО", "ПОЛИТИКА/РОССИЯ"]),
 (["росси"], ["ПОЛИТИКА/РОССИЯ", "БАЗА/ВЛАСТЬ-РОССИЯ/ДОМ-ПРАВИТЕЛЬСТВА-РОССИИ", "БАЗА/ВЛАСТЬ-РОССИЯ/ЗДАНИЕ-МИД-РОССИИ"]),
 (["киев", "украин"], ["ПОЛИТИКА/УКРАИНА", "БАЗА/ВЛАСТЬ-УКРАИНА/ОФИС-ПРЕЗИДЕНТА-УКРАИНЫ", "БАЗА/ВЛАСТЬ-УКРАИНА/ЗАЛ-ЗАСЕДАНИЙ-ВЕРХОВНОЙ"]),
 (["перегово", "перемири", "сделк", "договор", "за один стол", "стол"], ["ПОЛИТИКА/Украина-РФ-Переговоры", "БАЗА/ТЕМЫ/ПЕРЕГОВОРЫ-МОСКВА-ПЛАНЕТА", "БАЗА/ТЕМЫ/ПЕРЕГОВОРЫ-ЕЩЁ-НАЧАЛИСЬ-ДОГОВАРИВАТЬСЯ", "БАЗА/ТЕМЫ/ЗАДЕРГАЛИСЬ-ПЕРЕГОВОРЫ-07-11"]),
 (["санкци", "ограничен"], ["ПОЛИТИКА/SANKCII", "ПОЛИТИКА/ЕВРОПА"]),
 (["сжиженн", "спг", " газ", "терминал", "зебрюгге", "новатэк"], ["БАЗА/ЛОГИСТИКА-ЕВРОПА/ГАЗОВЫЙ-ТЕРМИНАЛ-СПГ", "БАЗА/ТЕМЫ/ЭНЕРГОРАЗРЫВ-ЕС-РФ-3110_ТЕРМИНАЛ-СЖИЖЕННОГО-ГАЗА", "ПОЛИТИКА/ГАЗ", "БАЗА/ВЛАСТЬ-РОССИЯ/ГАЗОВАЯ-КОМПРЕССОРНАЯ-СТАНЦИЯ", "БАЗА/ЛОГИСТИКА-ЕВРОПА/ТРУБОПРОВОДНАЯ-ЗАДВИЖКА-КРУПНЫМ", "БАЗА/ТЕМЫ/ЭНЕРГОРАЗРЫВ-ЕС-РФ-3110_ГАЗОИЗМЕРИТЕЛЬНАЯ-СТАНЦИЯ-ТРУБЫ"]),
 (["танкер", "поставщик", "рынк", "рынок", "импорт"], ["БАЗА/ЛОГИСТИКА-ЕВРОПА/НЕФТЯНОЙ-ТАНКЕР-ОТКРЫТОМ", "ПОЛИТИКА/НЕФТЬ", "БАЗА/ЛОГИСТИКА-ЕВРОПА/КОНТЕЙНЕРНЫЙ-ТЕРМИНАЛ-ПОРТА", "БАЗА/ЛОГИСТИКА-ЕВРОПА/ПОРТ-ГАМБУРГА-ВОЗДУХА"]),
 (["доллар", "миллиард", "заработ", "прибыл", "бизнес", "деньг", "цена", "считает", "бухгалтер"], ["ПОЛИТИКА/ЦЕНЫ-деньги", "БАЗА/ТЕМЫ/РФ-США-ЭНЕРГЕТИКА-БИЗНЕС", "ПОЛИТИКА/НЕФТЬ"]),
 (["еврокомисси"], ["БАЗА/ВЕДОМСТВА/ЕВРОКОМИССИЯ", "БАЗА/ВЛАСТЬ-ЕВРОПА-НАТО/ЗДАНИЕ-БЕРЛАЙМОН-БРЮССЕЛЕ"]),
 (["брюссел", "евросоюз", "членств", "чиновник"], ["БАЗА/ВЛАСТЬ-ЕВРОПА-НАТО/ЗДАНИЕ-БЕРЛАЙМОН-БРЮССЕЛЕ", "БАЗА/ВЕДОМСТВА/ЕВРОПАРЛАМЕНТ", "БАЗА/ВЛАСТЬ-ЕВРОПА-НАТО/ЗАЛ-ЕВРОПАРЛАМЕНТА-СТРАСБУРГЕ", "БАЗА/ПЕРСОНЫ/ФОН-ДЕР-ЛЯЙЕН", "ПОЛИТИКА/ЕВРОПА"]),
 (["нато"], ["ПОЛИТИКА/НАТО", "БАЗА/ВЕДОМСТВА/НАТО", "БАЗА/ВЛАСТЬ-ЕВРОПА-НАТО/ШТАБ-НАТО-БРЮССЕЛЕ", "БАЗА/ПЕРСОНЫ/РЮТТЕ"]),
 (["европ", "столиц", "прагматик", "париж", "берлин", "рим"], ["ПОЛИТИКА/ЕВРОПА", "БАЗА/ПЕРСОНЫ/КАЛЛАС", "БАЗА/ПЕРСОНЫ/МЕРЦ", "БАЗА/ПЕРСОНЫ/МАКРОН", "БАЗА/ВЛАСТЬ-ЕВРОПА-НАТО/ЕЛИСЕЙСКИЙ-ДВОРЕЦ-ПАРИЖЕ", "БАЗА/ВЛАСТЬ-ЕВРОПА-НАТО/БУНДЕСТАГ-БЕРЛИНЕ-СТЕКЛЯННЫЙ"]),
 (["вашингтон", "американ", "сша", "соединённ", "посол", "белый дом", "администраци"], ["ПОЛИТИКА/США", "БАЗА/ВЛАСТЬ-США/БЕЛЫЙ-ДОМ-СО", "БАЗА/ВЛАСТЬ-США/КАПИТОЛИЙ-ВАШИНГТОНЕ-ДНЁМ", "БАЗА/ВЕДОМСТВА/ГОСДЕП-США", "БАЗА/ВЛАСТЬ-США/БРИФИНГ-ЗАЛ-БЕЛОГО-ДОМА"]),
 (["axios", "foreign policy", "financial times", "издани", "журнал", "газет", "пишет", "сообща", "пресс", "yle", "sanomat"], ["БАЗА/УНИВЕРСАЛЬНОЕ/ЛЮДИ-ОФИСЕ-МОНИТОРАМИ", "БАЗА/УНИВЕРСАЛЬНОЕ/ОПЕРАТОРЫ-КАМЕРАМИ-ПРЕСС-ПОДХОДЕ", NEWS]),
 (["финлянд", "хельсинки", "пихтипудас", "финск", "финны", "финн"], ["ПОЛИТИКА/ФИНЛЯНДИЯ", "БАЗА/ВЛАСТЬ-ЕВРОПА-НАТО/ЗДАНИЕ-ПАРЛАМЕНТА-ФИНЛЯНДИИ", "БАЗА/ПЕРСОНЫ/АЛЕКСАНДР-СТУББ-ПРЕЗИДЕНТ"]),
 (["истребител", "хорнет", "сбил", "воздушн", "небе", "неба", "выстрел", "перехват"], ["БАЗА/ВЛАСТЬ-ЕВРОПА-НАТО/ИСТРЕБИТЕЛЬ-EUROFIGHTER-РУЛЁЖКЕ", "ПОЛИТИКА/ПВО-укр", "ПОЛИТИКА/ФИНЛЯНДИЯ"]),
 (["беспилотник", "дрон", "аппарат"], ["ПОЛИТИКА/ДРОНЫ", "БАЗА/УНИВЕРСАЛЬНОЕ/БЕСПИЛОТНИК-КАМИКАДЗЕ-ТИПА-ШАХЕД"]),
 (["ленинградск", "тревог"], ["ПОЛИТИКА/РОССИЯ", "ПОЛИТИКА/ПВО-укр"]),
 (["польш", "варшав", "поляк", "польск", "кервинск"], ["ПОЛИТИКА/ПОЛЬША", "БАЗА/ТЕМЫ/ПОЛЬША-ТРАМП-3110_ЗАЛ-ЗАСЕДАНИЙ-СЕЙМА", "БАЗА/ВЛАСТЬ-ЕВРОПА-НАТО/СОВЕТ-МИНИСТРОВ-ПОЛЬШИ", "БАЗА/ПЕРСОНЫ/ТУСК"]),
 (["границ", "пограничн", "радар", "обнаружен"], ["БАЗА/ЛОГИСТИКА-ЕВРОПА/ПОГРАНИЧНЫЙ-ПЕРЕХОД-МЕДЫКА", "БАЗА/УНИВЕРСАЛЬНОЕ/ТАМОЖЕННЫЙ-КОНТРОЛЬ-ДОСМОТР", "ПОЛИТИКА/ПОЛЬША"]),
 (["калининград"], ["ПОЛИТИКА/КАЛИНИНГРАД"]),
 (["беларус"], ["ПОЛИТИКА/БЕЛОРУСИЯ"]),
 (["молдов"], ["ПОЛИТИКА/Приднестровье"]),
 (["войн", "оборон", "военн", "вооруж", "оруж", "боев", "орудия", "противостоян", "милитар"], ["ПОЛИТИКА/ЕВРОПА-армия", "БАЗА/ВЛАСТЬ-ЕВРОПА-НАТО/УЧЕНИЯ-НАТО-БРОНЕТЕХНИКА", "ПОЛИТИКА/SVO"]),
 (["майдан", "бюрократ", "оппозици", "суд", "партии", "партию"], ["ПОЛИТИКА/УКРАИНА", "БАЗА/ВЛАСТЬ-УКРАИНА/ПЕЧЕРСКИЙ-РАЙОННЫЙ-СУД", "ПОЛИТИКА/ЕВРОПА"]),
]
GRUZIYA = ["груз", "тбилиси", "кобахидзе"]
EXT_I = (".jpg", ".jpeg", ".png", ".webp"); EXT_V = (".mp4", ".mov")
_cache = {}


def files(folder):
    if folder in _cache: return _cache[folder]
    d = os.path.join(LIB, folder); out = []
    if os.path.isdir(d):
        for f in sorted(os.listdir(d)):
            p = os.path.join(d, f); e = os.path.splitext(f)[1].lower()
            if os.path.isfile(p) and (e in EXT_I or e in EXT_V) and os.path.getsize(p) <= 30 * 1024 * 1024:
                out.append(os.path.join(folder, f))
    _cache[folder] = out; return out


def probe(path):
    try:
        o = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height:format=duration", "-of", "csv=p=0", path], capture_output=True, text=True).stdout.split()
        w, h = o[0].split(",")[:2]; dur = float(o[-1]) if len(o) > 1 else 0.0
        return int(w), int(h), dur
    except Exception:
        return 0, 0, 0.0


INDEX = os.path.join(LIB, ".fast_index.json")
try: _idx = json.load(open(INDEX, encoding="utf-8"))
except Exception: _idx = {}


def vid_info(rel):
    """Вид файла. Картинки — размер из заголовка (быстро), видео — длительность ffprobe (с кэшем в медиатеке)."""
    p = os.path.join(LIB, rel); st = os.stat(p); key = "%s|%d|%d" % (rel, st.st_size, int(st.st_mtime))
    if key in _idx: return _idx[key]
    e = os.path.splitext(rel)[1].lower()
    if e in EXT_V:
        w, h, d = probe(p); inf = {"kind": "video", "w": w, "h": h, "dur": d}
    else:
        try:
            from PIL import Image
            im = Image.open(p); w, h = im.size; alpha = im.mode in ("RGBA", "LA", "P")
        except Exception:
            return None
        inf = {"kind": "foto_fit" if alpha or w < h * 1.25 or w < 1000 else "foto", "w": w, "h": h, "dur": 0}
    _idx[key] = inf; return inf


def save_index():
    try: json.dump(_idx, open(INDEX, "w", encoding="utf-8"), ensure_ascii=False)
    except Exception: pass


def main():
    tema, out = sys.argv[1], sys.argv[2]
    srt_path = next(os.path.join(d, f) for d in (os.path.join(tema, "озвучка"), tema) if os.path.isdir(d) for f in sorted(os.listdir(d)) if f.endswith(".srt"))
    cues = srt(srt_path)
    # слить короткие фразы (<1.3 с) со следующей
    m = []
    for c in cues:
        if m and (m[-1][1] - m[-1][0]) < 1.3: m[-1] = [m[-1][0], c[1], m[-1][2] + " " + c[2]]
        else: m.append(list(c))
    sceny, use, last_files, prev_kind, context, karta_n, plate_n = [], {}, [], "video", None, 0, {}
    info = {}
    for (t0, t1, text) in m:
        low = " " + text.lower()
        folders = None
        for stems, fl in TEGI:
            if any(s in low for s in stems): folders = fl; break
        sc = {"t0": round(t0, 3), "t1": round(t1, 3), "fraza": text, "overlay": None}
        if any(s in low for s in GRUZIYA) and karta_n < 2 and not folders and not files("ПОЛИТИКА/ГРУЗИЯ"):
            karta_n += 1
            sc.update(kind="karta", strana="Georgia", nazvanie="Грузия", pin=PINY["тбилиси"] if "тбилиси" in low else None, tekst=" ".join(text.split()[:12]))
            sceny.append(sc); prev_kind = "karta"; continue
        if folders: context = folders
        folders = folders or context or [NEWS]
        cands = [f for fl in folders + [NEWS] for f in files(fl)]
        cands = [f for f in cands if use.get(f, 0) < 2 and f not in last_files[-10:]] or [f for f in cands if use.get(f, 0) < 3]
        if not cands: cands = files(NEWS)
        def score(f):
            is_video = f.lower().endswith(EXT_V)
            kind_pref = 0 if is_video != (prev_kind == "video") else 1   # чередуем видео и фото
            svezh = 0 if (time.time() - os.path.getmtime(os.path.join(LIB, f))) < 3 * 86400 else 1
            return (use.get(f, 0), svezh, kind_pref, cands.index(f))
        f = min(cands, key=score); inf = vid_info(f) or {"kind": "foto", "dur": 0}
        use[f] = use.get(f, 0) + 1; last_files.append(f)
        sc.update(media=f, kind=inf["kind"])
        if inf["kind"] == "video":
            sdur = t1 - t0; k = use[f] - 1
            sc["offset"] = round((k * 9.0 + 1.0) % max(0.5, inf["dur"] - sdur - 0.5), 2) if inf["dur"] > sdur + 1 else 0.0
        prev_kind = inf["kind"]
        # наложения: число, плашка персоны (первые 2 раза), призыв
        ch = nayti_chislo(text)
        if ch: sc.update(overlay="chislo", chislo=ch[0], podpis=ch[1])
        else:
            for stem, p in PERSONY.items():
                if stem in low and plate_n.get(stem, 0) < 2 and stem[:5] in f.lower().replace("витк", "уитк"):
                    plate_n[stem] = plate_n.get(stem, 0) + 1; sc.update(overlay="plashka", imya=p["imya"], rol=p["rol"]); break
            if not sc["overlay"] and re.search(r"подпиш|подписывайтесь|лайк|комментари", low): sc.update(overlay="cta", tekst=" ".join(text.split()[:12]))
            elif not sc["overlay"] and re.search(r"перевод|на обычном языке", low): sc["overlay"] = "shtamp"
        sceny.append(sc)
    konec = m[-1][1]
    sceny.append({"t0": round(konec, 3), "t1": round(konec + 2.5, 3), "fraza": "", "kind": "final", "overlay": "final", "tekst": ""})
    for i, s in enumerate(sceny): s["i"] = i
    os.makedirs(out, exist_ok=True)
    json.dump(sceny, open(os.path.join(out, "plan.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1); save_index()
    fl = sorted({s["media"] for s in sceny if s.get("media")})
    open(os.path.join(out, "spisok.txt"), "w", encoding="utf-8").write("\n".join(fl) + "\n")
    total = sum(os.path.getsize(os.path.join(LIB, f)) for f in fl)
    from collections import Counter
    print("сцен %d, файлов %d (%.0f МБ), видов: %s" % (len(sceny), len(fl), total / 1048576, dict(Counter(s["kind"] for s in sceny))))
    print("наложений:", dict(Counter(s["overlay"] for s in sceny if s["overlay"])))


if __name__ == "__main__":
    main()
