"""
esquema.py — el mòdul de l'esquema de la v5 (esborrany 1, 28/10/2026)
═══════════════════════════════════════════════════════════════════════════════
L'ÚNIC lloc on es defineixen:
  - la taula dels 31 fitxers
  - els codis de POS (banda anglesa i catalana) i de grammar
  - el nom de cada clau a cada nivell, qui l'escriu i si es mostra
  - les llistes fixes (modals, verbs lleugers, regions, registres, tags)
  - l'ordre de POS i la funció d'ordenació alfabètica (clau_ordre)

Norma: cap script no escriu un nom de clau entre cometes. Fa servir les
constants d'aquí (K.ENG_TEXT, K.POS_ENG...). Una clau que no és aquí dona
error (vegeu `comprova_fila`), no `None`.

Les claus que venen de l'XML les escriu el pas 01. La resta, el pas que
diu la columna `pas` de CLAUS_*.
"""
from __future__ import annotations

import re
import unicodedata

VERSIO_ESQUEMA = "2026-10-28.1"
COMMIT_SOFTCATALA = "1fd6ef2"          # 07/12/2026, la base de la v6 (la v5: 2e3ea9f, 18/07/2026)

# ─────────────────────────────────────────────────────────────────────────────
# 1. Els fitxers (taula fixa de la v4; el número entra a tots els ids)
#    v6 (19/12): adjectives-1.xml ja no hi és (la seva única entrada, repayable, és a
#    adjectives-0.xml); es treu de la taula però els altres números no canvien.
# ─────────────────────────────────────────────────────────────────────────────
FITXERS = {
    1: "adjectives-0.xml", 3: "adjectives-to-check-3.xml",
    4: "adverbs.xml", 5: "affixes.xml", 6: "conjunctions.xml", 7: "determiners.xml",
    8: "expressions.xml", 9: "interjections.xml", 10: "nouns-0.xml", 11: "nouns-1.xml",
    12: "nouns-2.xml", 13: "nouns-3.xml", 14: "nouns-4.xml", 15: "nouns-common-1.xml",
    16: "nouns-common-2.xml", 17: "nouns-dacco.xml", 18: "nouns-groups.xml",
    19: "nouns-scientific-names.xml", 20: "nouns-termcat.xml", 21: "nouns-to-check.xml",
    22: "numerals.xml", 23: "prepositions.xml", 24: "pronouns.xml", 25: "proper-nouns.xml",
    26: "rest.xml", 27: "sentences-termcat.xml", 28: "verbs-common-1.xml",
    29: "verbs-common-2.xml", 30: "verbs-done.xml", 31: "verbs-notcommon.xml",
}
NUM_FITXER = {nom: n for n, nom in FITXERS.items()}


# ─────────────────────────────────────────────────────────────────────────────
# 2. Identificadors
#    <e>      fitxer_e            15_2221
#    <eng>    fitxer_e_eng        15_2221_2
#    <cat>    fitxer_e_eng_cN     15_2221_2_c3
#    femenina fitxer_e_eng + fN   15_2221_2f1   (pas 04)
# ─────────────────────────────────────────────────────────────────────────────
def id_e(fitxer_num: int, e_num: int) -> str:
    return f"{fitxer_num}_{e_num}"

def id_eng(fitxer_num: int, e_num: int, eng_num: int) -> str:
    return f"{fitxer_num}_{e_num}_{eng_num}"

def id_cat(id_de_l_eng: str, cat_num: int) -> str:
    return f"{id_de_l_eng}_c{cat_num}"

def id_femenina(id_original: str, n: int) -> str:
    return f"{id_original}f{n}"

RE_ID_ENG = re.compile(r"^\d{1,2}_\d+_\d+(f\d+)?$")


# ─────────────────────────────────────────────────────────────────────────────
# 3. Codis de POS i de grammar (tal com són a la v5)
#    ATENCIÓ: a la banda anglesa la v5 diu pl_n i prop_n (la v4 deia n_p i np).
#    A la banda catalana, np vol dir nom propi.
# ─────────────────────────────────────────────────────────────────────────────
POS_ENG = {"n", "adj", "v", "adv", "expr", "pl_n", "num", "prep", "ij", "pron",
           "prop_n", "conj", "det", "sfx", "pfx", "prefix"}
