"""
01_llegir_xml.py — PAS 01 de la v6: llegir els XML (30 a la v6: adjectives-1.xml ja no hi és)
═══════════════════════════════════════════════════════════════════════════════
CÒPIA EXACTA dels XML: no es corregeix ni es normalitza res. S'hi afegeixen:
  - els números: id_e (fitxer_e), id (fitxer_e_eng), cat_num
  - el fitxer i la línia de cada <e>, <eng>, <cat> i <example>
  - les claus amb el seu nom definitiu (esquema.py) i totes declarades
  - qualsevol atribut que l'esquema no conegui va a `altres_atributs`
    (no es perd res) i surt al control

Estructura de sortida: una llista de registres, un per <e>, amb tres nivells:
  <e> → engs (cada <eng>) → i, al mateix nivell que engs, cats (les <cat>
  de l'<e>) i exemples_e. Les traduccions encara són de l'<e>: es copien a
  cada <eng> al pas 02.

ÚS (des de C:\\dicK):
    python scripts\\01_llegir_xml.py                 (llegeix xml\\, els corregits)
    python scripts\\01_llegir_xml.py --xml xml_font  (els originals de Softcatalà)

SORTIDA: json\\01_llegir_xml.json · control\\01_llegir_xml.xlsx

CONTROL: el text de l'XML es torna a llegir per un camí independent
(expressions regulars) i es compara, valor per valor, amb el JSON. Si alguna
cosa no quadra, el full "resum" la marca en vermell.
CONCILIACIÓ (19/11): l'inicial es compta a l'XML (expressions regulars, pel seu
compte) i el final al JSON. Cap reclassificació: és una còpia.
"""
from __future__ import annotations

import argparse
import html
import json
import re
import sys
import xml.parsers.expat
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import esquema as E                      # noqa: E402
from esquema import K                    # noqa: E402
from control import Control, ARREL       # noqa: E402

NOM_PAS = "01_llegir_xml"


# ─────────────────────────────────────────────────────────────────────────────
# Lectura amb expat (dona la línia de cada element)
# ─────────────────────────────────────────────────────────────────────────────
def _buit(atributs: dict) -> dict:
    return {clau: "" for clau in atributs.values()}


def llegir_fitxer(ruta: Path, num: int) -> list[dict]:
    nom = ruta.name
    registres: list[dict] = []
    pila: list[str] = []
    estat = {"e": None, "elem": None, "text": []}

    p = xml.parsers.expat.ParserCreate("UTF-8")

    def obre(tag, attrs):
        pila.append(tag)
        linia = p.CurrentLineNumber
        if tag == "e":
            e_num = len(registres) + 1
            reg = {K.ID_E: E.id_e(num, e_num), K.FITXER: nom, K.FITXER_NUM: num,
                   K.E_NUM: e_num, K.LINIA_E: linia}
            reg.update(_buit(E.ATRIBUTS_E))
            reg[K.ALTRES_ATRIBUTS] = {}
            reg[K.ENGS], reg[K.CATS], reg[K.EXEMPLES_E] = [], [], []
            for a, v in attrs.items():
                if a in E.ATRIBUTS_E:
                    reg[E.ATRIBUTS_E[a]] = v
                else:
                    reg[K.ALTRES_ATRIBUTS][a] = v
            registres.append(reg)
            estat["e"] = reg
        elif tag in ("eng", "cat"):
            reg = estat["e"]
            if tag == "eng":
                n = len(reg[K.ENGS]) + 1
                el = {K.ID: E.id_eng(num, reg[K.E_NUM], n), K.ENG_NUM: n, K.LINIA: linia,
                      K.ENG_TEXT: ""}
                el.update(_buit(E.ATRIBUTS_ENG))
                mapa = E.ATRIBUTS_ENG
                reg[K.ENGS].append(el)
            else:
                n = len(reg[K.CATS]) + 1
                el = {K.CAT_NUM: n, K.LINIA: linia, K.CAT_TEXT: ""}
                el.update(_buit(E.ATRIBUTS_CAT))
                mapa = E.ATRIBUTS_CAT
                reg[K.CATS].append(el)
            el[K.ALTRES_ATRIBUTS] = {}
            for a, v in attrs.items():
                if a in mapa:
                    el[mapa[a]] = v
                else:
                    el[K.ALTRES_ATRIBUTS][a] = v
            estat["elem"], estat["text"] = el, []
        elif tag == "example":
            ex = {K.SENT_ENG: attrs.get("sent_eng", ""), K.SENT_CAT: attrs.get("sent_cat", ""),
                  K.LINIA: linia}
            altres = {a: v for a, v in attrs.items() if a not in ("sent_eng", "sent_cat")}
            if altres:
                ex[K.ALTRES_ATRIBUTS] = altres
            estat["e"][K.EXEMPLES_E].append(ex)

    def tanca(tag):
        pila.pop()
        if tag in ("eng", "cat") and estat["elem"] is not None:
            clau = K.ENG_TEXT if tag == "eng" else K.CAT_TEXT
            estat["elem"][clau] = "".join(estat["text"])       # tal qual, sense strip
            estat["elem"] = None
        elif tag == "e":
            estat["e"] = None

    def text(t):
        if estat["elem"] is not None:
            estat["text"].append(t)

    p.StartElementHandler = obre
    p.EndElementHandler = tanca
    p.CharacterDataHandler = text
    with open(ruta, "rb") as f:
        p.ParseFile(f)
    return registres


