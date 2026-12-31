"""
04_femenins.py — PAS 04 de la v5: femenins i plurals anglesos
═══════════════════════════════════════════════════════════════════════════════
FEMENÍ ANGLÈS (feminine_eng, llista des del pas 03)
  - El bloc original CONSERVA el número (és el masculí).
  - Per a cada forma femenina, un bloc nou: id + f1, f2… (15_2221_2f1), còpia
    de l'original amb el text femení i `deriva_de` = id de l'original. Sense la
    pronúncia (ipa_uk, ipa_us), que és la del masculí (29/12: sisters ≠ /ˈbrʌðərz/).
  - Repartiment de les traduccions:
        amb forma femenina (aviador / aviadora) → masculí: aviador
                                                 femení: aviadora (POS m→f, mp→fp)
                                                 (si en té dues: continguda / contenguda)
        femenina sense parella (infantesa)      → a tots dos
        comuna (mf, mfp) o sense gènere          → a tots dos
        masculina sense parella (pendó, histrió) → a tots dos, amb el gènere de
                                                   l'XML, i surt al full «dubtoses»
REGLA "NOMÉS ÉS FEMENÍ / MASCULÍ" (el 1b de la v4)
  - Si un bloc porta un comment que diu que el terme només és femení (o
    masculí), les traduccions de l'altre gènere que tenen parella es canvien
    per la parella. Les invariables (pendó) es queden.
PARELLES DE SEXE BARREJAT (cas 37, 29/12): si la paraula anglesa és «masculí and femení»
  (brother and sister, husband and wife, son and daughter…, en qualsevol ordre), és sempre un
  grup mixt: en català va en masculí plural i no se li posa el femení (germans, no germanes).
  El femení de la <cat> és bo per a les altres <eng> del grup (brothers/sisters, siblings).
PLURAL ANGLÈS (plural_eng)
  - Va a `flexions.plural` (origen "xml"). NO crea cap bloc. Els blocs femenins
    no hereten el plural.
RECLASSIFICACIÓ (19/11): un cop passats, feminine_eng i plural_eng es BUIDEN (la
informació és en un sol lloc: el bloc femení amb deriva_de, i flexions.plural).

CONTROL: conciliació (especificacio_controls.md), amb tres reclassificacions
mesurades: «plural → flexions», «femení → bloc nou», «només un gènere».

ÚS (des de C:\\dicK):   python scripts\\04_femenins.py
ENTRADA: json\\03_normalitzar.json
SORTIDA: json\\04_femenins.json · control\\04_femenins.xlsx
"""
from __future__ import annotations

import copy
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import esquema as E                      # noqa: E402
from esquema import K                    # noqa: E402
from control import Control, ARREL       # noqa: E402

NOM_PAS = "04_femenins"
ENTRADA = ARREL / "json" / "03_normalitzar.json"
SORTIDA = ARREL / "json" / f"{NOM_PAS}.json"

RE_NOMES_FEM = re.compile(r"nom[eé]s?\s+(?:es|és)?\s*femen[ií]", re.I)
RE_NOMES_MASC = re.compile(r"nom[eé]s?\s+(?:es|és)?\s*mascul[ií]", re.I)
A_FEMENI = {"m": "f", "mp": "fp"}
A_MASCULI = {"f": "m", "fp": "mp"}
_PARELLES = [("brother", "sister"), ("husband", "wife"), ("son", "daughter"), ("boy", "girl"), ("man", "woman"),
             ("men", "women"), ("king", "queen"), ("father", "mother"), ("uncle", "aunt"), ("nephew", "niece"),
             ("grandfather", "grandmother"), ("grandson", "granddaughter"), ("mr", "mrs"), ("sir", "madam"),
             ("lord", "lady"), ("gentleman", "lady"), ("gentlemen", "ladies"), ("prince", "princess"),
             ("brothers", "sisters"), ("sons", "daughters"), ("boys", "girls"), ("bride", "groom"),
             ("mr.", "mrs."), ("dad", "mum"), ("dad", "mom")]
PARELLES_MIXTES = {f"{a} and {b}" for x, y in _PARELLES for a, b in ((x, y), (y, x))}


def parella_mixta(text: str) -> bool:
    """brother and sister, husband and wife… (cas 37): grup de dos sexes."""
    return text.lower().strip() in PARELLES_MIXTES