# (n_p: 1 cas a la v5, al registre → pl_n. pfx/prefix/sfx: s'unifiquen, registre D02)
POS_ENG_VELLS = {"n_p": "pl_n", "np": "prop_n"}   # només per llegir coses de la v4

POS_CAT = {"m", "f", "mf", "mp", "fp", "mfp", "adj", "v", "adv", "expr", "num",
           "prep", "ij", "pron", "conj", "det", "np", "np_m", "np_f", "np_mp",
           "pfx", "sfx", "prefix"}

GRAMMAR_ENG = {"tr", "intr", "ditr", "tr_ref", "aux", "ref", "cop"}
GRAMMAR_CAT = {"tr", "intr", "intr_pron", "tr_pron", "pron", "aux", "cop", "cop_pron"}

# Ordre de POS per als superíndexs (decidit 28/10: POS primer, etim dins del POS)
ORDRE_POS = ["n", "pl_n", "prop_n", "v", "adj", "adv", "pron", "det", "prep",
             "conj", "ij", "num", "expr", "prefix", "sfx"]

# Ordre de les accepcions dels verbs pel règim (taula de la v4, 03_calcular_pesos)
RANG_GRAMMAR = {"aux": 0, "cop": 1, "tr": 2, "": 2, "ditr": 3,
                "intr": 4, "ref": 5, "tr_ref": 6}


# ─────────────────────────────────────────────────────────────────────────────
# 4. Llistes fixes
# ─────────────────────────────────────────────────────────────────────────────
MODALS_PURS = {"can", "could", "may", "might", "must", "must not", "shall",
               "should", "will", "would",
               "used to"}                           # els únics verbs sense "to" (used to: semimodal, v6 20/12)

VERBS_LLEUGERS = {"be", "have", "get", "give", "go", "come", "keep", "make",
                  "put", "take", "do", "let", "set"}  # regla de l'amfitrió (pas 12)

REGIONS = {"UK", "US", "AU", "IN", "CA"}              # tags → region (pas 08)
REGISTRES = {"slang"}                                 # tags → register (pas 08)

# Notes internes de Softcatalà (pas 03): no es mostren al Kindle (D13)
CAMPS_NOTA_INTERNA = ["comment_eng", "comment_cat", "remark", "remark_eng", "remark_cat"]
PATRONS_NOTA_INTERNA = [r"^\s*TODO\b", r"^\s*revisar\b", r"^[^.]{0,40}\?\s*$"]

# Separadors dels atributs amb més d'una forma (pas 03)
SEPARADORS = {
    "feminine_eng": r"\s+or\s+|\s*[,;]\s*",
    "plural_eng":   r"\s+or\s+|\s*[,;]\s*",
    "feminine_cat": r"\s+o\s+|\s*[,;]\s*",
    "plural_cat":   r"\s+o\s+|\s*[,;]\s*",
    "variants_eng": r"\s*;\s*",
    "variants_cat": r"\s*;\s*",
    "inflection_eng": r"\s*;\s*",
}
CAMPS_ESPAIS = ["area", "tags_eng", "tags_cat"]       # llistes separades per espais

TAGS_FORMA_CURTA = {"abbreviation", "acronym", "initialism", "clipping",
                    "symbol", "contraction"}          # pas 07 (Roman: numerals)

# Pesos de les accepcions (taula de la v4; P_total ascendent = la general primer)
PESOS = {
    "area": 1000, "def_eng": 250, "def_cat": 250,
    "remark_eng": 50, "sinonim_eng": 50, "comment_eng": 50,
    "attributive": 5000,
}
TAGS_PES_ALT = {"old", "rare", "obsolete", "archaic", "dialectal", "unusual",
                "nonstandard", "argot", "vulgar", "pejorative", "derogatory",
                "offensive", "disparaging", "euphemism", "childish"}   # 10
TAGS_PES_MIG = {"figurative", "French", "Latin", "Italian", "Spanish", "German",
                "Japanese", "Korean", "abbreviation", "symbol", "initialism",
                "acronym", "clipping", "contraction", "trademark"}     # 5
PES_TAG_ALT, PES_TAG_MIG = 10, 5


