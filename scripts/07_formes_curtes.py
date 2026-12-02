"""
07_formes_curtes.py — PAS 07 de la v5: les formes curtes remeten a la forma llarga
═══════════════════════════════════════════════════════════════════════════════
Dins de cada <e> (mai no se'n surt), cada bloc amb un tag de forma curta
(abbreviation, acronym, initialism, clipping, symbol, contraction) rep `see`
= el NÚMERO del bloc "net" més proper (sense tag de forma curta ni regional
UK/AU/IN/CA). La lògica és la del 5_short_forms.py de la v4:
  - primer es busca enrere i després endavant, perquè una <e> amb dos
    conceptes (CEBV / ME) faci que cada sigla vagi al seu;
  - un bloc femení (deriva_de) busca primer entre els femenins, i un de
    masculí entre els masculins (Mrs. → Mistress, Mr. → Mister);
  - AMPLIACIÓ v5: una sigla va primer a la forma llarga de la qual són les
    inicials (CEBV → chronic Epstein-Barr virus; ME → myalgic
    encephalomyelitis), i les formes de numeral (xifres, romans, «after a
    number») no poden ser destí (G → thousand, no → m);
  - 18/11 (cas MP): les inicials també poden triar una forma llarga regional
    (MP UK → Member of Parliament UK), i una sola lletra encaixa amb una forma
    d'una paraula (E → east, C → coulomb, l → liter, t → tonne); si n'hi ha
    més d'una, la de la mateixa regió;
  - si no hi ha cap bloc net, el primer bloc de l'<e>, i surt al control;
  - si la forma curta és l'única paraula de l'<e> (TV, NEET), no rep cap
    see: es queda com a entrada pròpia amb les seves traduccions.
El tag "Roman" no és d'aquí (pas 09). Que el destí d'un see no s'absorbeixi
com a locució ho decideix el muntatge (pas 13), no aquest pas.

ÚS (des de C:\\dicK):   python scripts\\07_formes_curtes.py
ENTRADA: json\\06_exemples.json
SORTIDA: json\\07_formes_curtes.json · control\\07_formes_curtes.xlsx
"""
from __future__ import annotations

import json
import re
import sys
from collections import defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import esquema as E                      # noqa: E402
from esquema import K                    # noqa: E402
from control import Control, ARREL, foto   # noqa: E402

NOM_PAS = "07_formes_curtes"
ENTRADA = ARREL / "json" / "06_exemples.json"
SORTIDA = ARREL / "json" / f"{NOM_PAS}.json"

REGIONALS_NO_US = {"UK", "AU", "IN", "CA"}
REMOTS = E.TAGS_FORMA_CURTA | REGIONALS_NO_US


def es_curta(b):
    return bool(set(b[K.TAGS_ENG]) & E.TAGS_FORMA_CURTA)


RE_DIGIT = re.compile(r"\d")
PETITES = {"of", "and", "the", "for", "in", "on", "to", "a", "an", "de"}


def es_net(b):
    """Un destí possible: sense tag de forma curta ni regional, i que no sigui
    una forma de numeral (xifra, romà, «after a number» — G → thousand, no → m)."""
    return not (set(b[K.TAGS_ENG]) & REMOTS) and not RE_DIGIT.search(b[K.ENG_TEXT]) \
        and "Roman" not in b[K.TAGS_ENG] and b[K.REMARK_ENG] != "after a number"


def inicials(text: str, saltar_petites: bool) -> str:
    paraules = [w for w in re.split(r"[\s\-/]+", text) if w]
    if saltar_petites:
        paraules = [w for w in paraules if w.lower() not in PETITES]
    return "".join(w[0] for w in paraules).upper()


def candidat_inicials(b):
    """Destí possible per inicials: no és forma curta, ni xifra, ni romà. A diferència d'es_net,
    SÍ que pot ser regional (MP UK → Member of Parliament UK)."""
    return not es_curta(b) and not RE_DIGIT.search(b[K.ENG_TEXT]) and "Roman" not in b[K.TAGS_ENG] \
        and b[K.REMARK_ENG] != "after a number"


