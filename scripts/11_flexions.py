"""
11_flexions.py — PAS 11 de la v5: les formes flexionades (TROBAR)
═══════════════════════════════════════════════════════════════════════════════
Per a cada entrada (eng_text + POS + etim) de POS n, v, adj, adv, troba les
formes de cada casella i diu on va cada una (decidit el 29/10 i el 30/10):

  CASELLES: n plural · v persona3, passat, participi, gerundi ·
            adj/adv comparatiu, superlatiu · (v) altres: formes arcaiques de
            les taules (hath, doth, wast), només per a la lupa.
  DESTÍ:    "visible" (capçalera + lupa) o "nomes_lupa".

FONTS, EN ORDRE (sense el Merriam-Webster):
  1. XML: el plural del pas 04 (origen "xml").
  2. KAIKKI (wiktionary\\formes_kaikki.json), amb l'etim que toca:
       - l'entrada té etim i el kaikki el té → aquell etim;
       - si no, i tots els etims del kaikki fan les mateixes formes → aquestes;
       - si no (CAS B: os ossa/ora/osar, wind wound/winded) → encaix de
         traduccions; si no és clar → IA amb tot el context de l'XML (àrea,
         def, remarks, grammar, sinònims, traduccions, exemples) i les
         definicions i formes de cada etim; si la IA no ho té clar → regla.
         Mai no es barregen formes de dos etims.
     Formes normals → visible. Amb etiqueta nonstandard, rare, archaic,
     obsolete, humorous, colloquial, informal, dialectal… → nomes_lupa.
     Comparatius amb more/most → fora. Brossa (canonical, plantilles,
     alternative…) → fora.
  3. Si el kaikki no té la paraula:
       - grafia alternativa (apologise = alt of apologize) → regla, nomes_lupa;
       - verb de diverses paraules (apply for) → formes del primer verb + la resta;
       - nom compost (pressure level, best man) → plural de l'última paraula;
       - adjectiu o adverbi → cap forma (amb more/most no cal res).
  4. REGLA ortogràfica (cat → cats, carry → carries, stop → stopped).
  5. VEREDICTES DE LA V4 (memoria\\veredictes_v4.json: les decisions manuals
     sobre unes 270 paraules, amb les formes que van quedar a la v4): manen per
     sobre de tot. Les seves visibles són la capçalera (les altres passen a la
     lupa); les de nomes_lupa s'hi afegeixen a la lupa; les de «fora» es treuen
     (col·lisions: number de numb, archer d'arch…).

EXPR AMB «TO» D'INFINITIU (to rain cats and dogs): es fan com un verb i porten
to_infinitiu = True (el muntatge les mostrarà sense «to»).

INCOMPTABLES: tots els noms porten plural a la lupa. A la capçalera, només si
una font el dona i el kaikki no diu «usually uncountable» (coffees sí,
informations només lupa).
VARIANTS (variant_de) i FORMES CURTES (see): les seves formes, nomes_lupa.

CLAU DE L'API (només per al cas B): variable d'entorn ANTHROPIC_API_KEY.
    $env:ANTHROPIC_API_KEY = (Get-Content C:\\dick_v4\\claude_api_key.txt -Raw).Trim()
Amb --sense-ia no es fa cap consulta (el cas B queda amb la regla, marcat).

ÚS (des de C:\\dicK):   python scripts\\11_flexions.py     (o --sense-ia)
ENTRADA: json\\10_etims.json · wiktionary\\formes_kaikki.json ·
         memoria\\flexions_ia_v5.json (si ja existeix)
SORTIDA: json\\11_flexions.json · control\\11_flexions.xlsx · memoria\\flexions_ia_v5.json
"""
from __future__ import annotations

import difflib
import json
import os
import re
import sys
import time
import unicodedata
import urllib.error
import urllib.request
from collections import Counter, defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import esquema as E                      # noqa: E402
from esquema import K                    # noqa: E402
from control import Control, ARREL, foto       # noqa: E402

NOM_PAS = "11_flexions"
ENTRADA = ARREL / "json" / "10_etims.json"
SORTIDA = ARREL / "json" / f"{NOM_PAS}.json"
KAIKKI = ARREL / "wiktionary" / "formes_kaikki.json"
MEM_IA = ARREL / "memoria" / "flexions_ia_v5.json"
MANUAL = ARREL / "memoria" / "flexions_manual.xlsx"     # decisions manuals (cas B)
VEREDICTES = ARREL / "memoria" / "veredictes_v4.json"   # veredictes manuals a la v4
MODEL = "claude-sonnet-5-5"

POS_K = {"n": "noun", "v": "verb", "adj": "adj", "adv": "adv"}
CASELLES = {"n": ["plural"], "v": ["present", "persona3", "passat", "participi", "gerundi", "altres"],
            "adj": ["comparatiu", "superlatiu"], "adv": ["comparatiu", "superlatiu"]}
BROSSA = {"canonical", "inflection-template", "table-tags", "alternative", "attributive", "positive",
          "adverb", "romanization", "class", "infinitive", "error-unrecognized-form"}
SECUNDARIES = {"nonstandard", "rare", "archaic", "obsolete", "humorous", "childish", "colloquial",
               "informal", "dialectal", "uncommon", "slang", "proscribed", "poetic", "dated", "nonce-word",
               "Internet", "eye-dialect", "pronunciation-spelling", "misspelling", "error-unknown-tag",
               "literary", "jocular", "regional"}
VOCALS = "aeiou"
# una forma és visible només si totes les seves etiquetes són d'aquestes (gramaticals i
# de regió estàndard); qualsevol altra (dialectal, Geordie, abbreviation…) → nomes_lupa

# Formes del kaikki que són errors i es treuen del tot (decidit l'1/11, en revisar els ghosts del muntatge)
FORA_V5 = {("automatic", "adj"): {"dubious"}, ("fan", "n"): {"fen"}, ("cum", "v"): {"come"},
           ("rive", "v"): {"rave", "rove"},
           ("it", "n"): {"its"}}                 # 18/11: el plural del nom «it» feia un ghost its n → it
