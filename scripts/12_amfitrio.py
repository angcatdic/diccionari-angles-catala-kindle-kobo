"""
12_amfitrio.py — PAS 12 de la v5: a quina entrada va cada locució
═══════════════════════════════════════════════════════════════════════════════
Les locucions de 3 o més paraules (als verbs i a les expr amb «to» d'infinitiu,
el «to» no compta) no fan entrada pròpia: van al final d'una altra entrada,
l'AMFITRIÓ. Aquest pas només ho decideix; qui les hi posa és el muntatge (13).

MAI NO S'ABSORBEIXEN: numerals (num) i noms propis (prop_n), els destins d'un
see (MAMSL → meters above mean sea level), les que tenen see (formes curtes) i
les variants (variant_de).

PER A LA RESTA, en aquest ordre (decidit el 28/10 i el 31/10):
  1. VERBS FRASALS (verb + partícules / something / someone): l'entrada verbal
     més llarga que existeixi (to put up with → put up → put).
  2. NOMS COMPOSTOS: el tros final més llarg que ja és una entrada
     (malacca walking stick → walking stick; electronic mail address → address);
     «X and Y» → X, si a cada banda hi ha una sola paraula (bread and butter → bread; brother and
     sister → brother; 29/12). «X of Y» → X (place of work → place; board of trustees → board); des del 29/12 també amb
     altres preposicions (party in default → party; right to vote → right), llevat que la Y porti
     majúscula després de «from» (person from Seville → from Seville) o que hi hagi una entrada més llarga al principi.
  3. LES FRASES (frases verbals, adverbials, expressions…) — revisat el 31/10:
     la regla de la primera paraula plena no sap si una paraula fa de nom o
     d'adjectiu (under separate cover → separate), i aquí la v4 triava millor:
       a) MEMÒRIA DE LA V4 (memoria\\amfitrions_v4.json): la PARAULA de la v4
          (under separate cover → cover; to fall on deaf ears → deaf), i el POS
          refet (si és el verb de la frase → v: to call a spade a spade → call v);
       b) FRASES NOVES → IA amb tot el context (memoria\\amfitrions_ia_v5.json);
       c) si no hi ha res segur → RESIDUAL: entrada pròpia, al control.
  0. Per sobre de tot, les DECISIONS MANUALS (memoria\\amfitrions_manual.xlsx,
     columna groga amfitrio_triat: «paraula|POS», p. ex. «come|v», o «paraula|POS|etim» per triar
     l'etim («last|n|» = la de sense etim), o «cap» = entrada pròpia).
  Afinaments de la v4 (31/10): si la paraula de la v4 és el lema d'un verb de la frase
  (caught up in → catch) → v; si fa d'adjectiu davant d'un nom (for good measure,
  on a daily basis, to turn a blind eye) → el nom que ve després.
  LOCUCIONS DE DUES PARAULES (decidit el 24/12, aplicat el 29/12): la llista revisada pel Salvador
  (memoria\\locucions_2_paraules_v6.xlsx) diu quines van dins d'una altra entrada: A) verb lleuger +
  adj/nom → la 2a paraula (to be able → able); B) verb + adverbi → el verb (to treat badly → treat);
  C) preposició + nom → el nom (at peace → peace). Columna «decisió»: buida = com diu la llista;
  «queda» = entrada pròpia; una paraula (o «paraula|POS», p. ex. «care|n») = aquest amfitrió,
  i la IA ja no el canvia. Si l'amfitrió no existeix, es queda.
  Les locucions de 3+ paraules que anaven a una d'aquestes van al mateix amfitrió (to be able to →
  able): mai una locució dins d'una altra.
  CLAU DE L'API (només si hi ha frases noves sense resposta desada):
    $env:ANTHROPIC_API_KEY = (Get-Content C:\\ClausAI\\claude_api_key.txt -Raw).Trim()

L'amfitrió és una entrada (grafia + POS + etim) que no és ella mateixa una
locució. Si la paraula té diversos POS, es tria segons el paper a la locució
(verb → v; nom → n; si no, n > adj > v > adv). Si té diversos etims dins el POS,
el de més accepcions (al control, perquè es pugui revisar).

ÚS (des de C:\\dicK):   python scripts\\12_amfitrio.py
ENTRADA: json\\11_flexions.json · memoria\\amfitrions_v4.json · memoria\\amfitrions_ia_v5.json
SORTIDA: json\\12_amfitrio.json · control\\12_amfitrio.xlsx
"""
from __future__ import annotations

import json
import os
import re
import sys
import time
import urllib.error
import urllib.request
from collections import Counter, defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import esquema as E                      # noqa: E402
from esquema import K                    # noqa: E402
from control import Control, ARREL, foto  # noqa: E402

