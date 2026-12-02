"""
08_regions.py — PAS 08 de la v5: regions, registre i grafies UK com a variant
═══════════════════════════════════════════════════════════════════════════════
1. MARQUES (el 6a de la v4, mecànic):
     UK / US / AU / IN / CA  → `region`   (es treuen dels tags)
     slang                   → `register` (es treu dels tags)
     Scottish i la resta es queden als tags.
2. GRAFIES (decidit el 28/10 i el 29/10): cada bloc UK/AU/IN/CA busca el seu
   company dins la mateixa <e>, amb el mateix POS, que no sigui forma curta
   ni regional (primer els marcats US, després els que no porten regió).
   És la MATEIXA paraula escrita diferent si (sense el "to" dels verbs):
     a) la parella (o cada parella de mots que canvia) és a VarCon
        (memoria\varcon_parelles.json: colour/color, cheque/check, tyre/tire…), o
     b) només canvien les terminacions regulars: -our/-or, -ise/-ize,
        -isation/-ization, -re/-er, ae/oe → e, ll/l, -xion/-ction, -ogue/-og,
        -mme/-m, -ence/-ense, -eable/-able, plough/plow, grey/gray, guionets i espais.
   Llavors `variant_de` = {id del lema, tipus "regio", nota = la regió}:
   sortirà a la línia 3 del lema. Si no, són paraules diferents
   (tinned/canned, hairgrip/bobby pin): només la marca.
   (La distància de Levenshtein ≤ 0,35 de la v4 NO serveix: deia que
   blackboard/chalkboard o whilst/while eren la mateixa paraula, i que
   cheque/check o metre/meter no ho eren. Ara només es mostra al control.)
   El company sense marca NO rep cap marca US aquí (això és feina del registre).
3. GRAFIES JUNTES / SEPARADES / AMB GUIÓ (decidit el 18/11, cas 15 de les proves
   al Kindle): dins la mateixa <e>, amb el mateix POS, els blocs el text dels quals
   és igual sense espais ni guions (smoke screen / smokescreen, on line / on-line /
   online) són la mateixa paraula: el lema és el que Softcatalà posa PRIMER a
   l'XML i els altres en són variants (`variant_de` tipus "grafia"): línia 3 i
   lupa. En <e> diferents (well known / well-known) no es toquen.
CONTROL: conciliació (especificacio_controls.md): «tags → region / register»,
   «grafia UK → variant», «grafia junta/separada → variant».

ÚS (des de C:\\dicK):   python scripts\\08_regions.py
ENTRADA: json\\07_formes_curtes.json · memoria\\varcon_parelles.json
SORTIDA: json\\08_regions.json · control\\08_regions.xlsx
"""
from __future__ import annotations

import json
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import esquema as E                      # noqa: E402
from esquema import K                    # noqa: E402
from control import Control, ARREL       # noqa: E402

NOM_PAS = "08_regions"
ENTRADA = ARREL / "json" / "07_formes_curtes.json"
SORTIDA = ARREL / "json" / f"{NOM_PAS}.json"

VARCON = ARREL / "memoria" / "varcon_parelles.json"
LLINDAR_V4 = 0.35                        # només per al control
NO_US = E.REGIONS - {"US"}

REGLES = [(r"ll", "l"), (r"our", "or"), (r"ae", "e"), (r"oe", "e"), (r"grey", "gray"), (r"plough", "plow"),
          (r"([iy])s(e|es|ed|ing|er|ers|able|m|ms|t|ts)\b", r"\1z\2"), (r"([iy])sation", r"\1zation"),
          (r"([^aeiou])re(s|d)?\b", r"\1er\2"), (r"xion", "ction"), (r"eable\b", "able"),
          (r"ogue(s)?\b", r"og\1"), (r"mme(s)?\b", r"m\1"), (r"ence\b", "ense"), (r"[- ]", "")]


def sense_to(t: str) -> str:
    return re.sub(r"^(to|not to) ", "", t.lower().strip())


def regular(t: str) -> str:
    t = sense_to(t)
    for a, b in REGLES:
        t = re.sub(a, b, t)
    return t


def carregar_varcon():
    dades = json.loads(VARCON.read_text(encoding="utf-8"))
    return {frozenset(p) for p in dades["parelles"]}


def mot_varcon(a, b, P):
    return a == b or frozenset((a, b)) in P


def mateixa_paraula(x: str, y: str, P) -> str:
    """'' si no ho és; si ho és, el motiu: 'varcon' o 'regular'."""
    a, b = sense_to(x), sense_to(y)
    if a == b:
        return ""
    if frozenset((a, b)) in P:
        return "varcon"
    wa, wb = a.split(" "), b.split(" ")
    if len(wa) == len(wb):
        ok = True
        for p, q in zip(wa, wb):
            if p == q or mot_varcon(p, q, P):
                continue
            pp, qq = p.split("-"), q.split("-")
            if len(pp) == len(qq) and all(mot_varcon(r, s, P) for r, s in zip(pp, qq)):
                continue
            ok = False
            break
        if ok:
            return "varcon"
    return "regular" if regular(x) == regular(y) else ""