# ─────────────────────────────────────────────────────────────────────────────
# 5. Les claus
#    Cada clau: (nom, nivell, pas que l'escriu, es_mostra, descripcio)
#    nivell: "eng" (el bloc, després del pas 02) · "cat" (cada traducció)
#    Els atributs de l'<e> es copien al bloc al pas 02 i hi conserven el nom.
# ─────────────────────────────────────────────────────────────────────────────
class K:
    # ── identitat i procedència (pas 01) ──
    ID = "id"                       # fitxer_e_eng (o …fN)
    ID_E = "id_e"                   # fitxer_e
    FITXER = "fitxer"               # nom de l'XML
    FITXER_NUM = "fitxer_num"
    LINIA = "linia"                 # línia de l'<eng> a l'XML corregit
    LINIA_E = "linia_e"             # línia de l'<e>
    E_NUM = "e_num"
    ENG_NUM = "eng_num"
    # ── atributs de l'<e> (pas 01; baixen al bloc al pas 02) ──
    AREA = "area"                   # pas 01: text tal qual; pas 03: llista (espais; _ = espai dins un valor)
    DEF_ENG = "def_eng"             # definició anglesa de l'<e>
    DEF_CAT = "def_cat"             # definició catalana de l'<e>
    REMARK = "remark"               # remark de l'<e> (≠ remark_eng)
    SCIENTIFIC_NAME = "scientific_name"
    OLDAREA = "oldarea"             # no es mostra
    TYPE = "type"
    DONE = "done"
    SRC = "src"                     # sempre buit; es copia i no es fa servir
    EXEMPLES_E = "exemples_e"       # llista {sent_eng, sent_cat, linia} (es reparteixen al pas 06)
    SENT_ENG = "sent_eng"
    SENT_CAT = "sent_cat"
    # ── atributs de l'<eng> (pas 01) ──
    ENG_TEXT = "eng_text"
    POS_ENG = "POS_eng"
    GRAMMAR_ENG = "grammar_eng"
    TAGS_ENG = "tags_eng"           # pas 01: text tal qual; pas 03: llista
    AFTER_ENG = "after_eng"
    BEFORE_ENG = "before_eng"
    FEMININE_ENG = "feminine_eng"   # llista des del pas 03
    PLURAL_ENG = "plural_eng"       # llista des del pas 03
    REMARK_ENG = "remark_eng"
    PRIMARY_ENG = "primary_eng"     # no en fem cas
    SINONIM_ENG = "sinonim_eng"     # l'atribut def de l'<eng>
    COMMENT_ENG = "comment_eng"
    VARIANTS_ENG = "variants_eng"   # llista des del pas 03
    NO_LEMMA_ENG = "no_lemma_eng"
    INFLECTION_ENG = "inflection_eng"  # llista des del pas 03
    PRIORITY_ENG = "priority_eng"
    IPA_UK = "ipa_uk"               # v6: la pronúncia britànica de Softcatalà, tal qual
    IPA_US = "ipa_us"               # v6: la pronúncia americana de Softcatalà, tal qual
    IPA_MANUAL = "ipa_manual"       # v6: «yes» si Softcatalà l'ha posada a mà (lead, wind…)
    CATS = "cats"                   # llista de traduccions (pas 01: les de l'<e>; pas 02: còpia a cada bloc)
    ENGS = "engs"                   # només al pas 01: els <eng> de l'<e>
    ALTRES_ATRIBUTS = "altres_atributs"   # atributs de l'XML que l'esquema no coneix (no es perd res)
    ALTRES_ATRIBUTS_E = "altres_atributs_e"  # els de l'<e>, quan baixen al bloc (pas 02)
    # ── atributs de la <cat> (pas 01) ──
    ID_CAT = "id_cat"
    CAT_NUM = "cat_num"
    CAT_TEXT = "cat_text"
    POS_CAT = "POS_cat"
    FEMININE_CAT = "feminine_cat"   # llista des del pas 03
    PLURAL_CAT = "plural_cat"
    GRAMMAR_CAT = "grammar_cat"
    AFTER_CAT = "after_cat"
    BEFORE_CAT = "before_cat"
    TAGS_CAT = "tags_cat"           # pas 01: text tal qual; pas 03: llista
    REMARK_CAT = "remark_cat"
    PRIMARY_CAT = "primary_cat"     # ordena (primera); no es mostra
    SINONIM_CAT = "sinonim_cat"
    COMMENT_CAT = "comment_cat"
    VARIANTS_CAT = "variants_cat"
    NO_LEMMA_CAT = "no_lemma_cat"
    PRIORITY_CAT = "priority_cat"    # 1 cas a la v5
    # ── claus del pipeline ──
    GRAMMAR_ENG_ORIGEN = "grammar_eng_origen"   # 03: "xml" | "defecte"
    NOTES_INTERNES = "notes_internes"           # 03: noms dels camps que són nota interna
    DERIVA_DE = "deriva_de"                     # 04: id de la masculina
    USAGE = "usage"                             # 05 (a la cat): llista {eng, cat}
    EXEMPLES = "exemples"                       # 06 (a la cat): llista {eng, cat, origen}
    SEE = "see"                                 # 07: id de la fila de destí
    SEE_ORIGEN = "see_origen"                   # 07: "forma_curta"; 08: "regio" …
    REGION = "region"                           # 08: llista
    REGISTER = "register"                       # 08: llista
    VARIANT_DE = "variant_de"                   # 08/09: {id, tipus: "regio"|"numeral", nota, altres_ids}
                                                #   altres_ids (09): els altres lemes (escala curta/llarga)
    ETIM = "etim"                               # 10: número d'etim del kaikki o None
    ETIM_ORIGEN = "etim_origen"                 # 10: "v4" | "encaix" | "ia" | "cap"
    FLEXIONS = "flexions"                       # 11: {casella: [{forma, origen, desti, marca}]}
    FLEXIONS_NOTA = "flexions_nota"             # 11: com s'han trobat (etim, cas B, compost…)
    TO_INFINITIU = "to_infinitiu"               # 11: expr que comença amb el «to» d'un verb (to rain cats and dogs)
    AMFITRIO = "amfitrio"                       # 12: id d'un bloc de l'entrada amfitriona, o None
    AMFITRIO_CLAU = "amfitrio_clau"             # 12: la clau de l'entrada amfitriona: "grafia|POS|etim"
    AMFITRIO_NOTA = "amfitrio_nota"             # 12: com s'ha triat
    AMFITRIO_ORIGEN = "amfitrio_origen"         # 12: "mai" | "v4" | "frasal" | "plena" | "ia" | "residual"