# Formes afegides a mà (18/11): el Wiktionary només dona more/most, el MW i l'Oxford -er/-est
FORMES_MANUALS_V5 = {("idle", "adj"): {"comparatiu": ["idler"], "superlatiu": ["idlest"]},
                     # 30/11 (cas 24): light «encendre» també fa lighted (NOAD: lit or lighted)
                     ("light", "v"): {"passat": ["lighted"], "participi": ["lighted"]}}

ETIQ_VISIBLES = {"plural", "past", "participle", "present", "singular", "third-person", "comparative",
                 "superlative", "US", "UK", "Canada", "Australia", "British", "Commonwealth", "Ireland",
                 "New-Zealand", "South-Africa", "North-American", "Britain", "sometimes", "also",
                 "especially", "usually", "often", "mainly", "common", "standard"}
MEM_V4_IA = ARREL / "memoria" / "flexions_v4_ia.json"


# ═════════════════════════════ utilitats ═════════════════════════════
def nucli(text: str, pos: str) -> str:
    """El que es flexiona: sense el «to» dels verbs ni l'article dels noms (a pinch → pinch)."""
    if pos == "v":
        return re.sub(r"^(not )?to ", "", text)
    if pos == "n":
        return re.sub(r"^(a|an|the) ", "", text)
    return text


def nrm(s: str) -> str:
    s = unicodedata.normalize("NFD", s.lower())
    s = "".join(c for c in s if unicodedata.category(c) != "Mn")
    return re.sub(r"[^a-z ]", "", s.replace("·", "")).strip()


def cats_de(b) -> list:
    return [c[K.CAT_TEXT] for c in b[K.CATS]]


def majuscula(forma: str, model: str) -> str:
    """Torna les majúscules del model a la forma, paraula per paraula (Pec Deck → Pec Decks)."""
    fm, mm = forma.split(" "), model.split(" ")
    if len(fm) != len(mm):
        return forma[:1].upper() + forma[1:] if model[:1].isupper() else forma
    return " ".join(f[:1].upper() + f[1:] if m[:1].isupper() and f[:1].islower() else f for f, m in zip(fm, mm))


# ═════════════════════════════ regla ═════════════════════════════
NO_MAN = ("human", "german", "roman", "shaman", "talisman", "caiman", "cayman", "ottoman", "dolman",
          "brahman", "norman", "desman", "leman", "ataman", "hetman")


def regla_plural(w: str) -> str:
    if w.endswith("woman"):
        return w[:-5] + "women"
    if w.endswith("man") and not w.lower().endswith(NO_MAN):
        return w[:-3] + "men"
    if re.search(r"(s|x|z|ch|sh)$", w):
        return w + "es"
    if re.search(r"[^aeiou]y$", w):
        return w[:-1] + "ies"
    return w + "s"


def doblar(w: str) -> bool:
    """CVC monosíl·lab (stop, plan), sense w/x/y finals."""
    return bool(re.fullmatch(r"[^aeiou]*[aeiou][^aeiouwxy]", w)) and len(w) <= 4


def regla_verb(w: str) -> dict:
    p3 = w + "es" if re.search(r"(s|x|z|ch|sh|[^aeiou]o)$", w) else \
        (w[:-1] + "ies" if re.search(r"[^aeiou]y$", w) else w + "s")
    if w.endswith("e"):
        past = w + "d"
    elif re.search(r"[^aeiou]y$", w):
        past = w[:-1] + "ied"
    elif re.search(r"[aeiou]c$", w) and len(w) > 3:
        past = w + "ked"
    elif doblar(w):
        past = w + w[-1] + "ed"
    else:
        past = w + "ed"
    if w.endswith("ie"):
        ger = w[:-2] + "ying"
    elif w.endswith("e") and not w.endswith(("ee", "ye", "oe")) and len(w) > 2:
        ger = w[:-1] + "ing"
    elif re.search(r"[aeiou]c$", w) and len(w) > 3:
        ger = w + "king"
    elif doblar(w):
        ger = w + w[-1] + "ing"
    else:
        ger = w + "ing"
    return {"persona3": [p3], "passat": [past], "participi": [past], "gerundi": [ger]}


# be: les vuit formes a la capçalera (decidit el 30/10): (am/is/are; was/were; been; being);
# també a les locucions (be sick → am/is/are sick…). La casella "present" és només de be.
BE = {"present": ["am", "is", "are"], "passat": ["was", "were"], "participi": ["been"], "gerundi": ["being"]}


# ═════════════════════════════ kaikki ═════════════════════════════
def casella_de(tags: set, pos: str):
    if pos == "noun":
        return "plural" if "plural" in tags else None
    if pos in ("adj", "adv"):
        return "comparatiu" if "comparative" in tags else "superlatiu" if "superlative" in tags else None
    if "participle" in tags:
        return "participi" if "past" in tags else "gerundi" if "present" in tags else None
    if "third-person" in tags and "singular" in tags and "present" in tags and \
            not tags & {"subjunctive", "first-person", "second-person"}:
        return "persona3"
    if "past" in tags and not tags & {"subjunctive", "first-person", "second-person", "plural",
                                       "third-person", "imperative"}:
        return "passat"
    return None


RE_HEAD_SECUNDARI = re.compile(r"^\((" + "|".join(sorted(SECUNDARIES, key=len, reverse=True)) + r")\b", re.I)


def registres_secundaris(L: dict) -> set:
    """Registres del kaikki que són d'un sentit marcat (bad «(slang)» → badder):
    les seves formes van només a la lupa."""
    return {h[0] for h in L.get("head", []) if isinstance(h, list) and RE_HEAD_SECUNDARI.match(h[1].strip())}


