"""
mesura_grups_v6.py — PUNT 0 del pla de la v6: les traduccions de grup, encaixen amb cada paraula?
═══════════════════════════════════════════════════════════════════════════════
Softcatalà agrupa en un <e> diverses <eng> amb les mateixes <cat>. Nosaltres fem una entrada per a
cada <eng> amb TOTES les traduccions del grup, i algunes no encaixen amb la paraula tota sola
(brother and sister → «germanes»; siblings → «fills»). Això és una MESURA, no canvia res:
  1. tria a l'atzar 300 <e> amb 2 o més <eng> (sempre les mateixes: llavor fixa);
  2. la IA mira cada parella (paraula anglesa, traducció) i diu si la traducció va bé per a aquella
     paraula TOTA SOLA: bé / dubtós / no, amb el motiu;
  3. un Excel amb els percentatges i la llista dels «no» i «dubtós», per revisar-los a mà.
Les respostes es desen a memoria\\mesura_grups_v6.json a mesura que arriben (si es talla, continua).

CLAU: $env:ANTHROPIC_API_KEY = (Get-Content C:\\ClausAI\\claude_api_key.txt -Raw).Trim()
ÚS (des de C:\\dicK):   python scripts\\mesura_grups_v6.py          (--mostra N: una altra mida)
ENTRADA: xml\\*.xml (els de Softcatalà amb els pegats, sortida del pas 00)
SORTIDA: memoria\\mesura_grups_v6.json · control\\mesura_grups_v6.xlsx
"""
from __future__ import annotations

import json
import os
import random
import re
import sys
import time
import urllib.error
import urllib.request
import xml.etree.ElementTree as ET
from collections import Counter
from pathlib import Path

ARREL = Path(__file__).resolve().parent.parent
XML = ARREL / "xml"
MEM = ARREL / "memoria" / "mesura_grups_v6.json"
SORTIDA = ARREL / "control" / "mesura_grups_v6.xlsx"
MODEL = "claude-sonnet-5-5"
MOSTRA = int(sys.argv[sys.argv.index("--mostra") + 1]) if "--mostra" in sys.argv else 300
PER_CONSULTA = 10
LLAVOR = 20261221

PROMPT = """Ets un lexicògraf d'un diccionari anglès-català per a lectors de novel·les en anglès.

El diccionari de Softcatalà agrupa en un mateix bloc diverses paraules angleses (sinònims o variants) amb les mateixes traduccions catalanes. El nostre diccionari en fa una ENTRADA PER A CADA PARAULA ANGLESA, i a cada entrada hi posa TOTES les traduccions del bloc. De vegades una traducció va bé per a una paraula del bloc però no per a una altra: per exemple, al bloc {brothers; brother and sister; siblings} → {germans, germanes}, «germanes» va bé per a «siblings» però NO per a «brother and sister» (sempre és un noi i una noia: en català, només «germans»).

Per a cada bloc, mira cada parella (paraula anglesa, traducció catalana) i decideix si aquella traducció és correcta per a aquella paraula anglesa TOTA SOLA, tal com la trobaria un lector en una novel·la:
- "bé": és una traducció correcta d'aquella paraula (encara que no sigui la més habitual);
- "dubtós": només en alguns contextos, o és massa general o massa concreta;
- "no": és incorrecta per a aquella paraula (sentit diferent, número o gènere que no hi encaixa, una altra categoria…).
Tingues en compte la definició, l'àrea i els exemples, si n'hi ha. No jutgis si falten traduccions: només si les que hi ha encaixen.

Respon NOMÉS amb una llista JSON amb les parelles que NO són "bé" (les altres s'entén que estan bé):
[{"bloc": "id", "eng": "paraula anglesa", "cat": "traducció", "veredicte": "no" o "dubtós", "motiu": "explicació breu en català"}, ...]
Si totes les parelles d'un bloc estan bé, no n'hi posis cap.

"""


