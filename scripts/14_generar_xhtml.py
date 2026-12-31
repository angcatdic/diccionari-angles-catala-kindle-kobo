"""
14_generar_xhtml.py — PAS 14 de la v5: el JSON del muntatge → els XHTML del Kindle
═══════════════════════════════════════════════════════════════════════════════
NOMÉS PINTA. No decideix res de contingut: l'ordre, els números, els superíndexs,
les fusions, els see, les formes de la capçalera i de la lupa ja venen del 13.

ESTRUCTURA: la de la v4 (09_generar_xhtml.py), que funciona bé al Kindle i no fa
petar el kindlegen (decidit l'1/11):
  - un estil mínim (styles.css: només sent_line i usage_line); la resta, dins
    l'XHTML;
  - cada traducció és un <blockquote> amb els marges a zero que comença per «•»
    (així, quan la línia no hi cap, el Kindle continua a sota del text);
  - les claus en lletra petita: <span style='font-size:0.85em'><small>…</small></span>;
  - la definició en cursiva i «—» abans del català;
  - el superíndex amb <sup>, una <hr/> entre entrades, la lupa en un <div> ocult
    (idx:orth amb idx:infl/idx:iform);
  - un fitxer per lletra (a.xhtml … z.xhtml, zz.xhtml per a la resta).

EL QUE CANVIA RESPECTE DE LA V4 (tot ve del JSON):
  - àrees amb espais (arts gràfiques); flexions senceres; línia 3 = variants;
    see a l'entrada just sota la capçalera; see a l'accepció amb l'enllaç a
    l'entrada exacta (amb superíndex); ghosts (només capçalera i see);
    locucions amb POS, regió i registre; regió i registre a l'accepció quan no
    van a la capçalera; usage en una línia; les notes internes no es mostren.

ÚS (des de C:\\dicK):   python scripts\\14_generar_xhtml.py
ENTRADA: json\\13_muntatge.json
SORTIDA: mobi\\xhtml\\a.xhtml … zz.xhtml · mobi\\styles.css · control\\14_generar_xhtml.xlsx
"""
from __future__ import annotations

import json
import string
import sys
import xml.etree.ElementTree as ET
from collections import Counter, defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import esquema as E                      # noqa: E402
from esquema import M                    # noqa: E402
from control import Control, ARREL       # noqa: E402

NOM_PAS = "14_generar_xhtml"
ENTRADA = ARREL / "json" / "13_muntatge.json"
DIR_MOBI = ARREL / "mobi"
DIR_XHTML = DIR_MOBI / "xhtml"
FITXERS = [f"{l}.xhtml" for l in string.ascii_lowercase] + ["zz.xhtml"]

BQ = "<blockquote align='left' style='margin-top:0; margin-bottom:0; padding-top:0; padding-bottom:0'>"
SMALL, ENDSMALL = "<span style='font-size:0.85em'><small>", "</small></span>"
IND = "&#160;&#160;&#160;&#160;"
NBSP = "&#160;"
BULLET = "•"
SEPARADOR = "\n<hr/>\n"
CSS = """.sent_line {
  display: block;
  margin-left: 2.2em;
  padding-left: 0em;
  text-indent: 0em;
}
.usage_line {
  display: block;
  margin-left: 3.2em;
  padding-left: 0em;
  text-indent: 0em;
}
"""
NOMS_CASELLA = {"plural": "plural", "present": "present", "persona3": "3a persona", "passat": "passat",
                "participi": "participi", "gerundi": "gerundi", "comparatiu": "comparatiu",
                "superlatiu": "superlatiu", "altres": "altres"}


def esc(t) -> str:
    return (str(t or "").replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
            .replace("'", "&apos;").replace('"', "&quot;"))


def petit(t: str) -> str:
    return f"{SMALL}{t}{ENDSMALL}" if t else ""


def junta(parts, sep="; ") -> str:
    return sep.join(p for p in parts if p)


def lligat(t: str) -> str:
    """Un text que no s'ha de partir de línia (els espais, durs)."""
    return esc(t).replace(" ", NBSP)


def fitxer_de(e) -> str:
    base = E.clau_ordre(e[M.PARAULA])[1]
    return f"{base[0]}.xhtml" if base and base[0] in string.ascii_lowercase else "zz.xhtml"