class M:
    """Claus del JSON del muntatge (pas 13): entrades, accepcions, traduccions, locucions."""
    # ── entrada ──
    PARAULA = "paraula"             # el lema (els verbs sense «to»)
    POS = "pos"
    ETIM = "etim"
    HOM = "hom"                     # superíndex (None si la grafia només té una entrada)
    NUM = "num"                     # posició al diccionari (dic_entry_num) / número de l'accepció
    REGION = "region"               # a la capçalera si totes les accepcions la porten; si no, a l'accepció
    REGISTER = "register"
    VARIANTS = "variants"           # [{text, tipus ("regio"|"numeral"|"xml"), region, id, flexions}]
    FLEXIONS = "flexions"           # les del pas 11, ajuntades: {casella: [{forma, origen, desti, marca}]}
    ACCEPCIONS = "accepcions"
    LOCUCIONS = "locucions"
    CONTROL = "_control"            # claus de treball; el generador no les llegeix
    GHOST = "ghost"                 # entrada de remissió d'una forma flexionada (abandoned² v → see abandon)
    FLEX_HEAD = "flex_head"         # línia 2: {"grups": [[formes]…], "resta": ""} (passat = participi una vegada;
                                    #   verbs de diverses paraules: «am / is / are; … + in cahoots with»)
    GRUPS = "grups"
    RESTA = "resta"
    IDX = "idx"                     # la lupa: {"orth": […], "iform": […]}
    ORTH = "orth"
    IFORM = "iform"
    PRON = "pron"                   # v6: pronúncia de la capçalera, ja simplificada: {"us": "…", "uk": "…"} o None
    CASELLA = "casella"             # al see d'un ghost: quines formes són (["passat", "participi"])
    # ── accepció (i locució) ──
    ORIGEN = "origen"               # ids dels blocs (o de les <cat>) d'on ve
    TEXT = "text"                   # locució / traducció
    DEF_ENG = "def_eng"
    DEF_CAT = "def_cat"
    SCIENTIFIC_NAME = "scientific_name"
    AREA = "area"
    REMARK = "remark"
    REMARK_ENG = "remark_eng"
    COMMENT_ENG = "comment_eng"
    SINONIM_ENG = "sinonim_eng"
    GRAMMAR = "grammar"
    GRAMMAR_ORIGEN = "grammar_origen"
    TAGS = "tags"
    ATTRIBUTIVE = "attributive"
    SEE = "see"                     # accepció: {text, pos, hom, num}; entrada i ghost: llista d'aquests objectes
    NOTES_INTERNES = "notes_internes"
    TRADUCCIONS = "traduccions"
    TO_INFINITIU = "to_infinitiu"
    # ── traducció ──
    FEMININE = "feminine"
    PLURAL = "plural"
    COMMENT = "comment"
    SINONIM = "sinonim"
    PRIMARY = "primary"
    PRIORITY = "priority"
    NO_LEMMA = "no_lemma"
    USAGE = "usage"
    EXEMPLES = "exemples"