def text_cats(cats):
    return " | ".join(f"{c[K.CAT_TEXT]} ({c[K.POS_CAT]})" for c in cats)


def renumerar(cats: list, id_bloc: str):
    for c in cats:
        c[K.ID_CAT] = E.id_cat(id_bloc, c[K.CAT_NUM])


def cats_femeni(cats: list, dubtoses: list, info: dict) -> list:
    nous = []
    for c in cats:
        n = copy.deepcopy(c)
        fem = c[K.FEMININE_CAT]
        if fem:
            n[K.CAT_TEXT] = fem[0]
            n[K.FEMININE_CAT] = fem[1:]                  # la segona forma, si n'hi ha
            n[K.POS_CAT] = A_FEMENI.get(c[K.POS_CAT], c[K.POS_CAT])
        elif c[K.POS_CAT] in ("m", "mp"):
            dubtoses.append({**info, "traduccio": c[K.CAT_TEXT], "POS_cat": c[K.POS_CAT]})
        nous.append(n)
    return nous


def cats_masculi(cats: list) -> list:
    nous = []
    for c in cats:
        n = copy.deepcopy(c)
        n[K.FEMININE_CAT] = []                           # la forma femenina va al bloc femení
        nous.append(n)
    return nous


def aplicar_nomes(b: dict, regla: list) -> None:
    """La regla "només és femení/masculí" sobre un bloc."""
    com = b[K.COMMENT_ENG]
    if RE_NOMES_FEM.search(com):
        sentit, mapa = "només femení", A_FEMENI
    elif RE_NOMES_MASC.search(com):
        sentit, mapa = "només masculí", A_MASCULI
    else:
        return
    abans = text_cats(b[K.CATS])
    for c in b[K.CATS]:
        if c[K.POS_CAT] in mapa and c[K.FEMININE_CAT] and sentit == "només femení":
            c[K.CAT_TEXT], c[K.FEMININE_CAT] = c[K.FEMININE_CAT][0], c[K.FEMININE_CAT][1:]
            c[K.POS_CAT] = mapa[c[K.POS_CAT]]
        # "només masculí": les traduccions ja són masculines (el femení és atribut);
        # només es treu la forma femenina perquè no surti al costat.
        elif sentit == "només masculí" and c[K.FEMININE_CAT]:
            c[K.FEMININE_CAT] = []
    regla.append({"id": b[K.ID], "eng_text": b[K.ENG_TEXT], "regla": sentit, "comment": com,
                  "abans": abans, "despres": text_cats(b[K.CATS])})


