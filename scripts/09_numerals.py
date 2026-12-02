"""
09_numerals.py — PAS 09 de la v5: els numerals
═══════════════════════════════════════════════════════════════════════════════
Només els <e> que tenen algun bloc de POS num o adj (ordinals) escrit amb
xifres, en romà o marcat «after a number» (33, XXXIII, 62nd, k, M). Els altres
<e> amb xifres (200m freestyle, MP3 player, 24/7, els daus) no es toquen.

FORMES (dins l'<e>, només els blocs num/adj):
  - de numeral: xifres (33, 3,200, 10⁹), romans (tag Roman), «after a number»;
  - en paraules de numeral: només paraules de nombre (one… ninety, hundred,
    thousand, million, billion, milliard…, ordinals, a/an/one/and):
    thirty-three, a hundred, eleven hundred, one thousand million;
  - sinònims (una altra paraula: zero ja hi és; nought, nil, deuce, grand,
    thou, twoscore, century, lakh, myriad…) i blocs d'altres POS: NO es toquen.
  - els blocs que ja tenen see de forma curta (pas 07: G → grand) no es toquen.

LEMA (decidit el 29/10, com el MW i l'Oxford): si hi ha la forma nua
(hundred, thousand, million, billion…, és a dir, existeix "a X" o "one X"),
el lema és X i va a la seva lletra (H, T, M…). Si no, la primera forma en
paraules de numeral (thirty-three, one thousand one hundred, sixty-second).

ESCALES (billion, trillion…): els blocs amb remark «short scale» / «long
scale» formen cada un el seu grup, amb el seu lema; les formes de numeral
(1,000,000,000, 10⁹) van a TOTS els lemes de l'<e> (variant_de.altres_ids); les
formes en paraules sense escala (one thousand million) van al primer lema.

Cada forma que no és lema rep `variant_de` = {id del lema, tipus "numeral",
nota = tags i remark (Roman, after a number, colloquial…), altres_ids}.
Sortirà a la línia 3 del lema. Els <e> sense cap forma en paraules de numeral
(U9 | U10, 101, 2D) no es toquen i surten al control.

ÚS (des de C:\\dicK):   python scripts\\09_numerals.py
ENTRADA: json\\08_regions.json
SORTIDA: json\\09_numerals.json · control\\09_numerals.xlsx
"""
from __future__ import annotations

import json
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from esquema import K                    # noqa: E402
from control import Control, ARREL, foto       # noqa: E402

NOM_PAS = "09_numerals"
ENTRADA = ARREL / "json" / "08_regions.json"
SORTIDA = ARREL / "json" / f"{NOM_PAS}.json"

POS_NUM = {"num", "adj"}
RE_DIGIT = re.compile(r"\d")
UNITATS = ("zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen "
           "fifteen sixteen seventeen eighteen nineteen twenty thirty forty fifty sixty seventy "
           "eighty ninety hundred thousand").split()
ORDINALS = ("first second third fourth fifth sixth seventh eighth ninth tenth eleventh twelfth "
            "thirteenth fourteenth fifteenth sixteenth seventeenth eighteenth nineteenth twentieth "
            "thirtieth fortieth fiftieth sixtieth seventieth eightieth ninetieth hundredth "
            "thousandth").split()
PARAULES_NUM = set(UNITATS) | set(ORDINALS) | {"a", "an", "and"}
RE_ILLION = re.compile(r"^[a-z]*(ill?i?on|illiard)(th)?$")   # million, milliard, octilion (sic a l'XML)…
INICIS = ("a ", "an ", "one ")


def es_forma_numeral(b) -> bool:
    return bool(RE_DIGIT.search(b[K.ENG_TEXT])) or "Roman" in b[K.TAGS_ENG] \
        or b[K.REMARK_ENG] == "after a number"


def en_paraules(text: str) -> bool:
    mots = [m for m in re.split(r"[\s\-]+", text.lower()) if m]
    return bool(mots) and all(m in PARAULES_NUM or RE_ILLION.match(m) for m in mots) \
        and not all(m in {"a", "an", "and"} for m in mots)


def escala(b) -> str:
    r = b[K.REMARK_ENG].lower()
    return "curta" if "short scale" in r else "llarga" if "long scale" in r else ""


def nota(b) -> str:
    parts = list(b[K.TAGS_ENG]) + ([b[K.REMARK_ENG]] if b[K.REMARK_ENG] else [])
    return ", ".join(parts)


def tria_lema(formes: list):
    textos = {f[K.ENG_TEXT].lower() for f in formes}
    for f in formes:
        t = f[K.ENG_TEXT].lower()
        if not t.startswith(INICIS) and any(i + t in textos for i in INICIS):
            return f
    for f in formes:
        if not f[K.ENG_TEXT].lower().startswith(INICIS):
            return f
    return formes[0]