def ancora(e) -> str:
    return f"e{e[M.NUM]}"


class Pintor:
    def __init__(self, entrades):
        self.per_num = {e[M.NUM]: e for e in entrades}
        self.n = Counter()

    # ── see ──
    def enllac(self, r) -> str:
        desti = self.per_num.get(r[M.NUM])
        href = f"{fitxer_de(desti)}#{ancora(desti)}" if desti else ""
        sup = f"<sup>{r[M.HOM]}</sup>" if r.get(M.HOM) else ""
        cas = ""
        if r.get(M.CASELLA):
            cas = " " + petit("<i>(" + ", ".join(NOMS_CASELLA.get(c, c) for c in r[M.CASELLA]) + ")</i>")
        self.n["see"] += 1
        return (f"<u><span class='see_label'>see</span></u> <span class='fletxeta'>&#x2192;</span> "
                f"<u><a href='{href}' class='target'>{esc(r[M.TEXT])}</a></u>{sup}{cas}")

    # ── capçalera ──
    @staticmethod
    def flex_head(e) -> str:
        fh = e.get(M.FLEX_HEAD)
        if not fh:
            return ""
        cos = "; ".join("/".join(esc(f) for f in g) for g in fh[M.GRUPS])
        if fh[M.RESTA]:
            cos += f" + {esc(fh[M.RESTA])}"
        return f"(pl. {cos})" if e[M.POS] in ("n", "det", "pron") else f"({cos})"   # 18/11: this (pl. these)

    @staticmethod
    def variant(v) -> str:
        """Línia 3: «UK old: connexion», «k (after a number)» (23/11: les marques de la variant)."""
        # 23/11: la regió davant (com sempre, «UK: colour»); les altres marques darrere, en cursiva i
        # entre parèntesis: «IV (Roman)», «UK: connexion (old)», «k (after a number)»
        regio = " ".join(v.get(M.REGION) or [])
        txt = (f"<i>{esc(regio)}:</i> " if regio else "") + esc(v[M.TEXT])
        darrere = ", ".join((v.get(M.TAGS) or []) + ([v[M.REMARK_ENG]] if v.get(M.REMARK_ENG) else []))
        if darrere:
            txt += f" <i>({esc(darrere)})</i>"
        return txt

    def pron(self, e) -> str:
        """v6: «/kæt/» si l'americana i la britànica són iguals; si no, «US /…/ · UK /…/» (US primer)."""
        p = e.get(M.PRON) or {}
        us, uk = p.get("us", ""), p.get("uk", "")
        if not (us or uk):
            return ""
        self.n["pron"] += 1
        if us == uk or not (us and uk):
            return f"<span class='pron'>/{esc(us or uk)}/</span>" if us and uk else \
                f"<span class='pron'>{petit('US' if us else 'UK')}{NBSP}/{esc(us or uk)}/</span>"
        return (f"<span class='pron'>{petit('US')}{NBSP}/{esc(us)}/ · {petit('UK')}{NBSP}/{esc(uk)}/</span>")

    def capcalera(self, e) -> str:
        sup = f"<sup>{e[M.HOM]}</sup>" if e[M.HOM] else ""
        l1 = f"<div class='linia1'><b>{esc(e[M.PARAULA])}</b>{sup}</div>"
        parts = [f"<i><span class='pos'>{esc(e[M.POS])}</span></i>"]
        pr = self.pron(e)
        if pr:
            parts.append(pr)
        fh = self.flex_head(e)
        if fh:
            parts.append(f"<i><span class='flex_head'>{fh}</span></i>")
        if e[M.REGION]:
            parts.append(f"<i><span class='region'>{esc(' '.join(e[M.REGION]))}</span></i>")
        if e[M.REGISTER]:
            parts.append(f"<i><span class='register'>{esc(' '.join(e[M.REGISTER]))}</span></i>")
        l2 = f"<div class='linia2'>{' '.join(parts)}</div>"
        l3 = ""
        if e[M.VARIANTS]:
            vs = [self.variant(v) for v in e[M.VARIANTS]]
            l3 = f"<div class='linia3'>{' · '.join(vs)}</div>"
            self.n["linia3"] += 1
        l4 = ""
        if e[M.SEE]:
            l4 = "".join(f"<div class='linia4'>{self.enllac(r)}</div>" for r in e[M.SEE])
        return f"<div class='encapçalament'>{l1}{l2}{l3}{l4}</div>"

    # ── accepció ──
    @staticmethod
    def visible(obj, camp, intern) -> str:
        return "" if camp in intern else esc(obj.get(camp) or "")

    def meta(self, a) -> str:
        intern = set(a.get(M.NOTES_INTERNES) or [])
        sci = f"<i>{esc(a[M.SCIENTIFIC_NAME])}</i>" if a.get(M.SCIENTIFIC_NAME) else ""
        area = esc(", ".join(x.replace("_", " ") for x in a.get(M.AREA) or []))
        gram = f"<i>{esc(a[M.GRAMMAR])}</i>" if a.get(M.GRAMMAR) else ""
        return junta([esc(" ".join(a.get(M.REGION) or [])), esc(" ".join(a.get(M.REGISTER) or [])), sci, area,
                      self.visible(a, M.REMARK, intern),
                      gram, self.visible(a, M.REMARK_ENG, intern), self.visible(a, M.COMMENT_ENG, intern),
                      self.visible(a, M.SINONIM_ENG, intern), esc(", ".join(a.get(M.TAGS) or []))])

    @staticmethod
    def parella(p) -> str:
        eng, cat = esc(p.get("eng")), esc(p.get("cat"))
        return f"<i>{eng}</i> &#x2014; {cat}" if eng and cat else (f"<i>{eng}</i>" if eng else cat)

    def traduccio(self, t) -> str:
        self.n["traduccions"] += 1
        intern = {c.replace("_cat", "") for c in t.get(M.NOTES_INTERNES) or []}
        cap = esc(t[M.TEXT])
        if t[M.POS]:
            cap += f"{NBSP}<i>({esc(t[M.POS])})</i>"
        for v in t.get(M.VARIANTS) or []:
            cap += f", {esc(v)}"
        # 1/11: el femení (i el plural) salta sencer de línia: «/ sanguinolenta (f)» no es parteix
        for f in t.get(M.FEMININE) or []:
            cap += f" /{NBSP}{lligat(f)}{NBSP}<i>(f)</i>"
        for p in t.get(M.PLURAL) or []:
            cap += f" /{NBSP}{lligat(p)}{NBSP}<i>(pl)</i>"
        extra = junta([esc(t[M.GRAMMAR]), esc(", ".join(t.get(M.TAGS) or [])),
                       "" if "remark" in intern else esc(t.get(M.REMARK)),
                       "" if "comment" in intern else esc(t.get(M.COMMENT)),
                       esc(t.get(M.SINONIM))])
        if extra:
            cap += f"; {petit('<i>' + extra + '</i>')}"
        html = f"{BQ}{BULLET}&#160;{cap}</blockquote>"
        # 1/11: l'usage i els exemples, un nivell més endins (blockquote dins de blockquote), perquè
        # la segona línia comenci sota el text i no sota el pic
        for u in t.get(M.USAGE) or []:
            html += f"{BQ}{BQ}{petit(self.parella(u))}</blockquote></blockquote>"
            self.n["usages"] += 1
        for x in t.get(M.EXEMPLES) or []:
            html += f"{BQ}{BQ}{petit(self.parella(x))}</blockquote></blockquote>"
            self.n["exemples"] += 1
        return html

    def cos_accepcio(self, a, primera_linia: str) -> list:
        """Les línies d'una accepció (sense el <div>): número/def, marques, usage, traduccions o see."""
        linies = []
        de, dc = esc(a.get(M.DEF_ENG)), esc(a.get(M.DEF_CAT))
        defi = f"<i>{de}</i> &#x2014; {dc}" if de and dc else (f"<i>{de}</i>" if de else dc)
        meta = self.meta(a)
        if defi:
            linies.append(junta([primera_linia, petit(defi)], " "))
            if meta:
                linies.append(IND + petit(meta))
        else:
            linies.append(junta([primera_linia, petit(meta)], " "))
        if a.get(M.SEE):
            linies.append(f"<div class='see'>{IND}{self.enllac(a[M.SEE])}</div>")
            return linies
        if a.get(M.USAGE):
            linies.append(f"{BQ}{BQ}{petit(junta([self.parella(u) for u in a[M.USAGE]]))}</blockquote></blockquote>")
            self.n["usage_una_linia"] += 1
        for t in a[M.TRADUCCIONS]:
            linies.append(self.traduccio(t))
        return linies

    @staticmethod
    def uneix(linies) -> str:
        """Com la v4: <br/> entre línies, menys després d'un blockquote o d'un div (ja fan salt)."""
        out, anterior_salta = [], True
        for l in linies:
            if not l:
                continue
            if not anterior_salta and not l.startswith(("<blockquote", "<div")):
                out.append("<br/>")
            out.append(l)
            anterior_salta = l.endswith(("</blockquote>", "</div>"))
        return "".join(out)

    def accepcio(self, a) -> str:
        self.n["accepcions"] += 1
        return "<div class='filla'>" + self.uneix(self.cos_accepcio(a, f"{a[M.NUM]}.")) + "</div>"

    def locucio(self, l) -> str:
        self.n["locucions"] += 1
        marques = junta([esc(l[M.POS]), esc(" ".join(l.get(M.REGION) or [])), esc(" ".join(l.get(M.REGISTER) or []))], " ")
        cap = f"<span><b>{l[M.NUM]}. </b></span><span><b>{esc(l[M.TEXT])}</b></span>" + \
              (f" {petit('<i>' + marques + '</i>')}" if marques else "")
        linies = [cap]
        if l[M.VARIANTS]:          # 31/12: a la línia següent, lletra normal sense negreta (com harbour a harbor)
            linies.append(IND + " · ".join(self.variant(v) for v in l[M.VARIANTS]))
        for a in l[M.ACCEPCIONS]:
            cos = self.cos_accepcio(a, "")
            if cos and cos[0] == "":
                cos = cos[1:]
            elif cos and not cos[0].startswith(("<blockquote", "<div")):
                cos[0] = IND + cos[0]
            linies += cos
        return "<div class='filla expr-composta'>" + self.uneix(linies) + "</div>"

    # ── lupa ──
    def lupa(self, e) -> str:
        idx = e[M.IDX]
        orth = idx[M.ORTH]
        if not orth:
            return ""
        infl = "".join(f"<idx:iform value='{esc(f)}'/>" for f in idx[M.IFORM])
        self.n["iform"] += len(idx[M.IFORM])
        self.n["orth"] += len(orth)
        html = f"<idx:orth value='{esc(orth[0])}'>" + (f"<idx:infl>{infl}</idx:infl>" if infl else "") + "</idx:orth>"
        html += "".join(f"<idx:orth value='{esc(o)}'></idx:orth>" for o in orth[1:])
        return f"<div style='display:none'>{html}</div>"

    def entrada(self, e) -> str:
        self.n["entrades"] += 1
        self.n["ghosts"] += bool(e[M.GHOST])
        cos = "\n".join(self.accepcio(a) for a in e[M.ACCEPCIONS])
        locs = "\n".join(self.locucio(l) for l in e[M.LOCUCIONS])
        return f"""<idx:entry id='{ancora(e)}' name="word" scriptable="yes" spell="yes">
    {self.lupa(e)}
    <div class="entry-content">
        <a id='{ancora(e)}'></a>
        {self.capcalera(e)}
        {cos}
        {locs}
    </div>
</idx:entry>"""