NOM_PAS = "12_amfitrio"
ENTRADA = ARREL / "json" / "11_flexions.json"
SORTIDA = ARREL / "json" / f"{NOM_PAS}.json"
MEM_V4 = ARREL / "memoria" / "amfitrions_v4.json"
MEM_IA = ARREL / "memoria" / "amfitrions_ia_v5.json"
MEM_ENTRADA = ARREL / "memoria" / "amfitrio_entrada_ia_v5.json"   # 27/11: a quina ENTRADA de la paraula (POS, etim)
MANUAL = ARREL / "memoria" / "amfitrions_manual.xlsx"   # decisions manuals: manen per sobre de tot
DUES = ARREL / "memoria" / "locucions_2_paraules_v6.xlsx"   # 29/12: locucions de 2 paraules que van dins d'una altra
KAIKKI = ARREL / "wiktionary" / "formes_kaikki.json"   # només els «form of»: minds → mind, pieces → piece
MODEL = "claude-sonnet-5-5"
POS_V4 = {"n_p": "pl_n", "np": "pl_n"}
# 29/12: noms compostos «X prep Y» → X (com «X of Y»): party in default → party; right to vote → right
PREP_COMPOST = {"of", "in", "on", "at", "by", "for", "with", "without", "under", "to", "from", "into", "onto",
                "over", "after", "before", "behind", "between", "against", "within", "per", "through",
                "across", "around", "about", "upon", "like", "off", "out"}

PARTICULES = {"up", "down", "in", "out", "on", "off", "over", "away", "back", "through", "about", "around",
              "round", "along", "across", "by", "into", "onto", "upon", "with", "for", "to", "at", "from",
              "after", "ahead", "apart", "aside", "forth", "together", "under", "behind", "past", "of",
              "something", "someone", "somebody", "oneself", "sth", "sb", "it", "one's", "someone's"}
GRAMATICALS = {"a", "an", "the", "of", "to", "in", "on", "at", "by", "for", "with", "from", "into", "onto",
               "and", "or", "but", "as", "than", "so", "not", "no", "nor", "be", "is", "are", "was", "were",
               "one's", "someone's", "something", "someone", "somebody", "oneself", "one", "it", "its",
               "his", "her", "their", "my", "your", "our", "this", "that", "these", "those", "all", "any",
               "some", "very", "too", "up", "down", "out", "off", "over", "about", "upon", "under", "if",
               "who", "what", "which", "when", "where", "how", "you", "he", "she", "we", "they", "i", "me",
               "him", "them", "us", "there", "here", "then", "own", "s", "&", "-"}
LLEUGERS = set(E.VERBS_LLEUGERS)
MAI = {"num", "prop_n"}
PREF_POS = ["n", "adj", "v", "adv", "pl_n", "expr", "prep", "pron", "ij", "conj", "det"]


def nucli(text: str, verbal: bool) -> str:
    """Només el «to» inicial (1/11: «not to know» és una locució de 3 paraules, no l'entrada know)."""
    return re.sub(r"^to ", "", text) if verbal else text


def mots_de(t: str) -> list:
    return [m for m in re.split(r"\s+", t.strip()) if m]


PROMPT = """Ets un lexicògraf d'un diccionari anglès-català. Cada LOCUCIÓ de 3 o més paraules s'ha de posar dins d'una altra entrada del diccionari, l'amfitrió, com fan els diccionaris d'Oxford: a l'entrada de la paraula que dona sentit a la locució (normalment el nom principal; si no n'hi ha, el verb, l'adjectiu o l'adverbi principal; mai un verb lleuger com be, have, get, make, take, give, go, come, keep, put, do, let, set, ni una paraula gramatical).

Per a cada locució tens la llista d'ENTRADES POSSIBLES (paraula|POS — traduccions). Tria'n UNA, copiant-ne l'identificador exacte. Si cap no és clarament la bona, respon null.

Respon NOMÉS amb una llista JSON:
[{"id": "...", "amfitrio": "paraula|POS", "motiu": "explicació breu en català"}, ...]

"""


PROMPT_ENTRADA = """Ets un lexicògraf d'un diccionari anglès-català. Cada LOCUCIÓ ja té triada la PARAULA dins de la qual va (l'amfitrió), però aquesta paraula té diverses ENTRADES al diccionari (una per categoria gramatical, i de vegades diversos etims del mateix POS). Has de dir a quina entrada va: la de la categoria i el sentit que té la paraula DINS de la locució.
Exemples: «as clean as a hound's tooth» → clean|adj (no el nom ni el verb); «free of charge» → free|adj; «to take by surprise» → surprise|n; «for the record» → record|n.

Per a cada locució tens les ENTRADES POSSIBLES (paraula|POS|etim — traduccions). Copia'n l'identificador exacte. Si cap no és clarament la bona, respon null.

Respon NOMÉS amb una llista JSON:
[{"id": "...", "entrada": "paraula|POS|etim", "motiu": "explicació molt breu en català"}, ...]

"""


def consulta(clau_api: str, text: str, prompt: str = PROMPT) -> list:
    cos = json.dumps({"model": MODEL, "max_tokens": 8000,
                      "messages": [{"role": "user", "content": prompt + text}]}).encode("utf-8")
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
    raise RuntimeError("La IA no respon. Torna a executar el pas més tard: el que ja s'ha fet és desat.")


