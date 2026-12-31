"""
06_exemples.py — PAS 06 de la v5: cada exemple, sota la seva traducció
═══════════════════════════════════════════════════════════════════════════════
Els exemples són de l'<e> (exemples_e, copiats a cada bloc al pas 02). Aquí
cada exemple va a la traducció que li toca, amb el motor de la v4
(motor_exemples.py; únic canvi: més verbs irregulars i la cerca anglesa sense accents):
  1. EXCEPCIONS manuals de la v4 (memoria\\excepcions_exemples_v5.json), primer.
  2. Tria l'<eng>: el text anglès dins sent_eng (conjugacions, articles,
     oneself…). Els blocs femenins del mateix <e> també hi participen.
     Si cap no coincideix i l'<e> només té un bloc, aquell (trivial).
  3. Tria la traducció: el text català dins sent_cat (gènere, nombre,
     conjugació, contraccions; reserva: la forma femenina o el plural de
     l'XML). Si n'hi ha diverses: niades → la més llarga; idèntiques → una;
     sinònims → totes. Si cap no coincideix i només n'hi ha una, aquella.
  4. NO ES PERD CAP EXEMPLE (norma del 28/10): el que no s'ha pogut assignar
     va a la primera traducció (la primary, si n'hi ha) del primer <eng> que
     ha coincidit, o del primer bloc de l'<e>, amb origen "per_defecte".
Cada traducció rep `exemples`: llista de {"eng", "cat", "origen"}.
La llista exemples_e es treu del bloc un cop repartida (el control comprova
que cada exemple ha arribat almenys a una traducció).

CONCILIACIÓ (19/11): «exemples de l'<e> → traducció» (exemples_e −, exemples +).

ÚS (des de C:\\dicK):   python scripts\\06_exemples.py
ENTRADA: json\\05_usage.json · memoria\\excepcions_exemples_v5.json
SORTIDA: json\\06_exemples.json · control\\06_exemples.xlsx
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
import motor_exemples as M               # noqa: E402

NOM_PAS = "06_exemples"
ENTRADA = ARREL / "json" / "05_usage.json"
EXCEPCIONS = ARREL / "memoria" / "excepcions_exemples_v5.json"
SORTIDA = ARREL / "json" / f"{NOM_PAS}.json"


def posa(cat: dict, se: str, sc: str, origen: str):
    ex = {"eng": se, "cat": sc, "origen": origen}
    if not any(e["eng"] == se and e["cat"] == sc for e in cat[K.EXEMPLES]):
        cat[K.EXEMPLES].append(ex)


def primera_traduccio(bloc: dict):
    cats = bloc[K.CATS]
    if not cats:
        return None
    prim = [c for c in cats if c[K.PRIMARY_CAT]]
    return (prim or cats)[0]


def assignar_cats(cats, se, sc):
    """Part catalana del motor de la v4 (assignar_automatic), sense efectes:
    retorna la llista de (cat, tipus) on va l'exemple, o [] si no en troba."""
    coincid = []
    for cat in cats:
        t = cat[K.CAT_TEXT].strip()
        if not t:
            continue
        ok, tipus = M.cerca_flexible(t, sc)
        if not ok:
            for clau, etiqueta in ((K.FEMININE_CAT, "variant_feminine"), (K.PLURAL_CAT, "variant_plural")):
                for var in (cat.get(clau) or []):
                    ok2, _ = M.cerca_flexible(var, sc)
                    if ok2:
                        ok, tipus = True, etiqueta
                        break
                if ok:
                    break
        if ok:
            coincid.append((cat, tipus))
    if len(coincid) == 1:
        return [(coincid[0][0], f"auto_1_{coincid[0][1]}")]
    if len(coincid) >= 2:
        textos = [M.normalitzar(c[K.CAT_TEXT]) for c, _ in coincid]
        unics = sorted(set(textos), key=len)
        if len(unics) > 1 and all(unics[i] and unics[i] in unics[i + 1] for i in range(len(unics) - 1)):
            return [(max((c for c, _ in coincid), key=lambda c: len(c[K.CAT_TEXT])), "auto_multi_niat")]
        if len(unics) == 1:
            return [(coincid[0][0], "auto_multi_duplicat_exacte")]
        return [(c, "auto_multi_sinonims") for c, _ in coincid]
    if len(cats) == 1:
        return [(cats[0], "auto_trivial_1cat")]
    return []