def per_inicials(curta_b, blocs: list):
    """Una forma curta va a la forma llarga de la qual són les inicials (CEBV → chronic Epstein-Barr
    virus; 18/11: MP → Member of Parliament, MD → managing director, E → east, C → coulomb, l → liter).
    Una sola lletra només encaixa amb una forma llarga d'una paraula (t → tonne, no metric ton).
    Si n'hi ha més d'una (sinònims), la de la mateixa regió; si no, la no regional; si no, la primera."""
    sigla = re.sub(r"[^A-Za-z]", "", curta_b[K.ENG_TEXT]).upper()
    if not sigla:
        return None
    for saltar in (False, True):
        cands = [b for b in blocs if b is not curta_b and candidat_inicials(b)
                 and inicials(re.sub(r"^(to|not to) ", "", b[K.ENG_TEXT]), saltar) == sigla]
        if len(cands) > 1:
            # són sinònims (compact disk / compact disc): la de la mateixa regió; si no, la que no és
            # regional; si no, la primera de l'XML
            reg = set(curta_b[K.TAGS_ENG]) & (REGIONALS_NO_US | {"US"})
            mateixa = [b for b in cands if set(b[K.TAGS_ENG]) & (REGIONALS_NO_US | {"US"}) == reg]
            if mateixa:
                cands = mateixa
            return min(cands, key=lambda b: (not es_net(b), b[K.ENG_NUM]))
        if len(cands) == 1:
            return cands[0]
    return None


def per_lletres(curta_b, blocs: list, net: list):
    """30/11 (Hg → mercury, cas 34). Si les inicials no encaixen en ordre:
    (a) les majúscules de la forma curta són les inicials en un altre ordre (PhD, del llatí Philosophiae
        Doctor → doctor of philosophy);
    (c) la forma sencera més curta que comença per la mateixa lletra (PCP → phencyclidine).
    (b) les lletres de la forma curta surten en ordre dins la forma sencera, començant per una paraula
        (kg → kilogram, Dr. → doctor, jr → junior, yr → year, Sat. → Saturday, HQ → military headquarters).
    Si n'hi ha diverses, la primera de l'XML."""
    text = curta_b[K.ENG_TEXT]
    maj = re.sub(r"[^A-Z]", "", text)
    lletres = re.sub(r"[^a-z]", "", text.lower())
    cands = [b for b, ok in zip(blocs, net) if ok and b is not curta_b and len(b[K.ENG_TEXT]) > len(text)]
    if len(maj) >= 2:
        a = [b for b in cands if sorted(maj) == sorted(inicials(re.sub(r"^(to|not to) ", "", b[K.ENG_TEXT]), True))]
        if a:
            return a[0]
    if not lletres:
        return None

    lletres = re.sub(r"(.)\1+", r"\1", lletres)          # Cllr → clr (councilor)

    def dins(b):
        paraules = re.findall(r"[a-z]+", b[K.ENG_TEXT].lower())
        for k, w in enumerate(paraules):
            if w[0] != lletres[0]:
                continue
            it = iter("".join(paraules[k:]))
            if all(ch in it for ch in lletres):
                return True
        return False
    a = [b for b in cands if dins(b)]
    if a:
        return a[0]
    # (c) la que comença per la mateixa lletra (PCP → phencyclidine, no angel dust)
    a = [b for b in cands if b[K.ENG_TEXT].lower().startswith(lletres[0])]
    return min(a, key=lambda b: len(b[K.ENG_TEXT])) if a else None


def primera(blocs, i, net):
    """30/11 (cas 34): si res no encaixa, la PRIMERA forma sencera del <e> (la principal de Softcatalà:
    Hg → mercury, £ → pound), no la del davant; si la curta és femenina, la primera femenina."""
    femeni = bool(blocs[i][K.DERIVA_DE])
    for j in range(len(blocs)):
        if j != i and net[j] and bool(blocs[j][K.DERIVA_DE]) == femeni:
            return blocs[j]
    return ancora(blocs, i, net)