def main():
    with open(ENTRADA, encoding="utf-8") as f:
        blocs = json.load(f)
    mem = json.loads(MEM_V4.read_text(encoding="utf-8"))["amfitrions"] if MEM_V4.exists() else {}
    formes_de = json.loads(KAIKKI.read_text(encoding="utf-8"))["formes_de"] if KAIKKI.exists() else {}
    manual = {}
    if MANUAL.exists():
        import openpyxl
        for fila in list(openpyxl.load_workbook(MANUAL, read_only=True).worksheets[0].iter_rows(values_only=True))[1:]:
            if fila and fila[0] and fila[4] not in (None, ""):
                manual[(str(fila[0]), str(fila[1]))] = str(fila[4]).strip()

    def lemes_noms(m):
        """Només el singular d'un plural (terms → term), no el verb d'un gerundi (footing ≠ foot)."""
        return [a["lema"] for a in formes_de.get(f"{m}|noun", []) + formes_de.get(f"{m.lower()}|noun", [])
                if a["tipus"] == "form_of" and "plural" in a.get("tags", [])]

    def lemes_de(m):
        """Els lemes d'una forma flexionada (minds → mind; channels → channel)."""
        out = []
        for p_ in ("noun", "verb", "adj"):
            for a in formes_de.get(f"{m}|{p_}", []) + formes_de.get(f"{m.lower()}|{p_}", []):
                if a["tipus"] == "form_of" and a["lema"] not in out:
                    out.append(a["lema"])
        return out

    def verbal(b):
        return b[K.POS_ENG] == "v" or b.get(K.TO_INFINITIU)

    def n_mots(b):
        return len(mots_de(nucli(b[K.ENG_TEXT], verbal(b))))

    destins = {b[K.SEE] for b in blocs if b[K.SEE]}
    for b in blocs:
        b[K.AMFITRIO], b[K.AMFITRIO_CLAU], b[K.AMFITRIO_ORIGEN], b[K.AMFITRIO_NOTA] = None, "", "", ""

    # ── les entrades que poden fer d'amfitrió: 1 o 2 paraules (o 3+ que no s'absorbeixen) ──
    entrades = defaultdict(lambda: defaultdict(list))          # grafia → POS → [blocs]
    for b in blocs:
        if b[K.VARIANT_DE] or (b[K.SEE] and b[K.ID] not in destins):
            continue
        g = nucli(b[K.ENG_TEXT], verbal(b))
        pos = "v" if verbal(b) else b[K.POS_ENG]
        if n_mots(b) <= 2:
            entrades[g][pos].append(b)
            if g.lower() != g:
                entrades.setdefault(g.lower(), defaultdict(list))
    minus = defaultdict(list)
    for g in list(entrades):
        minus[g.lower()].append(g)

    def busca(g, prefs):
        """La millor entrada de la grafia g: (bloc, pos, nota) o None."""
        cands = [g] + [x for x in minus.get(g.lower(), []) if x != g]
        for gg in cands:
            per_pos = entrades.get(gg)
            if not per_pos:
                continue
            for pos in prefs + [p for p in PREF_POS if p not in prefs] + [p for p in per_pos if p not in PREF_POS]:
                xs = per_pos.get(pos)
                if not xs:
                    continue
                per_etim = Counter(x[K.ETIM] for x in xs)
                etim, _ = per_etim.most_common(1)[0]
                tria = next(x for x in xs if x[K.ETIM] == etim)
                nota = f"{len(per_etim)} etims: el de més accepcions" if len(per_etim) > 1 else ""
                return tria, pos, nota
        return None

    def primera_plena(ms, saltar_lleugers=True):
        for i, m in enumerate(ms):
            ml = m.lower().strip(",;:.!?")
            if ml in GRAMATICALS or (saltar_lleugers and ml in LLEUGERS):
                continue
            yield i, m.strip(",;:.!?")

    c = Control(NOM_PAS)
    saldo0 = foto(blocs)
    c.inicial_de(saldo0)
    CLAUS_PAS = (K.AMFITRIO, K.AMFITRIO_CLAU, K.AMFITRIO_NOTA, K.AMFITRIO_ORIGEN)
    files, origen, pendents = [], Counter(), []

    def registra(b, res, com, fila, v4, v4_txt, motiu=""):
        h, hpos, nota = res
        g = nucli(h[K.ENG_TEXT], verbal(h))
        b[K.AMFITRIO] = h[K.ID]
        b[K.AMFITRIO_CLAU] = f"{g}|{hpos}|{h[K.ETIM] or ''}"
        b[K.AMFITRIO_ORIGEN] = com
        b[K.AMFITRIO_NOTA] = (nota + "; " if nota and motiu else nota) + motiu
        origen[com] += 1
        coincideix = "" if not v4 else ("igual" if any(x["amfitrio"] == g for x in v4) else "DIFERENT")
        files.append({**fila, "origen": com, "amfitrio": f"{g} ({hpos})", "nota": b[K.AMFITRIO_NOTA],
                      "v4": v4_txt, "v4_vs_v5": coincideix})

    for b in blocs:
        if n_mots(b) < 3:
            continue
        text, pos = b[K.ENG_TEXT], b[K.POS_ENG]
        es_v = verbal(b)
        fila = {"id": b[K.ID], "locucio": text, "POS": pos}
        motiu_mai = ("numeral o nom propi" if pos in MAI else "destí d'un see" if b[K.ID] in destins
                     else "té see (forma curta)" if b[K.SEE] else "variant" if b[K.VARIANT_DE] else "")
        if motiu_mai:
            b[K.AMFITRIO_ORIGEN] = "mai"
            b[K.AMFITRIO_NOTA] = motiu_mai
            origen["mai"] += 1
            files.append({**fila, "origen": "mai", "amfitrio": "", "nota": motiu_mai, "v4": ""})
            continue
        ms = mots_de(nucli(text, es_v))
        v4 = mem.get(text) or mem.get(nucli(text, es_v))
        m_ = manual.get((text, pos))
        if m_:                                                                     # 0. decisió manual
            v4_txt = "; ".join(f"{x['amfitrio']} ({x['POS_amfitrio']})" for x in v4) if v4 else ""
            if m_.lower() == "cap":
                b[K.AMFITRIO_ORIGEN] = "residual"
                origen["residual (manual)"] += 1
                files.append({**fila, "origen": "residual (manual)", "amfitrio": "", "nota": "decisió manual: entrada pròpia", "v4": v4_txt})
                continue
            parts = [x.strip() for x in m_.split("|")]
            g_, p_ = parts[0], (parts[1] if len(parts) > 1 else "")
            r = busca(g_, [p_] if p_ else [])
            if r and len(parts) > 2:                   # «last|n|» = l'entrada de last n SENSE etim; «last|n|3» = etim 3
                xs_ = [x for x in entrades.get(g_, {}).get(p_, []) if (x[K.ETIM] or "") == parts[2]]
                r = (xs_[0], p_, "etim triat a mà") if xs_ else None
            if r:
                registra(b, r, "manual", fila, v4, v4_txt)
                continue
        v4_txt = "; ".join(f"{x['amfitrio']} ({x['POS_amfitrio']})" for x in v4) if v4 else ""
        res, com = None, ""
        frasal = es_v and all(m.lower() in PARTICULES for m in ms[1:])
        if frasal:                                                                 # 1. verb frasal
            for k in range(len(ms) - 1, 0, -1):
                r = busca(" ".join(ms[:k]), ["v"])
                if r and r[1] == "v":
                    res, com = r, "frasal"
                    break
            if not res:
                res, com = busca(ms[0], ["v"]), "frasal (altre POS)"
        elif pos in ("n", "pl_n"):                                                 # 2. nom compost
            baixes_ = [m.lower() for m in ms]
            # 29/12: «X and Y» → X (bread and butter → bread; brother and sister → brother; the whole kit and
            # caboodle → kit). Només si a cada banda hi ha una sola paraula; «garlic and parsley paste» → paste.
            nucli_and = ms[2:] if baixes_[:2] == ["the", "whole"] else ms[1:] if baixes_[0] == "the" else ms
            if len(nucli_and) == 3 and nucli_and[1].lower() in ("and", "or", "&"):
                x_ = nucli_and[0].strip(",")
                for t_ in [x_] + lemes_noms(x_):
                    r = busca(t_, ["n", "pl_n"])
                    if r and r[1] in ("n", "pl_n"):
                        res, com = r, "«X and Y» → X"
                        break
            i_p = None if res else next((i for i in range(1, len(ms) - 1) if baixes_[i] in PREP_COMPOST), None)
            if i_p is not None and not (baixes_[i_p] == "from" and ms[i_p + 1][:1].isupper()):   # person from Seville → el gentilici
                for j in range(len(ms) - 1, i_p + 1, -1):             # «leave of absence without pay» → leave of absence
                    r = busca(" ".join(ms[:j]), ["n", "pl_n"])
                    if r and r[1] in ("n", "pl_n"):
                        res, com = r, "«X prep Y» → l'entrada més llarga del principi"
                        break
                cap = ms[:i_p]
                trossos = [" ".join(cap[-k:]) for k in range(len(cap), 0, -1)] + cap[::-1]   # child born out of wedlock → child
                for t_ in trossos:
                    if res:
                        break
                    r = busca(t_, ["n", "pl_n"])
                    if r and r[1] in ("n", "pl_n"):
                        res, com = r, "«X of Y» → X" if baixes_[i_p] == "of" else "«X prep Y» → X"
            if not res:
                for k in range(len(ms) - 1, 0, -1):
                    if k == 1 and (ms[-1].lower() in GRAMATICALS or ms[-1].lower() in PREP_COMPOST):   # 31/12: mai una paraula gramatical
                        continue                                       # (odd man out ≠ out; runnel… through ≠ through)
                    r = busca(" ".join(ms[-k:]), ["n", "pl_n"])
                    if r and r[1] not in ("prep", "det", "pron", "conj", "art"):
                        res, com = r, "tros final més llarg"
                        break
        else:                                                                      # 3. frases
            if v4:
                baixes = [m.lower().strip(",;:.!?") for m in ms]
                for x in v4:
                    paraula = x["amfitrio"]
                    pl = paraula.lower()
                    es_el_verb = es_v and pl == baixes[0]
                    prefs = ["v"] if es_el_verb else [POS_V4.get(x["POS_amfitrio"], x["POS_amfitrio"])]
                    # a) la paraula de la v4 és el lema d'una forma verbal de la frase (caught → catch, stood → stand)
                    forma_v = next((m for m in baixes if m != pl and
                                    any(a["lema"].lower() == pl and a["tipus"] == "form_of"
                                        for a in formes_de.get(f"{m}|verb", []))), None)
                    if forma_v and not es_el_verb:
                        prefs = ["v"]
                    # b) la paraula de la v4 fa d'adjectiu davant d'un nom (on an equal footing, for good measure,
                    #    for dear life): l'amfitrió és el nom que ve després (o el tros «adj + nom», si és una entrada)
                    if pl in baixes and not es_el_verb and not forma_v:
                        i = baixes.index(pl)
                        seg = ms[i + 1].strip(",;:.!?") if i + 1 < len(ms) else ""
                        if seg and seg.lower() not in GRAMATICALS and entrades.get(paraula, {}).get("adj") \
                                and (busca(seg, ["n"]) or any(busca(l_, ["n"]) for l_ in lemes_noms(seg))):
                            r2 = busca(f"{paraula} {seg}", ["n"])
                            if not r2:
                                r2 = busca(seg, ["n"])
                                if not r2 or r2[1] != "n":
                                    r2 = next((busca(l_, ["n"]) for l_ in lemes_noms(seg) if busca(l_, ["n"])), None)
                            if r2 and r2[1] in ("n", "pl_n"):
                                res, com = r2, "v4: era un adjectiu → el nom que ve després"
                                break
                    r = busca(paraula, prefs)
                    if r:
                        res, com = r, "v4 (paraula) + POS refet" + (" (verb)" if forma_v else "")
                        break
            if not res:
                pendents.append((b, ms, es_v, fila, v4_txt))
                continue
        if not res:
            pendents.append((b, ms, es_v, fila, v4_txt))     # nom compost o frasal sense entrada: la IA
            continue
        registra(b, res, com, fila, v4, v4_txt)

    # ── IA per a les frases noves ──
    def candidates(ms, es_v):
        """Les entrades possibles: cada tros de la frase (de 1 a 3 paraules) que és una entrada."""
        out, vist = [], set()
        for k in (3, 2, 1):
            for i in range(0, len(ms) - k + 1):
                tros = [m.strip(",;:.!?") for m in ms[i:i + k]]
                if k == 1 and tros[0].lower() in GRAMATICALS:
                    continue
                g = " ".join(tros)
                alts = [g] + [x for x in minus.get(g.lower(), []) if x != g]
                if k == 1:
                    alts += lemes_de(g)                    # two minds → mind; to pieces → piece
                for gg in alts:
                    for p_, xs in (entrades.get(gg) or {}).items():
                        clau = (gg, p_)
                        if clau in vist:
                            continue
                        vist.add(clau)
                        trad = "; ".join(dict.fromkeys(c_[K.CAT_TEXT] for x in xs for c_ in x[K.CATS]))
                        out.append({"id": f"{gg}|{p_}", "text": gg, "pos": p_, "traduccions": trad[:120]})
        return out

    clau_api = os.environ.get("ANTHROPIC_API_KEY", "").strip()
    mem_ia = json.loads(MEM_IA.read_text(encoding="utf-8")) if MEM_IA.exists() else {"respostes": {}}

    def clau_ia(b):
        return f"{b[K.ENG_TEXT]}|{b[K.POS_ENG]}|{' ; '.join(sorted(c_[K.CAT_TEXT] for c_ in b[K.CATS]))}"

    def signatura(p):
        return sorted(x["id"] for x in candidates(p[1], p[2]))

    # es torna a preguntar si la llista d'entrades possibles ha canviat (p. ex. ara hi ha mind per a «two minds»)
    falten = [p for p in pendents if clau_ia(p[0]) not in mem_ia["respostes"]
              or mem_ia["respostes"][clau_ia(p[0])].get("candidats") != signatura(p)]
    print(f"Frases noves per a la IA: {len(pendents)} ({len(falten)} sense resposta desada)")
    if falten and "--sense-ia" not in sys.argv:
        if not clau_api:
            sys.exit("No trobo la clau. Escriu primer:\n"
                     "  $env:ANTHROPIC_API_KEY = (Get-Content C:\\ClausAI\\claude_api_key.txt -Raw).Trim()\n"
                     "(o executa amb --sense-ia)")
        for i in range(0, len(falten), 12):
            tros, text, per_id = falten[i:i + 12], [], {}
            for b, ms, es_v, fila, _ in tros:
                cands = candidates(ms, es_v)
                ex = [(x["eng"], x["cat"]) for c_ in b[K.CATS] for x in c_.get(K.EXEMPLES, [])][:2]
                text.append(f"LOCUCIÓ id {b[K.ID]}: «{b[K.ENG_TEXT]}» ({b[K.POS_ENG]}) = "
                            f"{'; '.join(c_[K.CAT_TEXT] for c_ in b[K.CATS])}"
                            + (f"  [àrea: {' '.join(b[K.AREA])}]" if b.get(K.AREA) else "")
                            + "".join(f"\n   exemple: {se} — {sc}" for se, sc in ex)
                            + "\n   ENTRADES POSSIBLES:\n"
                            + "\n".join(f"     {x['id']} — {x['traduccions']}" for x in cands))
                per_id[b[K.ID]] = (b, {x["id"] for x in cands})
            print(f"  consulta {i // 12 + 1} de {(len(falten) - 1) // 12 + 1}")
            for r in consulta(clau_api, "\n\n".join(text)):
                q = per_id.get(str(r.get("id")))
                if not q:
                    continue
                a = r.get("amfitrio")
                mem_ia["respostes"][clau_ia(q[0])] = {"amfitrio": a if a in q[1] else None,
                                                     "motiu": r.get("motiu", ""), "model": MODEL,
                                                     "candidats": sorted(q[1])}
            MEM_IA.write_text(json.dumps(mem_ia, ensure_ascii=False, indent=0), encoding="utf-8")
    for b, ms, es_v, fila, v4_txt in pendents:
        r = mem_ia["respostes"].get(clau_ia(b))
        res = None
        if r and r.get("amfitrio"):
            g, p_ = r["amfitrio"].rsplit("|", 1)
            res = busca(g, [p_])
        if res:
            registra(b, res, "IA", fila, None, v4_txt, r.get("motiu", ""))
        else:
            b[K.AMFITRIO_ORIGEN] = "residual"
            origen["residual"] += 1
            files.append({**fila, "origen": "residual", "amfitrio": "",
                          "nota": (r or {}).get("motiu", "sense resposta de la IA"), "v4": v4_txt})

    # ── locucions de dues paraules (29/12) — abans de triar l'entrada (POS i etim) amb la IA ──
    dues, n_dues = {}, Counter()
    if DUES.exists():
        import openpyxl
        for fila in list(openpyxl.load_workbook(DUES, read_only=True).worksheets[0].iter_rows(values_only=True))[1:]:
            if fila and fila[2]:
                dues[str(fila[2]).strip()] = (str(fila[0]).strip(), str(fila[3] or "").strip(),
                                              str(fila[5] or "").strip())
    PREFS_GRUP = {"A": ["adj", "n"], "B": ["v"], "C": ["n", "pl_n"]}
    files2, vistes2 = [], set()
    for b in blocs:
        if n_mots(b) != 2 or b[K.ENG_TEXT] not in dues:
            continue
        text, pos = b[K.ENG_TEXT], b[K.POS_ENG]
        vistes2.add(text)
        grup, amf, dec = dues[text]
        fila = {"id": b[K.ID], "locucio": text, "POS": pos, "grup": grup}
        motiu_mai = ("numeral o nom propi" if pos in MAI else "destí d'un see" if b[K.ID] in destins
                     else "té see (forma curta)" if b[K.SEE] else "variant" if b[K.VARIANT_DE] else "")
        if motiu_mai or dec.lower() == "queda":
            n_dues["queda (decisió)" if not motiu_mai else f"queda ({motiu_mai})"] += 1
            files2.append({**fila, "resultat": "queda", "amfitrio": "", "nota": motiu_mai or "decisió manual"})
            continue
        paraula, _, pos_dec = (dec or amf).partition("|")       # decisió «care|n»: paraula i POS
        paraula, pos_dec = paraula.strip(), pos_dec.strip()
        primer = mots_de(nucli(text, verbal(b)))[0]
        prefs = [pos_dec] if pos_dec else ["v"] if paraula.lower() == primer.lower() else PREFS_GRUP.get(grup, [])
        r = busca(paraula, prefs)
        if r and pos_dec and r[1] != pos_dec:
            r = None
        if not r or r[0][K.ID] == b[K.ID]:
            n_dues["queda (no hi ha l'amfitrió)"] += 1
            files2.append({**fila, "resultat": "queda", "amfitrio": paraula, "nota": "l'amfitrió no existeix"})
            continue
        h, hpos, nota = r
        b[K.AMFITRIO] = h[K.ID]
        b[K.AMFITRIO_CLAU] = f"{nucli(h[K.ENG_TEXT], verbal(h))}|{hpos}|{h[K.ETIM] or ''}"
        b[K.AMFITRIO_ORIGEN] = "dues paraules" + (" (manual)" if dec else "")
        b[K.AMFITRIO_NOTA] = nota
        n_dues["dins d'una altra entrada" + (" (decisió manual)" if dec else "")] += 1
        files2.append({**fila, "resultat": "dins", "amfitrio": f"{b[K.AMFITRIO_CLAU]}", "nota": nota})
    # mai una locució dins d'una altra: les que anaven a una locució que ara té amfitrió, van al seu amfitrió
    per_bloc = {b[K.ID]: b for b in blocs}
    redirigides = []
    for b in blocs:
        h = per_bloc.get(b[K.AMFITRIO]) if b[K.AMFITRIO] else None
        if h is not None and h[K.AMFITRIO]:
            redirigides.append({"id": b[K.ID], "locucio": b[K.ENG_TEXT], "POS": b[K.POS_ENG],
                                "abans": b[K.AMFITRIO_CLAU], "ara": h[K.AMFITRIO_CLAU]})
            b[K.AMFITRIO], b[K.AMFITRIO_CLAU] = h[K.AMFITRIO], h[K.AMFITRIO_CLAU]
            b[K.AMFITRIO_NOTA] = (b[K.AMFITRIO_NOTA] + "; " if b[K.AMFITRIO_NOTA] else "") + \
                f"abans dins de {redirigides[-1]['abans']}, que ara és una locució"
    c.resum("locucions de 2 paraules de la llista (memoria\\locucions_2_paraules_v6.xlsx)", len(dues),
            len(vistes2), "les que falten ja no hi són (full 'dues_no_trobades')")
    for k, v in sorted(n_dues.items()):
        c.resum(f"   {k}", None, v)
    c.resum("locucions que anaven a una locució i ara van al seu amfitrió", None, len(redirigides), "full 'redirigides'")
    c.full("dues_paraules", ["id", "locucio", "POS", "grup", "resultat", "amfitrio", "nota"], files2)
    c.full("dues_no_trobades", ["locucio", "grup", "amfitrio", "decisio"],
           [{"locucio": t, "grup": g, "amfitrio": a, "decisio": d} for t, (g, a, d) in dues.items() if t not in vistes2])
    c.full("redirigides", ["id", "locucio", "POS", "abans", "ara"], redirigides)
    print(f"Locucions de 2 paraules: " + " · ".join(f"{k}: {v}" for k, v in sorted(n_dues.items()))
          + f" · redirigides: {len(redirigides)}")

    # ── 27/11: A QUINA ENTRADA DE LA PARAULA (POS i etim) ──────────────────────────────────────────
    # La paraula amfitriona no es toca. Si té més d'una entrada (clean n / v / adj / adv; bank¹ / bank²),
    # la IA diu a quina va, segons el paper de la paraula DINS la locució. Les decisions manuals manen.
    per_id = {x[K.ID]: x for x in blocs}

    def opcions(g):
        out = {}
        for p_, xs in (entrades.get(g) or {}).items():
            for x in xs:
                k = f"{g}|{p_}|{x[K.ETIM] or ''}"
                o = out.setdefault(k, {"bloc": x, "trad": []})
                for c_ in x[K.CATS]:
                    if c_[K.CAT_TEXT] not in o["trad"]:
                        o["trad"].append(c_[K.CAT_TEXT])
        return out
    mem_e = json.loads(MEM_ENTRADA.read_text(encoding="utf-8")) if MEM_ENTRADA.exists() else {"respostes": {}}
    dubtoses = []
    for b in blocs:
        if not b[K.AMFITRIO] or b[K.AMFITRIO_ORIGEN] in ("manual", "dues paraules (manual)"):   # la IA no canvia les decisions
            continue
        g = b[K.AMFITRIO_CLAU].rsplit("|", 2)[0]
        ops = opcions(g)
        if len(ops) > 1:
            dubtoses.append((b, g, ops))

    def clau_e(b, g):
        return f"{b[K.ENG_TEXT]}|{b[K.POS_ENG]}|{g}"
    falten_e = [d for d in dubtoses if clau_e(d[0], d[1]) not in mem_e["respostes"]
                or mem_e["respostes"][clau_e(d[0], d[1])].get("candidats") != sorted(d[2])]
    print(f"Locucions amb una paraula de diverses entrades: {len(dubtoses)} ({len(falten_e)} sense resposta desada)")
    if falten_e and "--sense-ia" not in sys.argv:
        if not clau_api:
            sys.exit("No trobo la clau (per a l'entrada de les locucions). Escriu primer:\n"
                     "  $env:ANTHROPIC_API_KEY = (Get-Content C:\\ClausAI\\claude_api_key.txt -Raw).Trim()\n"
                     "(o executa amb --sense-ia)")
        N = 40
        for i in range(0, len(falten_e), N):
            tros, text, q_ = falten_e[i:i + N], [], {}
            for b, g, ops in tros:
                text.append(f"LOCUCIÓ id {b[K.ID]}: «{b[K.ENG_TEXT]}» ({b[K.POS_ENG]}) = "
                            f"{'; '.join(c_[K.CAT_TEXT] for c_ in b[K.CATS])} · paraula amfitriona: {g}\n"
                            "   ENTRADES POSSIBLES:\n"
                            + "\n".join(f"     {k} — {'; '.join(o['trad'][:6])}" for k, o in ops.items()))
                q_[b[K.ID]] = (b, g, ops)
            print(f"  entrada de les locucions: consulta {i // N + 1} de {(len(falten_e) - 1) // N + 1}")
            for r in consulta(clau_api, "\n\n".join(text), PROMPT_ENTRADA):
                q = q_.get(str(r.get("id")))
                if not q:
                    continue
                a = r.get("entrada")
                mem_e["respostes"][clau_e(q[0], q[1])] = {"entrada": a if a in q[2] else None,
                                                         "motiu": r.get("motiu", ""), "model": MODEL,
                                                         "candidats": sorted(q[2])}
            MEM_ENTRADA.write_text(json.dumps(mem_e, ensure_ascii=False, indent=0), encoding="utf-8")
    canvis_e, n_ok_e = [], 0
    for b, g, ops in dubtoses:
        r = mem_e["respostes"].get(clau_e(b, g))
        if not r or not r.get("entrada") or r["entrada"] not in ops:
            continue                                    # v6: una resposta vella amb una entrada que ja no hi és
        n_ok_e += 1
        if r["entrada"] == b[K.AMFITRIO_CLAU]:
            continue
        nou = ops[r["entrada"]]["bloc"]
        canvis_e.append({"id": b[K.ID], "locucio": b[K.ENG_TEXT], "POS": b[K.POS_ENG],
                         "abans": b[K.AMFITRIO_CLAU], "ara": r["entrada"], "motiu": r.get("motiu", "")})
        b[K.AMFITRIO] = nou[K.ID]
        b[K.AMFITRIO_CLAU] = r["entrada"]
        b[K.AMFITRIO_NOTA] = (b[K.AMFITRIO_NOTA] + "; " if b[K.AMFITRIO_NOTA] else "") + \
            f"entrada triada per la IA (abans {canvis_e[-1]['abans']})"
    c.resum("locucions amb una paraula de diverses entrades (POS o etim)", None, len(dubtoses))
    c.resum("   amb resposta de la IA", None, n_ok_e, f"{len(dubtoses) - n_ok_e} sense (es queden com eren)")
    c.resum("   entrada canviada per la IA", None, len(canvis_e), "full 'entrada_ia'")
    c.full("entrada_ia", ["id", "locucio", "POS", "abans", "ara", "motiu"], canvis_e)

    # ── control ──
    n_cand = sum(1 for b in blocs if n_mots(b) >= 3)
    c.resum("locucions de 3 o més paraules = suma dels orígens", n_cand, sum(origen.values()))
    for k, v in origen.most_common():
        c.resum(f"origen: {k}", None, v)
    amb_v4 = [f for f in files if f.get("v4")]
    c.resum("amb amfitrió a la v4", None, len(amb_v4))
    c.resum("v4: la mateixa paraula", None, sum(1 for f in amb_v4 if f.get("v4_vs_v5") == "igual"))
    c.resum("v4: paraula diferent (per revisar)", None, sum(1 for f in amb_v4 if f.get("v4_vs_v5") == "DIFERENT"),
            "full 'diferents_v4'")
    ids = {b[K.ID] for b in blocs}
    c.resum("amfitrions que no existeixen", 0, sum(1 for b in blocs if b[K.AMFITRIO] and b[K.AMFITRIO] not in ids))
    c.resum("amfitrions que són ells mateixos locucions absorbides", 0,
            sum(1 for b in blocs if b[K.AMFITRIO] and per_bloc.get(b[K.AMFITRIO], {}).get(K.AMFITRIO)))
    # conciliació: una columna per origen de l'amfitrió (el pas només hi afegeix les claus amfitrio_*)
    final = foto(blocs)
    per_o = defaultdict(list)
    for b in blocs:
        per_o[b.get(K.AMFITRIO_ORIGEN) or "(cap)"].append(b)
    for o in sorted(per_o, key=lambda o: -len(per_o[o])):
        abans_o = foto([{k: v for k, v in b.items() if k not in CLAUS_PAS} for b in per_o[o]])
        mov = Counter(foto(per_o[o]))
        mov.subtract(abans_o)
        mov = Counter({k: v for k, v in mov.items() if v})
        if mov:
            c.moviments[f"amfitrió: {o}"] = mov
    c.final_de(final)
    cols = ["id", "locucio", "POS", "origen", "amfitrio", "nota", "v4", "v4_vs_v5"]
    c.full("locucions", cols, files)
    c.full("diferents_v4", cols, [f for f in files if f.get("v4_vs_v5") == "DIFERENT"])
    c.full("residuals", cols, [f for f in files if f["origen"] == "residual"])

    with open(SORTIDA, "w", encoding="utf-8") as f:
        json.dump(blocs, f, ensure_ascii=False, separators=(",", ":"))
    ruta_c = c.desa()
    print(f"{len(blocs)} blocs · {n_cand} locucions → {SORTIDA}")
    print("  " + " · ".join(f"{k}: {v}" for k, v in origen.most_common()))
    print(f"Control: {ruta_c}  ·  {'TOT QUADRA' if c.tot_quadra() else 'HI HA DIFERÈNCIES: mira el full resum'}")


if __name__ == "__main__":
    main()
