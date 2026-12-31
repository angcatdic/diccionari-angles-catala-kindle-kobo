"""
convertir_pegats_v6.py — els pegats de la v5 (per número de línia) → pegats de la v6 (per text)
═══════════════════════════════════════════════════════════════════════════════
Es fa UNA SOLA VEGADA, per passar a la v6 (19/12/2026). Per a cada pegat de la v5:
  1. agafa el seu <e> als XML de la v5 (C:\\dicK_v5\\xml_font, on el número de línia és bo);
  2. busca a les dades noves (xml_font) el bloc que més s'hi assembla, sense tenir en compte
     la IPA ni l'ordre dels atributs;
  3. decideix:
       - JA APLICAT: al bloc nou hi ha la línia nova i no la vella → es treu (Softcatalà ja ho ha fet);
       - APLICABLE: hi ha la línia vella → es guarda per al pas 00, amb el text del bloc com a «context»;
       - ALTRES (Softcatalà ho ha canviat d'una altra manera, o ja no hi és) → es treu
         (revisats un per un amb el Salvador el 19/12: pegats_v5_contra_v6_pistes.xlsx).
  Els pegats NOUS de la v6 van a part, a registre\\pegats_v6_nous.json (el pas 00 llegeix tots dos).

ÚS (des de C:\\dicK):   python scripts\\convertir_pegats_v6.py
ENTRADA: registre\\pegats.json · registre\\pegats_manuals.json · C:\\dicK_v5\\xml_font · xml_font
SORTIDA: registre\\pegats_v6.json · registre\\pegats_v6_trets.xlsx
"""
from __future__ import annotations

import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from pegats_comu import nl, blocs          # noqa: E402

ARREL = Path(__file__).resolve().parent.parent
V5 = ARREL.parent / "dicK_v5" / "xml_font"
V6 = ARREL / "xml_font"
SORTIDA = ARREL / "registre" / "pegats_v6.json"
TRETS = ARREL / "registre" / "pegats_v6_trets.xlsx"

# Els pegats nous de la v6 ja no són aquí: van a registre\\pegats_v6_nous.json (els llegeix el pas 00).


def main():
    pegats = [dict(p, origen="automàtic") for p in json.loads((ARREL / "registre" / "pegats.json").read_text(encoding="utf-8"))]
    pegats += [dict(p, origen="manual") for p in json.loads((ARREL / "registre" / "pegats_manuals.json").read_text(encoding="utf-8"))]
    l5 = {f.name: f.read_text(encoding="utf-8").split("\n") for f in V5.glob("*.xml")}
    l6 = {f.name: f.read_text(encoding="utf-8").split("\n") for f in V6.glob("*.xml")}

    # blocs de la v6, normalitzats, i un índex de línia <eng>/<cat> → blocs
    b6, per_linia = [], defaultdict(set)
    for f, ls in sorted(l6.items()):
        for a, b in blocs(ls):
            n = [nl(x) for x in ls[a:b + 1]]
            b6.append((f, a, n))
            for x in n:
                per_linia[x].add(len(b6) - 1)

    guardats, trets, n = [], [], Counter()
    for p in pegats:
        ls, i = l5.get(p["fitxer"]), int(p["linia"]) - 1
        if not ls or i >= len(ls) or ls[i] != p["vella"]:
            trets.append(dict(p, motiu="ja no quadrava a la v5")); n["ja no quadrava a la v5"] += 1
            continue
        a, b = next((x, y) for x, y in blocs(ls) if x <= i <= y)
        b5 = [nl(x) for x in ls[a:b + 1]]
        vella = nl(p["vella"])
        nova = None if p["nova"] is None else "\n".join(nl(x) for x in p["nova"].split("\n"))
        context = [x for x in b5 if x != vella and x.startswith(("<eng", "<cat"))]
        punts = Counter(j for x in context for j in per_linia.get(x, ()))
        for j in per_linia.get(vella, ()):
            punts[j] += 0.5
        if nova and "\n" not in nova:
            for j in per_linia.get(nova, ()):
                punts[j] += 0.5
        if not punts:
            trets.append(dict(p, motiu="no trobo el bloc a la v6")); n["no trobo el bloc"] += 1
            continue
        j = punts.most_common(1)[0][0]
        linies = b6[j][2]
        nova_hi_es = nova is not None and all(x in linies for x in nova.split("\n"))
        if vella in linies and not nova_hi_es:
            # quina ocurrència és (si hi ha blocs idèntics al mateix fitxer, el pas 00 tria el mateix)
            iguals = sorted((x, y) for x, y in blocs(ls) if [nl(z) for z in ls[x:y + 1]] == b5)
            guardats.append({"id": p["id"], "tipus": p["tipus"], "que": p.get("que", ""), "origen": p["origen"],
                             "context": context, "ocurrencia": iguals.index((a, b)) + 1,
                             "vella": vella, "nova": nova})
            n["aplicable"] += 1
        else:
            motiu = "ja aplicat per Softcatalà" if (nova_hi_es or (nova is None and vella not in linies)) \
                else "Softcatalà ho ha canviat d'una altra manera (revisat el 19/12)"
            trets.append(dict(p, motiu=motiu)); n[motiu] += 1

    SORTIDA.write_text(json.dumps(guardats, ensure_ascii=False, indent=1), encoding="utf-8")
    from openpyxl import Workbook
    wb = Workbook(); ws = wb.active; ws.title = "trets"
    cols = ["motiu", "origen", "id", "tipus", "que", "fitxer", "linia", "vella", "nova"]
    ws.append(cols)
    for p in sorted(trets, key=lambda x: x["motiu"]):
        ws.append([str(p.get(c)) if p.get(c) is not None else "" for c in cols])
    wb.save(TRETS)
    print(f"{len(pegats)} pegats de la v5:")
    for k, v in n.most_common():
        print(f"  {k}: {v}")
    print(f"→ {SORTIDA} ({len(guardats)} pegats) · {TRETS} ({len(trets)} trets)")


if __name__ == "__main__":
    main()
