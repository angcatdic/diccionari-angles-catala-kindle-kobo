"""
pronuncies_kaikki.py — eina de preparació (no és un pas): extreu del kaikki
(Wiktionary), UNA sola vegada, les pronúncies (IPA) de les paraules del nostre
diccionari. Per a la v6 (29/12/2026).

NO DECIDEIX RES. Per a cada paraula + POS + etim del kaikki desa totes les IPA
amb les seves etiquetes (UK, US, Received-Pronunciation, General-American…),
sense repetir-les. Les fa servir després el muntatge per:
  - posar pronúncia a les paraules d'UNA paraula (també amb guionet) que
    Softcatalà no en té (decidit el 19/12);
  - comparar-la amb la de Softcatalà als homògrafs (tear, bow, row, wound…).
Només es guarden les paraules d'una paraula que són al diccionari
(json\\12_amfitrio.json), amb la grafia exacta o en minúscules.

ÚS (des de C:\\dicK):   python scripts\\pronuncies_kaikki.py
ENTRADA: C:\\dicK_v5\\wiktionary\\kaikki.org-dictionary-English.jsonl (2,8 GB; o el
         camí que es doni com a primer argument) · json\\12_amfitrio.json
SORTIDA: wiktionary\\pronuncies_kaikki.json
"""
import json
import re
import sys
import time
from collections import Counter, defaultdict
from pathlib import Path

ARREL = Path(__file__).resolve().parent.parent
KAIKKI = Path(sys.argv[1]) if len(sys.argv) > 1 else \
    ARREL.parent / "dicK_v5" / "wiktionary" / "kaikki.org-dictionary-English.jsonl"
ENTRADA = ARREL / "json" / "12_amfitrio.json"
SORTIDA = ARREL / "wiktionary" / "pronuncies_kaikki.json"
RE_WORD = re.compile(r'^\{"word": "((?:[^"\\]|\\.)*)"')


def paraules_diccionari() -> set:
    blocs = json.loads(ENTRADA.read_text(encoding="utf-8"))
    p = set()
    for b in blocs:
        t = b["eng_text"]
        if b["POS_eng"] == "v":
            t = re.sub(r"^(not )?to ", "", t)
        if " " in t.strip():
            continue                        # només les d'una paraula (també amb guionet)
        p.add(t)
        p.add(t.lower())
    return p


def main():
    for f in (KAIKKI, ENTRADA):
        if not f.exists():
            sys.exit(f"No trobo {f}")
    nostres = paraules_diccionari()
    print(f"{len(nostres)} grafies d'una paraula al diccionari")
    pron = defaultdict(list)                 # "paraula|pos|etim" → [{"ipa", "tags"}]
    pos_vists = Counter()
    n, t0 = 0, time.time()
    with open(KAIKKI, encoding="utf-8") as f:
        for linia in f:
            n += 1
            if n % 200000 == 0:
                print(f"  {n} línies · {len(pron)} paraules amb IPA · {int(time.time() - t0)} s")
            m = RE_WORD.match(linia)
            if m:
                w = json.loads(f'"{m.group(1)}"')
                if w not in nostres and w.lower() not in nostres:
                    continue
            if '"ipa"' not in linia:
                continue
            r = json.loads(linia)
            w = r.get("word", "")
            if r.get("lang_code", "en") != "en" or (w not in nostres and w.lower() not in nostres):
                continue
            clau = f"{w}|{r.get('pos', '')}|{r.get('etymology_number') or 0}"
            pos_vists[r.get("pos", "")] += 1
            for s in r.get("sounds") or []:
                if not s.get("ipa"):
                    continue
                x = {"ipa": s["ipa"], "tags": sorted(set(s.get("tags") or []) | set(s.get("raw_tags") or []))}
                if x not in pron[clau]:
                    pron[clau].append(x)
    SORTIDA.parent.mkdir(exist_ok=True)
    SORTIDA.write_text(json.dumps({"font": str(KAIKKI.name), "pronuncies": pron}, ensure_ascii=False),
                       encoding="utf-8")
    paraules = {k.split("|")[0].lower() for k in pron}
    print(f"{n} línies llegides en {int(time.time() - t0)} s")
    print(f"{len(pron)} paraula+POS+etim amb IPA · {len(paraules)} paraules diferents → {SORTIDA}")
    print("  POS: " + " · ".join(f"{k}: {v}" for k, v in pos_vists.most_common(12)))


if __name__ == "__main__":
    main()
