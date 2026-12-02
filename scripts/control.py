"""
control.py — l'Excel de control comú a tots els passos de la v5
═══════════════════════════════════════════════════════════════════════════════
Cada pas fa:

    from control import Control
    c = Control("01_llegir_xml")
    c.resum("e (<e>)", xml=68754, json=68754)          # files de comprovació
    c.recompte("abans", dades_abans, nivells)          # opcional
    c.recompte("despres", dades_despres, nivells)
    c.full("dubtosos", ["id", "motiu"], files)         # fulls amb casos
    c.desa()                                           # control\\01_llegir_xml.xlsx

El full "resum" diu, per a cada comprovació, si quadra (DIFF = 0 en verd) o no
(en vermell). El full "claus" compta, per a cada clau i cada nivell, quantes
vegades porta un valor no buit abans i després del pas.

CONCILIACIÓ (19/11, especificacio_controls.md): com una conciliació comptable.
    c.inicial(blocs)                          # saldo inicial (abans de tocar res)
    t = c.abans("femení → bloc", [b])         # foto dels objectes que la regla tocarà
    ...la regla fa la feina...
    c.despres(t, [b] + femenins)              # el moviment = després − abans (mesurat)
    c.final(sortida)                          # saldo final
Quatre pestanyes (claus eng · claus cat · subclaus eng · subclaus cat):
    inicial | una columna per regla | final | NO EXPLICAT (= final − inicial − Σ regles)
El «no explicat» ha de ser 0 a totes les files; si no, el pas no quadra.
Les claus amb detall (valor per valor) són a esquema.DETALL_ENG / DETALL_CAT.
"""
from __future__ import annotations

import datetime
import json
import sys
from collections import Counter
from pathlib import Path

from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill

ARREL = Path(__file__).resolve().parent.parent          # C:\dicK
sys.path.insert(0, str(Path(__file__).resolve().parent))
import esquema as _E                                       # noqa: E402
DIR_CONTROL = ARREL / "control"

_CAP = PatternFill("solid", fgColor="DDEBF7")
_OK = PatternFill("solid", fgColor="C6EFCE")
_KO = PatternFill("solid", fgColor="FFC7CE")


def _ple(v) -> bool:
    return v is not False and v not in (None, "", [], {})


def comptar_claus(files, nivells: dict[str, str]) -> Counter:
    """Compta els valors no buits per (nivell, clau).

    `files`: la llista de registres del JSON.
    `nivells`: {"nom del nivell": "clau de la llista filla"}; el primer nivell
    és el registre mateix (valor ""). Ex.: {"e": "", "eng": "engs", "cat": "cats"}.
    Els nivells fills es busquen dins del nivell immediatament anterior.
    """
    c = Counter()
    noms = list(nivells)

    def recorre(regs, i):
        nom = noms[i]
        for r in regs:
            c[(nom, "(registres)")] += 1
            for k, v in r.items():
                if i + 1 < len(noms) and k == nivells[noms[i + 1]]:
                    continue
                if _ple(v):
                    c[(nom, k)] += 1
            if i + 1 < len(noms):
                recorre(r.get(nivells[noms[i + 1]]) or [], i + 1)

    recorre(files, 0)
    return c


# ─────────────────────────────────────────────────────────────────────────────
# Conciliació
# ─────────────────────────────────────────────────────────────────────────────
def _valors(clau, v):
    """Els valors d'una clau amb detall, per comptar-los un per un."""
    if isinstance(v, list):
        return [json.dumps(x, ensure_ascii=False, sort_keys=True) if isinstance(x, (dict, list)) else str(x)
                for x in v if _ple(x)]
    if isinstance(v, dict):
        if clau == _E.K.VARIANT_DE:
            return [str(v.get("tipus", ""))]
        return [str(k) for k in v]
    return [str(v)]


def _pest(clau, banda):
    return _E.PESTANYA_SUBCLAU.get(clau) or ("subclaus eng ocultes" if banda == "eng" else "subclaus cat ocultes")