def main():
    with open(ENTRADA, encoding="utf-8") as f:
        blocs = json.load(f)

    per_e = defaultdict(list)
    for b in blocs:
        per_e[b[K.ID_E]].append(b)

    c = Control(NOM_PAS)
    saldo0 = foto(blocs)
    c.inicial_de(saldo0)
    casos = Counter()
    lemes, variants, sinonims, sense_lema, altres_e, amb_see = [], [], [], [], [], []

    for id_e, grup in per_e.items():
        if not any(es_forma_numeral(b) for b in grup):
            continue
        cands = [b for b in grup if b[K.POS_ENG] in POS_NUM]
        if not any(es_forma_numeral(b) for b in cands):
            if any(es_forma_numeral(b) for b in grup):
                casos["<e> amb xifres que no és de numerals (no es toca)"] += 1
                altres_e.append({"id_e": id_e, "engs": " | ".join(b[K.ENG_TEXT] for b in grup)})
            continue
        lliures = []
        for b in cands:
            if b[K.SEE]:
                amb_see.append({"id": b[K.ID], "eng_text": b[K.ENG_TEXT], "see": b[K.SEE]})
                continue
            lliures.append(b)
        numerals = [b for b in lliures if es_forma_numeral(b)]
        paraules = [b for b in lliures if not es_forma_numeral(b) and en_paraules(b[K.ENG_TEXT])]
        resta = [b for b in grup if b not in numerals and b not in paraules and not b[K.SEE]]
        if not paraules:
            casos["<e> de numerals sense cap forma en paraules (no es toca)"] += 1
            sense_lema.append({"id_e": id_e, "engs": " | ".join(b[K.ENG_TEXT] for b in grup)})
            continue
        casos["<e> de numerals"] += 1

        # grups per escala (una <e> normal en té un de sol, amb escala "")
        per_escala = defaultdict(list)
        for b in paraules:
            per_escala[escala(b)].append(b)
        ordre = [k for k in dict.fromkeys(escala(b) for b in paraules) if k] or [""]
        lema_de = {}
        for k in ordre:
            lema_de[k] = tria_lema(per_escala[k])
        lemes_e = [lema_de[k] for k in ordre]
        principal = lemes_e[0]
        for l in lemes_e:
            lemes.append({"id": l[K.ID], "lema": l[K.ENG_TEXT], "escala": escala(l),
                          "engs_de_l_e": " | ".join(b[K.ENG_TEXT] for b in grup)})

        def marca(b, lema, altres=()):
            b[K.VARIANT_DE] = {"id": lema[K.ID], "tipus": "numeral", "nota": nota(b),
                               "altres_ids": [x[K.ID] for x in altres]}
            variants.append({"id": b[K.ID], "forma": b[K.ENG_TEXT], "nota": nota(b), "lema_id": lema[K.ID],
                             "lema": lema[K.ENG_TEXT],
                             "altres_lemes": " | ".join(x[K.ENG_TEXT] for x in altres)})

        for b in paraules:
            if b in lemes_e:
                continue
            k = escala(b)
            marca(b, lema_de.get(k, principal))
        for b in numerals:
            marca(b, principal, lemes_e[1:])
        for b in resta:
            sinonims.append({"id": b[K.ID], "eng_text": b[K.ENG_TEXT], "POS_eng": b[K.POS_ENG], "nota": nota(b),
                             "lema_de_l_e": principal[K.ENG_TEXT]})

    n_var = sum(1 for b in blocs if b[K.VARIANT_DE] and b[K.VARIANT_DE]["tipus"] == "numeral")
    for k, v in sorted(casos.items()):
        c.resum(k, None, v)
    c.resum("lemes de numeral", None, len(lemes), "full 'lemes'")
    c.resum("formes que passen a variant del lema", len(variants), n_var, "full 'variants'")
    c.resum("sinònims i altres POS de les <e> de numerals (entrada normal)", None, len(sinonims), "full 'sinonims'")
    c.resum("blocs amb see de forma curta (no es toquen)", None, len(amb_see), "full 'amb_see'")
    ids = {b[K.ID] for b in blocs}
    c.resum("variant_de que apunten a un bloc que no existeix", 0,
            sum(1 for b in blocs if b[K.VARIANT_DE] and
                any(i not in ids for i in [b[K.VARIANT_DE]["id"]] + b[K.VARIANT_DE].get("altres_ids", []))))
    per_id = {b[K.ID]: b for b in blocs}
    c.resum("lemes que són també variant", 0, sum(1 for l in lemes if per_id[l["id"]][K.VARIANT_DE]))
    final = foto(blocs)
    c.reparteix(saldo0, final, {"xifres, romans, a/one + lema → variant": lambda k: True})
    c.final_de(final)
    c.full("lemes", ["id", "lema", "escala", "engs_de_l_e"], lemes)
    c.full("variants", ["id", "forma", "nota", "lema_id", "lema", "altres_lemes"], variants)
    c.full("sinonims", ["id", "eng_text", "POS_eng", "nota", "lema_de_l_e"], sinonims)
    c.full("sense_lema", ["id_e", "engs"], sense_lema)
    c.full("no_numerals", ["id_e", "engs"], altres_e)
    c.full("amb_see", ["id", "eng_text", "see"], amb_see)

    with open(SORTIDA, "w", encoding="utf-8") as f:
        json.dump(blocs, f, ensure_ascii=False, separators=(",", ":"))
    ruta_c = c.desa()
    print(f"{len(blocs)} blocs → {SORTIDA}")
    for k, v in sorted(casos.items()):
        print(f"  {k}: {v}")
    print(f"  lemes: {len(lemes)} · variants: {len(variants)} · sinònims: {len(sinonims)} · amb see: {len(amb_see)}")
    print(f"Control: {ruta_c}  ·  {'TOT QUADRA' if c.tot_quadra() else 'HI HA DIFERÈNCIES: mira el full resum'}")


if __name__ == "__main__":
    main()