def main():
    with open(ENTRADA, encoding="utf-8") as f:
        blocs = json.load(f)

    c = Control(NOM_PAS)
    c.inicial(blocs)

    def nomes(objs):
        """La regla «només és femení/masculí», mesurada a part (només si algun bloc la porta)."""
        tocats = [o for o in objs if RE_NOMES_FEM.search(o[K.COMMENT_ENG]) or RE_NOMES_MASC.search(o[K.COMMENT_ENG])]
        if not tocats:
            return
        t = c.abans("només un gènere", tocats)
        for o in tocats:
            aplicar_nomes(o, regla)
        c.despres(t, tocats)

    n_formes_fem = sum(len(b[K.FEMININE_ENG]) for b in blocs)
    sortida, nous_fem, dubtoses, regla, plurals, mixtes = [], [], [], [], [], []
    for b in blocs:
        b.setdefault(K.DERIVA_DE, "")
        b.setdefault(K.FLEXIONS, {})
        # plural anglès → flexions
        if b[K.PLURAL_ENG]:
            t = c.abans("plural → flexions", [b])
            b[K.FLEXIONS]["plural"] = [{"forma": p, "origen": "xml", "desti": "visible"}
                                       for p in b[K.PLURAL_ENG]]
            plurals.append({"id": b[K.ID], "eng_text": b[K.ENG_TEXT], "plurals": " | ".join(b[K.PLURAL_ENG])})
            b[K.PLURAL_ENG] = []        # 19/11: reclassificat (ara és a flexions); la informació, en un sol lloc
            c.despres(t, [b])

        if parella_mixta(b[K.ENG_TEXT]) and any(x[K.FEMININE_CAT] for x in b[K.CATS]):   # cas 37
            t = c.abans("parella de sexes: sense femení", [b])
            mixtes.append({"id": b[K.ID], "eng_text": b[K.ENG_TEXT], "abans": text_cats(b[K.CATS]) + " · fem: "
                           + "; ".join(f for x in b[K.CATS] for f in x[K.FEMININE_CAT])})
            for x in b[K.CATS]:
                x[K.FEMININE_CAT] = []
            c.despres(t, [b])

        formes = b[K.FEMININE_ENG]
        if not formes:
            nomes([b])
            sortida.append(b)
            continue
        t_fem = c.abans("femení → bloc nou", [b])

        original_cats = b[K.CATS]
        info = {"id": b[K.ID], "eng_text": b[K.ENG_TEXT]}
        # blocs femenins
        femenins = []
        for n, forma in enumerate(formes, 1):
            f = copy.deepcopy(b)
            f[K.ID] = E.id_femenina(b[K.ID], n)
            f[K.ENG_TEXT] = forma
            f[K.DERIVA_DE] = b[K.ID]
            f[K.FEMININE_ENG] = []
            f[K.PLURAL_ENG] = []
            f[K.FLEXIONS] = {}
            f[K.IPA_UK] = f[K.IPA_US] = f[K.IPA_MANUAL] = ""   # 29/12: la pronúncia és la del masculí (sisters ≠ brothers)
            f[K.CATS] = cats_femeni(original_cats, dubtoses if n == 1 else [], {**info, "femeni": forma})
            renumerar(f[K.CATS], f[K.ID])
            femenins.append(f)
            nous_fem.append({"id": f[K.ID], "deriva_de": b[K.ID], "masculi": b[K.ENG_TEXT], "femeni": forma,
                             "traduccions_masc": text_cats(cats_masculi(original_cats)),
                             "traduccions_fem": text_cats(f[K.CATS])})
        # el masculí (l'original, amb el mateix número)
        b[K.CATS] = cats_masculi(original_cats)
        b[K.FEMININE_ENG] = []          # 19/11: reclassificat (ara són blocs nous amb deriva_de)
        c.despres(t_fem, [b] + femenins)
        nomes([b] + femenins)
        sortida.append(b)
        sortida.extend(femenins)

    # ── control ──
    n_fem_formes = n_formes_fem
    c.resum("blocs nous = formes femenines", n_fem_formes, len(nous_fem))
    c.resum("blocs: abans + nous = després", len(blocs) + len(nous_fem), len(sortida))
    ids = [b[K.ID] for b in sortida]
    c.resum("ids de bloc repetits", 0, len(ids) - len(set(ids)))
    ids_c = [x[K.ID_CAT] for b in sortida for x in b[K.CATS]]
    c.resum("ids de traducció repetits", 0, len(ids_c) - len(set(ids_c)))
    c.resum("blocs amb plural anglès → flexions.plural", None, len(plurals))
    c.resum("traduccions masculines sense parella copiades al femení (dubtoses)", None, len(dubtoses))
    c.resum("blocs amb la regla 'només és femení/masculí'", None, len(regla))
    c.resum("parelles de sexe barrejat sense femení (cas 37)", None, len(mixtes), "full 'parelles_mixtes'")
    c.final(sortida)
    c.full("femenins", ["id", "deriva_de", "masculi", "femeni", "traduccions_masc", "traduccions_fem"], nous_fem)
    c.full("dubtoses", ["id", "eng_text", "femeni", "traduccio", "POS_cat"], dubtoses)
    c.full("nomes_un_genere", ["id", "eng_text", "regla", "comment", "abans", "despres"], regla)
    c.full("plurals", ["id", "eng_text", "plurals"], plurals)
    c.full("parelles_mixtes", ["id", "eng_text", "abans"], mixtes)

    with open(SORTIDA, "w", encoding="utf-8") as f:
        json.dump(sortida, f, ensure_ascii=False, separators=(",", ":"))
    ruta_c = c.desa()
    print(f"{len(blocs)} blocs + {len(nous_fem)} femenins = {len(sortida)} → {SORTIDA}")
    print(f"  plurals a flexions: {len(plurals)} · dubtoses: {len(dubtoses)} · 'només un gènere': {len(regla)}"
          f" · parelles mixtes sense femení: {len(mixtes)}")
    print(f"Control: {ruta_c}  ·  {'TOT QUADRA' if c.tot_quadra() else 'HI HA DIFERÈNCIES: mira el full resum'}")


if __name__ == "__main__":
    main()
