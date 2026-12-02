"""
02_desplegar.py — PAS 02 de la v5: un bloc per <eng>
═══════════════════════════════════════════════════════════════════════════════
Cada <eng> passa a ser un bloc. Hi copia:
  - les claus de l'<e> (àrea, definició, remark, nom científic, oldarea,
    type, done, src, i la procedència: id_e, fitxer, e_num, linia_e);
    els atributs desconeguts de l'<e> van a `altres_atributs_e`;
  - TOTES les <cat> de l'<e>, cadascuna amb totes les seves claus i amb un
    número propi del bloc: id_cat = id del bloc + _cN (15_2221_2_c3);
  - els exemples de l'<e>, sense repartir, a `exemples_e` (pas 06).
Els <eng> amb `no_lemma` també fan bloc (el muntatge se'ls salta).

No es corregeix, es normalitza ni es treu res.

ÚS (des de C:\\dicK):   python scripts\\02_desplegar.py
ENTRADA: json\\01_llegir_xml.json
SORTIDA: json\\02_desplegar.json · control\\02_desplegar.xlsx

CONTROL: blocs = <eng>; traduccions = Σ (<eng> × <cat>) de cada <e>;
exemples copiats = Σ (<eng> × <example>); cap valor no es perd ni canvia
(es compara cada valor de cada clau, multiplicat pel nombre de còpies).
CONCILIACIÓ (19/11): inicial = la sortida del 01 (un cop per <e>, per <eng>, per <cat>);
final = els blocs. Tres reclassificacions: «atributs de l'<e> → cada bloc»,
«traduccions → cada bloc», «exemples de l'<e> → cada bloc». La prova fina (cap
valor perdut ni canviat) és la del full resum, valor per valor.
"""
from __future__ import annotations

import json
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import esquema as E                      # noqa: E402
from esquema import K                    # noqa: E402
from control import Control, ARREL, foto, foto_registres   # noqa: E402

NOM_PAS = "02_desplegar"
ENTRADA = ARREL / "json" / "01_llegir_xml.json"
SORTIDA = ARREL / "json" / f"{NOM_PAS}.json"


def desplegar(reg: dict) -> list[dict]:
    blocs = []
    comuns = {k: reg[k] for k in E.CLAUS_E_A_BLOC}
    for eng in reg[K.ENGS]:
        b = dict(eng)                                    # claus de l'<eng>
        b.update(comuns)                                 # claus de l'<e>
        b[K.ALTRES_ATRIBUTS_E] = dict(reg[K.ALTRES_ATRIBUTS])
        b[K.CATS] = []
        for cat in reg[K.CATS]:
            c = {K.ID_CAT: E.id_cat(eng[K.ID], cat[K.CAT_NUM])}
            c.update(cat)
            c[K.ALTRES_ATRIBUTS] = dict(cat[K.ALTRES_ATRIBUTS])
            b[K.CATS].append(c)
        b[K.EXEMPLES_E] = [dict(x) for x in reg[K.EXEMPLES_E]]
        blocs.append(b)
    return blocs


def petjada(valors) -> Counter:
    """Comptador de (nivell, clau, valor) — per comparar abans i després."""
    c = Counter()
    for nivell, d in valors:
        for k, v in d.items():
            c[(nivell, k, json.dumps(v, ensure_ascii=False, sort_keys=True))] += 1
    return c


