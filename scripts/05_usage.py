"""
05_usage.py — PAS 05 de la v5: l'usage (after / before)
═══════════════════════════════════════════════════════════════════════════════
Uneix el text amb l'after i el before, a les dues bandes:
    to light + after "a pipe, a candle"  →  to light a pipe · to light a candle
    pegar    + after "contra alguna cosa" →  pegar contra alguna cosa
La coma es parteix amb la regla de la v4 (fins a 3 paraules per tros, excepte
etc., o/or, /, +, "per tant", "i que", o si tots els trossos comencen amb la
mateixa preposició).

ON VA L'USAGE ANGLÈS (decidit el 27/10):
  - si alguna traducció del bloc té usage català → l'anglès va NOMÉS a
    aquestes, aparellat amb el català: un a un si tenen el mateix nombre de
    trossos; si una banda en té un de sol, es repeteix amb cadascun dels de
    l'altra (delicious weather — boníssim temps / — boníssim oratge, decidit
    el 29/10); si totes dues en tenen més d'un i no els mateixos, cadascun
    surt sol;
  - si cap traducció no en té → l'anglès va a TOTES (el muntatge el mostrarà
    una sola vegada si totes les traduccions de l'accepció final el porten).
RECLASSIFICACIÓ (19/11): un cop fet l'usage, l'after i el before (anglès i català)
es BUIDEN: la informació és a l'usage (cap pas posterior no els llegeix).

Cada traducció rep `usage`: una llista de {"eng": "...", "cat": "..."}
(un dels dos pot ser buit).

ÚS (des de C:\\dicK):   python scripts\\05_usage.py
ENTRADA: json\\04_femenins.json
SORTIDA: json\\05_usage.json · control\\05_usage.xlsx
"""
from __future__ import annotations

import json
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from esquema import K                    # noqa: E402
from control import Control, ARREL, foto   # noqa: E402

NOM_PAS = "05_usage"
ENTRADA = ARREL / "json" / "04_femenins.json"
SORTIDA = ARREL / "json" / f"{NOM_PAS}.json"

PREPOSICIONS = {"of", "in", "on", "at", "to", "for", "with", "from", "into", "about",
                "against", "over", "under", "de", "d'", "d\u2019", "en", "amb", "per",
                "del", "al", "als", "des", "fins", "entre"}


def comenca_amb_prep(text: str):
    t = text.strip().lower()
    for p in sorted(PREPOSICIONS, key=len, reverse=True):
        if t.startswith(p):
            return p
    return None


def dividir(valor: str) -> list[str]:
    """La regla de la coma de la v4 (3_construir_usage.py), tal qual."""
    v = (valor or "").strip()
    if not v:
        return []
    if "," not in v:
        return [v]
    low = v.lower()
    if "etc." in low or " o " in low or " or " in low or "/" in v or v.startswith("+") \
            or "per tant" in low or "i que" in low:
        return [v]
    parts = [p.strip() for p in v.split(",") if p.strip()]
    preps = [comenca_amb_prep(p) for p in parts]
    if all(p is not None for p in preps) and len(set(preps)) == 1:
        return [v]
    if max(len(p.split()) for p in parts) <= 3:
        return parts
    return [v]


def usages(text: str, after: str, before: str) -> list[str]:
    return [f"{text} {p}" for p in dividir(after)] + [f"{p} {text}" for p in dividir(before)]