def distancia(a: str, b: str) -> float:
    a, b = a.lower(), b.lower()
    if not a or not b:
        return 1.0
    p = list(range(len(b) + 1))
    for i, ca in enumerate(a, 1):
        q = [i]
        for j, cb in enumerate(b, 1):
            q.append(min(p[j] + 1, q[j - 1] + 1, p[j - 1] + (ca != cb)))
        p = q
    return p[-1] / max(len(a), len(b))


def es_curta(b):
    return bool(set(b[K.TAGS_ENG]) & E.TAGS_FORMA_CURTA)


def main():
    with open(ENTRADA, encoding="utf-8") as f:
        blocs = json.load(f)

    c = Control(NOM_PAS)
    c.inicial(blocs)

    # 1. marques
    n_tags_abans = Counter(t for b in blocs for t in b[K.TAGS_ENG])
    marcats = [b for b in blocs if set(b[K.TAGS_ENG]) & (E.REGIONS | E.REGISTRES)]
    t_marques = c.abans("tags → region / register", marcats)
    for b in blocs:
        b[K.REGION] = [t for t in b[K.TAGS_ENG] if t in E.REGIONS]
        b[K.REGISTER] = [t for t in b[K.TAGS_ENG] if t in E.REGISTRES]
        b[K.TAGS_ENG] = [t for t in b[K.TAGS_ENG] if t not in E.REGIONS and t not in E.REGISTRES]
        b.setdefault(K.VARIANT_DE, None)
    c.despres(t_marques, marcats)
    n_reg = Counter(r for b in blocs for r in b[K.REGION])
    n_rgs = Counter(r for b in blocs for r in b[K.REGISTER])
    for t in sorted(E.REGIONS):
        c.resum(f"tag {t} → region", n_tags_abans[t], n_reg[t])
    for t in sorted(E.REGISTRES):
        c.resum(f"tag {t} → register", n_tags_abans[t], n_rgs[t])

    # 2. grafies
    per_e = defaultdict(list)
    for b in blocs:
        per_e[b[K.ID_E]].append(b)

    P = carregar_varcon()
    casos = Counter()
    variants, diferents, sols, revisar, identics = [], [], [], [], []
    for grup in per_e.values():
        for b in grup:
            reg = set(b[K.REGION]) & NO_US
            if not reg or es_curta(b):
                continue
            base = [y for y in grup if y is not b and y[K.POS_ENG] == b[K.POS_ENG]
                    and not es_curta(y) and not (set(y[K.REGION]) & NO_US)]
            fila = {"id": b[K.ID], "eng_text": b[K.ENG_TEXT], "region": " ".join(b[K.REGION]),
                    "engs_de_l_e": " | ".join(y[K.ENG_TEXT] for y in grup)}
            for y in base:
                if sense_to(y[K.ENG_TEXT]) == sense_to(b[K.ENG_TEXT]):
                    identics.append({**fila, "company_id": y[K.ID], "company": y[K.ENG_TEXT],
                                     "company_region": " ".join(y[K.REGION])})
            if not base:
                casos["sense company dins l'<e>"] += 1
                sols.append(fila)
                continue
            femeni = bool(b[K.DERIVA_DE])
            cands = [(y, mateixa_paraula(b[K.ENG_TEXT], y[K.ENG_TEXT], P)) for y in base]
            bons = [(y, m) for y, m in cands if m]
            if bons:
                # primer US, després el mateix gènere, després el més semblant
                y, motiu = min(bons, key=lambda t: ("US" not in t[0][K.REGION],
                                                    bool(t[0][K.DERIVA_DE]) != femeni,
                                                    distancia(b[K.ENG_TEXT], t[0][K.ENG_TEXT])))
                d = distancia(b[K.ENG_TEXT], y[K.ENG_TEXT])
                t_v = c.abans("grafia UK → variant", [b])
                b[K.VARIANT_DE] = {"id": y[K.ID], "tipus": "regio", "nota": " ".join(sorted(reg))}
                c.despres(t_v, [b])
                marca = "US" if "US" in y[K.REGION] else "sense marca"
                casos[f"variant, company {marca}"] += 1
                variants.append({**fila, "company_id": y[K.ID], "company": y[K.ENG_TEXT],
                                 "company_region": " ".join(y[K.REGION]), "motiu": motiu, "distancia": round(d, 3)})
                continue
            us = [y for y in base if "US" in y[K.REGION]] or base
            y = min(us, key=lambda t: distancia(b[K.ENG_TEXT], t[K.ENG_TEXT]))
            d = distancia(b[K.ENG_TEXT], y[K.ENG_TEXT])
            f2 = {**fila, "company_id": y[K.ID], "company": y[K.ENG_TEXT],
                  "company_region": " ".join(y[K.REGION]), "motiu": "", "distancia": round(d, 3)}
            casos["paraula diferent"] += 1
            diferents.append(f2)
            if d <= LLINDAR_V4 and sense_to(y[K.ENG_TEXT]) != sense_to(b[K.ENG_TEXT]):
                revisar.append(f2)

    # 3. grafies juntes / separades / amb guió / amb una altra puntuació (mateixa <e>, mateix POS): el primer de l'XML és el lema
    juntes = []
    for grup in per_e.values():
        per_forma = defaultdict(list)
        for b in grup:
            if b[K.VARIANT_DE] or b[K.SEE] or es_curta(b):
                continue
            # 30/11 (cas 33): també les que només canvien per la puntuació (ha, ha, ha! / ha! ha! ha!)
            per_forma[(re.sub(r"[\s\-.,;:!?'’/\"]", "", sense_to(b[K.ENG_TEXT])), b[K.POS_ENG])].append(b)
        for xs in per_forma.values():
            if len({x[K.ENG_TEXT] for x in xs}) < 2:
                continue
            xs.sort(key=lambda x: (x[K.ENG_NUM], x[K.ID]))
            lema = xs[0]
            for b in xs[1:]:
                if b[K.ENG_TEXT] == lema[K.ENG_TEXT]:
                    continue                       # el mateix text repetit: no és cap variant
                t_g = c.abans("grafia junta/separada → variant", [b])
                b[K.VARIANT_DE] = {"id": lema[K.ID], "tipus": "grafia", "nota": ""}
                c.despres(t_g, [b])
                juntes.append({"id": b[K.ID], "eng_text": b[K.ENG_TEXT], "POS": b[K.POS_ENG],
                               "lema_id": lema[K.ID], "lema": lema[K.ENG_TEXT],
                               "engs_de_l_e": " | ".join(y[K.ENG_TEXT] for y in grup)})
    # una variant UK que apuntava a una grafia que ara és variant (sabre rattling → saber rattling →
    # saber-rattling): apunta directament al lema
    per_id = {b[K.ID]: b for b in blocs}
    redirigides = 0
    for b in blocs:
        v = b[K.VARIANT_DE]
        while v and per_id[v["id"]][K.VARIANT_DE]:
            v = {**v, "id": per_id[v["id"]][K.VARIANT_DE]["id"]}
        if v and v["id"] != b[K.VARIANT_DE]["id"]:
            b[K.VARIANT_DE] = v
            redirigides += 1
    c.resum("variants UK redirigides al lema (la seva parella era una grafia variant)", None, redirigides)
    c.resum("grafies juntes / separades / amb guió → variant (mateixa <e>)", None, len(juntes),
            "full 'grafies': el lema és el primer de l'XML")

    n_reg_no_us = sum(1 for b in blocs if set(b[K.REGION]) & NO_US and not es_curta(b))
    c.resum("blocs UK/AU/IN/CA (sense formes curtes) = suma dels casos", n_reg_no_us, sum(casos.values()))
    for k, v in sorted(casos.items()):
        c.resum(k, None, v)
    ids = {b[K.ID] for b in blocs}
    c.resum("variant_de que apunten a un bloc que no existeix", 0,
            sum(1 for b in blocs if b[K.VARIANT_DE] and b[K.VARIANT_DE]["id"] not in ids))
    c.resum("variants el lema de les quals és també variant", 0,
            sum(1 for b in blocs if b[K.VARIANT_DE] and
                any(x[K.ID] == b[K.VARIANT_DE]["id"] and x[K.VARIANT_DE] for x in per_e[b[K.ID_E]])))
    c.resum("paraules diferents que la v4 (Levenshtein ≤ 0,35) feia variant", None, len(revisar),
            "full 'revisar_v4': si alguna és la mateixa paraula, va al registre")
    c.resum("regional idèntic al seu company (error de l'XML)", None, len(identics), "full 'identics': al registre")
    c.nota("Grafies: VarCon / English Speller Database, Copyright 2000-2026 Kevin Atkinson (llicència permissiva; avís a memoria\\varcon_parelles.json)")
    c.final(blocs)
    cols = ["id", "eng_text", "region", "company_id", "company", "company_region", "motiu", "distancia", "engs_de_l_e"]
    c.full("variants", cols, variants)
    c.full("paraules_diferents", cols, diferents)
    c.full("sense_company", ["id", "eng_text", "region", "engs_de_l_e"], sols)
    c.full("revisar_v4", cols, sorted(revisar, key=lambda f: f["distancia"]))
    c.full("grafies", ["id", "eng_text", "POS", "lema_id", "lema", "engs_de_l_e"], juntes)
    c.full("identics", ["id", "eng_text", "region", "company_id", "company", "company_region", "engs_de_l_e"], identics)

    with open(SORTIDA, "w", encoding="utf-8") as f:
        json.dump(blocs, f, ensure_ascii=False, separators=(",", ":"))
    ruta_c = c.desa()
    print(f"{len(blocs)} blocs → {SORTIDA}")
    print("  " + " · ".join(f"{t}: {n_reg[t]}" for t in sorted(n_reg)) + f" · slang: {n_rgs['slang']}")
    for k, v in sorted(casos.items()):
        print(f"  {k}: {v}")
    print(f"Control: {ruta_c}  ·  {'TOT QUADRA' if c.tot_quadra() else 'HI HA DIFERÈNCIES: mira el full resum'}")


if __name__ == "__main__":
    main()