def document(nom, cos) -> str:
    return f"""<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE html PUBLIC "-//W3C//DTD XHTML 1.1//EN" "http://www.w3.org/TR/xhtml11/DTD/xhtml11.dtd">
<html xmlns="http://www.w3.org/1999/xhtml" xml:lang="ca"
    xmlns:idx="kindle:embed:dictionary"
    xmlns:mbp="asap.mobipocket.com/mbp">
<head>
    <title>Diccionari ({nom})</title>
    <link rel="stylesheet" type="text/css" href="../styles.css" />
</head>
<body>
<mbp:frameset>
{cos}
</mbp:frameset>
</body>
</html>
"""


def main():
    entrades = json.loads(ENTRADA.read_text(encoding="utf-8"))
    p = Pintor(entrades)
    c = Control(NOM_PAS)
    per_fitxer = defaultdict(list)
    for e in entrades:                                 # l'ordre és el del JSON (el 13 ja ha ordenat)
        per_fitxer[fitxer_de(e)].append(p.entrada(e))
    DIR_XHTML.mkdir(parents=True, exist_ok=True)
    (DIR_MOBI / "styles.css").write_text(CSS, encoding="utf-8")
    mides = []
    for nom in FITXERS:
        doc = document(nom, SEPARADOR.join(per_fitxer.get(nom, [])))
        ET.fromstring(doc.encode("utf-8"))             # si l'XML no és vàlid, s'atura aquí
        (DIR_XHTML / nom).write_text(doc, encoding="utf-8")
        mides.append({"fitxer": nom, "entrades": len(per_fitxer.get(nom, [])), "KB": len(doc.encode("utf-8")) // 1024})

    # control (23/11): el que hi ha al JSON = el que hi ha als XHTML, comptat DIRECTAMENT als fitxers escrits
    html = "".join((DIR_XHTML / nom).read_text(encoding="utf-8") for nom in FITXERS)
    h = {"entrades": html.count("<idx:entry "), "accepcions": html.count("<div class='filla'>"),
         "locucions": html.count("<div class='filla expr-composta'>"), "traduccions": html.count("•&#160;"),
         "orth": html.count("<idx:orth value="), "iform": html.count("<idx:iform value="),
         "linia3": html.count("<div class='linia3'>"), "see": html.count("<span class='see_label'>"),
         "flex_head": html.count("<span class='flex_head'>")}
    p.n.update({f"html_{k}": v for k, v in h.items()})
    n_trad = sum(len(a[M.TRADUCCIONS]) for e in entrades for a in e[M.ACCEPCIONS]) + \
        sum(len(a[M.TRADUCCIONS]) for e in entrades for l in e[M.LOCUCIONS] for a in l[M.ACCEPCIONS])
    c.resum("entrades (JSON = XHTML)", len(entrades), h["entrades"])
    c.resum("accepcions (JSON = XHTML)", sum(len(e[M.ACCEPCIONS]) for e in entrades), h["accepcions"])
    c.resum("locucions (JSON = XHTML)", sum(len(e[M.LOCUCIONS]) for e in entrades), h["locucions"])
    c.resum("traduccions (JSON = XHTML, una «•» cadascuna)", n_trad, h["traduccions"])
    c.resum("textos a la lupa, orth (JSON = XHTML)", sum(len(e[M.IDX][M.ORTH]) for e in entrades), h["orth"])
    c.resum("formes a la lupa, iform (JSON = XHTML)", sum(len(e[M.IDX][M.IFORM]) for e in entrades), h["iform"])
    c.resum("línia 3, variants (JSON = XHTML)", sum(1 for e in entrades if e[M.VARIANTS]), h["linia3"])
    c.resum("see (JSON = XHTML)", sum(len(e[M.SEE] or []) for e in entrades) +
            sum(1 for e in entrades for a in e[M.ACCEPCIONS] + [a for l in e[M.LOCUCIONS] for a in l[M.ACCEPCIONS]]
                if a.get(M.SEE)), h["see"])
    c.resum("capçaleres amb flexions, línia 2 (JSON = XHTML)", sum(1 for e in entrades if e.get(M.FLEX_HEAD)),
            h["flex_head"])
    c.resum("fitxers XHTML vàlids", len(FITXERS), len(mides))
    for k in ("ghosts", "usage_una_linia", "usages", "exemples"):
        c.resum(k, None, p.n[k])
    c.full("fitxers", ["fitxer", "entrades", "KB"], mides)
    ruta_c = c.desa()
    print(f"{p.n['entrades']} entrades → {DIR_XHTML} ({len(mides)} fitxers)")
    print(f"Control: {ruta_c}  ·  {'TOT QUADRA' if c.tot_quadra() else 'HI HA DIFERÈNCIES: mira el full resum'}")


if __name__ == "__main__":
    main()
