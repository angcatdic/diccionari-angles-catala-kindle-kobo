"""
13_muntatge.py — PAS 13 de la v5: l'únic lloc on es fan les entrades
═══════════════════════════════════════════════════════════════════════════════
Es fa per parts. PART 1: AGRUPAR, FUSIONAR I ORDENAR · PART 2: SEE I GHOSTS ·
PART 3: CAPÇALERA (flex_head), LUPA (idx) I USAGE EN UNA LÍNIA.

AGRUPAR (decidit l'1/11)
  - Una ENTRADA = grafia + POS + etim (els verbs sense «to»). La region i el
    register NO separen entrades: van a la capçalera si totes les accepcions
    els porten iguals; si no, a cada accepció (bloody adj: 2. UK maleït).
  - Les LOCUCIONS (amfitrio, pas 12) van dins l'entrada amfitriona, al final,
    en ordre alfabètic (clau_ordre). Cada locució és com una entrada petita:
    text, POS, region, register i les seves accepcions.
  - Les VARIANTS (variant_de: grafies UK, xifres dels numerals) van a la
    línia 3 del lema (o de la locució), amb les seves flexions per a la lupa.
    També les de l'atribut variants de l'XML.

FUSIONAR (regla del 26/10, afinada l'1/11)
  - Dues accepcions d'una entrada s'ajunten si totes les claus angleses són
    idèntiques (definició, àrea, règim, tags, remark, comment, sinònim, nom
    científic, see, region, register) I QUEDEN SEGUIDES després d'ordenar. Si
    n'hi ha una altra enmig, són sentits diferents (line: fila / línia /
    llinatge; date: data / cita / acompanyant). I, encara que siguin seguides,
    NOMÉS si són el mateix sentit: del mateix <e> de l'XML o amb alguna
    traducció en comú (edge: vora / avantatge / agudesa; fair: imparcial / ros).
  - Traduccions duplicades (mateix text, POS, grammar, tags, femení, plural):
    una sola vegada, amb els usages i els exemples de totes sense repetir.
  - Ordre de les traduccions dins l'accepció (1/11): bloc per bloc, en l'ordre
    d'ús dels blocs; dins de cada bloc la priority i la primary primer i
    després l'ordre de l'XML.

ORDENAR (decidit l'1/11)
  - ACCEPCIONS: l'ordre d'ús de la IA (memoria\\ordre_ia_v5.json, entrades de
    3 o més accepcions). On no n'hi ha: règim dels verbs, general abans que
    especialitzat (àrea; fitxers termcat/scientific/to-check/dacco; tags rars),
    freqüència de la traducció catalana (memoria\\freq_cat.json), ordre de l'XML.
    La priority de l'XML mana; els see i l'attributive, al final.
  - ENTRADES: clau_ordre. Mateixa grafia sense mirar majúscules = una família
    de superíndexs (mafia¹ Mafia²): la minúscula primer, després el POS
    (ORDRE_POS) i, dins del POS, l'ordre d'ús de la IA dels homògrafs; si no
    n'hi ha, per etim; les sense etim al final del seu POS.
  - El superíndex (hom) només si la família té més d'una entrada.

SEE I GHOSTS (part 2, decidit l'1/11)
  - Cada see (formes curtes: ft → foot) apunta a l'entrada exacta del destí:
    {text, pos, hom, num}. L'accepció que remet no mostra traduccions (són les
    del destí; es guarden a _control).
  - Si TOTES les accepcions d'una entrada remeten a la mateixa entrada, el see
    va a l'entrada i no es mostra cap accepció (es guarden a _control).
  - Un see a la MATEIXA entrada amb les mateixes traduccions (rem símbol → rem)
    s'ajunta a l'accepció de destí, que es queda les marques (symbol).
  - GHOSTS, com a la v4: si una forma flexionada VISIBLE (pas 11) és la grafia d'una
    altra entrada (abandoned adj, goods n, children n), es fa una entrada de
    remissió: abandoned² v → see abandon (passat, participi). Va després de les
    entrades de debò de la grafia; el Kindle la mostra a la fitxa del costat.

CAPÇALERA, LUPA I USAGE (part 3, decidit l'1/11)
  - flex_head (línia 2): les formes VISIBLES senceres. n: plural · v: present
    (be), 3a persona, passat, participi (si no és igual al passat), gerundi ·
    adj/adv: comparatiu, superlatiu. Diverses formes d'una casella, juntes.
    Verbs de diverses paraules: la resta s'escriu un sol cop (am / is / are;
    was / were; been; being + in cahoots with).
  - Variants (línia 3): només el text i la regió (UK: harbour); les seves
    formes van a la lupa.
  - idx (lupa): orth = lema, variants, locucions (amb «to» i sense, amb article
    i sense); iform = totes les formes (visibles i de lupa) de l'entrada, de
    les variants i de les locucions. Ghost: la forma.
  - usage: si totes les traduccions (2 o més) d'una accepció porten el mateix
    usage anglès i cap no en porta de català, va un sol cop a l'accepció.
  - Les flexions de treball passen a _control.

ÚS (des de C:\\dicK):   python scripts\\13_muntatge.py
ENTRADA: json\\12_amfitrio.json · memoria\\ordre_ia_v5.json · memoria\\freq_cat.json
SORTIDA: json\\13_muntatge.json · control\\13_muntatge.xlsx
"""
from __future__ import annotations

import json
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import esquema as E                      # noqa: E402
from esquema import K, M                 # noqa: E402
from control import Control, ARREL, foto, _compta, _valors, _ple   # noqa: E402

NOM_PAS = "13_muntatge"
ENTRADA = ARREL / "json" / "12_amfitrio.json"
SORTIDA = ARREL / "json" / f"{NOM_PAS}.json"
ORDRE_IA = ARREL / "memoria" / "ordre_ia_v5.json"
FREQ = ARREL / "memoria" / "freq_cat.json"
PRON_KAIKKI = ARREL / "wiktionary" / "pronuncies_kaikki.json"          # v6 (29/12): pronuncies_kaikki.py
PRON_IA = ARREL / "memoria" / "pronuncies_ia_v6.json"                  # v6 (29/12): pronuncies_ia_v6.py
PRON_HOMOGRAFS = ARREL / "memoria" / "homografs_pronuncia_v6.xlsx"     # v6 (29/12): decisions del Salvador
POS_KAIKKI = {"n": "noun", "pl_n": "noun", "v": "verb", "adj": "adj", "adv": "adv", "prep": "prep",
              "pron": "pron", "conj": "conj", "ij": "intj", "det": "det", "num": "num", "prop_n": "name"}


class Pronuncies:
    """v6 (29/12): d'on surt la pronúncia de cada entrada, per ordre:
      1. decisió del Salvador als homògrafs (memoria\\homografs_pronuncia_v6.xlsx): «W» = la del
         Wiktionary d'aquell etim; «US · UK» = aquesta;
      2. Softcatalà (ipa_us, ipa_uk de l'XML);
      3. Wiktionary (només entrades d'una paraula; mateix POS i, si n'hi ha, mateix etim);
      4. IA (memoria\\pronuncies_ia_v6.json).
    Totes passen per esquema.simplifica_ipa."""

    def __init__(self):
        self.kk = json.loads(PRON_KAIKKI.read_text(encoding="utf-8"))["pronuncies"] if PRON_KAIKKI.exists() else {}
        self.ia = json.loads(PRON_IA.read_text(encoding="utf-8"))["respostes"] if PRON_IA.exists() else {}
        self.manual = {}
        if PRON_HOMOGRAFS.exists():
            import openpyxl
            for f in list(openpyxl.load_workbook(PRON_HOMOGRAFS, read_only=True).worksheets[0].iter_rows(values_only=True))[1:]:
                if f and f[0] and f[10] not in (None, ""):
                    self.manual[(str(f[0]), str(f[1]), str(f[2] or ""))] = str(f[10]).strip()
        self.origen = Counter()
        self.files = []

    @staticmethod
    def neta(ipa: str) -> str:
        for a, b in (("ә", "ə"), ("і", "i"), ("ӕ", "æ"), ("g", "ɡ"), ("ʤ", "dʒ"), ("ʧ", "tʃ")):   # lletres
            ipa = ipa.replace(a, b)                       # ciríl·liques o llatines que s'hi assemblen (IA, 29/12)
        return E.simplifica_ipa(ipa.strip().strip("/[]").replace(".", ""))

    def wiktionary(self, w, pos, etim):
        pk = POS_KAIKKI.get(pos, "")
        for ww in dict.fromkeys((w, w.lower())):
            v = self.kk.get(f"{ww}|{pk}|{etim or 0}")
            if v is None and not etim:                       # la nostra entrada no té etim: si el Wiktionary
                ks = [k for k in self.kk if k.startswith(f"{ww}|{pk}|")]   # només en té un, aquell
                if len(ks) == 1:
                    v = self.kk[ks[0]]
            if v:
                def tria(tags):
                    xs = [self.neta(i["ipa"]) for i in v if set(i["tags"]) & tags]
                    return ", ".join(dict.fromkeys(x for x in xs if x))
                tots = ", ".join(dict.fromkeys(self.neta(i["ipa"]) for i in v if self.neta(i["ipa"])))
                us = tria({"US", "General-American"}) or tots
                uk = tria({"UK", "Received-Pronunciation"}) or tots
                return {"us": ", ".join(us.split(", ")[:2]), "uk": ", ".join(uk.split(", ")[:2])}
        return None

    def de(self, w, pos, etim, sc):
        m = self.manual.get((w, pos, str(etim or "")))
        if m:
            if m.upper() == "W":
                r = self.wiktionary(w, pos, etim)
                if r:
                    self.origen["homògraf: Wiktionary"] += 1
                    self.files.append({"entrada": w, "POS": pos, "etim": etim or "", "abans": sc, "ara": r})
                    return {**r, "origen": "wiktionary"}
            elif "·" in m:
                us, uk = [x.strip().strip("/") for x in m.split("·", 1)]
                self.origen["homògraf: a mà"] += 1
                r = {"us": self.neta(us), "uk": self.neta(uk)}
                self.files.append({"entrada": w, "POS": pos, "etim": etim or "", "abans": sc, "ara": r})
                return {**r, "origen": "manual"}
        if sc:
            self.origen["Softcatalà"] += 1
            return {**sc, "origen": "softcatala"}
        if " " in w.strip():
            self.origen["sense (diverses paraules)"] += 1
            return None
        r = self.wiktionary(w, pos, etim)
        if r:
            self.origen["Wiktionary"] += 1
            return {**r, "origen": "wiktionary"}
        x = self.ia.get(f"{w}|{pos}|{etim or ''}")
        if x and (x.get("us") or x.get("uk")):
            self.origen["IA"] += 1
            return {"us": self.neta(x.get("us") or ""), "uk": self.neta(x.get("uk") or ""), "origen": "ia"}
        self.origen["sense (una paraula)"] += 1
        return None

