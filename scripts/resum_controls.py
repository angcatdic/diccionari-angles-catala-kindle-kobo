"""
resum_controls.py — EL RESUM DE TOT EL CAMÍ (un sol Excel)
═══════════════════════════════════════════════════════════════════════════════
Ajunta els controls de cada pas (control\\00_pegats.xlsx … control\\14k_kobo.xlsx) i el diccionari muntat
(json\\12_amfitrio.json i json\\13_muntatge.json) en un sol Excel: control\\resum_controls.xlsx.
No torna a comptar les claus: fa servir el que cada pas ja ha comptat.

PESTANYES
  resum           una fila per pas: data i hora, estat (TOT QUADRA o no), «no explicat», xifres grosses
                  + dues comprovacions de tot el camí:
                    · CONTINUÏTAT: el final de cada pas = l'inicial del següent, clau per clau
                    · MATEIXA EXECUCIÓ: les dates van en ordre (00 abans que 01, 01 abans que 02…)
  claus eng, claus cat, subclaus …
                  una fila per clau (en l'ordre del Kindle) i una columna per pas amb el canvi NET
                  (final − inicial): XML | 00 | 01 | … | 13 | final. El detall regla per regla és a
                  l'Excel de cada pas.
  camí dels <eng> on va a parar cada bloc (capçalera, accepció, locució, variant, see…) i de quants
                  blocs està feta cada entrada
  camí de les <cat> com les <cat> de l'XML es copien a cada <eng> i es tornen a ajuntar en traduccions

ÚS (des de C:\\dicK):   python scripts\\resum_controls.py     (després de fer anar tot el camí)
"""
from __future__ import annotations

import datetime
import json
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from control import ARREL                 # noqa: E402
import esquema as E                       # noqa: E402

try:
    import openpyxl
    from openpyxl.styles import Font, PatternFill, Alignment
except ImportError:
    sys.exit("Cal openpyxl:  pip install openpyxl")

DIR = ARREL / "control"
SORTIDA = DIR / "resum_controls.xlsx"
PASSOS = ["00_pegats", "01_llegir_xml", "02_desplegar", "03_normalitzar", "04_femenins", "05_usage",
          "06_exemples", "07_formes_curtes", "08_regions", "09_numerals", "10_etims", "11_flexions",
          "12_amfitrio", "13_muntatge", "14_generar_xhtml", "14k_kobo"]
CONCILIATS = PASSOS[:14]                     # el 14 i el 14k no tenen conciliació (compten l'HTML)
PESTANYES = ["claus eng", "claus cat", "subclaus eng", "subclaus àrea", "subclaus tags", "subclaus eng ocultes",
             "subclaus cat", "subclaus cat ocultes"]
# avisos que ja sabem que surten i per què (si el número canvia, es tornen a marcar)
AVISOS_CONEGUTS = {("03_normalitzar", "verbs sense 'to'"): 2}     # used to · ∅ (aux)
VERD, VERMELL, GRIS = (PatternFill("solid", fgColor=c) for c in ("C6EFCE", "FFC7CE", "EEEEEE"))
B = Font(bold=True)


def llegeix(pas):
    f = DIR / f"{pas}.xlsx"
    if not f.exists():
        return None
    wb = openpyxl.load_workbook(f, read_only=True)
    out = {"fitxer": f, "data": None, "comprovacions": [], "claus": {}}
    files = list(wb["resum"].iter_rows(values_only=True)) if "resum" in wb.sheetnames else []
    if files and files[0] and files[0][0]:
        m = re.search(r"(\d\d/\d\d/\d{4} \d\d:\d\d)", str(files[0][0]))
        if m:
            out["data"] = datetime.datetime.strptime(m.group(1), "%d/%m/%Y %H:%M")
    for r in files:
        if r and r[0] and r[0] != "comprovació" and len(r) >= 4 and isinstance(r[3], (int, float)):
            out["comprovacions"].append((str(r[0]), r[1], r[2], r[3]))
    for sh in PESTANYES:
        if sh not in wb.sheetnames:
            continue
        rows = list(wb[sh].iter_rows(values_only=True))
        if not rows or "inicial" not in rows[0] or "final" not in rows[0]:
            continue
        h = rows[0]
        ii, ff = h.index("inicial"), h.index("final")
        ne = h.index("NO EXPLICAT") if "NO EXPLICAT" in h else None
        for r in rows[1:]:
            if not r or r[0] is None or str(r[0]).startswith("—"):
                continue
            out["claus"][(sh, str(r[0]))] = (r[ii] or 0, r[ff] or 0, (r[ne] or 0) if ne is not None else 0)
    return out