def formes_lema(L: dict, pos: str) -> dict:
    """{casella: {forma: (destí, etiquetes)}} d'un lema del kaikki."""
    out = defaultdict(dict)
    secundaris = registres_secundaris(L)
    te_capcalera = any(f.get("source") != "conjugation" and casella_de(set(f.get("tags", [])), pos)
                       and not set(f.get("tags", [])) & BROSSA for f in L["forms"])
    for f in L["forms"]:
        t = set(f.get("tags", []))
        forma = f.get("form", "").strip()
        if not forma or forma == "-" or t & BROSSA or re.match(r"^(more|most) ", forma):
            continue
        if f.get("source") == "conjugation":
            if pos == "verb" and "archaic" in t:
                out["altres"].setdefault(forma, ("nomes_lupa", sorted(t)))
                continue
            if te_capcalera:          # la taula només serveix si la capçalera no dona res (be)
                continue
        c = casella_de(t, pos)
        if not c:
            continue
        desti = "nomes_lupa" if (t - ETIQ_VISIBLES) or f.get("reg") in secundaris or forma.startswith("'") else "visible"
        antic = out[c].get(forma)
        if antic is None or (antic[0] == "nomes_lupa" and desti == "visible"):
            out[c][forma] = (desti, sorted(t))
    return out


def visibles(fl: dict) -> frozenset:
    return frozenset((c, f) for c, d in fl.items() if c != "altres" for f, (dd, _) in d.items() if dd == "visible")


# ═════════════════════════════ encaix i IA (cas B) ═════════════════════════════
def mots(s):
    return [m for m in nrm(s).split() if len(m) > 3]


def encaix(cats: list, etims: dict):
    pts = {}
    for k, L in etims.items():
        t = L.get("traduccions", {})
        p = sum(3 for c in cats if nrm(c) in {nrm(x) for x in t.get("ca", [])})
        rom = [x for l in ("fr", "it", "es") for x in t.get(l, [])]
        for c in cats:
            if any(len(m) >= 5 and any(difflib.SequenceMatcher(None, m, rm).ratio() >= 0.8
                                       for r in rom for rm in mots(r)) for m in mots(c)):
                p += 1
        pts[k] = p
    amb = [k for k, p in pts.items() if p > 0]
    return amb[0] if len(amb) == 1 else None


PROMPT = """Ets un lexicògraf. Per a cada paraula anglesa tens els seus ETIMS (homògrafs d'origen diferent, del Wiktionary), cadascun amb les seves definicions i les seves FORMES flexionades, i una o més ENTRADES d'un diccionari anglès-català amb les traduccions catalanes i el context.

Per a cada entrada, digues a quin etim pertany, perquè hi puguem posar les formes d'aquell etim. Si no n'estàs segur, respon null. És millor null que una suposició.

Respon NOMÉS amb una llista JSON:
[{"id": "...", "etim": "1", "motiu": "explicació breu en català"}, ...]

"""


def text_etims(etims: dict, pos: str) -> str:
    out = []
    for k, L in etims.items():
        fl = formes_lema(L, pos)
        fs = "; ".join(f"{c}: {', '.join(d)}" for c, d in fl.items() if c != "altres" and d)
        out.append(f"  ETIM {k}: {' | '.join(L.get('glosses', [])[:5])}   [formes: {fs or '—'}]")
    return "\n".join(out)


def text_bloc(b, grup_e) -> str:
    p = [f"    id {b[K.ID]}: traduccions catalanes = {'; '.join(cats_de(b))}"]
    altres = [x[K.ENG_TEXT] for x in grup_e if x is not b]
    if altres:
        p.append(f"      sinònims anglesos de l'entrada: {'; '.join(altres)}")
    for clau, nom in ((K.AREA, "àrea"), (K.DEF_ENG, "def anglesa"), (K.DEF_CAT, "def catalana"),
                      (K.REMARK_ENG, "remark"), (K.REMARK, "remark de l'entrada"), (K.GRAMMAR_ENG, "grammar"),
                      (K.TAGS_ENG, "tags")):
        v = b.get(clau)
        if v:
            p.append(f"      {nom}: {' '.join(v) if isinstance(v, list) else v}")
    ex = [(x["eng"], x["cat"]) for c in b[K.CATS] for x in c.get(K.EXEMPLES, [])][:3]
    for se, sc in ex:
        p.append(f"      exemple: {se} — {sc}")
    return "\n".join(p)


