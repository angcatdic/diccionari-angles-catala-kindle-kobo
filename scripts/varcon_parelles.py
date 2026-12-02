"""
varcon_parelles.py — eina (no és un pas): extreu de VarCon / English Speller
Database les parelles de grafies d'un mateix mot (colour/color, cheque/check…)
i les desa a memoria\\varcon_parelles.json, amb l'avís de copyright.
Només s'executa si es vol renovar la llista.

Font: https://github.com/en-wl/wordlist (data/scowl-pre.txt)
Només els lemes que porten codi de grafia (A americà, B/Z britànic, C canadenc,
D australià); dues formes del mateix grup són la mateixa paraula.

ÚS:  python scripts\\varcon_parelles.py <camí a scowl-pre.txt>
"""
import itertools
import json
import re
import sys
from pathlib import Path

ARREL = Path(__file__).resolve().parent.parent
SORTIDA = ARREL / "memoria" / "varcon_parelles.json"
AVIS = ("Copyright 2000-2026 by Kevin Atkinson. Permission to use, copy, modify, distribute, and sell "
        "any part of the English Speller Database (ESDB, previously known as SCOWLv2), or word lists "
        "created from it, is hereby granted without fee, provided that the above copyright notice "
        "appears in all copies and that both the above copyright notice and this notice appear in "
        "supporting documentation. Kevin Atkinson makes no representations about the suitability of "
        "this database for any purpose. It is provided \"as is\" without express or implied warranty.")
RE_CODIS = re.compile(r"^(?:[ABZCD][.=?v~V@x-]*)(?: [ABZCD][.=?v~V@x-]*)*$")


def main():
    grups, cur = [], []
    with open(sys.argv[1], encoding="utf-8") as f:
        for line in f:
            line = line.rstrip("\n")
            if not line.strip():
                if len(cur) > 1:
                    grups.append(cur)
                cur = []
                continue
            parts = line.split(": ")
            for k, p in enumerate(parts):
                if "<" in p:
                    w = p.split(" <")[0].strip()
                    codis = parts[k - 1].split("]")[-1].strip() if k else ""
                    if w != "-" and RE_CODIS.match(codis):
                        cur.append(w.lower())
                    break
    if len(cur) > 1:
        grups.append(cur)
    par = sorted({tuple(sorted((a, b))) for g in grups for a, b in itertools.combinations(g, 2) if a != b})
    SORTIDA.parent.mkdir(exist_ok=True)
    SORTIDA.write_text(json.dumps({"font": "VarCon / English Speller Database, https://github.com/en-wl/wordlist",
                                   "avis": AVIS, "parelles": par}, ensure_ascii=False, indent=0), encoding="utf-8")
    print(f"{len(grups)} grups · {len(par)} parelles → {SORTIDA}")


if __name__ == "__main__":
    main()
