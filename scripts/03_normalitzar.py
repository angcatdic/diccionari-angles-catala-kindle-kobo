"""
03_normalitzar.py — PAS 03 de la v5: posar en una sola forma el que la font
escriu de diverses maneres, sense canviar-ne el contingut
═══════════════════════════════════════════════════════════════════════════════
1. LLISTES. Els atributs amb més d'una forma passen a llista:
     feminine/plural (eng):  " or ", coma, punt i coma
     feminine/plural (cat):  " o ",  coma, punt i coma
     variants, inflection:   punt i coma
     area, tags:             espais (el guió baix és part del valor: obres_públiques)
   Els separats només amb un espai (aviatress aviatrix) NO es parteixen: els
   corregeix el registre (pas 00).
2. TR PER DEFECTE. Els verbs sense grammar reben "tr", amb
   grammar_eng_origen = "defecte" (es mostra al Kindle com els altres).
3. NOTES INTERNES. Els comments i remarks que són notes de feina (TODO,
   revisar, preguntes curtes) es marquen a `notes_internes` i no es mostren.
4. ESPAIS. Es treuen els espais del principi i del final i els dobles, a
   tots els textos.
I COMPROVA (no canvia res) que tots els verbs portin "to", excepte els
modals purs. Si en falta algun, és un error que ha de corregir el registre.

CONCILIACIÓ (19/11): quatre reclassificacions mesurades, una per regla (espais,
llistes, tr per defecte, notes internes). Cada regla passa per tots els blocs i
se'n mesura el moviment (foto abans i després).

ÚS (des de C:\\dicK):   python scripts\\03_normalitzar.py
ENTRADA: json\\02_desplegar.json
SORTIDA: json\\03_normalitzar.json · control\\03_normalitzar.xlsx
"""
from __future__ import annotations

import json
import re
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import esquema as E                      # noqa: E402
from esquema import K                    # noqa: E402
from control import Control, ARREL, foto   # noqa: E402

NOM_PAS = "03_normalitzar"
ENTRADA = ARREL / "json" / "02_desplegar.json"
SORTIDA = ARREL / "json" / f"{NOM_PAS}.json"

RE_SEP = {k: re.compile(v) for k, v in E.SEPARADORS.items()}
RE_NOTA = [re.compile(p, re.I) for p in E.PATRONS_NOTA_INTERNA]
RE_ESPAIS = re.compile(r"\s{2,}")
NO_TOCAR = {K.ID, K.ID_E, K.ID_CAT, K.FITXER}


def netejar_espais(d: dict, on: str, canvis: list, ident: str):
    for k, v in d.items():
        if k in NO_TOCAR or not isinstance(v, str):
            continue
        nou = RE_ESPAIS.sub(" ", v.strip())
        if nou != v:
            canvis.append({"id": ident, "nivell": on, "clau": k, "abans": repr(v), "despres": nou})
            d[k] = nou


def a_llista(d: dict, clau: str, partits: list, ident: str):
    v = d.get(clau, "")
    if isinstance(v, list):
        return
    if clau in E.CAMPS_ESPAIS:
        d[clau] = v.split()
        return
    if not v:
        d[clau] = []
        return
    parts = [x for x in RE_SEP[clau].split(v) if x.strip()]
    d[clau] = parts
    if len(parts) > 1:
        partits.append({"id": ident, "clau": clau, "abans": v, "despres": " | ".join(parts)})


def es_nota(text: str) -> bool:
    return bool(text) and any(r.search(text) for r in RE_NOTA)