PESTANYES = ["claus eng", "claus cat", "subclaus eng", "subclaus àrea", "subclaus tags", "subclaus eng ocultes",
             "subclaus cat", "subclaus cat ocultes"]


def _ordre_files(pest, files):
    if pest in ("claus eng", "claus cat"):
        ordre = _E.ORDRE_CONCILIACIO_ENG if pest == "claus eng" else _E.ORDRE_CONCILIACIO_CAT
        pos = {k: i for i, k in enumerate(ordre)}
        return sorted(files, key=lambda x: (pos.get(x, len(ordre)), x.lower()))
    return sorted(files, key=lambda x: (x.split(":", 1)[0].lower(), x.lower()))


LLISTES_PECES = {"exemples_e": "frases", "exemples": "frases", "usage": "parelles"}   # una fila més: les peces


def _compta(c, obj, pest_claus, banda, detall, salta=()):
    """Compta les claus no buides d'un objecte (bloc, <e>, <eng> o traducció) i, si porten detall, els valors."""
    K = _E.K
    for k, v in obj.items():
        if k in _E.NO_COMPTAR or k in salta or k.startswith("_") or not _ple(v):
            continue
        if k == K.FLEXIONS:
            for cas, formes in v.items():
                for f in formes:
                    desti = "visibles" if f.get("desti", "visible") == "visible" else "només lupa"
                    c[(pest_claus, f"flexions ({desti})")] += 1
                    c[(_pest("flexions", banda), f"flexions:{cas}:{f.get('origen', '')}")] += 1
            continue
        c[(pest_claus, k)] += 1
        if k in LLISTES_PECES and isinstance(v, list):
            c[(pest_claus, f"{k} — {LLISTES_PECES[k]}")] += len(v)
            if k == "usage":
                c[(pest_claus, "usage — part anglesa")] += sum(1 for u in v if isinstance(u, dict) and u.get("eng"))
                c[(pest_claus, "usage — part catalana")] += sum(1 for u in v if isinstance(u, dict) and u.get("cat"))
        if k in detall:
            vals = v.split() if isinstance(v, str) and k in (K.AREA, K.TAGS_ENG, K.TAGS_CAT) else _valors(k, v)
            for x in vals:
                c[(_pest(k, banda), f"{k}:{x}")] += 1


def foto(blocs) -> Counter:
    """Saldo de cada clau i subclau d'una llista de blocs (claus eng, claus cat, subclaus)."""
    c = Counter()
    for b in blocs:
        c[("claus eng", "(blocs)")] += 1
        _compta(c, b, "claus eng", "eng", _E.DETALL_ENG)
        for t in b.get(_E.K.CATS) or []:
            c[("claus cat", "(traduccions)")] += 1
            _compta(c, t, "claus cat", "cat", _E.DETALL_CAT)
    return c


def foto_registres(registres) -> Counter:
    """Saldo de la sortida del pas 01 (un registre per <e>, amb engs i cats a dins): els atributs de
    l'<e> es compten un cop per <e>; els de l'<eng>, un cop per <eng> (fila «(blocs)»)."""
    K = _E.K
    c = Counter()
    for r in registres:
        c[("claus eng", "(<e>)")] += 1
        _compta(c, r, "claus eng", "eng", _E.DETALL_ENG)
        for el in r.get(K.ENGS) or []:
            c[("claus eng", "(blocs)")] += 1
            _compta(c, el, "claus eng", "eng", _E.DETALL_ENG)
        for t in r.get(K.CATS) or []:
            c[("claus cat", "(traduccions)")] += 1
            _compta(c, t, "claus cat", "cat", _E.DETALL_CAT)
    return c


