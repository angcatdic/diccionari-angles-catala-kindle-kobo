"""
00_pegats.py — PAS 00 de la v6: les correccions del registre, aplicades als XML
═══════════════════════════════════════════════════════════════════════════════
Copia els XML de Softcatalà (xml_font, que no es toquen mai) a xml\\ amb els pegats aplicats.

NOU A LA V6 (19/12/2026): els pegats ja no van per número de línia (canviaven a cada
actualització de Softcatalà) sinó PEL TEXT. Cada pegat de registre\\pegats_v6.json porta:
  - vella / nova: la línia normalitzada (sense IPA, sense indentació, atributs en ordre);
    nova = null: es treu la línia; amb salts de línia: s'hi afegeixen elements;
  - context: altres línies <eng>/<cat> del mateix <e>, per trobar el bloc bo;
  - ocurrencia: si hi ha blocs empatats, quin (1 = el primer).
El pegat busca el <e> que té la línia vella i més línies del context, i hi canvia la línia.
La línia nova conserva la indentació i la IPA (ipa_uk, ipa_us) de la que substitueix.
Si no troba la línia vella: si la nova ja hi és → «ja aplicat»; si no → «no aplicat» (al control).
Dos pegats a la mateixa línia s'encadenen (el segon troba la línia que ha deixat el primer).

CONCILIACIÓ: el saldo dels XML (el mateix recompte que el pas 01) abans i després, amb una columna
per tipus de correcció.

ÚS (des de C:\\dicK):   python scripts\\00_pegats.py
ENTRADA: xml_font\\*.xml · registre\\pegats_v6.json · registre\\pegats_v6_nous.json
SORTIDA: xml\\*.xml · control\\00_pegats.xlsx
"""
from __future__ import annotations

import importlib.util
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from control import Control, ARREL                     # noqa: E402
from pegats_comu import nl, blocs, amb_ipa             # noqa: E402

NOM_PAS = "00_pegats"
FONT = ARREL / "xml_font"
DESTI = ARREL / "xml"
PEGATS = ARREL / "registre" / "pegats_v6.json"                 # els de la v5, convertits (convertir_pegats_v6.py)
PEGATS_NOUS = ARREL / "registre" / "pegats_v6_nous.json"       # els nous de la v6 (s'hi afegeixen a mà)

_spec = importlib.util.spec_from_file_location("pas01", Path(__file__).resolve().parent / "01_llegir_xml.py")
_pas01 = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_pas01)
saldo_xml = _pas01.saldo_xml


class Xml:
    """Les línies de tots els fitxers i els seus blocs <e>, per buscar-hi els pegats."""

    def __init__(self, linies: dict):
        self.linies = linies
        self.blocs = []                                   # (fitxer, inici, final)
        self.per_linia = defaultdict(set)                 # línia normalitzada → blocs
        for f in sorted(linies):
            for a, b in blocs(linies[f]):
                self.blocs.append((f, a, b))
                for i in range(a, b + 1):
                    self.per_linia[nl(linies[f][i])].add(len(self.blocs) - 1)

    def normals(self, j):
        f, a, b = self.blocs[j]
        return [(i, nl(self.linies[f][i])) for i in range(a, b + 1) if self.linies[f][i] is not None]

    def tria(self, p):
        """El bloc del pegat: el que té la línia vella i més línies del context."""
        cands = self.per_linia.get(p["vella"], set())
        if not cands:
            return None
        punts = {j: sum(1 for x in p["context"] if j in self.per_linia.get(x, ())) for j in cands}
        millor = max(punts.values())
        empatats = sorted(j for j, v in punts.items() if v == millor)
        if p["context"] and millor == 0:
            return None                                    # la línia hi és, però en un altre <e>
        k = min(p.get("ocurrencia", 1), len(empatats)) - 1
        return empatats[k]

    def canvia(self, j, i, nova):
        f = self.blocs[j][0]
        vella = self.linies[f][i]
        self.per_linia[nl(vella)].discard(j)
        if nova is None:
            self.linies[f][i] = None
            return
        noves = [amb_ipa(x, vella) for x in nova.split("\n")]
        self.linies[f][i] = "\n".join(noves)                # si són diverses, van a la mateixa posició
        for x in noves:
            self.per_linia[nl(x)].add(j)

    def text(self, f):
        return "\n".join(l for l in self.linies[f] if l is not None)


def ja_aplicat(x: Xml, p) -> bool:
    if p["nova"] is None:
        return not x.per_linia.get(p["vella"])
    return all(x.per_linia.get(n) for n in p["nova"].split("\n"))


def main():
    c = Control(NOM_PAS)
    pegats = json.loads(PEGATS.read_text(encoding="utf-8"))
    nous = json.loads(PEGATS_NOUS.read_text(encoding="utf-8")) if PEGATS_NOUS.exists() else []
    c.nota(f"pegats de: {PEGATS.name} ({len(pegats)}) + {PEGATS_NOUS.name} ({len(nous)})")
    pegats += nous
    fitxers = sorted(p.name for p in FONT.glob("*.xml"))
    textos0 = {f: (FONT / f).read_text(encoding="utf-8") for f in fitxers}
    x = Xml({f: t.split("\n") for f, t in textos0.items()})
    saldo0 = Counter()
    for t in textos0.values():
        saldo0.update(saldo_xml(t))
    c.inicial_de(saldo0)

    per_tipus = defaultdict(list)
    for p in pegats:
        per_tipus[p["tipus"]].append(p)
    fets, ja, errors = [], [], []
    saldo_fitxer = {f: saldo_xml(t) for f, t in textos0.items()}
    for tipus, ps in per_tipus.items():
        tocats = set()
        for p in ps:
            j = x.tria(p)
            if j is None:
                (ja if ja_aplicat(x, p) else errors).append(p)
                continue
            f = x.blocs[j][0]
            i = next(i for i, n in x.normals(j) if n == p["vella"])
            x.canvia(j, i, p["nova"])
            fets.append(dict(p, fitxer=f, linia=i + 1))
            tocats.add(f)
        mov = Counter()
        for f in tocats:
            s1 = saldo_xml(x.text(f))
            mov.update(s1)
            mov.subtract(saldo_fitxer[f])
            saldo_fitxer[f] = s1
        c.moviments[f"{tipus} ({sum(1 for p in fets if p['tipus'] == tipus)})"] = Counter({k: v for k, v in mov.items() if v})

    DESTI.mkdir(exist_ok=True)
    saldo1 = Counter()
    for f in fitxers:
        text = x.text(f)
        (DESTI / f).write_text(text, encoding="utf-8")
        saldo1.update(saldo_xml(text))
    c.final_de(saldo1)

    c.resum("pegats aplicats (o que ja hi eren)", len(pegats), len(fets) + len(ja), "full 'no aplicats'")
    c.resum("fitxers XML escrits a xml\\", len(fitxers), len(fitxers))
    c.resum("pegats que ja hi eren (Softcatalà els ha aplicat)", None, len(ja), "full 'ja hi eren'")
    cols = ["id", "tipus", "que", "fitxer", "linia", "vella", "nova"]
    c.full("aplicats", cols, fets)
    c.full("ja hi eren", cols, ja)
    c.full("no aplicats", cols, errors)
    ruta = c.desa()
    print(f"{len(fets)} pegats aplicats · {len(ja)} ja hi eren · {len(errors)} no aplicats → {DESTI}")
    print(f"Control: {ruta}  ·  {'TOT QUADRA' if c.tot_quadra() else 'HI HA DIFERÈNCIES: mira el full resum'}")


if __name__ == "__main__":
    main()
