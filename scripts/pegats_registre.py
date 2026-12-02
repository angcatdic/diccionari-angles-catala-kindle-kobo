"""
pegats_registre.py — del registre (text per a persones) als PEGATS (canvis exactes, línia per línia)
═══════════════════════════════════════════════════════════════════════════════
El registre unificat (registre\\registre_unificat.json) diu els errors com els diria una persona
(«altiua → altiva», «canviar el gènere», «POS n→adj»). Aquest script en fa canvis exactes sobre els
XML de Softcatalà (xml_font): per a cada correcció, la LÍNIA VELLA i la LÍNIA NOVA dins el seu <e>.
El pas 00 només aplica aquests canvis, i comprova que la línia vella hi és tal qual.

Només es fan sols els tipus que tenen una forma clara. La resta van al full «a mà», amb el motiu,
per decidir-los un per un (es poden escriure directament a registre\\pegats_manuals.json, amb el
mateix format).

ÚS (des de C:\\dicK):   python scripts\\pegats_registre.py
ENTRADA: registre\\registre_unificat.json · xml_font\\*.xml
SORTIDA: registre\\pegats.json · registre\\pegats.xlsx
"""
from __future__ import annotations

import ast
import html
import json
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from control import ARREL                 # noqa: E402

REGISTRE = ARREL / "registre" / "registre_unificat.json"
XML = ARREL / "xml_font"
VARCON = ARREL / "memoria" / "varcon_parelles.json"
SORTIDA = ARREL / "registre" / "pegats.json"
EXCEL = ARREL / "registre" / "pegats.xlsx"

RE_LINIA = re.compile(r'^(\s*)<(eng|cat|example)\b([^>]*?)(/?)>(?:(.*?)</\2>)?\s*$')
RE_ATR = re.compile(r'([\w:]+)="([^"]*)"')


# ── una línia de l'XML: <eng class="n" tags="US">text</eng> ──
def llegeix(l: str):
    m = RE_LINIA.match(l)
    if not m:
        return None
    sang, tag, atrs, _, text = m.groups()
    return {"sang": sang, "tag": tag, "atrs": dict(RE_ATR.findall(atrs)), "text": html.unescape(text or "")}


def esc(t: str) -> str:
    return t.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace('"', "&quot;")


def uk_us(a: str, b: str):
    """Quina de dues grafies és la britànica, per les regles de sempre (VarCon no diu l'ordre):
    ae/oe ↔ e (palaeo-, oecumenical), our ↔ or, re ↔ er (fibre, centre), ise ↔ ize, ll ↔ l (shrivelled),
    ogue ↔ og, mme ↔ m, ence ↔ ense. Retorna (UK, US) o None si no és cap d'aquestes."""
    regles = [(r"ae", r"e"), (r"oe", r"e"), (r"our", r"or"), (r"re\b", r"er\b"), (r"re-", r"er-"), (r"is", r"iz"),
              (r"ll", r"l"), (r"ogue", r"og"), (r"mme", r"m"), (r"ence", r"ense")]
    for x, y in ((a, b), (b, a)):
        for uk, us in regles:
            for m in re.finditer(uk, x):
                cand = x[:m.start()] + re.sub(uk, us.replace("\\b", ""), x[m.start():m.end()]) + x[m.end():]
                if cand == y:
                    return x, y
    return None


def escriu(d) -> str:
    atrs = "".join(f' {k}="{esc(v)}"' for k, v in d["atrs"].items())
    if d["tag"] == "example":
        return f'{d["sang"]}<example{atrs} />'
    return f'{d["sang"]}<{d["tag"]}{atrs}>{esc(d["text"])}</{d["tag"]}>'


class Fitxers:
    def __init__(self):
        self.linies = {}

    def element(self, fitxer, linia_e):
        """Les línies de l'<e> que comença a linia_e (1 = primera línia del fitxer): [(número, text)]."""
        if fitxer not in self.linies:
            self.linies[fitxer] = (XML / fitxer).read_text(encoding="utf-8").split("\n")
        ls = self.linies[fitxer]
        i, out = int(linia_e) - 1, []
        if "<e" not in ls[i]:
            return None
        while i < len(ls):
            out.append((i + 1, ls[i]))
            if "</e>" in ls[i]:
                return out
            i += 1
        return None