class Control:
    def __init__(self, nom_pas: str):
        self.nom = nom_pas
        self.files_resum: list[list] = []
        self.recomptes: dict[str, Counter] = {}
        self.fulls: list[tuple[str, list, list]] = []
        self.notes: list[str] = []
        self.saldo_inicial: Counter | None = None
        self.saldo_final: Counter | None = None
        self.moviments: dict[str, Counter] = {}            # regla → moviment mesurat

    # ── conciliació ──
    def inicial(self, blocs):
        self.saldo_inicial = foto(blocs)

    def final(self, blocs):
        self.saldo_final = foto(blocs)

    def reparteix(self, abans: Counter, despres: Counter, regles: dict):
        """Moviment mesurat d'una transformació de tot el conjunt (despres − abans), repartit entre
        regles: {nom: funció(fila) → bool}; la primera que encaixa s'emporta la fila."""
        for nom in regles:                                 # la columna hi és encara que no mogui res
            self.moviments.setdefault(nom, Counter())
        for k in set(abans) | set(despres):
            d = despres.get(k, 0) - abans.get(k, 0)
            if not d:
                continue
            for nom, pertany in regles.items():
                if pertany(k):
                    self.moviments.setdefault(nom, Counter())[k] += d
                    break

    def inicial_de(self, saldo: Counter):
        """Saldo inicial comptat per un altre camí (pas 01: l'XML; pas 02: els registres del 01)."""
        self.saldo_inicial = Counter(saldo)

    def final_de(self, saldo: Counter):
        self.saldo_final = Counter(saldo)

    def abans(self, regla: str, objs):
        self.moviments.setdefault(regla, Counter())
        return (regla, foto(objs))

    def despres(self, testimoni, objs):
        regla, f0 = testimoni
        f1 = foto(objs)
        mov = self.moviments[regla]
        for k in set(f0) | set(f1):
            d = f1.get(k, 0) - f0.get(k, 0)
            if d:
                mov[k] += d

    def no_explicat(self) -> Counter:
        if self.saldo_inicial is None or self.saldo_final is None:
            return Counter()
        out = Counter()
        for k in set(self.saldo_inicial) | set(self.saldo_final) | {k for m in self.moviments.values() for k in m}:
            d = self.saldo_final.get(k, 0) - self.saldo_inicial.get(k, 0) - \
                sum(m.get(k, 0) for m in self.moviments.values())
            if d:
                out[k] = d
        return out

    def resum(self, que: str, esperat, obtingut, nota: str = "") -> bool:
        """esperat=None → fila informativa (només es mostra el número)."""
        if esperat is None:
            self.files_resum.append([que, "", obtingut, "", nota])
            return True
        diff = (esperat - obtingut) if isinstance(esperat, (int, float)) and isinstance(obtingut, (int, float)) else ("" if esperat == obtingut else "≠")
        self.files_resum.append([que, esperat, obtingut, diff, nota])
        return diff in (0, "")

    def nota(self, text: str):
        self.notes.append(text)

    def recompte(self, etiqueta: str, files, nivells: dict[str, str]):
        self.recomptes[etiqueta] = comptar_claus(files, nivells)

    def full(self, nom: str, columnes: list[str], files: list):
        self.fulls.append((nom[:31], columnes, files))

    def tot_quadra(self) -> bool:
        return all(f[3] in (0, "") for f in self.files_resum) and not self.no_explicat()

    def desa(self, carpeta: Path | None = None) -> Path:
        carpeta = carpeta or DIR_CONTROL
        carpeta.mkdir(parents=True, exist_ok=True)
        wb = Workbook()
        ws = wb.active
        ws.title = "resum"
        ws.append([f"{self.nom} — {datetime.datetime.now():%d/%m/%Y %H:%M}"])
        ws["A1"].font = Font(bold=True, size=13)
        ws.append([])
        ws.append(["comprovació", "esperat", "obtingut", "DIFF", "nota"])
        for cel in ws[3]:
            cel.font = Font(bold=True)
            cel.fill = _CAP
        for f in self.files_resum:
            ws.append(f)
            if f[1] != "":
                ws.cell(ws.max_row, 4).fill = _OK if f[3] in (0, "") else _KO
        if self.notes:
            ws.append([])
            for n in self.notes:
                ws.append([n])
        for col, w in zip("ABCDE", (48, 14, 14, 10, 70)):
            ws.column_dimensions[col].width = w

        if self.recomptes:
            wc = wb.create_sheet("claus")
            etiquetes = list(self.recomptes)
            claus = sorted({k for c in self.recomptes.values() for k in c})
            cap = ["nivell", "clau"] + etiquetes
            if len(etiquetes) == 2:
                cap += ["diferència"]
            wc.append(cap)
            for cel in wc[1]:
                cel.font = Font(bold=True)
                cel.fill = _CAP
            for niv, clau in claus:
                vals = [self.recomptes[e].get((niv, clau), 0) for e in etiquetes]
                fila = [niv, clau] + vals
                if len(vals) == 2:
                    fila.append(vals[1] - vals[0])
                wc.append(fila)
            wc.freeze_panes = "C2"
            wc.column_dimensions["B"].width = 26

        if self.saldo_inicial is not None and self.saldo_final is not None:
            ne = self.no_explicat()
            regles = list(self.moviments)
            ws.append([])
            ws.append(["conciliació: files amb «no explicat» ≠ 0", 0, len(ne), -len(ne), "ha de ser 0 (pestanyes claus i subclaus)"])
            ws.cell(ws.max_row, 4).fill = _OK if not ne else _KO
            for pest in PESTANYES:
                files_p = _ordre_files(pest, {k[1] for k in (set(self.saldo_inicial) | set(self.saldo_final) |
                                                             {k for m in self.moviments.values() for k in m})
                                              if k[0] == pest})
                if not files_p:
                    continue
                w = wb.create_sheet(pest)
                w.append(["clau" if pest.startswith("claus") else "clau:valor", "inicial"] + regles +
                         ["final", "NO EXPLICAT"])
                for cel in w[1]:
                    cel.font = Font(bold=True)
                    cel.fill = _CAP
                    cel.alignment = Alignment(wrap_text=True, vertical="top")
                for clau in files_p:
                    if pest.startswith("claus") and clau in _E.PRIMERA_NO_ES_MOSTRA:
                        w.append(["— no es mostren al Kindle —"])
                        w.cell(w.max_row, 1).font = Font(italic=True, color="808080")
                    k = (pest, clau)
                    w.append([clau, self.saldo_inicial.get(k, 0)] +
                             [self.moviments[r].get(k, 0) or None for r in regles] +
                             [self.saldo_final.get(k, 0), ne.get(k, 0)])
                    cel = w.cell(w.max_row, len(regles) + 4)
                    cel.fill = _OK if not ne.get(k) else _KO
                    if any(self.moviments[r].get(k) for r in regles):
                        w.cell(w.max_row, 1).font = Font(bold=True)
                w.freeze_panes = "C2"
                w.auto_filter.ref = w.dimensions
                w.column_dimensions["A"].width = 40
                for i in range(2, len(regles) + 5):
                    w.column_dimensions[w.cell(1, i).column_letter].width = 14
                w.row_dimensions[1].height = 45

        for nom, cols, files in self.fulls:
            w = wb.create_sheet(nom)
            w.append(cols)
            for cel in w[1]:
                cel.font = Font(bold=True)
                cel.fill = _CAP
            for f in files:
                fila = [f.get(c, "") for c in cols] if isinstance(f, dict) else list(f)
                w.append([str(v) if isinstance(v, (list, dict)) else v for v in fila])
            w.freeze_panes = "A2"
            w.auto_filter.ref = w.dimensions
            for i in range(1, len(cols) + 1):
                w.column_dimensions[w.cell(1, i).column_letter].width = 22
            for fila in w.iter_rows(min_row=2):
                for cel in fila:
                    cel.alignment = Alignment(vertical="top", wrap_text=False)
        ruta = carpeta / f"{self.nom}.xlsx"
        wb.save(ruta)
        return ruta