# ─────────────────────────────────────────────────────────────────────────────
# Comprovació independent: tornar a llegir l'XML amb expressions regulars
# ─────────────────────────────────────────────────────────────────────────────
RE_ETIQUETA = re.compile(r"<(e|eng|cat|example)\b([^>]*?)(/?)>(?:([^<]*)</\1>)?", re.S)
RE_ATRIBUT = re.compile(r'([\w:]+)\s*=\s*"([^"]*)"')


def petjada_xml(text: str) -> Counter:
    c = Counter()
    for tag, attrs, _, contingut in RE_ETIQUETA.findall(text):
        c[(tag, "(element)", "")] += 1
        for a, v in RE_ATRIBUT.findall(attrs):
            c[(tag, a, html.unescape(v))] += 1
        if tag in ("eng", "cat"):
            c[(tag, "(text)", html.unescape(contingut))] += 1
    return c


def petjada_json(registres: list[dict]) -> Counter:
    inv_e = {v: k for k, v in E.ATRIBUTS_E.items()}
    inv_eng = {v: k for k, v in E.ATRIBUTS_ENG.items()}
    inv_cat = {v: k for k, v in E.ATRIBUTS_CAT.items()}
    c = Counter()

    def atributs(tag, el, inv, presents):
        for clau, atr in inv.items():
            if atr in presents:
                c[(tag, atr, el[clau])] += 1
        for a, v in el.get(K.ALTRES_ATRIBUTS, {}).items():
            c[(tag, a, v)] += 1

    for r in registres:
        c[("e", "(element)", "")] += 1
        atributs("e", r, inv_e, r["_presents"])
        for el in r[K.ENGS]:
            c[("eng", "(element)", "")] += 1
            atributs("eng", el, inv_eng, el["_presents"])
            c[("eng", "(text)", el[K.ENG_TEXT])] += 1
        for el in r[K.CATS]:
            c[("cat", "(element)", "")] += 1
            atributs("cat", el, inv_cat, el["_presents"])
            c[("cat", "(text)", el[K.CAT_TEXT])] += 1
        for ex in r[K.EXEMPLES_E]:
            c[("example", "(element)", "")] += 1
            c[("example", "sent_eng", ex[K.SENT_ENG])] += 1
            c[("example", "sent_cat", ex[K.SENT_CAT])] += 1
            for a, v in ex.get(K.ALTRES_ATRIBUTS, {}).items():
                c[("example", a, v)] += 1
    return c