FITXERS_ESPECIALITZATS = ("termcat", "scientific", "to-check", "dacco")
MOSTRA = [("bank", "n"), ("run", "v"), ("run", "n"), ("light", "n"), ("light", "adj"), ("time", "n"),
          ("set", "v"), ("fair", "adj"), ("spring", "n"), ("plane", "n"), ("date", "n"), ("ring", "n"),
          ("lead", "n"), ("play", "v"), ("get", "v"), ("line", "n"), ("hand", "n"), ("bloody", "adj"),
          ("mafia", "n"), ("Mafia", "n"), ("harbor", "n"), ("hundred", "num"), ("chubby", "adj"),
          ("eye", "n"), ("come", "v"), ("be", "v"), ("be in cahoots with", "v"), ("sing", "v"),
          ("abacus", "n"), ("big", "adj"), ("color", "n"), ("color", "v"), ("shock absorber", "n")]

# claus angleses que decideixen la fusió (bloc → accepció)
CLAUS_FUSIO = [(K.DEF_ENG, M.DEF_ENG), (K.DEF_CAT, M.DEF_CAT), (K.SCIENTIFIC_NAME, M.SCIENTIFIC_NAME),
               (K.AREA, M.AREA), (K.REMARK, M.REMARK), (K.REMARK_ENG, M.REMARK_ENG),
               (K.COMMENT_ENG, M.COMMENT_ENG), (K.SINONIM_ENG, M.SINONIM_ENG),
               (K.GRAMMAR_ENG, M.GRAMMAR), (K.TAGS_ENG, M.TAGS), (K.SEE, M.SEE),
               (K.REGION, M.REGION), (K.REGISTER, M.REGISTER)]


def es_verbal(b) -> bool:
    return b[K.POS_ENG] == "v" or bool(b.get(K.TO_INFINITIU))


def lema(b) -> str:
    """El text sense el «to» d'infinitiu (només el «to» inicial: «not to know» es queda igual)."""
    t = b[K.ENG_TEXT]
    return re.sub(r"^to ", "", t) if es_verbal(b) else t


def pos_de(b) -> str:
    """Les expr amb «to» d'infinitiu (to rain cats and dogs) es fan com un verb: POS v (1/11; to be able → be able v)."""
    return "v" if b.get(K.TO_INFINITIU) else b[K.POS_ENG]


def clau_ia(b) -> str:
    """La clau amb què ordre_ia.py va preguntar (allà «not to» també es treia)."""
    t = b[K.ENG_TEXT]
    w = re.sub(r"^(not )?to ", "", t) if es_verbal(b) else t
    pos = "v" if b.get(K.TO_INFINITIU) else b[K.POS_ENG]
    return f"{w}|{pos}|{b[K.ETIM] or ''}"


# ══ CONCILIACIÓ (23/11) ══════════════════════════════════════════════════════
# El final es compta a les entrades amb els MATEIXOS noms de fila que els blocs (area, tags_eng, cat_text…),
# perquè es vegi on va cada clau: una accepció compta com un bloc; una traducció, com una <cat>.
# El canvi de nom (tags_eng → tags, cat_text → text…) és a la pestanya «canvi de nom».
TRAD_M_K = [(M.TEXT, K.CAT_TEXT), (M.POS, K.POS_CAT), (M.FEMININE, K.FEMININE_CAT), (M.PLURAL, K.PLURAL_CAT),
            (M.GRAMMAR, K.GRAMMAR_CAT), (M.TAGS, K.TAGS_CAT), (M.REMARK, K.REMARK_CAT), (M.COMMENT, K.COMMENT_CAT),
            (M.SINONIM, K.SINONIM_CAT), (M.VARIANTS, K.VARIANTS_CAT), (M.PRIMARY, K.PRIMARY_CAT),
            (M.PRIORITY, K.PRIORITY_CAT), (M.NO_LEMMA, K.NO_LEMMA_CAT), (M.NOTES_INTERNES, K.NOTES_INTERNES),
            (M.USAGE, K.USAGE), (M.EXEMPLES, K.EXEMPLES)]
ACC_M_K = [(km, kb) for kb, km in CLAUS_FUSIO] + [(M.GRAMMAR_ORIGEN, K.GRAMMAR_ENG_ORIGEN),
                                                   (M.NOTES_INTERNES, K.NOTES_INTERNES)]
CLAUS_TREBALL = {K.OLDAREA, K.TYPE, K.DONE, K.SRC, K.PRIMARY_ENG, K.NO_LEMMA_ENG, K.PRIORITY_ENG, K.DERIVA_DE,
                 K.SEE_ORIGEN, K.ETIM_ORIGEN, K.FLEXIONS_NOTA, K.AMFITRIO, K.AMFITRIO_CLAU, K.AMFITRIO_NOTA,
                 K.AMFITRIO_ORIGEN, K.ALTRES_ATRIBUTS, K.ALTRES_ATRIBUTS_E, K.INFLECTION_ENG, K.IPA_MANUAL}


def rows_trad(c: Counter, t: dict):
    c[("claus cat", "(traduccions)")] += 1
    d = {kb: t.get(km) for km, kb in TRAD_M_K}
    d[K.PRIMARY_CAT] = "yes" if t.get(M.PRIMARY) else ""
    _compta(c, d, "claus cat", "cat", E.DETALL_CAT)


def rows_acc(c: Counter, a: dict, amb_trads=True):
    c[("claus eng", "(accepcions)")] += 1
    d = {kb: a.get(km) for km, kb in ACC_M_K}
    _compta(c, d, "claus eng", "eng", E.DETALL_ENG)
    if a.get(M.USAGE):
        c[("claus cat", "usage (una línia, a l'accepció)")] += 1
        c[("claus cat", "usage (una línia) — parelles")] += len(a[M.USAGE])
    if amb_trads:
        for t in a[M.TRADUCCIONS]:
            rows_trad(c, t)
        for t in (a.get(M.CONTROL) or {}).get("traduccions_amagades", []):
            c[("claus cat", "(traduccions amagades pel see: són les del destí)")] += 1


def rows_marques(c: Counter, x: dict, accs: list, fila: str):
    """region i register de la capçalera (fila «region (capçalera)») i de les accepcions."""
    for k in (M.REGION, M.REGISTER):
        if x.get(k):
            c[("claus eng", f"{k} ({fila})")] += 1
            for v in x[k]:
                c[("subclaus eng", f"{k}:{v}")] += 1
        for a in accs:
            if a.get(k):
                c[("claus eng", k)] += 1
                for v in a[k]:
                    c[("subclaus eng", f"{k}:{v}")] += 1


def rows_cap(c: Counter, x: dict, fila: str):
    """Capçalera d'una entrada o d'una locució: text, POS, etim, to, flexions, variants, see, línia 2, lupa."""
    c[("claus eng", fila)] += 1
    c[("claus eng", K.ENG_TEXT)] += 1
    pos = x.get(M.POS)
    if pos:
        c[("claus eng", K.POS_ENG)] += 1
        c[("subclaus eng", f"{K.POS_ENG}:{pos}")] += 1
    if x.get(M.ETIM):
        c[("claus eng", K.ETIM)] += 1
        c[("subclaus eng", f"{K.ETIM}:{x[M.ETIM]}")] += 1
    if x.get(M.TO_INFINITIU):
        c[("claus eng", K.TO_INFINITIU)] += 1
        c[("subclaus eng", f"{K.TO_INFINITIU}:True")] += 1
    fl = x.get(M.FLEXIONS)
    if fl is None:
        fl = (x.get(M.CONTROL) or {}).get("flexions") or {}
    _compta(c, {K.FLEXIONS: fl}, "claus eng", "eng", set())
    rows_variants(c, x)
    fh = x.get(M.FLEX_HEAD)
    if fh:
        c[("claus eng", "flex_head (línia 2)")] += 1
        c[("claus eng", "flex_head — formes")] += sum(len(g) for g in fh[M.GRUPS])
    pron = x.get(M.PRON) or {}
    if pron.get("us"):
        c[("claus eng", K.IPA_US)] += 1
    if pron.get("uk"):
        c[("claus eng", K.IPA_UK)] += 1
    idx = x.get(M.IDX)
    if idx:
        c[("claus eng", "idx: orth (lupa)")] += len(idx[M.ORTH])
        c[("claus eng", "idx: iform (lupa)")] += len(idx[M.IFORM])


