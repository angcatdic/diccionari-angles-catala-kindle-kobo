"""
00_pegats.py — PAS 00 de la v5: les correccions del registre, aplicades als XML
═══════════════════════════════════════════════════════════════════════════════
Copia els XML de Softcatalà (xml_font, que no es toquen mai) a xml\\ amb els pegats aplicats.
Els pegats són canvis exactes, línia per línia: {id, tipus, fitxer, linia, vella, nova}
(nova = null: es treu la línia; amb salts de línia: s'hi afegeixen elements).
  - registre\\pegats.json            el fa pegats_registre.py a partir del registre unificat
  - registre\\pegats_manuals.json    (si hi és) els que es decideixen a mà, amb el mateix format
Cada pegat comprova que la línia vella hi és TAL QUAL; si no, no s'aplica i surt al control.
Dos pegats a la mateixa línia s'encadenen (la vella del segon és la nova del primer).

CONCILIACIÓ: el saldo dels XML (el mateix recompte que el pas 01) abans i després, amb una columna
per tipus de correcció, mesurada aplicant els tipus un darrere l'altre.

ÚS (des de C:\\dicK):   python scripts\\00_pegats.py
ENTRADA: xml_font\\*.xml · registre\\pegats.json · registre\\pegats_manuals.json
SORTIDA: xml\\*.xml · control\\00_pegats.xlsx
"""
from __future__ import annotations

import importlib.util
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from control import Control, ARREL       # noqa: E402

NOM_PAS = "00_pegats"
FONT = ARREL / "xml_font"
DESTI = ARREL / "xml"
PEGATS = [ARREL / "registre" / "pegats.json", ARREL / "registre" / "pegats_manuals.json"]

_spec = importlib.util.spec_from_file_location("pas01", Path(__file__).resolve().parent / "01_llegir_xml.py")
_pas01 = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_pas01)
saldo_xml = _pas01.saldo_xml


def aplica(linies: list, pegats: list, errors: list) -> list:
    """linies: les del fitxer (cadascuna str o None si ja és treta). Retorna els pegats aplicats."""
    fets = []
    for p in pegats:
        i = int(p["linia"]) - 1
        if i >= len(linies) or linies[i] != p["vella"]:
            errors.append({**p, "ara": linies[i] if i < len(linies) else "(no hi ha la línia)"})
            continue
        linies[i] = p["nova"]
        fets.append(p)
    return fets


def main():
    c = Control(NOM_PAS)
    pegats = []
    for f in PEGATS:
        if f.exists():
            pegats += json.loads(f.read_text(encoding="utf-8"))
            c.nota(f"pegats de: {f.name}")
    fitxers = sorted(p.name for p in FONT.glob("*.xml"))
    linies = {f: (FONT / f).read_text(encoding="utf-8").split("\n") for f in fitxers}
    textos0 = {f: "\n".join(ls) for f, ls in linies.items()}
    saldo0 = Counter()
    for t in textos0.values():
        saldo0.update(saldo_xml(t))
    c.inicial_de(saldo0)

    # un tipus darrere l'altre, en l'ordre del fitxer de pegats: cada columna és el que mou aquell tipus
    per_tipus = defaultdict(list)
    for p in pegats:
        per_tipus[p["tipus"]].append(p)
    errors, fets = [], []
    saldo_fitxer = {f: saldo_xml(textos0[f]) for f in {p["fitxer"] for p in pegats} if f in linies}
    for tipus, ps in per_tipus.items():
        nous = aplica_tipus = [p for p in ps if p["fitxer"] in linies]
        for p in ps:
            if p["fitxer"] not in linies:
                errors.append({**p, "ara": "(no hi ha el fitxer)"})
        fets_t = []
        for f in {p["fitxer"] for p in aplica_tipus}:
            fets_t += aplica(linies[f], [p for p in nous if p["fitxer"] == f], errors)
        mov = Counter()
        for f in {p["fitxer"] for p in fets_t}:
            s1 = saldo_xml("\n".join(l for l in linies[f] if l is not None))
            mov.update(s1)
            mov.subtract(saldo_fitxer[f])
            saldo_fitxer[f] = s1
        c.moviments[f"{tipus} ({len({p['id'] for p in fets_t})})"] = Counter({k: v for k, v in mov.items() if v})
        fets += fets_t

    DESTI.mkdir(exist_ok=True)
    saldo1 = Counter()
    for f in fitxers:
        text = "\n".join(l for l in linies[f] if l is not None)
        (DESTI / f).write_text(text, encoding="utf-8")
        saldo1.update(saldo_xml(text))
    c.final_de(saldo1)

    c.resum("pegats aplicats", len(pegats), len(fets), "full 'no aplicats'")
    c.resum("correccions del registre aplicades", len({p["id"] for p in pegats}), len({p["id"] for p in fets}))
    c.resum("fitxers XML escrits a xml\\", len(fitxers), len(fitxers))
    c.full("aplicats", ["id", "tipus", "fitxer", "linia", "que", "vella", "nova"], fets)
    c.full("no aplicats", ["id", "tipus", "fitxer", "linia", "que", "vella", "ara"], errors)
    ruta = c.desa()
    print(f"{len(fets)} de {len(pegats)} pegats · {len({p['id'] for p in fets})} correccions → {DESTI}")
    print(f"Control: {ruta}  ·  {'TOT QUADRA' if c.tot_quadra() else 'HI HA DIFERÈNCIES: mira el full resum'}")


if __name__ == "__main__":
    main()
