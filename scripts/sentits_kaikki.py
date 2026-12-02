"""
sentits_kaikki.py — eina de preparació (no és un pas): treu del kaikki l'ORDRE
DELS SENTITS de cada paraula del diccionari, amb les traduccions de cada sentit,
per ordenar les accepcions (el sentit principal primer: bank → «banc», no «biobanc»).

NO DECIDEIX RES. Per a cada paraula + POS + etim (noun, verb, adj, adv), la
llista dels sentits en l'ordre del Wiktionary: la glossa i les traduccions
ca/es/fr/it que el Wiktionary lliga a aquell sentit (les que van dins del sentit
i, si n'hi ha a part, les que porten el camp «sense», aparellades pel text).

ÚS (des de C:\\dicK):   python scripts\\sentits_kaikki.py
ENTRADA: wiktionary\\kaikki.org-dictionary-English.jsonl (2,8 GB) · json\\12_amfitrio.json
SORTIDA: wiktionary\\sentits_kaikki.json
"""
import difflib
import json
import re
import sys
import time
from pathlib import Path

ARREL = Path(__file__).resolve().parent.parent
KAIKKI = ARREL / "wiktionary" / "kaikki.org-dictionary-English.jsonl"
ENTRADA = ARREL / "json" / "12_amfitrio.json"
SORTIDA = ARREL / "wiktionary" / "sentits_kaikki.json"
POS = {"noun", "verb", "adj", "adv"}
LLENGUES = ("ca", "es", "fr", "it")
RE_WORD = re.compile(r'^\{"word": "((?:[^"\\]|\\.)*)"')


def norm(t: str) -> str:
    return re.sub(r"\s+", " ", re.sub(r"[^\w\s]", " ", (t or "").lower())).strip()


def main():
    for f in (KAIKKI, ENTRADA):
        if not f.exists():
            sys.exit(f"No trobo {f}")
    nostres = set()
    for b in json.loads(ENTRADA.read_text(encoding="utf-8")):
        t = re.sub(r"^(not )?to ", "", b["eng_text"]) if b["POS_eng"] == "v" else b["eng_text"]
        nostres.add(t)
        nostres.add(t.lower())
    sortida, n, t0 = {}, 0, time.time()
    with open(KAIKKI, encoding="utf-8") as f:
        for linia in f:
            n += 1
            if n % 200000 == 0:
                print(f"  {n} línies · {len(sortida)} paraules · {int(time.time() - t0)} s")
            m = RE_WORD.match(linia)
            if m and json.loads(f'"{m.group(1)}"') not in nostres and json.loads(f'"{m.group(1)}"').lower() not in nostres:
                continue
            r = json.loads(linia)
            w, pos = r.get("word", ""), r.get("pos")
            if r.get("lang_code", "en") != "en" or pos not in POS or (w not in nostres and w.lower() not in nostres):
                continue
            sentits = []
            for s in r.get("senses", []):
                if s.get("form_of") or s.get("alt_of"):
                    continue
                g = " ".join(s.get("glosses", [])[-1:]) or " ".join(s.get("raw_glosses", [])[-1:])
                if not g:
                    continue
                trad = {l: [] for l in LLENGUES}
                for tr in s.get("translations", []):            # el kaikki d'ara les posa dins el sentit
                    lc = tr.get("lang_code") or tr.get("code")
                    if lc in LLENGUES and tr.get("word") and tr["word"] not in trad[lc] and len(trad[lc]) < 10:
                        trad[lc].append(tr["word"])
                sentits.append({"glossa": g[:200], "tags": [t for t in s.get("tags", []) if t in
                                ("rare", "obsolete", "archaic", "dated", "slang", "informal", "dialectal",
                                 "figuratively", "uncommon", "historical")],
                                "trad": trad})
            if not sentits:
                continue
            glosses_n = [norm(s["glossa"]) for s in sentits]
            sense_ass = []
            for tr in r.get("translations", []):
                lc = tr.get("lang_code") or tr.get("code")
                if lc not in LLENGUES or not tr.get("word"):
                    continue
                sn = norm(tr.get("sense", ""))
                i = -1
                if sn:
                    for k, gn in enumerate(glosses_n):
                        if sn[:40] in gn or gn[:40] in sn:
                            i = k
                            break
                    if i < 0:
                        rat = [(difflib.SequenceMatcher(None, sn, gn).ratio(), k) for k, gn in enumerate(glosses_n)]
                        best = max(rat)
                        if best[0] >= 0.6:
                            i = best[1]
                if i < 0:
                    sense_ass.append((lc, tr["word"]))
                    continue
                if tr["word"] not in sentits[i]["trad"][lc] and len(sentits[i]["trad"][lc]) < 10:
                    sentits[i]["trad"][lc].append(tr["word"])
            e = r.get("etymology_number")
            clau = f"{w}|{pos}|{e if e is not None else ''}"
            prev = sortida.get(clau)
            if prev:
                prev["sentits"] += sentits[:15]
            else:
                sortida[clau] = {"sentits": sentits[:15],
                                 "sense_sentit": {l: [x for lc, x in sense_ass if lc == l][:10] for l in LLENGUES}}
    SORTIDA.write_text(json.dumps({"font": "kaikki.org (Wiktionary, CC-BY-SA): ordre dels sentits i traduccions de cada sentit",
                                   "paraules": sortida}, ensure_ascii=False), encoding="utf-8")
    print(f"{n} línies · {len(sortida)} paraula|POS|etim → {SORTIDA}  ({int(time.time() - t0)} s)")


if __name__ == "__main__":
    main()