CLAUS_E_A_BLOC = [K.ID_E, K.FITXER, K.FITXER_NUM, K.E_NUM, K.LINIA_E,
                  K.AREA, K.DEF_ENG, K.DEF_CAT, K.REMARK, K.SCIENTIFIC_NAME,
                  K.OLDAREA, K.TYPE, K.DONE, K.SRC]

# atribut de l'XML → clau (pas 01). El text de l'element: eng_text / cat_text.
ATRIBUTS_E = {"area": K.AREA, "def_eng": K.DEF_ENG, "def_cat": K.DEF_CAT,
              "remark": K.REMARK, "scientific_name": K.SCIENTIFIC_NAME,
              "oldarea": K.OLDAREA, "type": K.TYPE, "done": K.DONE, "src": K.SRC}
ATRIBUTS_ENG = {"class": K.POS_ENG, "grammar": K.GRAMMAR_ENG, "tags": K.TAGS_ENG,
                "after": K.AFTER_ENG, "before": K.BEFORE_ENG,
                "feminine": K.FEMININE_ENG, "plural": K.PLURAL_ENG,
                "remark": K.REMARK_ENG, "primary": K.PRIMARY_ENG,
                "def": K.SINONIM_ENG, "comment": K.COMMENT_ENG,
                "variants": K.VARIANTS_ENG, "no_lemma": K.NO_LEMMA_ENG,
                "inflection": K.INFLECTION_ENG, "priority": K.PRIORITY_ENG,
                "ipa_uk": K.IPA_UK, "ipa_us": K.IPA_US, "ipa_manual": K.IPA_MANUAL}
ATRIBUTS_CAT = {"class": K.POS_CAT, "feminine": K.FEMININE_CAT, "plural": K.PLURAL_CAT,
                "grammar": K.GRAMMAR_CAT, "after": K.AFTER_CAT, "before": K.BEFORE_CAT,
                "tags": K.TAGS_CAT, "remark": K.REMARK_CAT, "primary": K.PRIMARY_CAT,
                "def": K.SINONIM_CAT, "comment": K.COMMENT_CAT,
                "variants": K.VARIANTS_CAT, "no_lemma": K.NO_LEMMA_CAT,
                "priority": K.PRIORITY_CAT}
ATRIBUTS_LLISTA_ESPAIS = {"area", "tags"}       # l'XML separa els valors amb espais

# Caselles de flexions (pas 11) i destins
CASELLES_FLEXIO = {"n": ["plural"], "pl_n": [], "v": ["persona3", "passat", "participi", "gerundi"],
                   "adj": ["comparatiu", "superlatiu"], "adv": ["comparatiu", "superlatiu"]}
ORIGENS_FORMA = ["xml", "veredicte", "kaikki", "regla", "ia"]   # ordre de prioritat
DESTINS_FORMA = ["visible", "nomes_lupa"]


# Claus que la conciliació compta VALOR PER VALOR (subclaus); la resta, només si hi són (19/11)
DETALL_ENG = {K.POS_ENG, K.REGION, K.REGISTER, K.AREA, K.OLDAREA, K.GRAMMAR_ENG, K.GRAMMAR_ENG_ORIGEN,
              K.TAGS_ENG, K.TYPE, K.DONE, K.PRIMARY_ENG, K.NO_LEMMA_ENG, K.PRIORITY_ENG, K.NOTES_INTERNES,
              K.SEE_ORIGEN, K.VARIANT_DE, K.ETIM, K.ETIM_ORIGEN, K.TO_INFINITIU, K.AMFITRIO_ORIGEN,
              K.ALTRES_ATRIBUTS, K.ALTRES_ATRIBUTS_E}