def rows_variants(c: Counter, x: dict, nomes_blocs=False):
    for v in x.get(M.VARIANTS) or []:
        if v["tipus"] == "xml":
            if nomes_blocs:
                continue
            c[("claus eng", K.VARIANTS_ENG)] += 1
            continue
        c[("claus eng", K.VARIANT_DE)] += 1
        c[("subclaus eng", f"{K.VARIANT_DE}:{v['tipus']}")] += 1
        if v.get(M.TAGS):
            c[("claus eng", "tags_eng (variant)")] += 1
            for t_ in v[M.TAGS]:
                c[("subclaus tags", f"tags_eng:{t_}")] += 1
        if v.get(M.REMARK_ENG):
            c[("claus eng", "remark_eng (variant)")] += 1
        if v.get(M.REGION):
            c[("claus eng", "region (variant)")] += 1
            for r in v[M.REGION]:
                c[("subclaus eng", f"region:{r}")] += 1
        vfl = v.get(M.FLEXIONS)
        if vfl is None:
            vfl = (v.get(M.CONTROL) or {}).get("flexions") or {}
        _compta(c, {K.FLEXIONS: vfl}, "claus eng", "eng", set())


# Registres (29/12/2026): marques angleses i catalanes que volen dir el mateix registre.
# «figurative/figurat» no compta (és un sentit), ni les de lloc o de tipus.
REGISTRES = {
    "col·loquial": {"informal", "colloquial", "slang", "col·loquial", "popular"},
    "vulgar": {"vulgar"},
    "despectiu": {"derogatory", "pejorative", "offensive", "despectiu", "pejoratiu"},
    "formal": {"formal", "literary", "literari"},
    "antic": {"old", "archaic", "obsolete", "antic"},
    "infantil": {"childish", "infantil"},
    "eufemisme": {"euphemism", "eufemisme"},
    "humorístic": {"humorous", "ironically", "humorístic", "irònic"},
}


def registres(tags) -> set:
    """Registres d'una llista de marques (conjunt buit = neutre)."""
    ts = set(tags or [])
    return {r for r, marques in REGISTRES.items() if ts & marques}


def foto_m(entrades) -> Counter:
    c = Counter()
    for e in entrades:
        if e.get(M.GHOST):
            c[("claus eng", "(ghosts)")] += 1
            c[("claus eng", "see (ghost)")] += len(e.get(M.SEE) or [])
            continue
        rows_cap(c, e, "(entrades)")
        if e.get(M.SEE):
            c[("claus eng", "see (entrada sencera)")] += 1
        amag = (e.get(M.CONTROL) or {}).get("accepcions_amagades", [])
        c[("claus eng", "(accepcions amagades pel see: l'entrada remet sencera)")] += len(amag)
        for a in amag:
            c[("claus cat", "(traduccions amagades pel see: són les del destí)")] += \
                len((a.get(M.CONTROL) or {}).get("traduccions_amagades", []))
        rows_marques(c, e, e[M.ACCEPCIONS], "capçalera")
        for a in e[M.ACCEPCIONS]:
            rows_acc(c, {**a, M.REGION: [], M.REGISTER: []})
        for l in e[M.LOCUCIONS]:
            rows_cap(c, l, "(locucions)")
            rows_marques(c, l, l[M.ACCEPCIONS], "locució")
            for a in l[M.ACCEPCIONS]:
                rows_acc(c, {**a, M.REGION: [], M.REGISTER: []})
    return c


def traca_ids(blocs, entrades, ajuntats_see) -> list:
    """Cada bloc ha d'haver anat a una accepció (o ser una variant) i cada <cat> a una traducció. Per a
    cadascun, els valors de les claus que es mostren han de ser al lloc on ha anat. Retorna el que no hi és,
    amb el motiu si és previst (les variants comparteixen les accepcions del lema)."""
    acc_de, trad_de, cap_de = {}, {}, {}
    for e in entrades:
        if e.get(M.GHOST):
            continue
        conts = [(e, e[M.ACCEPCIONS] + (e.get(M.CONTROL) or {}).get("accepcions_amagades", []))] + \
                [(l, l[M.ACCEPCIONS]) for l in e[M.LOCUCIONS]]
        for x, accs in conts:
            for a in accs:
                for i in a[M.ORIGEN]:
                    acc_de[i], cap_de[i] = a, (e, x)
                for t in a[M.TRADUCCIONS] + (a.get(M.CONTROL) or {}).get("traduccions_amagades", []):
                    for i in t[M.ORIGEN]:
                        trad_de[i] = (t, a)
        for v in e[M.VARIANTS] + [v for l in e[M.LOCUCIONS] for v in l[M.VARIANTS]]:
            if v["tipus"] != "xml":
                for i in [v["id"]] + v.get("altres_ids", []):
                    cap_de[i] = (e, v)
    rem = {i for f in ajuntats_see for i in f["ids"].split()}
    out = []

    def falta(b, clau, valor, previst=""):
        out.append({"id": b[K.ID], "entrada": b[K.ENG_TEXT], "POS": b[K.POS_ENG], "clau": clau,
                    "valor": str(valor)[:200], "previst": previst})
    claus_t = [(km, kb) for km, kb in TRAD_M_K if km in (M.TEXT, M.POS, M.GRAMMAR, M.TAGS, M.FEMININE, M.PLURAL)]
    for b in blocs:
        es_var = bool(b[K.VARIANT_DE])
        a = acc_de.get(b[K.ID])
        if a is None:
            if not es_var or b[K.ID] not in cap_de:
                falta(b, "(bloc)", "no és a cap accepció ni variant")
                continue
            # variant: les seves marques, a la variant; la resta de claus, a alguna accepció del lema
            e, vobj = cap_de[b[K.ID]]
            for t_ in b[K.TAGS_ENG]:
                if t_ not in (vobj.get(M.TAGS) or []):
                    falta(b, K.TAGS_ENG, t_)
            if b[K.REMARK_ENG] and K.REMARK_ENG not in b[K.NOTES_INTERNES] and not vobj.get(M.REMARK_ENG):
                falta(b, K.REMARK_ENG, b[K.REMARK_ENG])
            accs = e[M.ACCEPCIONS] + (e.get(M.CONTROL) or {}).get("accepcions_amagades", []) + \
                [x for l in e[M.LOCUCIONS] for x in l[M.ACCEPCIONS]]
            for kb, km in CLAUS_FUSIO:
                if kb in (K.SEE, K.REGION, K.REGISTER, K.TAGS_ENG, K.REMARK_ENG) or not _ple(b[kb]):
                    continue
                if not any(x[km] == b[kb] for x in accs):
                    falta(b, kb, b[kb], "variant: el lema no ho porta")
            textos = {t[M.TEXT] for x in accs for t in x[M.TRADUCCIONS] + (x.get(M.CONTROL) or {}).get("traduccions_amagades", [])}
            for cc in b[K.CATS]:
                if cc[K.CAT_TEXT] not in textos:
                    falta(b, K.CAT_TEXT, cc[K.CAT_TEXT], "variant: el lema no té aquesta traducció")
            continue
        e, x = cap_de[b[K.ID]]
        for kb, km in CLAUS_FUSIO:
            v = b[kb]
            if not _ple(v):
                continue
            if kb in (K.REGION, K.REGISTER):
                if not set(v) <= set(a[km]) | set(x.get(km) or []):
                    falta(b, kb, v)
            elif kb == K.SEE:
                if not a[M.SEE] and b[K.ID] not in rem:
                    falta(b, kb, v)
            elif a[km] != v:
                falta(b, kb, v)
        for cc in b[K.CATS]:
            r = trad_de.get(cc[K.ID_CAT])
            if r is None:
                falta(b, "(traducció)", cc[K.CAT_TEXT])
                continue
            t, ta = r
            for km, kb in claus_t:
                ok = set(cc[kb]) <= set(t[km]) if km == M.TAGS else t[km] == cc[kb]
                if not ok:
                    falta(b, kb, cc[kb])
            us = t[M.USAGE] + (ta.get(M.USAGE) or [])
            for u in cc[K.USAGE]:
                if u not in us:
                    falta(b, K.USAGE, u)
            for x_ in cc[K.EXEMPLES]:
                if x_ not in t[M.EXEMPLES]:
                    falta(b, K.EXEMPLES, x_)
    return out


def sig_fusio(b) -> str:
    return json.dumps([b[k] for k, _ in CLAUS_FUSIO], ensure_ascii=False, sort_keys=True)


def especialitzat(b) -> int:
    t = set(b[K.TAGS_ENG])
    return (1 if b[K.AREA] else 0) + (1 if any(x in b[K.FITXER] for x in FITXERS_ESPECIALITZATS) else 0) \
        + (1 if t & E.TAGS_PES_ALT else 0)