def main():
    regs = json.loads(REGISTRE.read_text(encoding="utf-8"))
    fx = Fitxers()
    pegats, a_ma = [], []
    nous = {}                                       # (fitxer, línia) → text nou (per encadenar dos canvis a la mateixa línia)

    def actual(fitxer, n, vella):
        return nous.get((fitxer, n), vella)

    def canvia(r, fitxer, n, vella, nova, que):
        v = actual(fitxer, n, vella)
        nous[(fitxer, n)] = nova
        pegats.append({"id": r["id"], "tipus": r["tipus"], "fitxer": fitxer, "linia": n, "vella": v,
                       "nova": nova, "que": que})

    def manual(r, motiu):
        a_ma.append({"id": r["id"], "tipus": r["tipus"], "fitxer": r["fitxer"], "linia": r["linia"],
                     "diu": r["diu"], "hauria": r["hauria"], "decisio": r["decisio"], "motiu": motiu})

    def fletxa(t):
        m = re.match(r"""\s*["'«]?(.+?)["'»]?\s*→\s*["'«]?(.+?)["'»]?(\s*\(.*\))?\s*$""", t or "")
        return (m.group(1), m.group(2)) if m else None

    for r in regs:
        if r["accio"] != "APLICAR":
            continue
        t = r["tipus"]
        el = fx.element(r["fitxer"], r["linia"]) if r["linia"] else None
        if el is None:
            manual(r, "sense línia de l'<e>")
            continue
        linies = [(n, actual(r["fitxer"], n, l)) for n, l in el]
        linies = [(n, l) for n, l in linies if l is not None]        # una línia ja treta per un altre pegat
        llegides = [(n, l, llegeix(l)) for n, l in linies]

        # ── typos i altres «a → b» dins el text ──
        if t in ("D03 typo", "D11 expr amb 'to'", "D09 article", "D01 caràcters", "typo") or \
                (t == "D05 POS" and not re.search(r"POS\s+\S+\s*→", r["hauria"])):
            ab = fletxa(r["hauria"])
            if not ab:
                manual(r, "no entenc el canvi")
                continue
            a, b = ab
            pat = re.compile(r"(?<![\w\-])" + re.escape(esc(a)) + r"(?![\w\-])")
            trobades = [(n, l) for n, l in linies if pat.search(l)]
            if len(trobades) != 1 or len(pat.findall(trobades[0][1])) != 1:
                manual(r, f"«{a}» surt {sum(len(pat.findall(l)) for _, l in linies)} vegades a l'<e>")
                continue
            n, l = trobades[0]
            canvia(r, r["fitxer"], n, l, pat.sub(esc(b).replace("\\", "\\\\"), l), f"«{a}» → «{b}»")

        # ── verbs sense «to» ──
        elif t == "D10 verb sense 'to'":
            ab = fletxa(r["hauria"])
            cands = [(n, l, d) for n, l, d in llegides if d and d["tag"] == "eng" and ab and d["text"] == ab[0]]
            if not ab or len(cands) != 1:
                manual(r, "no trobo l'<eng>")
                continue
            n, l, d = cands[0]
            d["text"] = ab[1]
            canvia(r, r["fitxer"], n, l, escriu(d), f"«{ab[0]}» → «{ab[1]}»")

        # ── gènere de la traducció ──
        elif t == "D06 gènere":
            m = re.match(r"\s*(.+?)\s*\((m|f)\)", r["diu"])
            cands = [(n, l, d) for n, l, d in llegides
                     if m and d and d["tag"] == "cat" and d["text"] == m.group(1) and d["atrs"].get("class") == m.group(2)]
            if len(cands) != 1:
                manual(r, f"{len(cands)} <cat> amb aquest text i gènere")
                continue
            n, l, d = cands[0]
            nou = "f" if m.group(2) == "m" else "m"
            d["atrs"]["class"] = nou
            canvia(r, r["fitxer"], n, l, escriu(d), f"«{d['text']}» {m.group(2)} → {nou}")

        # ── POS de l'anglès ──
        elif t in ("D05 POS", "POS (pas 1a v4)"):
            m = re.search(r"POS\s+(\S+?)\s*→\s*(\S+)", r["hauria"])
            textos = [x.strip() for x in r["diu"].split("‹")[0].split("→")[0].split("|")]
            cands = [(n, l, d) for n, l, d in llegides if m and d and d["tag"] == "eng" and d["text"] in textos
                     and d["atrs"].get("class") == m.group(1)]
            if not cands:
                manual(r, "no trobo els <eng> amb aquest POS")
                continue
            for n, l, d in cands:
                d["atrs"]["class"] = m.group(2)
                canvia(r, r["fitxer"], n, l, escriu(d), f"«{d['text']}» {m.group(1)} → {m.group(2)}")

        # ── duplicats idèntics ──
        elif t == "D07 duplicat":
            vist, fets = {}, 0
            for n, l, d in llegides:
                if d and d["tag"] in ("eng", "cat"):
                    k = (d["tag"], d["text"], json.dumps(d["atrs"], sort_keys=True))
                    if k in vist and d["text"] == r["diu"].split("‹")[0].strip():
                        canvia(r, r["fitxer"], n, l, None, f"treure el duplicat «{d['text']}»")
                        fets += 1
                    vist[k] = n
            if not fets:
                manual(r, "no trobo el duplicat idèntic")

        # ── regions (D08: VarCon diu quina és US i quina UK; taula 74: ho diu el registre) ──
        elif t in ("D08 regió", "regió (TAULA_74 v4)"):
            if t == "D08 regió" and "intercanviar" in r["hauria"]:
                ws = [re.sub(r"\s*\((US|UK)\)\s*$", "", w.strip()) for w in r["diu"].split("‹")[0].split("/")]
                fets = 0
                for n, l, d in llegides:
                    if d and d["tag"] == "eng" and d["text"] in ws:
                        tags = d["atrs"].get("tags", "").split()
                        d["atrs"]["tags"] = " ".join({"US": "UK", "UK": "US"}.get(x, x) for x in tags)
                        if tags != d["atrs"]["tags"].split():
                            canvia(r, r["fitxer"], n, l, escriu(d), f"«{d['text']}»: US ↔ UK")
                            fets += 1
                if fets != 2:
                    manual(r, "no trobo les dues marques per intercanviar")
                continue
            if t == "D08 regió":
                ws = [w.strip() for w in r["diu"].split("‹")[0].split("/")]
                par = uk_us(*ws[:2]) if len(ws) == 2 else None
                marca = {par[0]: "UK", par[1]: "US"} if par else {None: None}
            else:
                marca = {m.group(1): m.group(2) for m in re.finditer(r"(\S[^·]*?)\s+(US|UK)\b", r["hauria"])}
            if None in marca.values() or len(marca) < 2:
                manual(r, "cap regla de grafia no diu quina és UK i quina US")
                continue
            fets = 0
            for n, l, d in llegides:
                if d and d["tag"] == "eng" and d["text"] in marca:
                    tags = d["atrs"].get("tags", "").split()
                    if marca[d["text"]] in tags:
                        continue
                    d["atrs"]["tags"] = " ".join(tags + [marca[d["text"]]])
                    canvia(r, r["fitxer"], n, l, escriu(d), f"«{d['text']}» + {marca[d['text']]}")
                    fets += 1
            if not fets:
                manual(r, "no trobo els <eng> (o ja hi són marcats)")

        # ── tags catalans a la banda anglesa ──
        elif t == "D17 tags":
            ab = fletxa(r["hauria"])
            m = re.search(r"«(.+?)».*→\s*«(.+?)»", r["hauria"])
            cands = [(n, l, d) for n, l, d in llegides if m and d and d["tag"] == "eng"
                     and m.group(1) in d["atrs"].get("tags", "").split()]
            if not cands:
                manual(r, "no trobo el tag")
                continue
            for n, l, d in cands:
                d["atrs"]["tags"] = " ".join(m.group(2) if x == m.group(1) else x for x in d["atrs"]["tags"].split())
                canvia(r, r["fitxer"], n, l, escriu(d), f"tags «{m.group(1)}» → «{m.group(2)}»")

        # ── les correccions que vas fer a mà a la v4 (diferències d'elements) ──
        elif t == "correcció v4":
            menys = [ast.literal_eval(x[1:]) for x in r["diu"].split("\n") if x.startswith("-")]
            mes = [ast.literal_eval(x[1:]) for x in r["diu"].split("\n") if x.startswith("+")]

            def coincideix(d, el_):
                if el_[0] == "ex":
                    return d["tag"] == "example" and dict(el_[1]) == {k: v for k, v in d["atrs"].items()
                                                                      if k in ("sent_eng", "sent_cat")}
                return d["tag"] == el_[0] and d["text"] == el_[1] and dict(el_[2]) == d["atrs"]

            ok = True
            for i, vell in enumerate(menys):
                cands = [(n, l, d) for n, l, d in llegides if d and coincideix(d, vell)]
                if len(cands) != 1:
                    ok = False
                    break
            if not ok or not menys:
                manual(r, "l'element de la v4 no hi és igual")
                continue
            for i, vell in enumerate(menys):
                n, l, d = next((n, l, d) for n, l, d in llegides if d and coincideix(d, vell))
                if i < len(mes):
                    nou_ = mes[i]
                    if nou_[0] == "ex":
                        d["atrs"].update(dict(nou_[1]))
                    else:
                        d["tag"], d["text"], d["atrs"] = nou_[0], nou_[1], dict(nou_[2])
                    nova = escriu(d)
                    if i == len(menys) - 1:                 # més elements nous que vells: a continuació
                        for extra in mes[len(menys):]:
                            nova += "\n" + escriu({"sang": d["sang"], "tag": extra[0], "text": extra[1],
                                                   "atrs": dict(extra[2])})
                    canvia(r, r["fitxer"], n, l, nova, "correcció de la v4")
                else:
                    canvia(r, r["fitxer"], n, l, None, "correcció de la v4: treure l'element")
        else:
            manual(r, "tipus que es fa a mà")

    SORTIDA.write_text(json.dumps(pegats, ensure_ascii=False, indent=1), encoding="utf-8")
    try:
        from openpyxl import Workbook
        from openpyxl.styles import Font
        wb = Workbook()
        ws = wb.active
        ws.title = "resum"
        ws.append(["tipus", "pegats", "a mà"])
        ids_p = {}
        for p in pegats:
            ids_p.setdefault(p["tipus"], set()).add(p["id"])
        ids_m = Counter(m["tipus"] for m in a_ma)
        for t_ in sorted(set(ids_p) | set(ids_m), key=lambda x: -(len(ids_p.get(x, ())) + ids_m[x])):
            ws.append([t_, len(ids_p.get(t_, ())), ids_m[t_]])
        ws.append(["TOTAL (correccions)", len({p["id"] for p in pegats}), len(a_ma)])
        for nom, cols, files in (("pegats", ["id", "tipus", "fitxer", "linia", "que", "vella", "nova"], pegats),
                                 ("a mà", ["id", "tipus", "fitxer", "linia", "motiu", "diu", "hauria", "decisio"], a_ma)):
            w = wb.create_sheet(nom)
            w.append(cols)
            for f in files:
                w.append([("(treure la línia)" if f.get(c) is None and c == "nova" else f.get(c)) for c in cols])
            for cel in w[1]:
                cel.font = Font(bold=True)
            w.freeze_panes = "A2"
        wb.save(EXCEL)
    except ImportError:
        pass
    n_corr = len({p["id"] for p in pegats})
    print(f"{n_corr} correccions → {len(pegats)} pegats ({SORTIDA}) · {len(a_ma)} a mà · {EXCEL}")


if __name__ == "__main__":
    main()