DETALL_CAT = {K.POS_CAT, K.GRAMMAR_CAT, K.TAGS_CAT, K.PRIMARY_CAT, K.NO_LEMMA_CAT, K.PRIORITY_CAT,
              K.NOTES_INTERNES, K.ALTRES_ATRIBUTS}
# Ordre de les files a la conciliació (19/11): l'ordre en què es veuen al Kindle;
# després, les que no es mostren. Les que no són a la llista van al final.
ORDRE_CONCILIACIO_ENG = [
    "(<e>)", "(blocs)", "(entrades)", "(ghosts)", "(locucions)", "(accepcions)",
    "(accepcions amagades pel see: l'entrada remet sencera)",
    K.ENG_TEXT, K.POS_ENG, K.IPA_US, K.IPA_UK, "flexions (visibles)", "flexions (només lupa)", "flex_head (línia 2)", "flex_head — formes",
    "idx: orth (lupa)", "idx: iform (lupa)", K.INFLECTION_ENG,
    K.PLURAL_ENG, K.FEMININE_ENG, "region (capçalera)", "region (locució)", K.REGION, "register (capçalera)",
    "register (locució)", K.REGISTER, K.VARIANTS_ENG, K.VARIANT_DE, "region (variant)", "tags_eng (variant)",
    "remark_eng (variant)", "see (entrada sencera)", "see (ghost)", K.SEE,
    K.DEF_ENG, K.DEF_CAT, K.SCIENTIFIC_NAME, K.AREA, K.REMARK, K.GRAMMAR_ENG, K.REMARK_ENG,
    K.COMMENT_ENG, K.SINONIM_ENG, K.TAGS_ENG, K.EXEMPLES_E, "exemples_e — frases",
    # ── no es mostren (after/before: només serveixen per fer l'usage, pas 05) ──
    K.AFTER_ENG, K.BEFORE_ENG, K.OLDAREA, K.TYPE, K.DONE, K.SRC, K.PRIMARY_ENG, K.NO_LEMMA_ENG, K.PRIORITY_ENG, K.IPA_MANUAL, K.NOTES_INTERNES,
    K.GRAMMAR_ENG_ORIGEN, K.DERIVA_DE, K.SEE_ORIGEN, K.ETIM, K.ETIM_ORIGEN, K.FLEXIONS_NOTA,
    K.TO_INFINITIU, K.AMFITRIO, K.AMFITRIO_CLAU, K.AMFITRIO_NOTA, K.AMFITRIO_ORIGEN,
    K.ALTRES_ATRIBUTS, K.ALTRES_ATRIBUTS_E]
ORDRE_CONCILIACIO_CAT = [
    "(traduccions)", "(traduccions amagades pel see: són les del destí)", K.CAT_TEXT, K.POS_CAT, K.FEMININE_CAT, K.PLURAL_CAT, K.VARIANTS_CAT, K.GRAMMAR_CAT,
    K.TAGS_CAT, K.REMARK_CAT, K.COMMENT_CAT, K.SINONIM_CAT, K.USAGE, "usage — parelles", "usage — part anglesa",
    "usage — part catalana", "usage (una línia, a l'accepció)", "usage (una línia) — parelles", K.EXEMPLES,
    "exemples — frases",
    # ── no es mostren (after/before: només serveixen per fer l'usage, pas 05) ──
    K.AFTER_CAT, K.BEFORE_CAT, K.PRIMARY_CAT, K.NO_LEMMA_CAT, K.PRIORITY_CAT, K.NOTES_INTERNES, K.ALTRES_ATRIBUTS]
PRIMERA_NO_ES_MOSTRA = {K.AFTER_ENG, K.AFTER_CAT}          # on comença el tros «no es mostren»
# Pestanyes de subclaus: clau → pestanya
PESTANYA_SUBCLAU = {K.AREA: "subclaus àrea", K.TAGS_ENG: "subclaus tags",
                    K.POS_ENG: "subclaus eng", K.REGION: "subclaus eng", K.REGISTER: "subclaus eng",
                    K.GRAMMAR_ENG: "subclaus eng", K.VARIANT_DE: "subclaus eng", K.ETIM: "subclaus eng",
                    K.TO_INFINITIU: "subclaus eng", "flexions": "subclaus eng",
                    K.POS_CAT: "subclaus cat", K.GRAMMAR_CAT: "subclaus cat", K.TAGS_CAT: "subclaus cat"}