def ordre_files(sh, claus):
    """L'ordre del Kindle (esquema) i després la resta, alfabètic."""
    base = E.ORDRE_CONCILIACIO_ENG if sh in ("claus eng",) else E.ORDRE_CONCILIACIO_CAT if sh == "claus cat" else []
    pos = {k: i for i, k in enumerate(base)}
    return sorted(claus, key=lambda k: (pos.get(k, len(pos)), k))


def camins(c):
    """Camí dels <eng> (blocs del pas 12) i de les <cat>, a partir del diccionari muntat (pas 13)."""
    blocs = json.loads((ARREL / "json" / "12_amfitrio.json").read_text(encoding="utf-8"))
    entrades = json.loads((ARREL / "json" / "13_muntatge.json").read_text(encoding="utf-8"))
    desti = {}                                   # id del bloc → on va
    n_blocs_entrada = Counter()
    n_blocs_acc = Counter()
    trad_de_cats = Counter()                     # quantes còpies de <cat> té cada traducció
    n_amagades = 0
    for e in entrades:
        if e.get("ghost"):
            continue
        ids_e = set()
        cont = [("accepció d'una entrada", e["accepcions"]),
                ("accepció amagada (l'entrada remet sencera a una altra: see)", (e.get("_control") or {}).get("accepcions_amagades", []))]
        cont += [("locució dins una entrada", l["accepcions"]) for l in e["locucions"]]
        for nom, accs in cont:
            for a in accs:
                n_blocs_acc[min(len(a["origen"]), 6)] += 1
                for i in a["origen"]:
                    d = nom
                    if nom == "accepció d'una entrada":
                        d = "accepció d'una entrada (amb see)" if a.get("see") else nom
                    desti[i] = d
                    ids_e.add(i)
                amag = (a.get("_control") or {}).get("traduccions_amagades", [])
                n_amagades += len(amag) + (len(a["traduccions"]) if "amagada" in nom else 0)
                for t in a["traduccions"] + amag:
                    trad_de_cats[min(len(t["origen"]), 6)] += 1
        for v in e["variants"] + [v for l in e["locucions"] for v in l["variants"]]:
            if v["tipus"] != "xml":
                for i in [v["id"]] + v.get("altres_ids", []):
                    desti[i] = f"variant a la línia 3 ({v['tipus'] or 'altres'})"
                    ids_e.add(i)
        n_blocs_entrada[min(len(ids_e), 6)] += 1
    per_desti = Counter(desti.get(b["id"], "NO TROBAT") for b in blocs)
    n_cats_xml = sum(len(b["cats"]) for b in blocs)
    return {"blocs": len(blocs), "per_desti": per_desti, "n_blocs_entrada": n_blocs_entrada,
            "n_blocs_acc": n_blocs_acc, "entrades": sum(1 for e in entrades if not e.get("ghost")),
            "ghosts": sum(1 for e in entrades if e.get("ghost")), "copies_cat": n_cats_xml,
            "traduccions": sum(trad_de_cats.values()), "trad_de_cats": trad_de_cats, "amagades": n_amagades}