def blocs_xml():
    """[(id_e, fitxer, text del bloc per a la IA, [eng], [cat])] de tots els <e> amb 2 o més <eng>."""
    out = []
    for f in sorted(XML.glob("*.xml")):
        for i, e in enumerate(ET.parse(f).getroot().iter("e"), 1):
            engs = [x for x in e.findall("eng") if (x.text or "").strip()]
            cats = [x for x in e.findall("cat") if (x.text or "").strip()]
            if len(engs) < 2 or not cats:
                continue
            def desc(x, extra=("feminine", "plural", "grammar", "tags", "before", "after", "remark", "comment")):
                atr = "; ".join(f"{k}={x.get(k)}" for k in extra if x.get(k))
                return f"{x.text.strip()} ({x.get('class', '')}{'; ' + atr if atr else ''})"
            linies = [f"BLOC id {f.stem}_{i}"]
            for k in ("def_eng", "def_cat", "area", "remark", "scientific_name"):
                if e.get(k):
                    linies.append(f"  {k}: {e.get(k)}")
            linies.append("  paraules angleses: " + " | ".join(desc(x) for x in engs))
            linies.append("  traduccions: " + " | ".join(desc(x) for x in cats))
            for ex in e.findall("example")[:2]:
                linies.append(f"  exemple: {ex.get('sent_eng', '')} — {ex.get('sent_cat', '')}")
            out.append((f"{f.stem}_{i}", f.name, "\n".join(linies),
                        [x.text.strip() for x in engs], [x.text.strip() for x in cats]))
    return out


def consulta(clau_api: str, text: str) -> list:
    cos = json.dumps({"model": MODEL, "max_tokens": 6000,
                      "messages": [{"role": "user", "content": PROMPT + text}]}).encode("utf-8")
    req = urllib.request.Request("https://api.anthropic.com/v1/messages", data=cos, method="POST",
                                 headers={"x-api-key": clau_api, "anthropic-version": "2023-06-01",
                                          "content-type": "application/json"})
    for intent in range(4):
        try:
            with urllib.request.urlopen(req, timeout=180) as r:
                resp = json.loads(r.read().decode("utf-8"))
            txt = "".join(p.get("text", "") for p in resp.get("content", []))
            m = re.search(r"\[.*\]", txt, re.S)
            return json.loads(m.group(0)) if m else []
        except urllib.error.HTTPError as e:
            detall = e.read().decode("utf-8", "replace")[:500]
            if 400 <= e.code < 500 and e.code != 429:
                raise RuntimeError(f"L'API diu {e.code}: {detall}")
            time.sleep(20 * (intent + 1))
        except (urllib.error.URLError, TimeoutError, json.JSONDecodeError) as e:
            print(f"    error ({e}); torno a provar")
            time.sleep(10 * (intent + 1))
    raise RuntimeError("La IA no respon. Torna a executar més tard: el que ja s'ha fet és desat.")