def ancora(blocs, i, net):
    femeni = bool(blocs[i][K.DERIVA_DE])
    ordre = list(range(i - 1, -1, -1)) + list(range(i + 1, len(blocs)))
    for j in ordre:
        if net[j] and bool(blocs[j][K.DERIVA_DE]) == femeni:
            return blocs[j]
    for j in ordre:
        if net[j]:
            return blocs[j]
    return None


def main():
    with open(ENTRADA, encoding="utf-8") as f:
        blocs = json.load(f)
    for b in blocs:
        b.setdefault(K.SEE, "")
        b.setdefault(K.SEE_ORIGEN, "")

    per_e = defaultdict(list)
    for b in blocs:
        per_e[b[K.ID_E]].append(b)

    c = Control(NOM_PAS)
    saldo0 = foto(blocs)
    c.inicial_de(saldo0)
    sees, sols, fallback = [], [], []
    for id_e, grup in per_e.items():
        if not any(es_curta(b) for b in grup):
            continue
        net = [es_net(b) for b in grup]
        for i, b in enumerate(grup):
            if not es_curta(b) or b[K.SEE]:
                continue
            a = per_inicials(b, grup) or per_lletres(b, grup, net) or primera(grup, i, net)
            if a is None:
                a = grup[0]
                if a is b:
                    sols.append({"id": b[K.ID], "eng_text": b[K.ENG_TEXT], "tags": " ".join(b[K.TAGS_ENG]),
                                 "traduccions": " | ".join(x[K.CAT_TEXT] for x in b[K.CATS])})
                    continue
                fallback.append({"id": b[K.ID], "eng_text": b[K.ENG_TEXT], "desti": a[K.ENG_TEXT],
                                 "engs_de_l_e": " | ".join(x[K.ENG_TEXT] for x in grup)})
            b[K.SEE] = a[K.ID]
            b[K.SEE_ORIGEN] = "forma_curta"
            sees.append({"id": b[K.ID], "forma_curta": b[K.ENG_TEXT], "tags": " ".join(b[K.TAGS_ENG]),
                         "desti_id": a[K.ID], "desti": a[K.ENG_TEXT]})

    n_curtes = sum(1 for b in blocs if es_curta(b))
    c.resum("blocs amb tag de forma curta", n_curtes, len(sees) + len(sols),
            "= see afegits + formes curtes soles a la seva <e>")
    c.resum("see afegits", None, len(sees), "full 'see'")
    c.resum("formes curtes soles (entrada pròpia, sense see)", None, len(sols), "full 'soles'")
    c.resum("sense bloc net a l'<e> → el primer bloc", None, len(fallback), "full 'sense_net' (per revisar)")
    ids = {b[K.ID] for b in blocs}
    c.resum("see que apunten a un bloc que no existeix", 0, sum(1 for s in sees if s["desti_id"] not in ids))
    final = foto(blocs)
    c.reparteix(saldo0, final, {"see de les formes curtes": lambda k: True})
    c.final_de(final)
    c.full("see", ["id", "forma_curta", "tags", "desti_id", "desti"], sees)
    c.full("soles", ["id", "eng_text", "tags", "traduccions"], sols)
    c.full("sense_net", ["id", "eng_text", "desti", "engs_de_l_e"], fallback)

    with open(SORTIDA, "w", encoding="utf-8") as f:
        json.dump(blocs, f, ensure_ascii=False, separators=(",", ":"))
    ruta_c = c.desa()
    print(f"{len(blocs)} blocs → {SORTIDA}")
    print(f"  formes curtes: {n_curtes} · see: {len(sees)} · soles: {len(sols)} · sense bloc net: {len(fallback)}")
    print(f"Control: {ruta_c}  ·  {'TOT QUADRA' if c.tot_quadra() else 'HI HA DIFERÈNCIES: mira el full resum'}")


if __name__ == "__main__":
    main()