def main():
    dades = {p: llegeix(p) for p in PASSOS}
    falten = [p for p, d in dades.items() if d is None]
    wb = openpyxl.Workbook()

    # ── 1. RESUM ──
    ws = wb.active
    ws.title = "resum"
    ws.append([f"RESUM DE TOT EL CAMÍ — {datetime.datetime.now():%d/%m/%Y %H:%M}"])
    ws["A1"].font = Font(bold=True, size=13)
    ws.append([])
    ws.append(["pas", "data i hora", "estat", "comprovacions amb diferència", "files amb «no explicat» ≠ 0",
               "blocs (final)", "entrades (final)", "traduccions (final)"])
    for cel in ws[3]:
        cel.font = B
    problemes = []
    for p in PASSOS:
        d = dades[p]
        if d is None:
            ws.append([p, "", "NO HI HA L'EXCEL"])
            problemes.append(f"{p}: no hi ha l'Excel del control")
            continue
        dif = [x for x in d["comprovacions"] if x[3]
               and not any(x[0].startswith(t) and x[2] == n for (pp, t), n in AVISOS_CONEGUTS.items() if pp == p)]
        coneguts = [x for x in d["comprovacions"] if x[3] and x not in dif]
        ne = [k for k, v in d["claus"].items() if v[2]]
        blocs = d["claus"].get(("claus eng", "(blocs)"), (None, None))[1]
        entr = d["claus"].get(("claus eng", "(entrades)"), (None, None))[1]
        trads = d["claus"].get(("claus cat", "(traduccions)"), (None, None))[1]
        estat = ("TOT QUADRA" + (" (avís conegut)" if coneguts else "")) if not dif and not ne else "HI HA DIFERÈNCIES"
        ws.append([p, d["data"].strftime("%d/%m/%Y %H:%M") if d["data"] else "", estat,
                   "; ".join(f"{x[0]} ({x[3]:+})" for x in dif + coneguts)[:250], len(ne), blocs or None, entr, trads])
        ws.cell(ws.max_row, 3).fill = VERD if estat.startswith("TOT QUADRA") else VERMELL
    ws.append([])

    # continuïtat i ordre de les dates
    cont = []
    for a, b in zip(CONCILIATS, CONCILIATS[1:]):
        da, db = dades[a], dades[b]
        if not da or not db:
            continue
        for k in set(da["claus"]) | set(db["claus"]):
            fa = da["claus"].get(k, (0, 0, 0))[1]
            ib = db["claus"].get(k, (0, 0, 0))[0]
            if fa != ib:
                cont.append((a, b, k[0], k[1], fa, ib))
    dates = [(p, dades[p]["data"]) for p in PASSOS if dades[p] and dades[p]["data"]]
    desordre = [(a, b) for (a, ta), (b, tb) in zip(dates, dates[1:]) if tb < ta]
    for nom, ok, txt in (("continuïtat: final de cada pas = inicial del següent", not cont,
                          f"{len(cont)} claus no quadren (full 'continuïtat')" if cont else "totes les claus"),
                         ("mateixa execució: dates en ordre del 00 al 14k", not desordre,
                          "; ".join(f"{b} és anterior a {a}: torna a fer anar del {b} en endavant" for a, b in desordre)
                          or "en ordre"),
                         ("hi són tots els Excels", not falten, ", ".join(falten) or "tots")):
        ws.append([nom, "", "BÉ" if ok else "MALAMENT", txt])
        ws.cell(ws.max_row, 3).fill = VERD if ok else VERMELL
        if not ok:
            problemes.append(f"{nom}: {txt}")
    if any(ws.cell(r, 3).value == "HI HA DIFERÈNCIES" for r in range(4, 4 + len(PASSOS))):
        problemes.append("algun pas té comprovacions amb diferència (mira la columna D)")
    ws.append([])
    ws.append(["TOT EL CAMÍ QUADRA" if not problemes else "HI HA COSES PER MIRAR: " + " · ".join(problemes)])
    ws.cell(ws.max_row, 1).font = Font(bold=True, size=12)
    ws.cell(ws.max_row, 1).fill = VERD if not problemes else VERMELL
    for col, w in zip("ABCDEFGH", (22, 17, 24, 70, 14, 12, 12, 14)):
        ws.column_dimensions[col].width = w

    # ── 2. LA TAULA DEL CAMÍ, CLAU PER CLAU ──
    for sh in PESTANYES:
        claus = sorted({k[1] for p in CONCILIATS if dades[p] for k in dades[p]["claus"] if k[0] == sh})
        if not claus:
            continue
        w = wb.create_sheet(sh)
        w.append(["clau", "XML"] + [p[:2] for p in CONCILIATS] + ["final"])
        w.append(["", "(inicial)"] + [p[3:] for p in CONCILIATS] + [""])
        for cel in list(w[1]) + list(w[2]):
            cel.font = B
        for clau in ordre_files(sh, claus):
            vals = [dades[p]["claus"].get((sh, clau)) if dades[p] else None for p in CONCILIATS]
            prim = next((v for v in vals if v is not None), (0, 0, 0))
            ult = next((v for v in reversed(vals) if v is not None), (0, 0, 0))
            deltes = [(v[1] - v[0]) if v and v[1] != v[0] else None for v in vals]
            if not prim[0] and not ult[1] and not any(deltes):
                continue
            w.append([clau, prim[0]] + deltes + [ult[1]])
            r = w.max_row
            w.cell(r, 1).font = B if any(deltes) else Font()
            for j in range(len(CONCILIATS)):
                if deltes[j]:
                    w.cell(r, 3 + j).fill = GRIS
        w.freeze_panes = "B3"
        w.column_dimensions["A"].width = 46
        for j in range(len(CONCILIATS) + 2):
            w.column_dimensions[openpyxl.utils.get_column_letter(2 + j)].width = 10

    # ── 3. EL CAMÍ DELS <eng> I DE LES <cat> ──
    try:
        cm = camins(None)
    except FileNotFoundError:
        cm = None
    if cm:
        w = wb.create_sheet("camí dels <eng>")
        x00 = dades["00_pegats"]["claus"].get(("claus eng", "(blocs)"), (None, None, 0)) if dades["00_pegats"] else (None, None)
        x04 = dades["04_femenins"]["claus"].get(("claus eng", "(blocs)"), (None, None, 0)) if dades["04_femenins"] else (None, None)
        w.append(["D'ON VÉNEN ELS BLOCS", "quants"])
        w.append(["<eng> a l'XML de Softcatalà", x00[0]])
        w.append(["  ± pas 00 (pegats del registre)", (x00[1] - x00[0]) if x00[0] is not None else None])
        w.append(["  + pas 04 (femenins anglesos: blocs nous)", (x04[1] - x04[0]) if x04[0] is not None else None])
        w.append(["= blocs", cm["blocs"]])
        w.append([])
        w.append(["ON VAN A PARAR", "blocs"])
        for k, v in cm["per_desti"].most_common():
            w.append(["  → " + k, v])
        w.append(["  total", sum(cm["per_desti"].values())])
        w.append([])
        w.append(["QUÈ HI HA AL DICCIONARI", "quants"])
        w.append(["entrades", cm["entrades"]])
        w.append(["fitxes de remissió (ghosts: formes que són entrada d'una altra paraula)", cm["ghosts"]])
        w.append([])
        w.append(["DE QUANTS BLOCS ESTÀ FETA CADA ENTRADA", "entrades"])
        for n in sorted(cm["n_blocs_entrada"]):
            w.append([f"  {n if n < 6 else '6 o més'} bloc{'s' if n != 1 else ''}", cm["n_blocs_entrada"][n]])
        w.append([])
        w.append(["DE QUANTS BLOCS ESTÀ FETA CADA ACCEPCIÓ (fusions)", "accepcions"])
        for n in sorted(cm["n_blocs_acc"]):
            w.append([f"  {n if n < 6 else '6 o més'} bloc{'s' if n != 1 else ''}", cm["n_blocs_acc"][n]])
        for r in w.iter_rows():
            if r[0].value and not str(r[0].value).startswith(" "):
                r[0].font = B
        w.column_dimensions["A"].width = 75
        w.column_dimensions["B"].width = 12

        w = wb.create_sheet("camí de les <cat>")
        c00 = dades["00_pegats"]["claus"].get(("claus cat", "(traduccions)"), (None, None, 0)) if dades["00_pegats"] else (None, None)
        w.append(["LES <cat>", "quantes"])
        w.append(["<cat> a l'XML de Softcatalà", c00[0]])
        w.append(["  ± pas 00 (pegats)", (c00[1] - c00[0]) if c00[0] is not None else None])
        w.append(["còpies després de desplegar (cada <cat> va a cada <eng> del seu <e>) i dels femenins", cm["copies_cat"]])
        w.append(["traduccions (les repetides de la mateixa accepció, ajuntades)", cm["traduccions"]])
        w.append(["  de les quals amagades (l'accepció remet amb see: es veuen les del destí)", cm["amagades"]])
        w.append(["  visibles al diccionari", cm["traduccions"] - cm["amagades"]])
        w.append([])
        w.append(["DE QUANTES CÒPIES ESTÀ FETA CADA TRADUCCIÓ", "traduccions"])
        for n in sorted(cm["trad_de_cats"]):
            w.append([f"  {n if n < 6 else '6 o més'}", cm["trad_de_cats"][n]])
        for r in w.iter_rows():
            if r[0].value and not str(r[0].value).startswith(" "):
                r[0].font = B
        w.column_dimensions["A"].width = 85
        w.column_dimensions["B"].width = 12

    if cont:
        w = wb.create_sheet("continuïtat")
        w.append(["pas", "següent", "pestanya", "clau", "final del pas", "inicial del següent"])
        for x in cont:
            w.append(list(x))
    wb.save(SORTIDA)
    print(f"Resum: {SORTIDA}")
    print("TOT EL CAMÍ QUADRA" if not problemes else "HI HA COSES PER MIRAR:\n  " + "\n  ".join(problemes))


if __name__ == "__main__":
    main()