def main():
    with open(ENTRADA, encoding="utf-8") as f:
        blocs = json.load(f)

    c = Control(NOM_PAS)
    saldo = foto(blocs)
    c.inicial_de(saldo)

    def mesura(regla):
        nonlocal saldo
        nou = foto(blocs)
        c.reparteix(saldo, nou, {regla: lambda k: True})
        saldo = nou

    espais, partits, defecte, notes, sense_to = [], [], [], [], []
    # 4. espais (primer, perquè les llistes surtin netes)
    for b in blocs:
        bid = b[K.ID]
        netejar_espais(b, "bloc", espais, bid)
        for cat in b[K.CATS]:
            netejar_espais(cat, "cat", espais, cat[K.ID_CAT])
        for ex in b[K.EXEMPLES_E]:
            netejar_espais(ex, "exemple", espais, bid)
    mesura("espais")

    # 1. llistes
    for b in blocs:
        bid = b[K.ID]
        for clau in (K.AREA, K.TAGS_ENG, K.FEMININE_ENG, K.PLURAL_ENG, K.VARIANTS_ENG, K.INFLECTION_ENG):
            a_llista(b, clau, partits, bid)
        for cat in b[K.CATS]:
            for clau in (K.TAGS_CAT, K.FEMININE_CAT, K.PLURAL_CAT, K.VARIANTS_CAT):
                a_llista(cat, clau, partits, cat[K.ID_CAT])
    mesura("text → llista")

    for b in blocs:
        bid = b[K.ID]
        # 2. tr per defecte
        if b[K.POS_ENG] == "v" and not b[K.GRAMMAR_ENG]:
            b[K.GRAMMAR_ENG] = "tr"
            b[K.GRAMMAR_ENG_ORIGEN] = "defecte"
            defecte.append({"id": bid, "eng_text": b[K.ENG_TEXT], "fitxer": b[K.FITXER], "linia": b[K.LINIA],
                            "traduccions": " | ".join(x[K.CAT_TEXT] for x in b[K.CATS])})
        else:
            b[K.GRAMMAR_ENG_ORIGEN] = "xml" if b[K.GRAMMAR_ENG] else ""

    mesura("tr per defecte (i origen del grammar)")

    for b in blocs:
        bid = b[K.ID]
        # 3. notes internes
        b[K.NOTES_INTERNES] = [k for k in E.CAMPS_NOTA_INTERNA if k in b and es_nota(b[k])]
        for k in b[K.NOTES_INTERNES]:
            notes.append({"id": bid, "nivell": "bloc", "clau": k, "text": b[k]})
        for cat in b[K.CATS]:
            cat[K.NOTES_INTERNES] = [k for k in E.CAMPS_NOTA_INTERNA if k in cat and es_nota(cat[k])]
            for k in cat[K.NOTES_INTERNES]:
                notes.append({"id": cat[K.ID_CAT], "nivell": "cat", "clau": k, "text": cat[k]})

    mesura("notes internes")

    for b in blocs:
        bid = b[K.ID]
        # comprovació del "to" (no es canvia res)
        t = b[K.ENG_TEXT]
        if (b[K.POS_ENG] == "v" and not t.startswith(("to ", "not to ")) and t not in E.MODALS_PURS):
            sense_to.append({"id": bid, "eng_text": t, "fitxer": b[K.FITXER], "linia": b[K.LINIA]})

    # ── control ──
    c.resum("blocs (no en canvia el nombre)", len(blocs), len(blocs))
    c.resum("valors amb espais corregits", None, len(espais), "llista al full 'espais'")
    c.resum("atributs partits en més d'una forma", None, len(partits), "llista al full 'llistes'")
    c.resum("verbs amb tr per defecte", None, len(defecte), "es mostra al Kindle; full 'tr_defecte'")
    c.resum("notes internes marcades (no es mostren)", None, len(notes), "full 'notes_internes'")
    c.resum("verbs sense 'to' (fora dels modals purs)", 0, len(sense_to),
            "han de ser 0 un cop aplicat el registre; full 'verbs_sense_to'")
    per_sep = Counter(p["clau"] for p in partits)
    for k, n in sorted(per_sep.items()):
        c.nota(f"partits a {k}: {n}")
    c.final(blocs)
    c.full("llistes", ["id", "clau", "abans", "despres"], partits)
    c.full("tr_defecte", ["id", "eng_text", "fitxer", "linia", "traduccions"], defecte)
    c.full("notes_internes", ["id", "nivell", "clau", "text"], notes)
    c.full("verbs_sense_to", ["id", "eng_text", "fitxer", "linia"], sense_to)
    c.full("espais", ["id", "nivell", "clau", "abans", "despres"], espais[:20000])

    with open(SORTIDA, "w", encoding="utf-8") as f:
        json.dump(blocs, f, ensure_ascii=False, separators=(",", ":"))
    ruta_c = c.desa()
    print(f"{len(blocs)} blocs → {SORTIDA}")
    print(f"  espais: {len(espais)} · partits: {len(partits)} · tr per defecte: {len(defecte)} · "
          f"notes internes: {len(notes)} · verbs sense 'to': {len(sense_to)}")
    print(f"Control: {ruta_c}  ·  {'TOT QUADRA' if c.tot_quadra() else 'HI HA AVISOS: mira el full resum'}")


if __name__ == "__main__":
    main()