def saldo_xml(text: str) -> Counter:
    """El saldo inicial de la conciliació, comptat a l'XML (expressions regulars, no expat), amb els
    mateixos noms de clau que la conciliació del JSON."""
    from control import _pest
    c = Counter()

    def compta(pest, banda, clau, v, detall):
        if v == "":
            return
        c[(pest, clau)] += 1
        if clau in detall:
            for x in (v.split() if clau in (K.AREA, K.TAGS_ENG, K.TAGS_CAT) else [v]):
                c[(_pest(clau, banda), f"{clau}:{x}")] += 1

    for bloc_e in re.findall(r"<e\b.*?</e>", text, re.S):
        exemples = 0
        for tag, attrs, _, contingut in RE_ETIQUETA.findall(bloc_e):
            atrs = {a: html.unescape(v) for a, v in RE_ATRIBUT.findall(attrs)}
            if tag == "e":
                c[("claus eng", "(<e>)")] += 1
                altres = {a: v for a, v in atrs.items() if a not in E.ATRIBUTS_E}
                for a, v in atrs.items():
                    if a in E.ATRIBUTS_E:
                        compta("claus eng", "eng", E.ATRIBUTS_E[a], v, E.DETALL_ENG)
                if altres:
                    c[("claus eng", K.ALTRES_ATRIBUTS)] += 1
                    for a in altres:
                        c[(_pest(K.ALTRES_ATRIBUTS, "eng"), f"{K.ALTRES_ATRIBUTS}:{a}")] += 1
            elif tag in ("eng", "cat"):
                mapa = E.ATRIBUTS_ENG if tag == "eng" else E.ATRIBUTS_CAT
                pest, banda = ("claus eng", "eng") if tag == "eng" else ("claus cat", "cat")
                c[(pest, "(blocs)" if tag == "eng" else "(traduccions)")] += 1
                compta(pest, banda, K.ENG_TEXT if tag == "eng" else K.CAT_TEXT, html.unescape(contingut), set())
                altres = {a: v for a, v in atrs.items() if a not in mapa}
                for a, v in atrs.items():
                    if a in mapa:
                        compta(pest, banda, mapa[a], v, E.DETALL_ENG if tag == "eng" else E.DETALL_CAT)
                if altres:
                    c[(pest, K.ALTRES_ATRIBUTS)] += 1
                    for a in altres:
                        c[(_pest(K.ALTRES_ATRIBUTS, banda), f"{K.ALTRES_ATRIBUTS}:{a}")] += 1
            elif tag == "example":
                exemples += 1
        if exemples:
            c[("claus eng", K.EXEMPLES_E)] += 1
            c[("claus eng", "exemples_e — frases")] += exemples
    return c


