"""
diagnostic_kaikki.py — eina (no és un pas): treu del kaikki els registres
sencers d'unes quantes paraules difícils, per veure EXACTAMENT on i com hi ha
les formes (plurals, conjugacions, comparatius) abans d'escriure l'extracció.

No decideix res i no canvia res: només llegeix el kaikki i desa un fitxer petit.
Per a cada registre es guarda: word, pos, etymology_number, forms, head_templates,
inflection_templates i, de cada sentit, només glosses, tags, raw_tags i form_of
(les traduccions i els exemples es treuen perquè no ocupin).

ÚS (des de C:\\dicK):   python scripts\\diagnostic_kaikki.py
ENTRADA: wiktionary\\kaikki.org-dictionary-English.jsonl  (2,8 GB; trigarà uns minuts)
SORTIDA: wiktionary\\diagnostic_kaikki.json
"""
import json
import sys
import time
from pathlib import Path

ARREL = Path(__file__).resolve().parent.parent
KAIKKI = ARREL / "wiktionary" / "kaikki.org-dictionary-English.jsonl"
SORTIDA = ARREL / "wiktionary" / "diagnostic_kaikki.json"

PARAULES = [
    # noms: irregulars, llatins i grecs, invariables, compostos
    "foot", "feet", "child", "man", "woman", "ox", "mouse", "louse", "die", "dice",
    "hippopotamus", "octopus", "cactus", "focus", "analysis", "index", "appendix",
    "criterion", "datum", "data", "sheep", "fish", "deer", "series", "means", "news",
    "scissors", "pants", "people", "goods", "cloth", "brother", "knife", "roof",
    "potato", "hero", "bus", "cat", "attorney general", "passer-by", "mother-in-law",
    # incomptables
    "information", "advice", "furniture", "water", "coffee", "sand",
    # verbs: irregulars, dobles, frasals, ortografia
    "run", "ran", "go", "be", "have", "do", "get", "bear", "hang", "light", "lie",
    "lay", "dive", "dream", "learn", "spell", "burn", "prove", "mow", "sew",
    "carry", "stop", "picnic", "panic", "travel", "give up", "look after",
    # adjectius i adverbis
    "good", "better", "bad", "far", "little", "big", "quick", "fast", "well",
    "beautiful", "happy", "clever", "fun",
]
CLAUS_SENTIT = ("glosses", "tags", "raw_tags", "form_of", "alt_of")


def main():
    if not KAIKKI.exists():
        sys.exit(f"No trobo {KAIKKI}")
    objectius = set(PARAULES)
    marques = {f'"word": "{p}"' for p in objectius}
    trobats, n, t0 = [], 0, time.time()
    with open(KAIKKI, encoding="utf-8") as f:
        for linia in f:
            n += 1
            if n % 200000 == 0:
                print(f"  {n} línies · {len(trobats)} registres · {int(time.time() - t0)} s")
            if not any(m in linia for m in marques):
                continue
            r = json.loads(linia)
            if r.get("word") not in objectius or r.get("lang_code", "en") != "en":
                continue
            trobats.append({
                "word": r.get("word"), "pos": r.get("pos"),
                "etymology_number": r.get("etymology_number"),
                "forms": r.get("forms", []),
                "head_templates": r.get("head_templates", []),
                "inflection_templates": r.get("inflection_templates", []),
                "senses": [{k: s[k] for k in CLAUS_SENTIT if k in s} for s in r.get("senses", [])],
            })
    SORTIDA.write_text(json.dumps(trobats, ensure_ascii=False, indent=1), encoding="utf-8")
    falten = sorted(objectius - {r["word"] for r in trobats})
    print(f"{n} línies llegides · {len(trobats)} registres de {len(objectius) - len(falten)} paraules → {SORTIDA}")
    if falten:
        print(f"  no trobades: {', '.join(falten)}")
    print(f"  {int(time.time() - t0)} s")


if __name__ == "__main__":
    main()