class Muntador:
    def __init__(self, blocs, ordre, freq):
        self.blocs = blocs
        self.per_id = {b[K.ID]: b for b in blocs}
        self.ordre_acc = ordre.get("accepcions", {})
        self.ordre_hom = ordre.get("homografs", {})
        self.freq = freq
        self.fusions = 0
        self.trad_fusionades = 0
        self.reord_registre = 0
        self.reord_exemples = []
        self.origen_ordre = Counter()
        self.marcades = []                  # cas 19: accepcions marcades ajuntades a la general
        self.trad_marcades = 0
        self.quasi = []
        self.mov_cas19 = Counter()
        self.sense_def, self.trad_sense_def, self.mov_sense_def = [], 0, Counter()

    # ── regles simples d'ordre d'un bloc (on la IA no ha ordenat) ──
    def clau_regles(self, b):
        gram = E.RANG_GRAMMAR.get(b[K.GRAMMAR_ENG] or "", 2) if b[K.POS_ENG] == "v" else 0
        fq = max([self.freq.get(c[K.CAT_TEXT], 0) for c in b[K.CATS]] or [0])
        return (gram, especialitzat(b), -fq, b[K.FITXER_NUM], b[K.E_NUM], b[K.ENG_NUM])

    # ── traduccions ──
    @staticmethod
    def traduccio(c) -> dict:
        return {M.TEXT: c[K.CAT_TEXT], M.POS: c[K.POS_CAT], M.FEMININE: c[K.FEMININE_CAT],
                M.PLURAL: c[K.PLURAL_CAT], M.GRAMMAR: c[K.GRAMMAR_CAT], M.TAGS: c[K.TAGS_CAT],
                M.REMARK: c[K.REMARK_CAT], M.COMMENT: c[K.COMMENT_CAT], M.SINONIM: c[K.SINONIM_CAT],
                M.VARIANTS: c[K.VARIANTS_CAT], M.PRIMARY: c[K.PRIMARY_CAT] == "yes",
                M.PRIORITY: c[K.PRIORITY_CAT], M.NO_LEMMA: c[K.NO_LEMMA_CAT],
                M.NOTES_INTERNES: c[K.NOTES_INTERNES], M.USAGE: list(c[K.USAGE]),
                M.EXEMPLES: list(c[K.EXEMPLES]), M.ORIGEN: [c[K.ID_CAT]]}

    def per_registre(self, out, tags_eng, nom="") -> list:
        """Ordre per registre (29/12/2026): primer les traduccions del mateix registre que la
        paraula anglesa, després les neutres i al final les d'altres registres. Dins de cada
        grup es manté l'ordre que ja tenien (priority, primary, ordre de Softcatalà)."""
        re_ = registres(tags_eng)
        def rang(t):
            rc = registres(t[M.TAGS])
            if rc == re_ or (rc & re_):
                return 0
            return 1 if not rc else 2
        nou = sorted(out, key=rang)
        if nou != out:
            self.reord_registre += 1
            self.reord_exemples.append((nom, " ".join(tags_eng or []) or "(neutre)", "; ".join(t[M.TEXT] for t in out), "; ".join(t[M.TEXT] + (" (" + " ".join(t[M.TAGS]) + ")" if t[M.TAGS] else "") for t in nou)))
        return nou

    def traduccions(self, blocs_ordenats) -> list:
        out, per_clau = [], {}
        for b in blocs_ordenats:
            cats = sorted(b[K.CATS], key=lambda c: (0 if c[K.PRIORITY_CAT] else 1,
                                                    0 if c[K.PRIMARY_CAT] == "yes" else 1, c[K.CAT_NUM]))
            for c in cats:
                t = self.traduccio(c)
                clau = json.dumps([t[M.TEXT], t[M.POS], t[M.GRAMMAR], sorted(t[M.TAGS]),
                                   t[M.FEMININE], t[M.PLURAL]], ensure_ascii=False)
                if clau in per_clau:
                    d = per_clau[clau]
                    self.trad_fusionades += 1
                    d[M.ORIGEN] += t[M.ORIGEN]
                    d[M.PRIMARY] = d[M.PRIMARY] or t[M.PRIMARY]
                    for k in (M.USAGE, M.EXEMPLES, M.NOTES_INTERNES, M.VARIANTS):
                        for x in t[k]:
                            if x not in d[k]:
                                d[k].append(x)
                    for k in (M.REMARK, M.COMMENT, M.SINONIM, M.PRIORITY, M.NO_LEMMA):
                        if not d[k] and t[k]:
                            d[k] = t[k]
                    continue
                per_clau[clau] = t
                out.append(t)
        return out

    # ── accepcions d'un grup de blocs (una entrada o una locució) ──
    def accepcions(self, blocs, ordre_ia=None):
        """Retorna (accepcions ordenades, com s'ha ordenat)."""
        pos_ia = {i: n for n, i in enumerate(ordre_ia or [])}

        def rang_bloc(b):
            if b[K.ID] in pos_ia:
                return (0, pos_ia[b[K.ID]])
            return (1,) + self.clau_regles(b)

        # fusió de les accepcions iguals que queden SEGUIDES després d'ordenar (decidit l'1/11):
        # si la IA n'ha posat una altra enmig, són sentits diferents i no s'ajunten (line: fila / línia / llinatge)
        # i (1/11, vespre: edge, fair) només si són el mateix sentit: del mateix <e> o amb alguna traducció en comú
        grups = []
        for b in sorted(blocs, key=rang_bloc):
            if grups and sig_fusio(grups[-1][-1]) == sig_fusio(b):
                g = grups[-1]
                mateix_e = any(x[K.ID_E] == b[K.ID_E] for x in g)
                comparteixen = bool({c[K.CAT_TEXT] for x in g for c in x[K.CATS]} & {c[K.CAT_TEXT] for c in b[K.CATS]})
                if mateix_e or comparteixen:
                    g.append(b)
                    continue
            grups.append([b])
        self.fusions += len(blocs) - len(grups)
        accs = []
        for xs in grups:
            b0 = xs[0]
            a = {M.NUM: None, M.ORIGEN: [b[K.ID] for b in xs]}
            for kb, km in CLAUS_FUSIO:
                a[km] = b0[kb]
            a[M.GRAMMAR_ORIGEN] = b0[K.GRAMMAR_ENG_ORIGEN]
            a[M.ATTRIBUTIVE] = "attributive" in b0[K.TAGS_ENG]
            a[M.NOTES_INTERNES] = sorted({n for b in xs for n in b[K.NOTES_INTERNES]})
            a[M.TRADUCCIONS] = self.per_registre(self.traduccions(xs), b0[K.TAGS_ENG], b0[K.ENG_TEXT])
            prio = min([-int(b[K.PRIORITY_ENG]) for b in xs if str(b[K.PRIORITY_ENG]).isdigit()] or [0])
            a["_rang"] = (1 if a[M.ATTRIBUTIVE] else 0, 1 if a[M.SEE] else 0, prio, rang_bloc(b0))
            accs.append(a)
        accs.sort(key=lambda a: a["_rang"])
        r0 = Counter()
        for a in accs:
            rows_acc(r0, a)
        self.ajunta_marcades(accs)
        r1 = Counter()
        for a in accs:
            rows_acc(r1, a)
        self.mov_cas19.update(r1)
        self.mov_cas19.subtract(r0)
        self.ajunta_sense_def(accs)
        r2 = Counter()
        for a in accs:
            rows_acc(r2, a)
        self.mov_sense_def.update(r2)
        self.mov_sense_def.subtract(r1)
        n_ia = sum(1 for b in blocs if b[K.ID] in pos_ia)
        com = "una" if len(accs) == 1 else ("ia" if n_ia and n_ia == sum(1 for b in blocs if not b[K.SEE])
                                             else ("ia+regles" if n_ia else "regles"))
        for i, a in enumerate(accs, 1):
            a[M.NUM] = i
            del a["_rang"]
        return accs, com

    def ajunta_marcades(self, accs: list):
        """Cas 19 (18/11, revisat el 20/11 amb hex): dues accepcions de la mateixa entrada amb les
        mateixes claus angleses que només canvien per la regió o el registre. Si TOTES les traduccions
        de la marcada ja són a la general (sense marca), s'hi ajunta: la general es queda la marca
        (hex US, pushchair UK) i els usages i exemples de la marcada. Si en té alguna de més, totes dues."""
        sense_marca = [k for k, _ in CLAUS_FUSIO if k not in (K.REGION, K.REGISTER)]

        def sig(a):
            return json.dumps([a[dict(CLAUS_FUSIO)[k]] for k in sense_marca], ensure_ascii=False, sort_keys=True)

        def clau_t(t):
            return json.dumps([t[M.TEXT], t[M.POS], t[M.GRAMMAR], sorted(t[M.TAGS]), t[M.FEMININE], t[M.PLURAL]],
                              ensure_ascii=False)
        for a in list(accs):
            if not (a[M.REGION] or a[M.REGISTER]) or a[M.SEE]:
                continue
            g = next((x for x in accs if x is not a and not x[M.REGION] and not x[M.REGISTER] and not x[M.SEE]
                      and sig(x) == sig(a)), None)
            if g is None:
                continue
            per_clau = {clau_t(t): t for t in g[M.TRADUCCIONS]}
            if not all(clau_t(t) in per_clau for t in a[M.TRADUCCIONS]):
                if {t[M.TEXT] for t in a[M.TRADUCCIONS]} <= {t[M.TEXT] for t in g[M.TRADUCCIONS]}:
                    self.quasi.append((a, g))         # mateix text, però amb POS, règim o tags diferents
                continue
            for t in a[M.TRADUCCIONS]:
                d = per_clau[clau_t(t)]
                d[M.ORIGEN] += t[M.ORIGEN]
                d[M.PRIMARY] = d[M.PRIMARY] or t[M.PRIMARY]
                for k in (M.USAGE, M.EXEMPLES, M.NOTES_INTERNES, M.VARIANTS):
                    for x in t[k]:
                        if x not in d[k]:
                            d[k].append(x)
                for k in (M.REMARK, M.COMMENT, M.SINONIM):
                    if not d[k] and t[k]:
                        d[k] = t[k]
                self.trad_marcades += 1
            g[M.ORIGEN] += a[M.ORIGEN]
            g[M.REGION], g[M.REGISTER] = list(a[M.REGION]), list(a[M.REGISTER])
            g[M.NOTES_INTERNES] = sorted(set(g[M.NOTES_INTERNES]) | set(a[M.NOTES_INTERNES]))
            accs.remove(a)
            self.marcades.append(a)

    def ajunta_sense_def(self, accs: list):
        """28/11 (harbor): una accepció SENSE definició, amb les mateixes claus que una altra de la mateixa
        entrada que SÍ que en té (àrea, marques, règim…). Si TOTES les seves traduccions ja són a la definida,
        s'hi ajunta (amb els usages i els exemples). Si en té alguna de més, totes dues, com abans."""
        sense_def = [k for k, _ in CLAUS_FUSIO if k not in (K.DEF_ENG, K.DEF_CAT)]

        def sig(a):
            return json.dumps([a[dict(CLAUS_FUSIO)[k]] for k in sense_def], ensure_ascii=False, sort_keys=True)

        def clau_t(t):
            return json.dumps([t[M.TEXT], t[M.POS], t[M.GRAMMAR], sorted(t[M.TAGS]), t[M.FEMININE], t[M.PLURAL]],
                              ensure_ascii=False)
        for a in list(accs):
            if a[M.DEF_ENG] or a[M.DEF_CAT] or a[M.SEE]:
                continue
            for g in [x for x in accs if x is not a and (x[M.DEF_ENG] or x[M.DEF_CAT]) and not x[M.SEE]
                      and sig(x) == sig(a)]:
                per_clau = {clau_t(t): t for t in g[M.TRADUCCIONS]}
                if not all(clau_t(t) in per_clau for t in a[M.TRADUCCIONS]):
                    continue
                for t in a[M.TRADUCCIONS]:
                    d = per_clau[clau_t(t)]
                    d[M.ORIGEN] += t[M.ORIGEN]
                    d[M.PRIMARY] = d[M.PRIMARY] or t[M.PRIMARY]
                    for k in (M.USAGE, M.EXEMPLES, M.NOTES_INTERNES, M.VARIANTS):
                        for x in t[k]:
                            if x not in d[k]:
                                d[k].append(x)
                    for k in (M.REMARK, M.COMMENT, M.SINONIM):
                        if not d[k] and t[k]:
                            d[k] = t[k]
                    self.trad_sense_def += 1
                g[M.ORIGEN] += a[M.ORIGEN]
                g[M.NOTES_INTERNES] = sorted(set(g[M.NOTES_INTERNES]) | set(a[M.NOTES_INTERNES]))
                accs.remove(a)
                self.sense_def.append((a, g))
                break

    @staticmethod
    def marques_a_capcalera(cont: dict, accs: list):
        """region i register: a la capçalera si totes les accepcions els porten iguals (i no buits)."""
        for k in (M.REGION, M.REGISTER):
            vals = {json.dumps(sorted(a[k])) for a in accs}
            if len(vals) == 1 and accs and accs[0][k]:
                cont[k] = sorted(accs[0][k])
                for a in accs:
                    a[k] = []
            else:
                cont[k] = []

    @staticmethod
    def ajunta_flexions(blocs) -> dict:
        out = {}
        for b in blocs:
            for cas, formes in (b[K.FLEXIONS] or {}).items():
                dest = out.setdefault(cas, [])
                for f in formes:
                    prev = next((x for x in dest if x["forma"] == f["forma"]), None)
                    if prev is None:
                        dest.append(dict(f))
                    elif prev["desti"] != "visible" and f["desti"] == "visible":
                        prev.update(f)
        return out

    @staticmethod
    def pronuncia(blocs) -> dict | None:
        """v6: la pronúncia de la capçalera, ja simplificada (esquema.simplifica_ipa). Si els blocs de
        l'entrada en porten de diferents, la que Softcatalà ha posat a mà (ipa_manual) i, si no, la més
        repetida. Les entrades sense cap pronúncia: None."""
        parells = [(b.get(K.IPA_US) or "", b.get(K.IPA_UK) or "") for b in blocs
                   if b.get(K.IPA_US) or b.get(K.IPA_UK)]
        if not parells:
            return None
        manuals = [(b.get(K.IPA_US) or "", b.get(K.IPA_UK) or "") for b in blocs if b.get(K.IPA_MANUAL)]
        us, uk = Counter(manuals or parells).most_common(1)[0][0]
        return {"us": E.simplifica_ipa(us), "uk": E.simplifica_ipa(uk)}

    @staticmethod
    def sense_repetir(variants: list) -> list:
        out = []
        for v in variants:
            prev = next((x for x in out if x[M.TEXT] == v[M.TEXT]), None)
            if prev is None:
                out.append(v)
            elif v["tipus"] != "xml":                         # un altre bloc variant amb el mateix text
                prev.setdefault("altres_ids", []).append(v["id"])
                for t_ in v.get(M.TAGS) or []:
                    if t_ not in prev.setdefault(M.TAGS, []):
                        prev[M.TAGS].append(t_)
                if v.get(M.REMARK_ENG) and not prev.get(M.REMARK_ENG):
                    prev[M.REMARK_ENG] = v[M.REMARK_ENG]
        return out

    @staticmethod
    def variants_xml(blocs) -> list:
        out = []
        for b in blocs:
            for v in b[K.VARIANTS_ENG]:
                if v and v not in [x[M.TEXT] for x in out]:
                    out.append({M.TEXT: v, "tipus": "xml", M.REGION: [], M.TAGS: [], M.REMARK_ENG: "",
                                "id": b[K.ID], M.FLEXIONS: {}})
        return out