def mes_concrets(blocs_c: list, se: str) -> list:
    """28/11: de les paraules del mateix <e> que surten a l'exemple, les més concretes. Si una és dins d'una
    altra (low / low-pitched, damn / damned, bar / barring), es queda la llarga; si n'hi ha alguna escrita
    tal qual a la frase (cloak-and-dagger, no cloak and dagger), es queden aquestes."""
    if len(blocs_c) < 2:
        return blocs_c
    low = se.lower()
    nets = [b for b in blocs_c if re.search(r"(?<![\w-])" + re.escape(re.sub(r"^to ", "", b[K.ENG_TEXT].strip().lower()))
                                            + r"(?![\w-])", low)]
    if nets:
        blocs_c = nets
    textos = [re.sub(r"^to ", "", b[K.ENG_TEXT].strip().lower()) for b in blocs_c]
    return [b for b, t in zip(blocs_c, textos) if not any(t != u and t in u for u in textos)] or blocs_c


def coincidents(grup: list, se: str) -> list:
    """Les paraules del <e> que surten a l'exemple (o una forma seva), les més concretes."""
    co = [b for b in grup if b[K.ENG_TEXT].strip() and M.cerca_flexible_eng(b[K.ENG_TEXT].strip(), se)[0]]
    if not co:      # ampliació v5: sense accents (solfège = solfege)
        co = [b for b in grup if b[K.ENG_TEXT].strip() and
              M.cerca_flexible_eng(M.sense_accents(b[K.ENG_TEXT].strip()), M.sense_accents(se))[0]]
    return mes_concrets(co, se)