# la resta de subclaus angleses → «subclaus eng ocultes»; les catalanes → «subclaus cat ocultes»

NO_COMPTAR = {K.ID, K.ID_E, K.FITXER, K.FITXER_NUM, K.LINIA, K.LINIA_E, K.E_NUM, K.ENG_NUM,
              K.ID_CAT, K.CAT_NUM, K.CATS, K.ENGS}                     # identitat: no es concilien


def claus_declarades() -> set[str]:
    return {v for k, v in vars(K).items() if not k.startswith("_") and isinstance(v, str)}


def comprova_fila(fila: dict, nivell: str = "eng") -> None:
    """Error si la fila porta una clau que no és a l'esquema."""
    sobrants = set(fila) - claus_declarades()
    if sobrants:
        raise KeyError(f"claus no declarades a esquema.py ({nivell}): {sorted(sobrants)}")


# ─────────────────────────────────────────────────────────────────────────────
# 6. L'ordre alfabètic (una sola funció per a tot el pipeline)
#    Primer paraules, després símbols, al final números. Sense accents,
#    majúscules ni guions; salta l'article i el guionet dels afixos; desempat:
#    minúscula abans que majúscula, sense accent abans que amb accent.
#    (Els verbs ja no porten "to" a la capçalera; el muntatge el treu abans.)
# ─────────────────────────────────────────────────────────────────────────────
_ARTICLES = ("the ", "a ", "an ")
_RE_PARENTESI = re.compile(r"\([^)]*\)")


def _sense_accents(t: str) -> str:
    return "".join(c for c in unicodedata.normalize("NFD", t) if unicodedata.category(c) != "Mn")


# 18/11 (cas 7): llatinismes i manlleus que comencen per «a» i van a la A, com una sola paraula
NO_SALTA_ARTICLE = {"a priori", "a cappella", "à la nage"}


def clau_ordre(text: str) -> tuple:
    t = _RE_PARENTESI.sub(" ", text).strip()
    low = t.lower()
    for a in (() if low in NO_SALTA_ARTICLE else _ARTICLES):
        if low.startswith(a) and len(low) > len(a):
            t, low = t[len(a):], low[len(a):]
            break
    t = t.lstrip("-–—").strip()
    base = re.sub(r"[\s\-–—'’.·]", "", _sense_accents(t).lower())
    primer = base[:1]
    grup = 0 if primer.isalpha() else (2 if primer.isdigit() else 1)
    majuscula = 1 if t[:1].isupper() else 0
    accent = 1 if _sense_accents(t) != t else 0
    return (grup, base, majuscula, accent, t)


# ─────────────────────────────────────────────────────────────────────────────
# Pronúncia (v6, 18/12/2026): la IPA de Softcatalà (estil Wiktionary) → estil Oxford, més senzill.
# Provat al Kindle i al Kobo (diari 18/12): les lligadures surten amples al Kindle i els diacrítics
# de sota sobren per a un lector de novel·les. No canvia la pronúncia, només com s'escriu.
# ─────────────────────────────────────────────────────────────────────────────
_IPA_CANVIS = [("ɝ", "ɜːr"), ("ɚ", "ər"), ("ɹ", "r"), ("ɫ", "l"), ("ʍ", "w"), ("ɾ", "t"), ("ɛ", "e"), ("ʰ", "")]


def simplifica_ipa(v: str) -> str:
    """t͡ʃæns/ [t͡ʃʰæns] → tʃæns; ˈbɝd, ˈbɚ̞d → ˈbɜːrd, ˈbərd; variants repetides, una sola vegada."""
    if not v:
        return ""
    v = v.split("/")[0]                                  # treu «/ [transcripció estreta]»
    v = v.replace("\u0361", "")                          # lligadura (t͡ʃ → tʃ)
    v = re.sub("[\u0300-\u036f]", "", unicodedata.normalize("NFD", v))   # diacrítics combinants
    v = unicodedata.normalize("NFC", v)
    for a, b in _IPA_CANVIS:
        v = v.replace(a, b)
    return ", ".join(dict.fromkeys(x.strip() for x in v.split(",") if x.strip()))
