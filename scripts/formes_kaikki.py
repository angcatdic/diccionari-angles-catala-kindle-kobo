"""
formes_kaikki.py — eina de preparació (no és un pas): extreu del kaikki, UNA
sola vegada, les formes de les paraules del nostre diccionari, per al pas 11.

NO DECIDEIX RES. Per a cada paraula + POS + etim del kaikki (només noun, verb,
adj, adv) desa, de TOTS els registres (els duplicats s'ajunten):
  - forms: totes les formes, amb tags, raw_tags i source (també les de les
    taules de conjugació: hath, doth, wast…), sense treure'n cap;
  - head: el text de la capçalera del Wiktionary («plural cacti or cactuses»);
    cada forma i cada capçalera porta `reg`, el número del registre d'on ve
    (bad té tres registres: el normal, el «not comparable» i el d'argot);
  - comptables: recompte de les etiquetes countable / uncountable / usually /
    plural-only dels sentits;
  - glosses (fins a 8) i traduccions ca/es/fr/it (fins a 8 per llengua), per
    poder triar l'etim quan la nostra entrada no en té (pas 11, cas B);
  - es_forma_de: si TOTS els sentits són «form of» / «alt of» (ran = past of
    run; rin), el registre no és un lema i es desa a part, a `formes_de`.
Només es guarden les paraules que són al nostre diccionari (json\\10_etims.json),
amb la grafia exacta o en minúscules; i, a `formes_de`, les que apunten a una
paraula del diccionari.

ÚS (des de C:\\dicK):   python scripts\\formes_kaikki.py
ENTRADA: wiktionary\\kaikki.org-dictionary-English.jsonl (2,8 GB) · json\\10_etims.json
SORTIDA: wiktionary\\formes_kaikki.json
"""
import json
import re
import sys
import time
from collections import Counter, defaultdict
from pathlib import Path

ARREL = Path(__file__).resolve().parent.parent
KAIKKI = ARREL / "wiktionary" / "kaikki.org-dictionary-English.jsonl"
ENTRADA = ARREL / "json" / "10_etims.json"
SORTIDA = ARREL / "wiktionary" / "formes_kaikki.json"

POS = {"noun", "verb", "adj", "adv"}
ETIQ_COMPTABLE = {"countable", "uncountable", "usually", "plural-only", "singular-only", "in-plural", "plural"}
RE_WORD = re.compile(r'^\{"word": "((?:[^"\\]|\\.)*)"')


def paraules_diccionari() -> set:
    blocs = json.loads(ENTRADA.read_text(encoding="utf-8"))
    p = set()
    for b in blocs:
        t = b["eng_text"]
        if b["POS_eng"] == "v":
            t = re.sub(r"^(not )?to ", "", t)
        p.add(t)
        p.add(t.lower())
    return p


def main():
    for f in (KAIKKI, ENTRADA):
        if not f.exists():
            sys.exit(f"No trobo {f}")
    nostres = paraules_diccionari()
    print(f"{len(nostres)} grafies del diccionari")
    lemes = defaultdict(lambda: {"forms": [], "head": [], "comptables": Counter(), "glosses": [],
                                 "traduccions": defaultdict(list), "registres": 0})
    formes_de = defaultdict(list)
    n, t0 = 0, time.time()
    with open(KAIKKI, encoding="utf-8") as f:
        for linia in f:
            n += 1
            if n % 200000 == 0:
                print(f"  {n} línies · {len(lemes)} lemes · {int(time.time() - t0)} s")
            m = RE_WORD.match(linia)
            if m:
                w = json.loads(f'"{m.group(1)}"')
                rapid = w in nostres or w.lower() in nostres
            else:
                rapid = None                       # "word" no és la primera clau: cal llegir-ho tot
            if rapid is False and '"form_of"' not in linia and '"alt_of"' not in linia:
                continue
            r = json.loads(linia)
            if r.get("lang_code", "en") != "en" or r.get("pos") not in POS:
                continue
            w, pos = r.get("word", ""), r["pos"]
            sentits = r.get("senses", [])
            punters = [s for s in sentits if s.get("form_of") or s.get("alt_of")]
            if sentits and len(punters) == len(sentits):
                for s in punters:
                    for d in s.get("form_of", []) + s.get("alt_of", []):
                        lema = d.get("word", "")
                        if lema in nostres or lema.lower() in nostres:
                            formes_de[f"{w}|{pos}"].append({"lema": lema, "tipus": "form_of" if s.get("form_of") else "alt_of",
                                                           "tags": s.get("tags", []), "glossa": (s.get("glosses") or [""])[0]})
                continue
            if not (w in nostres or w.lower() in nostres):
                continue
            e = r.get("etymology_number")
            L = lemes[f"{w}|{pos}|{e if e is not None else ''}"]
            L["registres"] += 1
            ir = L["registres"]                     # de quin registre ve (els duplicats s'ajunten)
            for fo in r.get("forms", []):
                L["forms"].append({**{k: fo[k] for k in ("form", "tags", "raw_tags", "source") if k in fo}, "reg": ir})
            for h in r.get("head_templates", []):
                if h.get("expansion"):
                    L["head"].append([ir, h["expansion"]])
            for s in sentits:
                for t in s.get("tags", []):
                    if t in ETIQ_COMPTABLE:
                        L["comptables"][t] += 1
                for g in s.get("glosses", [])[:1]:
                    if len(L["glosses"]) < 8 and g not in L["glosses"]:
                        L["glosses"].append(g)
            for tr in r.get("translations", []):
                lc = tr.get("lang_code") or tr.get("code")
                if lc in ("ca", "es", "fr", "it") and tr.get("word") and len(L["traduccions"][lc]) < 8 \
                        and tr["word"] not in L["traduccions"][lc]:
                    L["traduccions"][lc].append(tr["word"])

    sortida = {"font": "kaikki.org-dictionary-English.jsonl (el mateix bolcat que la v4); Wiktionary, CC-BY-SA",
               "lemes": {k: {**v, "comptables": dict(v["comptables"]), "traduccions": dict(v["traduccions"])}
                         for k, v in lemes.items()},
               "formes_de": dict(formes_de)}
    SORTIDA.write_text(json.dumps(sortida, ensure_ascii=False), encoding="utf-8")
    n_formes = sum(len(v["forms"]) for v in lemes.values())
    print(f"{n} línies · {len(lemes)} lemes (paraula|POS|etim) · {n_formes} formes · "
          f"{len(formes_de)} registres «form of» → {SORTIDA}")
    print(f"  {int(time.time() - t0)} s")


if __name__ == "__main__":
    main()