def main():
    tots = blocs_xml()
    mostra = random.Random(LLAVOR).sample(tots, min(MOSTRA, len(tots)))
    mem = json.loads(MEM.read_text(encoding="utf-8")) if MEM.exists() else {"model": MODEL, "respostes": {}}
    falten = [b for b in mostra if b[0] not in mem["respostes"]]
    print(f"<e> amb 2 o més <eng>: {len(tots)} · mostra: {len(mostra)} · per preguntar: {len(falten)}")
    if falten:
        clau_api = os.environ.get("ANTHROPIC_API_KEY", "").strip()
        if not clau_api:
            sys.exit("No trobo la clau. Escriu primer:\n"
                     "  $env:ANTHROPIC_API_KEY = (Get-Content C:\\ClausAI\\claude_api_key.txt -Raw).Trim()")
        for i in range(0, len(falten), PER_CONSULTA):
            tros = falten[i:i + PER_CONSULTA]
            print(f"  consulta {i // PER_CONSULTA + 1} de {(len(falten) - 1) // PER_CONSULTA + 1}")
            resp = consulta(clau_api, "\n\n".join(b[2] for b in tros))
            for b in tros:
                mem["respostes"][b[0]] = [r for r in resp if str(r.get("bloc")) == b[0]]
            MEM.write_text(json.dumps(mem, ensure_ascii=False, indent=1), encoding="utf-8")

    # ── resultats ──
    parelles, per_veredicte, e_amb = 0, Counter(), Counter()
    per_n = {}
    files = []
    for id_e, fitxer, _, engs, cats in mostra:
        parelles += len(engs) * len(cats)
        rs = [r for r in mem["respostes"].get(id_e, []) if r.get("veredicte") in ("no", "dubtós")]
        vs = {r["veredicte"] for r in rs}
        e_amb["algun «no»" if "no" in vs else "només «dubtós»" if vs else "tot bé"] += 1
        g = min(len(engs), 5)
        per_n.setdefault(g, Counter())["blocs"] += 1
        per_n[g]["amb algun no"] += "no" in vs
        for r in rs:
            per_veredicte[r["veredicte"]] += 1
            files.append({"veredicte": r["veredicte"], "id_e": id_e, "fitxer": fitxer, "eng": r.get("eng", ""),
                          "cat": r.get("cat", ""), "motiu": r.get("motiu", ""),
                          "totes les eng": " | ".join(engs), "totes les cat": " | ".join(cats), "revisio": ""})
    bé = parelles - sum(per_veredicte.values())
    from openpyxl import Workbook
    from openpyxl.styles import Font
    wb = Workbook()
    ws = wb.active
    ws.title = "resum"
    ws.append(["", "quantes", "%"])
    ws.append([f"<e> amb 2 o més <eng> (de tot el diccionari)", len(tots), ""])
    ws.append(["<e> de la mostra", len(mostra), ""])
    for k in ("tot bé", "només «dubtós»", "algun «no»"):
        ws.append([f"  <e> amb {k}", e_amb[k], round(100 * e_amb[k] / len(mostra), 1)])
    ws.append(["parelles (paraula anglesa × traducció) de la mostra", parelles, ""])
    ws.append(["  bé", bé, round(100 * bé / parelles, 1)])
    for k in ("dubtós", "no"):
        ws.append([f"  {k}", per_veredicte[k], round(100 * per_veredicte[k] / parelles, 1)])
    ws.append([])
    ws.append(["segons el nombre de paraules angleses del bloc", "blocs", "amb algun «no»"])
    for g in sorted(per_n):
        ws.append([f"  {g}{'+' if g == 5 else ''} paraules", per_n[g]["blocs"], per_n[g]["amb algun no"]])
    ws.column_dimensions["A"].width = 55
    for c in ws[1]:
        c.font = Font(bold=True)
    ws2 = wb.create_sheet("no i dubtós")
    cols = ["veredicte", "eng", "cat", "motiu", "totes les eng", "totes les cat", "id_e", "fitxer", "revisio"]
    ws2.append(cols)
    for f in sorted(files, key=lambda x: (x["veredicte"] != "no", x["id_e"])):
        ws2.append([f[c] for c in cols])
    for c, w in zip("ABCDEFGHI", [10, 28, 24, 60, 50, 50, 12, 24, 20]):
        ws2.column_dimensions[c].width = w
    for c in ws2[1]:
        c.font = Font(bold=True)
    ws2.freeze_panes = "B2"
    ws2.auto_filter.ref = ws2.dimensions
    SORTIDA.parent.mkdir(exist_ok=True)
    wb.save(SORTIDA)
    print(f"Mostra: {len(mostra)} <e>, {parelles} parelles → bé {bé} · dubtós {per_veredicte['dubtós']} · no {per_veredicte['no']}")
    print(f"  <e> amb algun «no»: {e_amb['algun «no»']} ({100 * e_amb['algun «no»'] / len(mostra):.0f}%)")
    print(f"→ {SORTIDA}")


if __name__ == "__main__":
    main()