def main():
    with open(ENTRADA, encoding="utf-8") as f:
        blocs = json.load(f)
    exc = {}
    if EXCEPCIONS.exists():
        exc = json.loads(EXCEPCIONS.read_text(encoding="utf-8"))["excepcions"]

    # v6 (20/12): els id_e canvien quan Softcatalà afegeix entrades, i 63 de les 74 excepcions ja no es
    # trobaven per la clau. Ara, si la clau exacta no hi és, es busca per la frase (sent_eng|sent_cat),
    # sempre que la traducció o l'<eng> de l'excepció siguin al mateix <e>.
    exc_per_frase = defaultdict(list)
    for k in exc:
        exc_per_frase[k.split("|", 1)[1]].append(k)

    def aplicable(v, grup) -> bool:
        if isinstance(v, dict):
            return any(b[K.ENG_TEXT] == v.get("eng") for b in grup)
        objectius = [v] if isinstance(v, str) else v
        return any(x[K.CAT_TEXT] in objectius for b in grup for x in b[K.CATS])

    per_e = defaultdict(list)
    for b in blocs:
        per_e[b[K.ID_E]].append(b)
        for cat in b[K.CATS]:
            cat[K.EXEMPLES] = []

    c = Control(NOM_PAS)
    saldo0 = foto(blocs)
    c.inicial_de(saldo0)
    tipus_n = Counter()
    per_defecte, exc_no_aplicades, sense_desti = [], [], []
    total = 0
    exc_usades = set()

    for id_e, grup in per_e.items():
        exemples = grup[0][K.EXEMPLES_E]
        for ex in exemples:
            se, sc = ex[K.SENT_ENG].strip(), ex[K.SENT_CAT].strip()
            if not se and not sc:
                continue
            total += 1
            clau = f"{id_e}|{ex[K.SENT_ENG]}|{ex[K.SENT_CAT]}"
            if clau not in exc:
                for k in exc_per_frase.get(f"{ex[K.SENT_ENG]}|{ex[K.SENT_CAT]}", []):
                    if k not in exc_usades and aplicable(exc[k]["valor"], grup):
                        clau = k
                        tipus_n["excepcio trobada per la frase (id_e canviat)"] += 1
                        break

            # 1. excepció manual
            if clau in exc:
                exc_usades.add(clau)
                v = exc[clau]["valor"]
                fet = False
                if isinstance(v, dict):
                    blocs_eng = [b for b in grup if b[K.ENG_TEXT] == v.get("eng")]
                    for b in blocs_eng:
                        if v.get("cat"):
                            dest = [(x, "excepcio") for x in b[K.CATS] if x[K.CAT_TEXT] == v["cat"]]
                        else:
                            dest = [(x, "excepcio+" + t) for x, t in assignar_cats(b[K.CATS], se, sc)]
                        for x, t in dest:
                            posa(x, se, sc, t)
                            fet = True
                else:
                    # 28/11: la traducció la diu l'excepció; la PARAULA, la que surt a la frase (abans anava a
                    # totes les del <e>: «This is unspeakable.» també a indefinable, ineffable…)
                    objectius = [v] if isinstance(v, str) else v
                    co = [b for b in coincidents(grup, se) if any(x[K.CAT_TEXT] in objectius for x in b[K.CATS])]
                    for b in (co or grup):
                        for x in b[K.CATS]:
                            if x[K.CAT_TEXT] in objectius:
                                posa(x, se, sc, "excepcio")
                                fet = True
                if fet:
                    tipus_n["excepcio"] += 1
                    continue
                exc_no_aplicades.append({"clau": clau, "valor": json.dumps(v, ensure_ascii=False)})

            # 2. l'<eng>
            coincid = coincidents(grup, se)
            trivial = False
            if not coincid and len(grup) == 1:
                coincid, trivial = list(grup), True

            # 3. la traducció
            assignat = False
            for b in coincid:
                for x, t in assignar_cats(b[K.CATS], se, sc):
                    posa(x, se, sc, t + ("_eng_trivial" if trivial else ""))
                    tipus_n[t + ("_eng_trivial" if trivial else "")] += 1
                    assignat = True
            if assignat:
                continue

            # 4. no es perd res
            b = coincid[0] if coincid else grup[0]
            x = primera_traduccio(b)
            if x is None:
                sense_desti.append({"id_e": id_e, "eng": se, "cat": sc})
                continue
            posa(x, se, sc, "per_defecte")
            tipus_n["per_defecte"] += 1
            per_defecte.append({"id_e": id_e, "eng_text": b[K.ENG_TEXT], "traduccio": x[K.CAT_TEXT],
                                "motiu": "cap <eng> coincideix" if not coincid else "cap traducció coincideix",
                                "eng": se, "cat": sc,
                                "altres_traduccions": " | ".join(y[K.CAT_TEXT] for y in b[K.CATS] if y is not x)})

    # comprovació: cada exemple de cada <e> és almenys a una traducció
    rebuts = {(b[K.ID_E], e["eng"], e["cat"]) for b in blocs for x in b[K.CATS] for e in x[K.EXEMPLES]}
    esperats = {(id_e, ex[K.SENT_ENG].strip(), ex[K.SENT_CAT].strip()) for id_e, g in per_e.items()
                for ex in g[0][K.EXEMPLES_E] if ex[K.SENT_ENG].strip() or ex[K.SENT_CAT].strip()}
    perduts = esperats - rebuts
    for b in blocs:
        b.pop(K.EXEMPLES_E, None)
    final = foto(blocs)
    c.reparteix(saldo0, final, {"exemples de l'<e> → traducció": lambda k: True})
    c.final_de(final)
    n_vegades = Counter((b[K.ID_E], e["eng"], e["cat"]) for b in blocs for x in b[K.CATS] for e in x[K.EXEMPLES])
    c.resum("frases úniques de l'XML que han arribat a alguna traducció", len(esperats), len(esperats & set(n_vegades)))
    c.resum("frases que van a més d'una traducció (coincideixen amb diverses)", None,
            sum(1 for v in n_vegades.values() if v > 1), "per això les frases finals són més que les úniques")

    c.resum("exemples diferents de l'XML", len(esperats), len(esperats))
    c.resum("exemples perduts (no han arribat a cap traducció)", 0, len(perduts))
    c.resum("excepcions de la v4 aplicades", len(exc), len(exc_usades) - len(exc_no_aplicades),
            "les que no s'han pogut aplicar surten al full 'excepcions_no_aplicades'")
    c.resum("assignats per defecte (per revisar)", None, len(per_defecte), "full 'per_defecte'")
    for t, n in tipus_n.most_common():
        c.nota(f"{t}: {n}")
    c.full("per_defecte", ["id_e", "eng_text", "traduccio", "motiu", "eng", "cat", "altres_traduccions"], per_defecte)
    for k in exc:                                       # v6: les que no han trobat cap frase
        if k not in exc_usades:
            exc_no_aplicades.append({"clau": k, "valor": json.dumps(exc[k]["valor"], ensure_ascii=False)})
    c.full("excepcions_no_aplicades", ["clau", "valor"], exc_no_aplicades)
    c.full("perduts", ["id_e", "eng", "cat"], [{"id_e": a, "eng": b, "cat": d} for a, b, d in sorted(perduts)] + sense_desti)

    with open(SORTIDA, "w", encoding="utf-8") as f:
        json.dump(blocs, f, ensure_ascii=False, separators=(",", ":"))
    ruta_c = c.desa()
    print(f"{total} exemples → {SORTIDA}")
    print(f"  excepcions: {tipus_n['excepcio']} · per defecte: {len(per_defecte)} · perduts: {len(perduts)}")
    print(f"Control: {ruta_c}  ·  {'TOT QUADRA' if c.tot_quadra() else 'HI HA DIFERÈNCIES: mira el full resum'}")


if __name__ == "__main__":
    main()