def main():
    with open(ENTRADA, encoding="utf-8") as f:
        blocs = json.load(f)

    c = Control(NOM_PAS)
    saldo0 = foto(blocs)
    c.inicial_de(saldo0)
    amb_after = sum(1 for b in blocs if b[K.AFTER_ENG] or b[K.BEFORE_ENG])
    casos = Counter()
    partits, desiguals, a_totes = [], [], []

    for b in blocs:
        ue = usages(b[K.ENG_TEXT], b[K.AFTER_ENG], b[K.BEFORE_ENG])
        for clau in (K.AFTER_ENG, K.BEFORE_ENG):
            if "," in b[clau]:
                partits.append({"id": b[K.ID], "banda": "eng", "clau": clau, "valor": b[clau],
                                "trossos": " | ".join(dividir(b[clau]))})
        uc_per_cat = []
        for cat in b[K.CATS]:
            uc = usages(cat[K.CAT_TEXT], cat[K.AFTER_CAT], cat[K.BEFORE_CAT])
            uc_per_cat.append(uc)
            for clau in (K.AFTER_CAT, K.BEFORE_CAT):
                if "," in cat[clau]:
                    partits.append({"id": cat[K.ID_CAT], "banda": "cat", "clau": clau, "valor": cat[clau],
                                    "trossos": " | ".join(dividir(cat[clau]))})
        alguna_cat = any(uc_per_cat)

        if ue:
            if len(b[K.CATS]) <= 1:
                casos["anglès, una sola traducció"] += 1
            elif alguna_cat and all(uc_per_cat):
                casos["anglès, totes les traduccions tenen usage català"] += 1
            elif alguna_cat:
                casos["anglès, només algunes traduccions en tenen"] += 1
            else:
                casos["anglès, cap traducció en té → a totes"] += 1
                a_totes.append({"id": b[K.ID], "eng_text": b[K.ENG_TEXT], "usage_eng": " | ".join(ue),
                                "traduccions": " | ".join(x[K.CAT_TEXT] for x in b[K.CATS])})

        for cat, uc in zip(b[K.CATS], uc_per_cat):
            us = []
            if ue and (uc or not alguna_cat):
                if uc and len(uc) == len(ue):
                    us = [{"eng": e, "cat": k} for e, k in zip(ue, uc)]
                elif uc and (len(ue) == 1 or len(uc) == 1):
                    # una banda en té un de sol: serveix per a tots els de l'altra
                    us = [{"eng": e, "cat": k} for e in ue for k in uc]
                elif uc:
                    us = [{"eng": e, "cat": ""} for e in ue] + [{"eng": "", "cat": k} for k in uc]
                    desiguals.append({"id": cat[K.ID_CAT], "usage_eng": " | ".join(ue), "usage_cat": " | ".join(uc)})
                else:
                    us = [{"eng": e, "cat": ""} for e in ue]
            elif uc:
                us = [{"eng": "", "cat": k} for k in uc]
            cat[K.USAGE] = us

    # reclassificació: l'after i el before ja són a l'usage
    sense_usage = 0
    for b in blocs:
        if (b[K.AFTER_ENG] or b[K.BEFORE_ENG]) and not any(u["eng"] for x in b[K.CATS] for u in x[K.USAGE]):
            sense_usage += 1
        b[K.AFTER_ENG] = b[K.BEFORE_ENG] = ""
        for x in b[K.CATS]:
            x[K.AFTER_CAT] = x[K.BEFORE_CAT] = ""
    final = foto(blocs)
    c.reparteix(saldo0, final, {"after / before → usage": lambda k: True})
    c.final_de(final)
    c.resum("blocs amb after/before anglès que no han donat cap usage anglès", 0, sense_usage,
            f"de {amb_after} blocs amb after/before")
    n_trad_amb = sum(1 for b in blocs for x in b[K.CATS] if x[K.USAGE])
    c.resum("blocs (no en canvia el nombre)", len(blocs), len(blocs))
    for k, v in casos.most_common():
        c.resum(k, None, v)
    c.resum("traduccions que porten usage", None, n_trad_amb)
    c.resum("after/before amb coma", None, len(partits), "full 'comes'")
    c.resum("aparellaments desiguals sense un de sol (cada usage surt sol)", None, len(desiguals), "full 'desiguals'")
    c.full("comes", ["id", "banda", "clau", "valor", "trossos"], partits)
    c.full("desiguals", ["id", "usage_eng", "usage_cat"], desiguals)
    c.full("angles_a_totes", ["id", "eng_text", "usage_eng", "traduccions"], a_totes)

    with open(SORTIDA, "w", encoding="utf-8") as f:
        json.dump(blocs, f, ensure_ascii=False, separators=(",", ":"))
    ruta_c = c.desa()
    print(f"{len(blocs)} blocs → {SORTIDA}")
    for k, v in casos.most_common():
        print(f"  {k}: {v}")
    print(f"  traduccions amb usage: {n_trad_amb} · comes: {len(partits)} · desiguals: {len(desiguals)}")
    print(f"Control: {ruta_c}  ·  {'TOT QUADRA' if c.tot_quadra() else 'HI HA DIFERÈNCIES: mira el full resum'}")


if __name__ == "__main__":
    main()