# ─────────────────────────────────────────────────────────────────────────────
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--xml", default="xml", help="carpeta dels XML (relativa a C:\\dicK)")
    ap.add_argument("--sortida", default=None)
    args = ap.parse_args()
    dir_xml = (ARREL / args.xml) if not Path(args.xml).is_absolute() else Path(args.xml)
    sortida = Path(args.sortida) if args.sortida else ARREL / "json" / f"{NOM_PAS}.json"

    c = Control(NOM_PAS)
    c.nota(f"XML llegits de: {dir_xml}")
    if dir_xml.name == "xml_font":
        c.nota("ATENCIÓ: són els XML ORIGINALS, sense les correccions del registre (pas 00).")

    tots, petjada_x, saldo_x = [], Counter(), Counter()
    fitxers_falten = []
    for num, nom in E.FITXERS.items():
        ruta = dir_xml / nom
        if not ruta.exists():
            fitxers_falten.append(nom)
            continue
        regs = llegir_fitxer(ruta, num)
        # marquem quins atributs hi eren de debò (per comparar "" buit amb absent)
        text = ruta.read_text(encoding="utf-8")
        tots.extend(regs)
        petjada_x += petjada_xml(text)
        saldo_x += saldo_xml(text)
        print(f"  {num:2d} {nom:30s} {len(regs):6d} <e>")

    # Per comparar exactament, cal saber quins atributs eren presents a l'XML
    # (un atribut buit `src=""` i un d'absent donen "" tots dos al JSON).
    # Ho tornem a llegir de l'XML per línia, amb el mateix expat.
    _marcar_presents(tots, dir_xml)

    pj = petjada_json(tots)
    n = Counter(k[0] for k, v in petjada_x.items() for _ in range(v) if k[1] == "(element)")
    nj = Counter(k[0] for k, v in pj.items() for _ in range(v) if k[1] == "(element)")
    c.resum("fitxers llegits", len(E.FITXERS), len(E.FITXERS) - len(fitxers_falten),
            ("falten: " + ", ".join(fitxers_falten)) if fitxers_falten else "")
    for tag, nom in (("e", "<e>"), ("eng", "<eng>"), ("cat", "<cat>"), ("example", "<example>")):
        c.resum(f"nombre de {nom}", n[tag], nj[tag])
    falten = petjada_x - pj
    sobren = pj - petjada_x
    c.resum("valors de l'XML que no són al JSON", 0, sum(falten.values()))
    c.resum("valors del JSON que no són a l'XML", 0, sum(sobren.values()))
    desconeguts = Counter((tag, a) for (tag, a, _v), k in pj.items() if a not in ("(element)", "(text)")
                          and a not in {"e": E.ATRIBUTS_E, "eng": E.ATRIBUTS_ENG, "cat": E.ATRIBUTS_CAT,
                                        "example": {"sent_eng": 1, "sent_cat": 1}}[tag])
    c.resum("atributs que l'esquema no coneix (a altres_atributs)", 0, sum(desconeguts.values()),
            ", ".join(f"{t}@{a}" for t, a in desconeguts) if desconeguts else "")

    # atribut per atribut (per veure-ho d'una ullada)
    per_atr = Counter()
    for (tag, a, v), k in petjada_x.items():
        if a not in ("(element)",) and v != "":
            per_atr[(tag, a, "xml")] += k
    for (tag, a, v), k in pj.items():
        if a not in ("(element)",) and v != "":
            per_atr[(tag, a, "json")] += k
    files_atr = sorted({(t, a) for t, a, _ in per_atr})
    c.full("atributs", ["element", "atribut", "XML (no buits)", "JSON (no buits)", "DIFF"],
           [[t, a, per_atr[(t, a, "xml")], per_atr[(t, a, "json")],
             per_atr[(t, a, "xml")] - per_atr[(t, a, "json")]] for t, a in files_atr])
    if falten or sobren:
        c.full("diferencies", ["costat", "element", "atribut", "valor", "vegades"],
               [["falta al JSON", t, a, v, k] for (t, a, v), k in falten.items()][:5000] +
               [["sobra al JSON", t, a, v, k] for (t, a, v), k in sobren.items()][:5000])

    for r in tots:
        r.pop("_presents", None)
        for el in r[K.ENGS] + r[K.CATS]:
            el.pop("_presents", None)
    from control import foto_registres
    c.inicial_de(saldo_x)
    c.final_de(foto_registres(tots))

    sortida.parent.mkdir(parents=True, exist_ok=True)
    with open(sortida, "w", encoding="utf-8") as f:
        json.dump(tots, f, ensure_ascii=False, indent=1)
    ruta_c = c.desa()
    print(f"\n{len(tots)} <e> → {sortida}")
    print(f"Control: {ruta_c}  ·  {'TOT QUADRA' if c.tot_quadra() else 'HI HA DIFERÈNCIES: mira el full resum'}")


def _marcar_presents(registres: list[dict], dir_xml: Path):
    """Afegeix a cada registre i element la llista temporal `_presents` amb els
    noms dels atributs que eren a l'XML (encara que fossin buits)."""
    per_fitxer: dict[str, list] = {}
    for r in registres:
        per_fitxer.setdefault(r[K.FITXER], []).append(r)
    for nom, regs in per_fitxer.items():
        ordre = []
        p = xml.parsers.expat.ParserCreate("UTF-8")
        p.StartElementHandler = lambda tag, attrs: ordre.append((tag, set(attrs))) if tag in ("e", "eng", "cat") else None
        with open(dir_xml / nom, "rb") as f:
            p.ParseFile(f)
        it = iter(ordre)
        for r in regs:
            tag, s = next(it)
            assert tag == "e"
            r["_presents"] = s
            # dins l'XML, els <eng> i les <cat> poden anar barrejats: els tornem a
            # repartir per ordre
            pendents_eng, pendents_cat = list(r[K.ENGS]), list(r[K.CATS])
            for _ in range(len(pendents_eng) + len(pendents_cat)):
                tag, s = next(it)
                (pendents_eng if tag == "eng" else pendents_cat).pop(0)["_presents"] = s


if __name__ == "__main__":
    main()