def consulta(clau_api: str, text: str) -> list:
    cos = json.dumps({"model": MODEL, "max_tokens": 4000,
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
    raise RuntimeError("La IA no respon. Torna a executar el pas més tard: el que ja s'ha fet és desat.")


# ═════════════════════════════ principal ═════════════════════════════
def main():
    global MODEL
    sense_ia = "--sense-ia" in sys.argv
    if "--model" in sys.argv:
        MODEL = sys.argv[sys.argv.index("--model") + 1]
    clau_api = os.environ.get("ANTHROPIC_API_KEY", "").strip()

    with open(ENTRADA, encoding="utf-8") as f:
        blocs = json.load(f)
    kk = json.loads(KAIKKI.read_text(encoding="utf-8"))
    per_wp = defaultdict(dict)
    for k, L in kk["lemes"].items():
        w, p, e = k.split("|")
        per_wp[(w, p)][e] = L
    formes_de = kk["formes_de"]
    mem_ia = json.loads(MEM_IA.read_text(encoding="utf-8")) if MEM_IA.exists() else {"respostes": {}}
    mem_v4 = json.loads(MEM_V4_IA.read_text(encoding="utf-8"))["formes"] if MEM_V4_IA.exists() else {}
    veredictes = json.loads(VEREDICTES.read_text(encoding="utf-8"))["veredictes"] if VEREDICTES.exists() else {}
    ver_per_paraula = defaultdict(list)
    for k in veredictes:
        a_, p_, e_ = k.split("|")
        ver_per_paraula[(a_, p_)].append(e_)
    manual = {}
    if MANUAL.exists():
        import openpyxl
        for fila in list(openpyxl.load_workbook(MANUAL, read_only=True).worksheets[0].iter_rows(values_only=True))[1:]:
            if fila and fila[0] and fila[4] not in (None, ""):
                manual[(str(fila[0]), str(fila[1]), str(fila[2] or ""))] = str(fila[4]).strip().lower()

    def ja_plural(w):
        """El kaikki diu que la paraula (o l'última paraula) ja és un plural (affairs, blinders)."""
        u = w.rsplit(" ", 1)[-1]
        return any("plural" in a.get("tags", []) and a["tipus"] == "form_of"
                   for a in formes_de.get(f"{u}|noun", []) + formes_de.get(f"{u.lower()}|noun", []))

    per_e = defaultdict(list)
    for b in blocs:
        per_e[b[K.ID_E]].append(b)

    def kaikki(w, pk):
        if (w, pk) in per_wp:
            return per_wp[(w, pk)], False
        if sum(ch.isupper() for ch in w) < 2 and (w.lower(), pk) in per_wp:   # KO no és ko
            return per_wp[(w.lower(), pk)], True
        return None, False

    c = Control(NOM_PAS)
    saldo0 = foto(blocs)
    c.inicial_de(saldo0)

    def per_origen(bs):
        """Formes per origen: {origen: Counter(fila de la conciliació)}."""
        out = defaultdict(Counter)
        for b in bs:
            for cas, formes in (b.get(K.FLEXIONS) or {}).items():
                for f in formes:
                    desti = "visibles" if f.get("desti", "visible") == "visible" else "només lupa"
                    o = f.get("origen", "")
                    out[o][("claus eng", f"flexions ({desti})")] += 1
                    out[o][("subclaus eng", f"flexions:{cas}:{o}")] += 1
        return out
    formes0 = per_origen(blocs)

    # ── 1a passada: per a cada clau d'entrada, què se'n sap ──
    # expr amb el «to» d'un verb (to rain cats and dogs, to be out of sorts): es fan com un verb
    verbs_coneguts = {nucli(b[K.ENG_TEXT], "v").split(" ")[0] for b in blocs if b[K.POS_ENG] == "v"} | \
                     {w for (w, p) in per_wp if p == "verb"}
    NO_VERB = {"the", "a", "an", "and", "fro", "no", "little", "some", "any", "all", "this", "that", "my", "your",
               "his", "her", "its", "our", "their", "one's", "someone's", "date", "order", "scale", "hand"}
    SEGUENT_DE_VERB = {"the", "a", "an", "one's", "someone's", "something", "someone", "somebody", "oneself", "it",
                       "up", "down", "off", "out", "in", "on", "over", "away", "back", "through", "about", "around"}
    for b in blocs:
        t = b[K.ENG_TEXT]
        mots = t.split(" ")
        i = 1 if t.startswith("to ") else 2
        es_verb = False
        if b[K.POS_ENG] == "expr" and re.match(r"^(not )?to \S", t) and len(mots) > i:
            v_ = mots[i]
            # verb conegut, o una paraula seguida d'un article o una partícula (to pave the way, to veer off)
            es_verb = v_ in verbs_coneguts or (v_.lower() not in NO_VERB and len(mots) > i + 1
                                               and mots[i + 1].lower() in SEGUENT_DE_VERB)
        b[K.TO_INFINITIU] = es_verb
    claus = defaultdict(list)
    for b in blocs:
        if b[K.POS_ENG] in POS_K:
            claus[(b[K.ENG_TEXT], b[K.POS_ENG], b[K.ETIM])].append(b)
        elif b[K.TO_INFINITIU]:
            claus[(b[K.ENG_TEXT], "v", b[K.ETIM])].append(b)

    resultat, cas_b, pendents_ia = {}, [], {}
    for (text, pos, etim), xs in claus.items():
        pk, w = POS_K[pos], nucli(text, pos)
        etims, minus = kaikki(w, pk)
        if etims:
            if etim and etim in etims:
                resultat[(text, pos, etim)] = ("kaikki", etims[etim], minus, f"etim {etim}")
                continue
            amb = {k: L for k, L in etims.items() if visibles(formes_lema(L, pk))}
            jocs = {visibles(formes_lema(L, pk)) for L in amb.values()}
            if len(jocs) <= 1:
                # totes iguals (o cap etim amb formes): s'ajunten
                fus = {"forms": [f for L in etims.values() for f in L["forms"]],
                       "head": [h for L in etims.values() for h in L.get("head", [])]}
                resultat[(text, pos, etim)] = ("kaikki", fus, minus, "etims iguals" if len(etims) > 1 else "")
                continue
            # cas B (les formes curtes i les variants no: les seves formes només van a la lupa)
            if all(x[K.SEE] or x[K.VARIANT_DE] for x in xs):
                resultat[(text, pos, etim)] = ("comuns", amb, minus, "forma curta o variant: formes comunes, només lupa")
                continue
            b0 = xs[0]
            m = manual.get((text, pos, "; ".join(cats_de(b0))))
            if m:
                fila = {"entrada": text, "POS": pos, "traduccions": "; ".join(cats_de(b0)), "com": "manual", "motiu": ""}
                if m in etims:
                    resultat[(text, pos, etim)] = ("kaikki", etims[m], minus, f"cas B: decisió manual → etim {m}")
                    cas_b.append({**fila, "tria": m})
                else:
                    resultat[(text, pos, etim)] = ("comuns", amb, minus, "cas B: decisió manual «cap» → formes comunes")
                    cas_b.append({**fila, "tria": "cap"})
                continue
            e_enc = encaix(cats_de(b0), amb)
            if e_enc:
                resultat[(text, pos, etim)] = ("kaikki", amb[e_enc], minus, f"cas B: encaix → etim {e_enc}")
                cas_b.append({"entrada": text, "POS": pos, "tria": e_enc, "com": "encaix",
                              "traduccions": "; ".join(cats_de(b0)), "motiu": ""})
                continue
            pendents_ia[(text, pos, etim)] = (w, pk, amb, xs, etims)
            continue
        # verb de diverses paraules que el kaikki no té: l'etim del primer verb
        if pos == "v" and " " in w and not w.startswith("be "):
            cap = w.split(" ", 1)[0]
            e2, _ = kaikki(cap, "verb")
            amb = {k: L for k, L in (e2 or {}).items() if visibles(formes_lema(L, "verb"))}
            jocs = {visibles(formes_lema(L, "verb")) for L in amb.values()}
            if len(jocs) > 1:
                b0 = xs[0]
                m = manual.get((text, pos, "; ".join(cats_de(b0))))
                if m:
                    fila = {"entrada": text, "POS": pos, "traduccions": "; ".join(cats_de(b0)), "com": "manual", "motiu": ""}
                    if m in (e2 or {}):
                        resultat[(text, pos, etim)] = ("frasal", e2[m], False, f"primer verb «{cap}», decisió manual → etim {m}")
                        cas_b.append({**fila, "tria": m})
                    else:
                        resultat[(text, pos, etim)] = ("comuns", amb, False, f"primer verb «{cap}», decisió manual «cap» → formes comunes")
                        cas_b.append({**fila, "tria": "cap"})
                    continue
                e_enc = encaix(cats_de(b0), amb)
                if e_enc:
                    resultat[(text, pos, etim)] = ("frasal", amb[e_enc], False, f"primer verb «{cap}», encaix → etim {e_enc}")
                    cas_b.append({"entrada": text, "POS": pos, "tria": e_enc, "com": "encaix (primer verb)",
                                  "traduccions": "; ".join(cats_de(b0)), "motiu": ""})
                else:
                    pendents_ia[(text, pos, etim)] = (cap, "verb", amb, xs, e2)
                continue
            if amb:
                resultat[(text, pos, etim)] = ("frasal", next(iter(amb.values())), False, f"formes de «{cap}»")
                continue
        resultat[(text, pos, etim)] = ("sense_kaikki", None, False, "")

    # ── IA per al cas B ──
    def clau_ia(text, pos, b):
        return f"{text}|{pos}|{' ; '.join(sorted(cats_de(b)))}"

    falten = [k for k, (w, pk, amb, xs, tots) in pendents_ia.items() if clau_ia(k[0], k[1], xs[0]) not in mem_ia["respostes"]]
    print(f"Cas B per a la IA: {len(pendents_ia)} ({len(falten)} sense resposta desada)")
    if falten and not sense_ia:
        if not clau_api:
            sys.exit("No trobo la clau. Escriu primer:\n"
                     "  $env:ANTHROPIC_API_KEY = (Get-Content C:\\dick_v4\\claude_api_key.txt -Raw).Trim()\n"
                     "(o executa amb --sense-ia)")
        for i in range(0, len(falten), 8):
            tros, text, per_id = falten[i:i + 8], [], {}
            for k in tros:
                w, pk, amb, xs, tots = pendents_ia[k]
                text.append(f"PARAULA: {w} ({pk})\n{text_etims(tots, pk)}\n  ENTRADES:")   # tots els etims (ken 3)
                text.append(text_bloc(xs[0], per_e[xs[0][K.ID_E]]))
                per_id[xs[0][K.ID]] = k
                text.append("")
            print(f"  consulta {i // 8 + 1} de {(len(falten) - 1) // 8 + 1}")
            for r in consulta(clau_api, "\n".join(text)):
                k = per_id.get(str(r.get("id")))
                if not k:
                    continue
                e = r.get("etim")
                mem_ia["respostes"][clau_ia(k[0], k[1], pendents_ia[k][3][0])] = {
                    "etim": str(e) if e not in (None, "", "null") else None, "motiu": r.get("motiu", ""), "model": MODEL}
            MEM_IA.write_text(json.dumps(mem_ia, ensure_ascii=False, indent=0), encoding="utf-8")
    for k, (w, pk, amb, xs, tots) in pendents_ia.items():
        r = mem_ia["respostes"].get(clau_ia(k[0], k[1], xs[0]))
        fila = {"entrada": k[0], "POS": k[1], "traduccions": "; ".join(cats_de(xs[0]))}
        es_frasal = k[1] == "v" and " " in nucli(k[0], "v") and w != nucli(k[0], "v")
        if r and r["etim"] in tots:
            resultat[k] = ("frasal" if es_frasal else "kaikki", tots[r["etim"]], False,
                           f"cas B: IA → etim {r['etim']}" + (f" de «{w}»" if es_frasal else ""))
            cas_b.append({**fila, "tria": r["etim"], "com": "IA", "motiu": r["motiu"]})
        else:
            # cap decisió: les formes que tenen tots els etims en comú (say → said); la regla, només on no n'hi hagi
            resultat[k] = ("comuns", amb, False, "cas B sense decisió → formes comunes de tots els etims"
                           + (f" de «{w}»" if es_frasal else ""))
            cas_b.append({**fila, "tria": "", "com": "comuns" if r else "pendent IA",
                          "motiu": (r or {}).get("motiu", "")})

    grafies = {nucli(b[K.ENG_TEXT], b[K.POS_ENG]) for b in blocs} | {nucli(b[K.ENG_TEXT], "v") for b in blocs}

    # ── 2a passada: formes de cada clau ──
    origen_n, casella_n = Counter(), Counter()
    sense_formes, compostos = [], []
    ver_aplicats, ver_no_aplicats, fora_v5, manuals_v5 = [], [], [], []

    def posa(fl, casella, forma, origen, desti, marca=""):
        llista = fl.setdefault(casella, [])
        for x in llista:
            if x["forma"] == forma:
                if x["desti"] == "nomes_lupa" and desti == "visible":
                    x["desti"] = "visible"
                return
        llista.append({"forma": forma, "origen": origen, "desti": desti, "marca": marca})

    def de_regla(fl, w, pos, desti):
        if pos == "n":
            posa(fl, "plural", regla_plural(w), "regla", desti)
        elif pos == "v":
            for cc, fs in (BE if w == "be" else regla_verb(w)).items():
                for f in fs:
                    posa(fl, cc, f, "regla", desti)

    for (text, pos, etim), xs in claus.items():
        font, L, minus, nota = resultat[(text, pos, etim)]
        pk, w = POS_K[pos], nucli(text, pos)
        fl = {}
        # 1. XML (el plural del pas 04, a qualsevol dels blocs de la clau)
        for b in xs:
            for x in (b.get(K.FLEXIONS) or {}).get("plural", []):
                posa(fl, "plural", x["forma"], "xml", "visible")
        # 2. kaikki
        usually = False
        if font == "kaikki":
            for cc, d in formes_lema(L, pk).items():
                for forma, (desti, tags) in d.items():
                    posa(fl, cc, majuscula(forma, w), "kaikki", desti,
                         ", ".join(t for t in tags if t in SECUNDARIES or t in {"US", "UK", "Canada", "Australia"}))
            usually = any("usually uncountable" in (h[1] if isinstance(h, list) else h) for h in L.get("head", []))
        if pos == "v" and w == "be":          # be: les vuit formes, fixes (la taula del kaikki, a la lupa)
            for cc in ("persona3", "passat", "participi", "gerundi"):
                fl.pop(cc, None)
            for cc, fs in BE.items():
                for f in fs:
                    posa(fl, cc, f, "regla", "visible")
        if pos == "v" and w.startswith("be ") and font == "kaikki":
            resta = w[3:]
            for cc in ("present", "persona3", "passat", "participi", "gerundi"):
                fl.pop(cc, None)
            for cc, fs in BE.items():
                for f in fs:
                    posa(fl, cc, f"{f} {resta}", "regla", "visible")
        # 2b. verb de diverses paraules amb les formes del primer verb (etim triat)
        elif font == "frasal":
            cap, resta = w.split(" ", 1)
            for cc, d in formes_lema(L, "verb").items():
                if cc == "altres":
                    continue
                for forma, (desti, _) in d.items():
                    posa(fl, cc, f"{forma} {resta}", "kaikki", desti)
            compostos.append({"entrada": text, "POS": pos, "com": f"verb de diverses paraules: {nota}"})
        # 3. sense kaikki
        elif font == "sense_kaikki":
            alt = formes_de.get(f"{w}|{pk}") or formes_de.get(f"{w.lower()}|{pk}")
            m4 = mem_v4.get(f"{w}|{pos}|{etim or ''}") or mem_v4.get(f"{w}|{pos}|")
            if m4:
                for cc in CASELLES[pos]:
                    for forma in m4.get(cc, []):
                        posa(fl, cc, forma, "ia_v4", "visible")
                for forma in m4.get("nomes_lupa", []):
                    posa(fl, CASELLES[pos][0], forma, "ia_v4", "nomes_lupa")
                nota = "memòria de la IA de la v4"
            elif pos == "n" and ja_plural(w):
                posa(fl, "plural", w, "regla", "visible")
                nota = "ja és un plural"
            elif alt and any(a["tipus"] == "alt_of" for a in alt):
                de_regla(fl, w, pos, "visible")
                nota = f"grafia alternativa de {alt[0]['lema']} → regla"
            elif " " in w and pos == "v":
                cap, resta = w.split(" ", 1)
                sub = {}
                if cap == "be":
                    sub = {cc: {f: "visible" for f in fs} for cc, fs in BE.items()}
                    nota = "verb de diverses paraules: formes de «be»"
                elif not sub:
                    for cc, fs in regla_verb(cap).items():
                        sub[cc] = {f: "visible" for f in fs}
                    nota = f"verb de diverses paraules: regla de «{cap}»"
                else:
                    nota = f"verb de diverses paraules: formes de «{cap}»"
                for cc, d in sub.items():
                    for forma, desti in d.items():
                        posa(fl, cc, f"{forma} {resta}", "kaikki" if "formes" in nota else "regla", desti)
                compostos.append({"entrada": text, "POS": pos, "com": nota})
            elif " " in w and pos == "n":
                cap, ult = w.rsplit(" ", 1)
                e2, m2 = kaikki(ult, "noun")
                fets = False
                if e2:
                    jocs = {visibles(formes_lema(L2, "noun")) for L2 in e2.values() if visibles(formes_lema(L2, "noun"))}
                    if len(jocs) == 1:
                        for L2 in e2.values():
                            for forma, (desti, _) in formes_lema(L2, "noun").get("plural", {}).items():
                                if desti == "visible":
                                    posa(fl, "plural", f"{cap} {majuscula(forma, ult) if m2 else forma}", "kaikki", "visible")
                                    fets = True
                if not fets:
                    posa(fl, "plural", f"{cap} {regla_plural(ult)}", "regla", "visible")
                nota = f"compost: plural de «{ult}»" + (" (kaikki)" if fets else " (regla)")
                compostos.append({"entrada": text, "POS": pos, "com": nota})
            elif pos in ("n", "v"):
                de_regla(fl, w, pos, "visible")
        elif font == "comuns":
            cap, _, resta = w.partition(" ") if pos == "v" and " " in w else (w, "", "")
            per_casella = None
            for L2 in L.values():
                v2 = defaultdict(set)
                for cc, d in formes_lema(L2, pk).items():
                    if cc != "altres":
                        for forma, (desti, _) in d.items():
                            if desti == "visible":
                                v2[cc].add(forma)
                per_casella = dict(v2) if per_casella is None else \
                    {cc: per_casella.get(cc, set()) & v2.get(cc, set()) for cc in set(per_casella) | set(v2)}
            regla = (BE if cap == "be" else regla_verb(cap)) if pos == "v" else \
                ({"plural": [regla_plural(w)]} if pos == "n" else {})
            for cc in CASELLES[pos]:
                if cc in ("altres", "present"):
                    continue
                comuns_cc = sorted((per_casella or {}).get(cc, set()))
                if comuns_cc:
                    for forma in comuns_cc:
                        posa(fl, cc, f"{majuscula(forma, cap)} {resta}".strip(), "kaikki", "visible", "comuna a tots els etims")
                else:
                    for forma in regla.get(cc, []):
                        posa(fl, cc, f"{forma} {resta}".strip(), "regla", "visible")
        # verb que el kaikki té sense formes (to exit etim 2, to make clean): regla (no els modals)
        if pos == "v" and not any(x["desti"] == "visible" for cc, l in fl.items() if cc != "altres" for x in l) \
                and text not in E.MODALS_PURS and w not in E.MODALS_PURS:
            cap, _, resta = w.partition(" ")
            e2, _ = kaikki(cap, "verb") if resta else (None, False)
            jocs = {visibles(formes_lema(L2, "verb")) for L2 in (e2 or {}).values() if visibles(formes_lema(L2, "verb"))}
            if len(jocs) == 1:          # el primer verb, si totes les seves formes coincideixen (make → made)
                for f, (cc_f) in [(f, cc) for cc, f in next(iter(jocs))]:
                    posa(fl, cc_f, f"{f} {resta}", "kaikki", "visible")
                nota = (nota + "; " if nota else "") + f"el kaikki no dona formes → formes de «{cap}»"
            else:
                for cc, fs in (BE if cap == "be" else regla_verb(cap)).items():
                    for f in fs:
                        posa(fl, cc, f"{f} {resta}".strip(), "regla", "visible")
                nota = (nota + "; " if nota else "") + "el kaikki no dona formes → regla"
        # incomptables i noms sense plural: sempre plural a la lupa
        if pos == "n":
            if usually:
                for x in fl.get("plural", []):
                    if x["origen"] == "kaikki":
                        x["desti"] = "nomes_lupa"
                        x["marca"] = (x["marca"] + ", " if x["marca"] else "") + "usually uncountable"
            if not fl.get("plural"):
                de_regla(fl, w, pos, "nomes_lupa")
                nota = (nota + "; " if nota else "") + "sense plural a cap font → regla, només lupa"
        # VEREDICTES de la v4 (manen per sobre de tot): capçalera = les seves visibles
        ets_v = ver_per_paraula.get((w, pos), [])
        clau_v = None
        if (etim or "") in ets_v:
            clau_v = f"{w}|{pos}|{etim or ''}"
        elif len(ets_v) == 1:
            clau_v = f"{w}|{pos}|{ets_v[0]}"
        elif ets_v:
            ver_no_aplicats.append({"entrada": text, "POS": pos, "etim": etim or "",
                                    "motiu": f"la v4 en té per als etims {', '.join(ets_v)} i aquesta entrada no en té cap d'aquests"})
        if clau_v:
            V = veredictes[clau_v]
            vis = {f for l in V["visibles"].values() for f in l}
            fora = set(V["fora"])
            canvis = []
            for cc in list(fl):
                nova = []
                for x in fl[cc]:
                    if x["forma"] in fora:
                        canvis.append(f"fora {x['forma']}")
                        continue
                    if vis and x["desti"] == "visible" and x["forma"] not in vis and cc != "altres":
                        x["desti"] = "nomes_lupa"
                        canvis.append(f"{x['forma']} → lupa")
                    nova.append(x)
                fl[cc] = nova
            for cc, l in V["visibles"].items():
                for forma in l:
                    if forma not in fora:
                        abans = [x for x in fl.get(cc, []) if x["forma"] == forma]
                        if not abans:
                            canvis.append(f"+ {forma}")
                        elif abans[0]["desti"] != "visible":
                            canvis.append(f"{forma} → visible")
                        posa(fl, cc, forma, "veredicte", "visible")
            totes = {x["forma"] for l in fl.values() for x in l}
            for forma in V["nomes_lupa"]:
                # el plural d'una altra grafia (adaptors d'adaptor) només si aquella grafia no té entrada pròpia
                lemes_f = {a["lema"] for a in formes_de.get(f"{forma}|{POS_K[pos]}", []) if a["tipus"] == "form_of"}
                if any(l_ != w and (l_ in grafies or l_.lower() in grafies) for l_ in lemes_f):
                    canvis.append(f"{forma}: ja el troba l'entrada {', '.join(sorted(lemes_f))}")
                    continue
                if forma not in totes and forma not in fora:
                    posa(fl, CASELLES[pos][0] if pos != "v" else "altres", forma, "veredicte", "nomes_lupa")
                    canvis.append(f"+ {forma} (lupa)")
            ver_aplicats.append({"entrada": text, "POS": pos, "etim": etim or "", "veredicte": clau_v,
                                 "canvis": "; ".join(canvis) or "cap (ja coincidia)",
                                 "motiu": " | ".join(V["motius"])[:300]})
            nota = (nota + "; " if nota else "") + "veredicte v4"
        # FORMES FORA de la v5 (1/11): errors del kaikki que farien ghosts falsos (come² → see cum)
        for cc in list(fl):
            treure = [x["forma"] for x in fl[cc] if x["forma"] in FORA_V5.get((w, pos), ())]
            if treure:
                fl[cc] = [x for x in fl[cc] if x["forma"] not in treure]
                fora_v5.append({"entrada": text, "POS": pos, "etim": etim or "", "casella": cc, "formes": ", ".join(treure)})
        # FORMES MANUALS de la v5 (18/11): idle → idler, idlest
        for cc, formes_m in FORMES_MANUALS_V5.get((w, pos), {}).items():
            for forma in formes_m:
                posa(fl, cc, forma, "manual", "visible")
                manuals_v5.append({"entrada": text, "POS": pos, "etim": etim or "", "casella": cc, "forma": forma})
        # variants i formes curtes: tot a la lupa
        if not fl:
            sense_formes.append({"entrada": text, "POS": pos, "etim": etim or "", "font": font, "nota": nota})
        for b in xs:
            fb = json.loads(json.dumps(fl))
            if b[K.VARIANT_DE] or b[K.SEE]:
                for llista in fb.values():
                    for x in llista:
                        x["desti"] = "nomes_lupa"
            b[K.FLEXIONS] = fb
            b[K.FLEXIONS_NOTA] = nota
        for cc, llista in fl.items():
            for x in llista:
                origen_n[(x["origen"], x["desti"])] += 1
                casella_n[(pos, cc, x["desti"])] += 1

    # ── control: cap forma no pot canviar les majúscules de la paraula ──
    def majuscules_ok(base: str, forma: str) -> bool:
        bw, fw = base.split(" "), forma.split(" ")
        if len(bw) != len(fw):
            return True
        for b_, f_ in zip(bw, fw):
            if not b_ or not f_:
                continue
            if b_[0].isupper() != f_[0].isupper():
                return False
            if len(b_) > 1 and b_.isupper() and not f_[:2].isupper():
                return False
        return True
    canvi_maj = []
    for (text, pos, etim), xs in claus.items():
        w = nucli(text, pos)
        for cc, llista in xs[0][K.FLEXIONS].items():
            for x in llista:
                if not majuscules_ok(w, x["forma"]) and not (pos == "v" and w.startswith("be ")):
                    canvi_maj.append({"entrada": text, "POS": pos, "casella": cc, "forma": x["forma"], "origen": x["origen"]})

    # ── control ──
    n_claus = len(claus)
    c.resum("entrades (paraula + POS + etim) de n, v, adj, adv", None, n_claus)
    per_font = Counter(r[0] for r in resultat.values())
    for k, v in sorted(per_font.items()):
        c.resum(f"font principal: {k}", None, v)
    c.resum("cas B (etims amb formes diferents)", None, len(cas_b), "full 'cas_B'")
    c.resum("formes que canvien les majúscules de la paraula", 0, len(canvi_maj), "full 'majuscules'")
    c.resum("veredictes de la v4 aplicats (entrades)", None, len(ver_aplicats), "full 'veredictes'")
    c.resum("veredictes que canvien alguna cosa", None, sum(1 for x in ver_aplicats if x["canvis"] != "cap (ja coincidia)"))
    c.resum("veredictes no aplicats (etim que no lliga)", None, len(ver_no_aplicats), "full 'veredictes_no_aplicats'")
    c.resum("entrades sense cap forma (adj/adv sense kaikki, etc.)", None, len(sense_formes), "full 'sense_formes'")
    for (o, d), v in sorted(origen_n.items()):
        c.nota(f"formes {o} → {d}: {v}")
    # conciliació: una columna per origen de les formes; la resta (notes, to_infinitiu), a part
    final = foto(blocs)
    formes1 = per_origen(blocs)
    explicat = Counter()
    for o in ["xml", "veredicte", "manual", "kaikki", "comuns", "frasal", "cas_B", "regla", "ia"] + \
            sorted((set(formes0) | set(formes1)) - {"xml", "veredicte", "manual", "kaikki", "comuns", "frasal",
                                                    "cas_B", "regla", "ia"}):
        if o not in formes0 and o not in formes1:
            continue
        mov = c.moviments.setdefault(f"formes: {o or '(sense origen)'}", Counter())
        for k in set(formes0.get(o, {})) | set(formes1.get(o, {})):
            d = formes1.get(o, {}).get(k, 0) - formes0.get(o, {}).get(k, 0)
            if d:
                mov[k] += d
                explicat[k] += d
    resta0 = Counter(saldo0)
    resta0.update(explicat)                    # el que queda per explicar = final − (inicial + formes)
    c.reparteix(resta0, final, {"notes de flexions i to_infinitiu": lambda k: True})
    c.final_de(final)
    c.full("cas_B", ["entrada", "POS", "tria", "com", "traduccions", "motiu"], cas_b)
    c.full("sense_formes", ["entrada", "POS", "etim", "font", "nota"], sense_formes)
    c.full("compostos", ["entrada", "POS", "com"], compostos)
    c.full("majuscules", ["entrada", "POS", "casella", "forma", "origen"], canvi_maj)
    c.full("veredictes", ["entrada", "POS", "etim", "veredicte", "canvis", "motiu"], ver_aplicats)
    c.full("veredictes_no_aplicats", ["entrada", "POS", "etim", "motiu"], ver_no_aplicats)
    c.full("formes_fora_v5", ["entrada", "POS", "etim", "casella", "formes"], fora_v5)
    c.full("formes_manuals_v5", ["entrada", "POS", "etim", "casella", "forma"], manuals_v5)
    c.full("caselles", ["POS", "casella", "desti", "formes"],
           [{"POS": p, "casella": cc, "desti": d, "formes": v} for (p, cc, d), v in sorted(casella_n.items())])

    with open(SORTIDA, "w", encoding="utf-8") as f:
        json.dump(blocs, f, ensure_ascii=False, separators=(",", ":"))
    ruta_c = c.desa()
    print(f"{len(blocs)} blocs · {n_claus} entrades → {SORTIDA}")
    print("  " + " · ".join(f"{k}: {v}" for k, v in sorted(per_font.items())) + f" · cas B: {len(cas_b)}")
    print(f"Control: {ruta_c}  ·  {'TOT QUADRA' if c.tot_quadra() else 'HI HA DIFERÈNCIES: mira el full resum'}")


if __name__ == "__main__":
    main()