def main():
    blocs = json.loads(ENTRADA.read_text(encoding="utf-8"))
    ordre = json.loads(ORDRE_IA.read_text(encoding="utf-8")) if ORDRE_IA.exists() else {}
    freq = json.loads(FREQ.read_text(encoding="utf-8"))["freq"] if FREQ.exists() else {}
    mu = Muntador(blocs, ordre, freq)
    prons = Pronuncies()
    c = Control(NOM_PAS)
    saldo0 = foto(blocs)
    c.inicial_de(saldo0)
    mov_cap = Counter()                                    # region i register que pugen a la capçalera

    def marques_mesurades(x, accs, fila):
        r0 = Counter()
        rows_marques(r0, {}, accs, fila)
        mu.marques_a_capcalera(x, accs)
        r1 = Counter()
        rows_marques(r1, x, accs, fila)
        mov_cap.update(r1)
        mov_cap.subtract(r0)
    n_cats = sum(len(b[K.CATS]) for b in blocs)

    # ── 1. AGRUPAR ──
    caps = [b for b in blocs if not b[K.AMFITRIO] and not b[K.VARIANT_DE]]
    per_entrada = defaultdict(list)                       # (lema, POS, etim) → blocs
    entrada_de = {}                                       # id del bloc → clau de l'entrada
    for b in caps:
        k = (lema(b), pos_de(b), b[K.ETIM] or "")
        per_entrada[k].append(b)
        entrada_de[b[K.ID]] = k
    loc_de = defaultdict(lambda: defaultdict(list))       # clau entrada → (text, POS) → blocs
    loc_id = {}                                           # id d'un bloc de locució → (clau entrada, (text, POS))
    sense_amfitrio = []
    for b in blocs:
        if b[K.AMFITRIO] and not b[K.VARIANT_DE]:
            k = entrada_de.get(b[K.AMFITRIO])
            if k is None:
                sense_amfitrio.append(b)
                continue
            kl = (lema(b), pos_de(b))
            loc_de[k][kl].append(b)
            loc_id[b[K.ID]] = (k, kl)
    for b in sense_amfitrio:                               # no hauria de passar: entrada pròpia, al control
        k = (lema(b), pos_de(b), b[K.ETIM] or "")
        per_entrada[k].append(b)
        entrada_de[b[K.ID]] = k
    variants_de = defaultdict(list)                        # clau entrada o (clau, locució) → variants
    variants_orfes = []
    for b in blocs:
        if not b[K.VARIANT_DE]:
            continue
        desti = b[K.VARIANT_DE]["id"]
        # 23/11 (traça): les marques de la variant van amb ella (connexion UK old, instal obsolete, k «after a number»)
        v = {M.TEXT: lema(b), "tipus": b[K.VARIANT_DE].get("tipus", ""), M.REGION: b[K.REGION],
             M.TAGS: list(b[K.TAGS_ENG]), M.REMARK_ENG: b[K.REMARK_ENG] if K.REMARK_ENG not in b[K.NOTES_INTERNES] else "",
             "id": b[K.ID], M.FLEXIONS: b[K.FLEXIONS] or {}}
        if desti in entrada_de:
            variants_de[entrada_de[desti]].append(v)
        elif desti in loc_id:
            variants_de[loc_id[desti]].append(v)
        else:
            variants_orfes.append(b)

    # ── 2. FUSIONAR I ORDENAR LES ACCEPCIONS ──
    entrades = []
    for k, xs in per_entrada.items():
        w, pos, etim = k
        ordre_ia = mu.ordre_acc.get(clau_ia(xs[0]), {}).get("ordre")
        accs, com = mu.accepcions(xs, ordre_ia)
        mu.origen_ordre[com] += 1
        e = {M.PARAULA: w, M.POS: pos, M.ETIM: etim or None, M.HOM: None, M.NUM: None}
        marques_mesurades(e, accs, "capçalera")
        e[M.VARIANTS] = mu.sense_repetir(variants_de.get(k, []) + mu.variants_xml(xs))
        e[M.FLEXIONS] = mu.ajunta_flexions(xs)
        e[M.PRON] = prons.de(w, pos, etim, mu.pronuncia(xs))   # v6: Softcatalà > Wiktionary > IA
        e[M.TO_INFINITIU] = any(b[K.TO_INFINITIU] for b in xs)
        e[M.ACCEPCIONS] = accs
        locs = []
        for (lt, lp), ys in loc_de.get(k, {}).items():
            laccs, _ = mu.accepcions(ys)
            loc = {M.TEXT: lt, M.POS: lp, M.TO_INFINITIU: any(b[K.TO_INFINITIU] for b in ys)}
            marques_mesurades(loc, laccs, "locució")
            loc[M.VARIANTS] = mu.sense_repetir(variants_de.get((k, (lt, lp)), []) + mu.variants_xml(ys))
            loc[M.FLEXIONS] = mu.ajunta_flexions(ys)
            loc[M.ACCEPCIONS] = laccs
            locs.append(loc)
        locs.sort(key=lambda l: E.clau_ordre(l[M.TEXT]))
        n = len(accs)
        for loc in locs:
            n += 1
            loc[M.NUM] = n
        e[M.LOCUCIONS] = locs
        e[M.CONTROL] = {"ordre": com, "clau_ia": clau_ia(xs[0]),
                        "sense_amfitrio": [b[K.ID] for b in xs if b[K.AMFITRIO]]}
        entrades.append(e)

    # conciliació, primer tram (agrupar i fusionar), mesurat
    COLS = ["agrupar en entrades i locucions", "variants a la línia 3", "fusió d'accepcions",
            "accepcions marcades ajuntades (cas 19)", "sense definició ajuntades a la definida", "traduccions repetides", "marques a la capçalera",
            "claus de treball (no passen al muntatge)", "see a la mateixa entrada (rem)", "ghosts",
            "see resolts (amagades)", "capçalera, lupa i usage en una línia"]
    for col in COLS:
        c.moviments[col] = Counter()
    var_final = Counter()
    for e in entrades:
        rows_variants(var_final, e, nomes_blocs=True)
        for l in e[M.LOCUCIONS]:
            rows_variants(var_final, l, nomes_blocs=True)
    mov_var = Counter(var_final)
    mov_var.subtract(foto([b for b in blocs if b[K.VARIANT_DE]]))
    for nom, mov in (("variants a la línia 3", mov_var), ("marques a la capçalera", mov_cap),
                     ("accepcions marcades ajuntades (cas 19)", mu.mov_cas19),
                     ("sense definició ajuntades a la definida", mu.mov_sense_def)):
        c.moviments[nom].update({k: v for k, v in mov.items() if v})
    tall = foto_m(entrades)
    abans = Counter(saldo0)
    for nom in ("variants a la línia 3", "marques a la capçalera", "accepcions marcades ajuntades (cas 19)",
                "sense definició ajuntades a la definida"):
        abans.update(c.moviments[nom])
    AGRUPAR = {"(entrades)", "(locucions)", K.ENG_TEXT, K.POS_ENG, K.ETIM, K.TO_INFINITIU, K.VARIANTS_ENG,
               K.IPA_US, K.IPA_UK,                         # v6: la IPA dels blocs → una per entrada
               "flexions (visibles)", "flexions (només lupa)"}

    def base(k):
        return k[1].split(":", 1)[0]
    c.reparteix(abans, tall, {
        "claus de treball (no passen al muntatge)": lambda k: base(k) in CLAUS_TREBALL,
        "traduccions repetides": lambda k: k[0] in ("claus cat", "subclaus cat", "subclaus cat ocultes"),
        "agrupar en entrades i locucions": lambda k: k[1] in AGRUPAR or base(k) in (K.POS_ENG, K.ETIM,
                                                                                   K.TO_INFINITIU, "flexions"),
        "fusió d'accepcions": lambda k: True})

    def tram(nom):
        nonlocal tall
        nou = foto_m(entrades)
        c.reparteix(tall, nou, {nom: lambda k: True})
        tall = nou

    # ── 2b. SEE A LA MATEIXA ENTRADA AMB LES MATEIXES TRADUCCIONS → S'AJUNTA (rem símbol → rem) ──
    ajuntats_see = []
    for e in entrades:
        per_bloc = {i: a for a in e[M.ACCEPCIONS] for i in a[M.ORIGEN]}
        for a in list(e[M.ACCEPCIONS]):
            t = per_bloc.get(a[M.SEE])
            if t is None or t is a or not ({x[M.TEXT] for x in a[M.TRADUCCIONS]} <= {x[M.TEXT] for x in t[M.TRADUCCIONS]}):
                continue
            t[M.ORIGEN] += a[M.ORIGEN]
            t[M.TAGS] = t[M.TAGS] + [x for x in a[M.TAGS] if x not in t[M.TAGS]]
            for tr in a[M.TRADUCCIONS]:                     # 23/11 (traça): els ids de les <cat> no es perden
                d = next(x for x in t[M.TRADUCCIONS] if x[M.TEXT] == tr[M.TEXT])
                d[M.ORIGEN] += tr[M.ORIGEN]
                for k in (M.USAGE, M.EXEMPLES, M.TAGS):
                    d[k] += [x for x in tr[k] if x not in d[k]]
            mu.trad_fusionades += len(a[M.TRADUCCIONS])
            e[M.ACCEPCIONS].remove(a)
            ajuntats_see.append({"entrada": e[M.PARAULA], "POS": e[M.POS], "ids": " ".join(a[M.ORIGEN])})
            for n_, x in enumerate(e[M.ACCEPCIONS] + e[M.LOCUCIONS], 1):
                x[M.NUM] = n_

    tram("see a la mateixa entrada (rem)")

    # ── 2c. GHOSTS: formes flexionades que són la grafia d'una altra entrada ──
    grafies = defaultdict(list)
    for e in entrades:
        e[M.GHOST] = False
        e[M.SEE] = []
        grafies[e[M.PARAULA]].append(e)
    ghosts_de = defaultdict(list)                      # (forma, POS) → [(entrada, casella)]
    for e in entrades:
        for cas, formes in e[M.FLEXIONS].items():
            for f in formes:
                w = f["forma"]
                if f["desti"] != "visible":            # 1/11: les de la lupa (arcaiques) no fan ghost (book² → bake)
                    continue
                # 18/11 (casos 2-4): els plurals dels determinants fan ghost encara que no hi hagi entrada
                # (these det → see this, plural), com el NOAD
                if w != e[M.PARAULA] and (w in grafies or e[M.POS] == "det") \
                        and (e, cas) not in ghosts_de[(w, e[M.POS])]:
                    ghosts_de[(w, e[M.POS])].append((e, cas))
    ghosts = []
    for (w, pos), objs in ghosts_de.items():
        g = {M.PARAULA: w, M.POS: pos, M.ETIM: None, M.HOM: None, M.NUM: None, M.GHOST: True,
             M.REGION: [], M.REGISTER: [], M.VARIANTS: [], M.FLEXIONS: {}, M.TO_INFINITIU: False,
             M.ACCEPCIONS: [], M.LOCUCIONS: [], M.SEE: [],
             M.CONTROL: {"ghost_de": [(e, cas) for e, cas in objs]}}
        ghosts.append(g)
    entrades += ghosts

    tram("ghosts")

    # ── 3. ORDENAR LES ENTRADES I SUPERÍNDEXS ──
    rang_pos = {p: i for i, p in enumerate(E.ORDRE_POS)}

    def rang_etim(e):
        hom = mu.ordre_hom.get(f"{e[M.PARAULA]}|{'v' if e[M.TO_INFINITIU] else e[M.POS]}", {}).get("ordre")
        et = e[M.ETIM] or ""
        if hom and et in hom:
            return (0, hom.index(et))
        return (1 if et else 2, int(et) if et.isdigit() else 0)

    entrades.sort(key=lambda e: (E.clau_ordre(e[M.PARAULA])[:2], E.clau_ordre(e[M.PARAULA]), e[M.GHOST],
                                 rang_pos.get(e[M.POS], 99), e[M.POS], rang_etim(e)))
    families = defaultdict(list)
    for i, e in enumerate(entrades, 1):
        e[M.NUM] = i
        families[E.clau_ordre(e[M.PARAULA])[:2] + (e[M.PARAULA].lower(),)].append(e)
    n_hom = 0
    for fam in families.values():
        if len(fam) > 1:
            for j, e in enumerate(fam, 1):
                e[M.HOM] = j
            n_hom += len(fam)

    # ── 3b. RESOLDRE ELS SEE (ara que hi ha números i superíndexs) ──
    def ref(e, **extra):
        return {M.TEXT: e[M.PARAULA], M.POS: e[M.POS], M.HOM: e[M.HOM], M.NUM: e[M.NUM], **extra}

    on_es = {}                                         # id d'un bloc → entrada on ha anat a parar
    for e in entrades:
        for a in e[M.ACCEPCIONS]:
            for i in a[M.ORIGEN]:
                on_es[i] = e
        for l in e[M.LOCUCIONS]:
            for a in l[M.ACCEPCIONS]:
                for i in a[M.ORIGEN]:
                    on_es[i] = e
        for v in e[M.VARIANTS]:
            if v["tipus"] != "xml":
                on_es[v["id"]] = e
    n_see_acc, n_see_ent, see_perduts, autoref = 0, 0, [], []
    for e in entrades:
        if e[M.GHOST]:
            per_desti = {}
            for x, cas in e[M.CONTROL].pop("ghost_de"):
                per_desti.setdefault(x[M.NUM], (x, []))[1].append(cas)
            ordre_cas = ["plural", "present", "persona3", "passat", "participi", "gerundi",
                         "comparatiu", "superlatiu", "altres"]
            e[M.SEE] = [ref(x, **{M.CASELLA: sorted(cas, key=lambda c_: ordre_cas.index(c_) if c_ in ordre_cas else 99)})
                        for x, cas in per_desti.values()]
            continue
        for a in e[M.ACCEPCIONS] + [a for l in e[M.LOCUCIONS] for a in l[M.ACCEPCIONS]]:
            if not a[M.SEE]:
                continue
            desti = on_es.get(a[M.SEE])
            if desti is None:
                see_perduts.append({"entrada": e[M.PARAULA], "POS": e[M.POS], "desti": a[M.SEE]})
                a[M.SEE] = None
                continue
            if desti is e:
                autoref.append({"entrada": e[M.PARAULA], "POS": e[M.POS], "num": a[M.NUM]})
            a[M.SEE] = ref(desti)
            a[M.CONTROL] = {"traduccions_amagades": a[M.TRADUCCIONS]}
            a[M.TRADUCCIONS] = []
            n_see_acc += 1
        accs = e[M.ACCEPCIONS]
        if accs and all(a[M.SEE] for a in accs) and len({a[M.SEE][M.NUM] for a in accs}) == 1:
            e[M.SEE] = [accs[0][M.SEE]]
            e[M.CONTROL]["accepcions_amagades"] = accs
            e[M.ACCEPCIONS] = []
            for n_, l in enumerate(e[M.LOCUCIONS], 1):
                l[M.NUM] = n_
            n_see_ent += 1

    tram("see resolts (amagades)")

    # ── 3c. CAPÇALERA, LUPA I USAGE (part 3) ──
    # 18/11: també els det i els pron (this, pl. these)
    ORDRE_CAS = {"n": ["plural"], "det": ["plural"], "pron": ["plural"], "pl_n": [],
                 "v": ["present", "persona3", "passat", "participi", "gerundi"],
                 "adj": ["comparatiu", "superlatiu"], "adv": ["comparatiu", "superlatiu"]}

    def visibles(fl, cas):
        return [f["forma"] for f in fl.get(cas, []) if f["desti"] == "visible"]

    def flex_head(e):
        fl, pos = e[M.FLEXIONS], e[M.POS]
        grups = []
        for cas in ORDRE_CAS.get(pos, []):
            g = visibles(fl, cas)
            if cas == "participi" and g == visibles(fl, "passat"):
                continue
            if g:
                grups.append(g)
        resta = ""
        mots = e[M.PARAULA].split(" ")
        if pos == "v" and len(mots) > 1 and grups:
            r = " " + " ".join(mots[1:])
            if all(f.endswith(r) and " " not in f[:-len(r)] for g in grups for f in g):
                resta = r.strip()
                grups = [[f[:-len(r)] for f in g] for g in grups]
        return {M.GRUPS: grups, M.RESTA: resta} if grups else None

    def sense_article(t):
        m = re.match(r"^(the|a|an) (.+)$", t, re.I)
        return [t, m.group(2)] if m else [t]

    def totes_formes(fl):
        return [f["forma"] for formes in fl.values() for f in formes]

    def afegeix(llista, xs):
        for x in xs:
            if x and x not in llista:
                llista.append(x)

    def usage_una_linia(a):
        ts = a[M.TRADUCCIONS]
        if len(ts) < 2 or not all(t[M.USAGE] for t in ts):
            return False
        if any(u.get("cat") for t in ts for u in t[M.USAGE]):
            return False
        if len({json.dumps([u["eng"] for u in t[M.USAGE]]) for t in ts}) != 1:
            return False
        a[M.USAGE] = ts[0][M.USAGE]
        for t in ts:
            t[M.USAGE] = []
        return True

    n_flex_head, n_resta, n_usage1 = 0, 0, 0
    for e in entrades:
        if e[M.GHOST]:
            e[M.FLEX_HEAD] = None
            e[M.IDX] = {M.ORTH: [e[M.PARAULA]], M.IFORM: []}
            continue
        fh = flex_head(e)
        e[M.FLEX_HEAD] = fh
        n_flex_head += bool(fh)
        n_resta += bool(fh and fh[M.RESTA])
        orth, iform = [], []
        afegeix(orth, sense_article(e[M.PARAULA]))
        if e[M.TO_INFINITIU]:
            afegeix(orth, ["to " + e[M.PARAULA]])
        for v in e[M.VARIANTS]:
            afegeix(orth, sense_article(v[M.TEXT]))
            afegeix(iform, totes_formes(v.get(M.FLEXIONS) or {}))
        afegeix(iform, totes_formes(e[M.FLEXIONS]))
        for l in e[M.LOCUCIONS]:
            afegeix(orth, sense_article(l[M.TEXT]))
            if l[M.POS] == "v" or l[M.TO_INFINITIU]:
                afegeix(orth, ["to " + l[M.TEXT]])
            for v in l[M.VARIANTS]:
                afegeix(orth, sense_article(v[M.TEXT]))
                afegeix(iform, totes_formes(v.get(M.FLEXIONS) or {}))
            afegeix(iform, totes_formes(l[M.FLEXIONS]))
            l[M.CONTROL] = {"flexions": l.pop(M.FLEXIONS)}
            for a in l[M.ACCEPCIONS]:
                n_usage1 += usage_una_linia(a)
        e[M.IDX] = {M.ORTH: orth, M.IFORM: [x for x in iform if x not in orth]}
        e[M.CONTROL]["flexions"] = e.pop(M.FLEXIONS)
        for v in e[M.VARIANTS] + [v for l in e[M.LOCUCIONS] for v in l[M.VARIANTS]]:
            v[M.CONTROL] = {"flexions": v.pop(M.FLEXIONS, {})}
        for a in e[M.ACCEPCIONS]:
            n_usage1 += usage_una_linia(a)
        for a in e[M.ACCEPCIONS] + [a for l in e[M.LOCUCIONS] for a in l[M.ACCEPCIONS]]:
            a.setdefault(M.USAGE, [])
    for e in entrades:
        if e[M.GHOST]:
            e.pop(M.FLEXIONS, None)

    tram("capçalera, lupa i usage en una línia")
    c.final_de(tall)
    for col in [k for k, v in c.moviments.items() if not v]:
        del c.moviments[col]

    # ── 3d. TRAÇA PER IDENTIFICADOR (19/11): cada valor de cada bloc i de cada <cat> ha d'arribar al final ──
    traca = traca_ids(blocs, entrades, ajuntats_see)

    # ── 4. CONTROL ──
    def totes_accs(e):
        return e[M.ACCEPCIONS] + e[M.CONTROL].get("accepcions_amagades", [])

    def trads(a):
        return len(a[M.TRADUCCIONS]) + len(a.get(M.CONTROL, {}).get("traduccions_amagades", []))

    vists = Counter()
    for e in entrades:
        for a in totes_accs(e):
            vists.update(a[M.ORIGEN])
        for l in e[M.LOCUCIONS]:
            for a in l[M.ACCEPCIONS]:
                vists.update(a[M.ORIGEN])
        for v in e[M.VARIANTS] + [v for l in e[M.LOCUCIONS] for v in l[M.VARIANTS]]:
            if v["tipus"] != "xml":
                vists[v["id"]] += 1
                vists.update(v.get("altres_ids", []))
    n_acc = sum(len(e[M.ACCEPCIONS]) for e in entrades)
    n_loc = sum(len(e[M.LOCUCIONS]) for e in entrades)
    n_trad = sum(trads(a) for e in entrades for a in totes_accs(e)) + \
        sum(trads(a) for e in entrades for l in e[M.LOCUCIONS] for a in l[M.ACCEPCIONS])
    cats_variants = sum(len(b[K.CATS]) for b in blocs if b[K.VARIANT_DE])
    c.resum("blocs del pas 12, cadascun en un sol lloc", len(blocs), sum(1 for v in vists.values() if v == 1),
            "accepció, locució o variant")
    c.resum("blocs que surten dues vegades", 0, sum(1 for v in vists.values() if v > 1))
    c.resum("traduccions: les del pas 12 = les que hi són (també les amagades pels see) + fusionades + les de les variants", n_cats,
            n_trad + mu.trad_fusionades + mu.trad_marcades + mu.trad_sense_def + cats_variants,
            "les variants comparteixen les traduccions del lema")
    c.resum("variants sense lema", 0, len(variants_orfes))
    c.resum("locucions sense amfitrió (van com a entrada pròpia)", 0, len(sense_amfitrio))
    c.resum("capçaleres amb flexions (línia 2)", None, n_flex_head, f"{n_resta} verbs de diverses paraules amb la resta un sol cop")
    c.resum("entrades amb formes visibles de la línia 2 que no la tenen", 0,
            sum(1 for e in entrades if not e[M.GHOST] and not e[M.FLEX_HEAD]
                and any(f["desti"] == "visible" for cas in ORDRE_CAS.get(e[M.POS], [])
                        for f in e[M.CONTROL]["flexions"].get(cas, []))))
    c.resum("accepcions amb l'usage en una línia", None, n_usage1)
    c.resum("formes a la lupa (iform)", None, sum(len(e[M.IDX][M.IFORM]) for e in entrades))
    c.resum("textos a la lupa (orth)", None, sum(len(e[M.IDX][M.ORTH]) for e in entrades))
    c.resum("see que no troben el destí", 0, len(see_perduts))
    c.resum("entrades", None, len(entrades), f"{len(ghosts)} ghosts")
    c.resum("accepcions que remeten (see)", None, n_see_acc)
    c.resum("entrades que remeten senceres (només see)", None, n_see_ent)
    c.resum("see a la mateixa entrada ajuntats (rem)", None, len(ajuntats_see))
    c.resum("see a la mateixa entrada que queden", None, len(autoref))
    c.resum("  amb superíndex", None, n_hom)
    c.resum("accepcions (després de fusionar)", None, n_acc, f"{mu.fusions} blocs fusionats")
    c.resum("locucions dins d'una entrada", None, n_loc)
    c.resum("variants a la línia 3", None, sum(len(e[M.VARIANTS]) for e in entrades))
    c.resum("traduccions repetides fusionades", None, mu.trad_fusionades)
    c.resum("accepcions reordenades per registre", None, mu.reord_registre)
    for k, v in sorted(prons.origen.items()):
        c.resum(f"pronúncia: {k}", None, v)
    c.full("pronuncia homografs", ["entrada", "POS", "etim", "abans", "ara"],
           [{**f, "abans": json.dumps(f["abans"], ensure_ascii=False), "ara": json.dumps(f["ara"], ensure_ascii=False)}
            for f in prons.files])
    c.resum("accepcions marcades ajuntades a la general (cas 19, es queda la marca)", None, len(mu.marcades),
            f"{mu.trad_marcades} traduccions")
    c.resum("accepcions sense definició ajuntades a la definida (28/11)", None, len(mu.sense_def),
            f"{mu.trad_sense_def} traduccions · full 'sense definició ajuntades'")
    c.full("sense definició ajuntades", ["entrada", "POS", "traduccions", "definicio", "ids"],
           [{"entrada": mu.per_id[g[M.ORIGEN][0]][K.ENG_TEXT], "POS": mu.per_id[g[M.ORIGEN][0]][K.POS_ENG],
             "traduccions": "; ".join(t[M.TEXT] for t in a[M.TRADUCCIONS]),
             "definicio": (g[M.DEF_ENG] or g[M.DEF_CAT])[:120], "ids": " ".join(a[M.ORIGEN])} for a, g in mu.sense_def])
    for k_, v_ in sorted(mu.origen_ordre.items()):
        c.resum(f"ordre de les accepcions: {k_}", None, v_)
    c.resum("entrades amb region a la capçalera", None, sum(1 for e in entrades if e[M.REGION]))
    c.resum("entrades amb region en alguna accepció", None,
            sum(1 for e in entrades if any(a[M.REGION] for a in e[M.ACCEPCIONS])))

    def txt_see(r):
        return f"→ see {r[M.TEXT]}{'' if r[M.HOM] is None else r[M.HOM]} ({r[M.POS]})" + \
            (f" [{', '.join(r[M.CASELLA])}]" if r.get(M.CASELLA) else "")

    def resum_trads(a):
        if a[M.SEE]:
            return txt_see(a[M.SEE])
        return "; ".join(t[M.TEXT] for t in a[M.TRADUCCIONS])[:120]

    def primera(e):
        if e[M.SEE]:
            return " · ".join(txt_see(r) for r in e[M.SEE])
        return resum_trads(e[M.ACCEPCIONS][0]) if e[M.ACCEPCIONS] else ""

    def marques(a):
        m = [" ".join(a[M.REGION]), " ".join(a[M.REGISTER]), " ".join(a[M.AREA]), a[M.GRAMMAR],
             " ".join(a[M.TAGS]), "see" if a[M.SEE] else ""]
        return " · ".join(x for x in m if x)

    files = []
    for w, p in MOSTRA:
        for e in entrades:
            if e[M.PARAULA] == w and e[M.POS] == p:
                cap = f"{w}{'' if e[M.HOM] is None else ' ' + str(e[M.HOM])} {p}" + \
                      (f" {' '.join(e[M.REGION] + e[M.REGISTER])}" if e[M.REGION] or e[M.REGISTER] else "")
                fh = e[M.FLEX_HEAD]
                txt_fh = "" if not fh else "(" + "; ".join(" / ".join(g) for g in fh[M.GRUPS]) + \
                    (f" + {fh[M.RESTA]}" if fh[M.RESTA] else "") + ")"
                files.append({"entrada": cap, "etim": e[M.ETIM] or "", "ordre": e[M.CONTROL].get("ordre", "ghost"),
                              "num": "", "marques": txt_fh, "traduccions": "",
                              "variants": " · ".join((" ".join(v[M.REGION]) + ": " if v[M.REGION] else "") + v[M.TEXT]
                                                     for v in e[M.VARIANTS]),
                              "lupa": ", ".join(e[M.IDX][M.IFORM])[:200]})
                if e[M.SEE]:
                    files.append({"entrada": "", "num": "", "marques": "", "traduccions": primera(e)})
                for a in e[M.ACCEPCIONS]:
                    files.append({"entrada": "", "num": a[M.NUM], "marques": marques(a),
                                  "traduccions": resum_trads(a)})
                for l in e[M.LOCUCIONS][:8]:
                    files.append({"entrada": "", "num": l[M.NUM], "marques": "locució",
                                  "traduccions": l[M.TEXT] + " — " + resum_trads(l[M.ACCEPCIONS][0])})
                if len(e[M.LOCUCIONS]) > 8:
                    files.append({"entrada": "", "num": "…", "marques": f"{len(e[M.LOCUCIONS])} locucions"})
                files.append({})
    c.full("mostra", ["entrada", "etim", "ordre", "num", "marques", "traduccions", "variants", "lupa"], files)

    fams = []
    for fam in families.values():
        if len(fam) > 1 and any(e[M.PARAULA] in {w for w, _ in MOSTRA} or len({x[M.PARAULA] for x in fam}) > 1
                                for e in fam):
            for e in fam:
                fams.append({"num": e[M.NUM], "entrada": e[M.PARAULA], "hom": e[M.HOM], "POS": e[M.POS],
                             "etim": e[M.ETIM] or "", "primera accepció": primera(e)[:60]})
    c.full("homografs (mostra)", ["num", "entrada", "hom", "POS", "etim", "primera accepció"], fams[:3000])
    regio = [{"entrada": e[M.PARAULA], "POS": e[M.POS], "num": a[M.NUM], "region": " ".join(a[M.REGION]),
              "register": " ".join(a[M.REGISTER]), "traduccions": resum_trads(a)[:60]}
             for e in entrades if any(a[M.REGION] or a[M.REGISTER] for a in e[M.ACCEPCIONS])
             for a in e[M.ACCEPCIONS]]
    c.full("region a l'accepcio", ["entrada", "POS", "num", "region", "register", "traduccions"], regio)
    mirar = [{"entrada": e[M.PARAULA], "POS": e[M.POS], "motiu": "comença per «not to»"}
             for e in entrades if e[M.PARAULA].startswith("not to ")]
    mirar += [{"entrada": b[K.ENG_TEXT], "POS": b[K.POS_ENG], "motiu": "no_lemma (descripció, no és un lema)",
               "amfitrio": b[K.AMFITRIO_CLAU]} for b in blocs if b[K.NO_LEMMA_ENG]]
    mirar += [{"entrada": b[K.ENG_TEXT], "POS": b[K.POS_ENG], "motiu": "variant sense lema"} for b in variants_orfes]
    c.full("ordre per registre", ["entrada", "registre anglès", "abans", "ara"], mu.reord_exemples)
    c.full("a mirar", ["entrada", "POS", "motiu", "amfitrio"], mirar)
    c.full("ghosts", ["num", "entrada", "hom", "POS", "remet a", "entrades de la grafia"],
           [{"num": e[M.NUM], "entrada": e[M.PARAULA], "hom": e[M.HOM], "POS": e[M.POS], "remet a": primera(e),
             "entrades de la grafia": ", ".join(f"{x[M.POS]}{'' if x[M.HOM] is None else x[M.HOM]}"
                                                for x in grafies[e[M.PARAULA]])}
            for e in entrades if e[M.GHOST]])
    c.full("see", ["num", "entrada", "hom", "POS", "com", "remet a"],
           [{"num": e[M.NUM], "entrada": e[M.PARAULA], "hom": e[M.HOM], "POS": e[M.POS],
             "com": "entrada sencera" if e[M.SEE] else f"accepció {a[M.NUM]}",
             "remet a": txt_see(e[M.SEE][0] if e[M.SEE] else a[M.SEE])}
            for e in entrades if not e[M.GHOST]
            for a in (e[M.CONTROL]["accepcions_amagades"][:1] if e[M.SEE] else [a for a in e[M.ACCEPCIONS] if a[M.SEE]])])
    c.full("see a la mateixa entrada", ["entrada", "POS", "num", "ids"], ajuntats_see + autoref)
    c.full("see sense desti", ["entrada", "POS", "desti"], see_perduts)
    no_arriben = [f for f in traca if not f["previst"]]
    c.resum("traça: valors de l'XML que no arriben al final (sense motiu previst)", 0, len(no_arriben),
            "full 'traça'")
    for mot, n_ in Counter(f["previst"] for f in traca if f["previst"]).most_common():
        c.resum(f"traça: no arriben, previst — {mot}", None, n_)
    c.full("traça", ["id", "entrada", "POS", "clau", "valor", "previst"], traca)
    c.full("marcades ajuntades (cas 19)", ["entrada", "POS", "marca", "traduccions", "ids"],
           [{"entrada": mu.per_id[a[M.ORIGEN][0]][K.ENG_TEXT], "POS": mu.per_id[a[M.ORIGEN][0]][K.POS_ENG],
             "marca": " ".join(a[M.REGION] + a[M.REGISTER]), "traduccions": "; ".join(t[M.TEXT] for t in a[M.TRADUCCIONS]),
             "ids": " ".join(a[M.ORIGEN])} for a in mu.marcades])

    with open(SORTIDA, "w", encoding="utf-8") as f:
        json.dump(entrades, f, ensure_ascii=False, separators=(",", ":"))
    ruta_c = c.desa()
    print(f"{len(entrades)} entrades · {n_acc} accepcions · {n_loc} locucions → {SORTIDA}")
    print("  ordre: " + " · ".join(f"{k}: {v}" for k, v in sorted(mu.origen_ordre.items())))
    print("  pronúncia: " + " · ".join(f"{k}: {v}" for k, v in sorted(prons.origen.items())))
    print(f"Control: {ruta_c}  ·  {'TOT QUADRA' if c.tot_quadra() else 'HI HA DIFERÈNCIES: mira el full resum'}")


if __name__ == "__main__":
    main()