def main():
    with open(ENTRADA, encoding="utf-8") as f:
        regs = json.load(f)

    blocs = []
    for r in regs:
        blocs.extend(desplegar(r))

    c = Control(NOM_PAS)
    n_eng = sum(len(r[K.ENGS]) for r in regs)
    n_cat_esperat = sum(len(r[K.ENGS]) * len(r[K.CATS]) for r in regs)
    n_ex_esperat = sum(len(r[K.ENGS]) * len(r[K.EXEMPLES_E]) for r in regs)
    c.resum("blocs = <eng> del pas 01", n_eng, len(blocs))
    c.resum("traduccions = Σ <eng> × <cat>", n_cat_esperat, sum(len(b[K.CATS]) for b in blocs))
    c.resum("exemples copiats = Σ <eng> × <example>", n_ex_esperat, sum(len(b[K.EXEMPLES_E]) for b in blocs))
    c.resum("blocs amb no_lemma (fan bloc igualment)",
            sum(1 for r in regs for e in r[K.ENGS] if e[K.NO_LEMMA_ENG]),
            sum(1 for b in blocs if b[K.NO_LEMMA_ENG]))
    ids = [b[K.ID] for b in blocs]
    c.resum("ids de bloc repetits", 0, len(ids) - len(set(ids)))
    ids_c = [x[K.ID_CAT] for b in blocs for x in b[K.CATS]]
    c.resum("ids de traducció repetits", 0, len(ids_c) - len(set(ids_c)))

    # cap valor no es perd ni canvia: el que hi havia, multiplicat per les còpies
    abans, despres = Counter(), Counter()
    for r in regs:
        n = len(r[K.ENGS])
        for k in E.CLAUS_E_A_BLOC:
            abans[("e", k, json.dumps(r[k], ensure_ascii=False))] += n
        abans[("e", K.ALTRES_ATRIBUTS_E, json.dumps(r[K.ALTRES_ATRIBUTS], ensure_ascii=False, sort_keys=True))] += n
        for eng in r[K.ENGS]:
            for k, v in eng.items():
                abans[("eng", k, json.dumps(v, ensure_ascii=False, sort_keys=True))] += 1
        for cat in r[K.CATS]:
            for k, v in cat.items():
                abans[("cat", k, json.dumps(v, ensure_ascii=False, sort_keys=True))] += n
        for x in r[K.EXEMPLES_E]:
            abans[("ex", "", json.dumps(x, ensure_ascii=False, sort_keys=True))] += n
    claus_eng = set(k for r in regs for e in r[K.ENGS] for k in e)
    for b in blocs:
        for k in E.CLAUS_E_A_BLOC:
            despres[("e", k, json.dumps(b[k], ensure_ascii=False))] += 1
        despres[("e", K.ALTRES_ATRIBUTS_E, json.dumps(b[K.ALTRES_ATRIBUTS_E], ensure_ascii=False, sort_keys=True))] += 1
        for k in claus_eng:
            despres[("eng", k, json.dumps(b[k], ensure_ascii=False, sort_keys=True))] += 1
        for cat in b[K.CATS]:
            for k, v in cat.items():
                if k == K.ID_CAT:
                    continue
                despres[("cat", k, json.dumps(v, ensure_ascii=False, sort_keys=True))] += 1
        for x in b[K.EXEMPLES_E]:
            despres[("ex", "", json.dumps(x, ensure_ascii=False, sort_keys=True))] += 1
    c.resum("valors que falten després de desplegar", 0, sum((abans - despres).values()))
    c.resum("valors que sobren després de desplegar", 0, sum((despres - abans).values()))

    ini, fin = foto_registres(regs), foto(blocs)
    c.inicial_de(ini)
    c.final_de(fin)
    c.reparteix(ini, fin, {
        "traduccions → cada bloc": lambda k: k[0] in ("claus cat", "subclaus cat", "subclaus cat ocultes"),
        "exemples de l'<e> → cada bloc": lambda k: k[1].startswith("exemples_e"),
        "atributs de l'<e> → cada bloc": lambda k: True,
    })

    with open(SORTIDA, "w", encoding="utf-8") as f:
        json.dump(blocs, f, ensure_ascii=False, separators=(",", ":"))
    ruta_c = c.desa()
    print(f"{len(regs)} <e> → {len(blocs)} blocs → {SORTIDA}")
    print(f"Control: {ruta_c}  ·  {'TOT QUADRA' if c.tot_quadra() else 'HI HA DIFERÈNCIES: mira el full resum'}")


if __name__ == "__main__":
    main()
