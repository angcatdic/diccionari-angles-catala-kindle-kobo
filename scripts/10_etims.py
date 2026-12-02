"""
10_etims.py — PAS 10 de la v5: l'etim de cada bloc (per separar homògrafs)
═══════════════════════════════════════════════════════════════════════════════
L'etim només es busca ON CAL: la mateixa paraula amb el mateix POS en més d'una
<e> (cada <e> és un sentit) i amb 2 o més etims al kaikki. La resta de blocs
reben etim = None amb etim_origen "no_cal".

Per a cada bloc que ho necessita, en aquest ordre (decidit el 28/10 i el 29/10):
  0. DECISIONS MANUALS (memoria\\flexions_manual.xlsx, columna etim_triat):
     un número d'etim, o «cap». Manen per sobre de tot (decidit el 31/10).
  1. MEMÒRIA DE LA V4 (memoria\\etims_v4.json): les decisions finals de la v4
     (encaix, IA, revisió manual, correccions), reconegudes pel contingut
     (eng_text + POS + traduccions; si les traduccions han canviat, pel número
     id_v5 sempre que el text i el POS coincideixin). Les que la v4 va deixar
     SENSE etim no es copien: es tornen a preguntar (pas 3).
  2. ENCAIX MECÀNIC amb les traduccions de cada etim del kaikki: català igual
     (3 punts), paraula romànica semblant fr/it/es (1 punt). Només si UN SOL
     etim té punts.
  3. IA (Claude, per l'API), amb tot el context: definicions i traduccions de
     cada etim; i de cada bloc, les traduccions, def, àrea, remarks, els altres
     <eng> de l'<e> i els exemples. Les respostes es desen a
     memoria\\etims_ia_v5.json a mesura que arriben: no es pregunta mai dues
     vegades el mateix. Si la IA no ho té clar → sense etim.
  4. Si no: etim = None, etim_origen "cap". Al muntatge: totes les accepcions
     sense etim d'una paraula + POS fan UNA entrada, al final del seu POS.

CLAU DE L'API: només de la variable d'entorn ANTHROPIC_API_KEY. Abans d'executar:
    $env:ANTHROPIC_API_KEY = (Get-Content C:\\dick_v4\\claude_api_key.txt -Raw).Trim()
Amb --sense-ia no es fa cap consulta (es pot executar sense clau).

ÚS (des de C:\\dicK):   python scripts\\10_etims.py            (o --sense-ia, o --model NOM)
ENTRADA: json\\09_numerals.json · wiktionary\\index_etym_kaikki.json ·
         wiktionary\\glosses_{noun,verb,adj}.json · memoria\\etims_v4.json ·
         memoria\\etims_ia_v5.json (si ja existeix) · memoria\\flexions_manual.xlsx
SORTIDA: json\\10_etims.json · control\\10_etims.xlsx · memoria\\etims_ia_v5.json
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
from esquema import K                    # noqa: E402
from control import Control, ARREL, foto       # noqa: E402

NOM_PAS = "10_etims"
ENTRADA = ARREL / "json" / "09_numerals.json"
SORTIDA = ARREL / "json" / f"{NOM_PAS}.json"
WIKT = ARREL / "wiktionary"
MEM_V4 = ARREL / "memoria" / "etims_v4.json"
MEM_IA = ARREL / "memoria" / "etims_ia_v5.json"
MEM_DERIV = ARREL / "memoria" / "etims_derivades_ia_v5.json"     # 30/11: banking (cas 22)
MANUAL = ARREL / "memoria" / "flexions_manual.xlsx"     # decisions manuals: manen per sobre de tot

POS_KAIKKI = {"n": "noun", "pl_n": "noun", "v": "verb", "adj": "adj", "adv": "adv"}
FITXER_GLOSSES = {"n": "noun", "pl_n": "noun", "v": "verb", "adj": "adj", "adv": "adv"}
MODEL = "claude-sonnet-5-5"        # es pot canviar amb --model NOM
PARAULES_PER_CONSULTA = 8


# ── utilitats ──
def paraula(text: str, pos: str) -> str:
    return re.sub(r"^to ", "", text) if pos == "v" else text


def nrm(s: str) -> str:
    s = unicodedata.normalize("NFD", s.lower())
    s = "".join(c for c in s if unicodedata.category(c) != "Mn")
    return re.sub(r"[^a-z ]", "", s.replace("·", "")).strip()


def mots(s: str) -> list:
    return [m for m in nrm(s).split() if len(m) > 3]


def clau_contingut(text, pos, cats) -> str:
    return f"{text}|{pos}|{' ; '.join(sorted(cats))}"


def cats_de(b) -> list:
    return [c[K.CAT_TEXT] for c in b[K.CATS]]


# ── encaix mecànic ──
def puntua(cats: list, etim: dict):
    t = etim.get("traduccions", {})
    punts, per_que = 0, []
    ca = {nrm(x) for x in t.get("ca", [])}
    for c in cats:
        if nrm(c) in ca:
            punts += 3
            per_que.append(f"ca: {c}")
    romaniques = [(l, x) for l in ("fr", "it", "es") for x in t.get(l, [])]
    for c in cats:
        trobat = False
        for m in mots(c):
            if len(m) < 5:
                continue
            for l, r in romaniques:
                if any(difflib.SequenceMatcher(None, m, rm).ratio() >= 0.8 for rm in mots(r)):
                    punts += 1
                    per_que.append(f"{l}: {c} ~ {r}")
                    trobat = True
                    break
            if trobat:
                break
    return punts, per_que


def encaix(cats: list, etims: dict):
    pts = {k: puntua(cats, v) for k, v in etims.items()}
    amb = [k for k, (p, _) in pts.items() if p > 0]
    if len(amb) == 1:
        return amb[0], "; ".join(pts[amb[0]][1]), ""
    if len(amb) > 1:
        return None, "", ", ".join(f"etim {k}: {pts[k][0]}" for k in amb)
    return None, "", ""


# ── IA ──
def text_etims(etims: dict) -> str:
    linies = []
    for k, v in etims.items():
        gl = list(dict.fromkeys(v.get("glosses", [])))[:6]
        t = v.get("traduccions", {})
        tr = "; ".join(f"{l}={', '.join(t.get(l, [])[:6])}" for l in ("ca", "es", "fr", "it") if t.get(l))
        linies.append(f"  ETIM {k}: " + " | ".join(gl) + (f"   [{tr}]" if tr else ""))
    return "\n".join(linies)


def text_bloc(b, grup_e, exemples) -> str:
    parts = [f"    id {b[K.ID]}: traduccions catalanes = {'; '.join(cats_de(b))}"]
    altres = [x[K.ENG_TEXT] for x in grup_e if x is not b]
    if altres:
        parts.append(f"      sinònims anglesos de la mateixa entrada: {'; '.join(altres)}")
    for clau, nom in ((K.AREA, "àrea"), (K.DEF_ENG, "def anglesa"), (K.DEF_CAT, "def catalana"),
                      (K.REMARK_ENG, "remark"), (K.REMARK, "remark de l'entrada"), (K.TAGS_ENG, "tags")):
        v = b.get(clau)
        if v:
            parts.append(f"      {nom}: {' '.join(v) if isinstance(v, list) else v}")
    for se, sc in exemples[:3]:
        parts.append(f"      exemple: {se} — {sc}")
    return "\n".join(parts)


PROMPT = """Ets un lexicògraf. Per a cada paraula anglesa tens la llista dels seus ETIMS (homògrafs d'origen diferent, del Wiktionary) amb les seves definicions i traduccions, i uns quants SENTITS d'un diccionari anglès-català (cada sentit amb les seves traduccions catalanes i el context que hi hagi).

Per a cada sentit, digues a quin etim pertany. Si no n'estàs segur, o cap etim no correspon al sentit, respon null. És millor null que una suposició.

Respon NOMÉS amb una llista JSON, un objecte per sentit:
[{"id": "...", "etim": "2", "motiu": "explicació breu en català"}, ...]

"""


PROMPT_DERIV = """Ets un lexicògraf. Cada paraula anglesa de la llista sembla DERIVADA d'una BASE que té diversos etims (homògrafs d'origen diferent). Per a cada SENTIT de la derivada (amb les seves traduccions catalanes), digues de quin etim de la base ve.
Exemple: «banking» n — banca → ve de bank (diners); inclinació, peralt (d'un avió) → ve de bank (riba, inclinar-se).
Si la paraula no ve de la base (evening no ve de even; early no ve de ear) o no ho saps segur, respon null.

Respon NOMÉS amb una llista JSON:
[{"id": "...", "etim": "1", "motiu": "explicació molt breu en català"}, ...]

"""

# 30/11: derivades que la IA partia i que són d'un sol origen (decidit a mà): no es parteixen
NO_PARTIR = {"shared", "steady", "charming", "husky", "winning", "gallantly", "tranny", "shipment", "rolling",
             "ceiling"}

SUFIXOS = [("ings", ""), ("ing", ""), ("ing", "e"), ("ed", ""), ("ed", "e"), ("ers", ""), ("er", ""), ("er", "e"),
           ("ness", ""), ("ment", ""), ("less", ""), ("ful", ""), ("able", ""), ("able", "e"), ("ish", ""),
           ("ly", ""), ("y", ""), ("y", "e"), ("es", ""), ("s", "")]


def bases_de(w: str) -> list:
    out = []
    for suf, afegeix in SUFIXOS:
        if w.endswith(suf) and len(w) - len(suf) >= 3:
            b = w[:-len(suf)] + afegeix
            out.append(b)
            if len(b) >= 4 and b[-1] == b[-2] and not afegeix:
                out.append(b[:-1])                      # shopping → shop
    return out


def consulta(clau_api: str, text: str, prompt: str = PROMPT) -> list:
    cos = json.dumps({"model": MODEL, "max_tokens": 16000,
                      "messages": [{"role": "user", "content": prompt + text}]}).encode("utf-8")
    req = urllib.request.Request("https://api.anthropic.com/v1/messages", data=cos, method="POST",
                                 headers={"x-api-key": clau_api, "anthropic-version": "2023-06-01",
                                          "content-type": "application/json"})
    for intent in range(4):
        try:
            with urllib.request.urlopen(req, timeout=180) as r:
                resp = json.loads(r.read().decode("utf-8"))
            txt = "".join(p.get("text", "") for p in resp.get("content", []))
            if resp.get("stop_reason") == "max_tokens":
                print("    avís: la resposta s'ha tallat per llargada; aprofito els elements sencers")
            m = re.search(r"\[.*\]", txt, re.S)
            try:
                return json.loads(m.group(0)) if m else []
            except json.JSONDecodeError:
                pass
            # 30/11: si la llista no és sencera (tallada), es recuperen un per un els elements complets
            out = []
            for x in re.findall(r"\{[^{}]*\}", txt):
                try:
                    out.append(json.loads(x))
                except json.JSONDecodeError:
                    continue
            if not out:
                raise json.JSONDecodeError("resposta sense cap element llegible", txt[:200], 0)
            return out
        except urllib.error.HTTPError as e:
            detall = e.read().decode("utf-8", "replace")[:500]
            if 400 <= e.code < 500 and e.code != 429:
                raise RuntimeError(f"L'API diu {e.code}: {detall}\n(no torno a provar: és un error de la petició, no de la xarxa)")
            espera = 20 * (intent + 1)
            print(f"    error {e.code} ({detall[:120]}); torno a provar d'aquí a {espera} s")
            time.sleep(espera)
        except (urllib.error.URLError, TimeoutError, json.JSONDecodeError) as e:
            espera = 10 * (intent + 1)
            print(f"    error ({e}); torno a provar d'aquí a {espera} s")
            time.sleep(espera)
    raise RuntimeError("La IA no respon. Torna a executar el pas més tard: el que ja s'ha fet és desat.")


def main():
    global MODEL
    sense_ia = "--sense-ia" in sys.argv
    if "--model" in sys.argv:
        MODEL = sys.argv[sys.argv.index("--model") + 1]
    clau_api = os.environ.get("ANTHROPIC_API_KEY", "").strip()

    with open(ENTRADA, encoding="utf-8") as f:
        blocs = json.load(f)
    index = json.loads((WIKT / "index_etym_kaikki.json").read_text(encoding="utf-8"))
    glosses = {p: json.loads((WIKT / f"glosses_{q}.json").read_text(encoding="utf-8"))
               for p, q in {"noun": "noun", "verb": "verb", "adj": "adj"}.items()
               if (WIKT / f"glosses_{q}.json").exists()}
    mem_v4 = json.loads(MEM_V4.read_text(encoding="utf-8"))["decisions"]
    per_contingut = {clau_contingut(d["eng_text"], d["POS_eng"], d["cats"]): d for d in mem_v4}
    per_id = {d["id_v5"]: d for d in mem_v4}
    mem_ia = json.loads(MEM_IA.read_text(encoding="utf-8")) if MEM_IA.exists() else {"respostes": {}}
    manual = {}
    if MANUAL.exists():
        import openpyxl
        for fila in list(openpyxl.load_workbook(MANUAL, read_only=True).worksheets[0].iter_rows(values_only=True))[1:]:
            if fila and fila[0] and fila[4] not in (None, ""):
                manual[(str(fila[0]), str(fila[1]), str(fila[2] or ""))] = str(fila[4]).strip().lower()

    c = Control(NOM_PAS)
    c.inicial(blocs)
    for b in blocs:
        b[K.ETIM] = None
        b[K.ETIM_ORIGEN] = "no_cal"

    per_e = defaultdict(list)
    for b in blocs:
        per_e[b[K.ID_E]].append(b)
    grups = defaultdict(list)
    for b in blocs:
        if b[K.VARIANT_DE] or b[K.SEE]:
            continue
        grups[(b[K.ENG_TEXT], b[K.POS_ENG])].append(b)

    files = {"v4": [], "encaix": [], "ia": [], "cap": [], "empats": [], "manual": []}
    pendents = defaultdict(list)          # (paraula, pos_kaikki) → blocs
    etims_de = {}
    for (text, pos), xs in grups.items():
        if len({x[K.ID_E] for x in xs}) < 2:
            continue
        pk = POS_KAIKKI.get(pos)
        w = paraula(text, pos)
        disponibles = index.get(f"{w}|{pk}") if pk else None
        if not disponibles or len(disponibles) < 2:
            continue
        etims = glosses.get(pk, {}).get(w) or {str(n): {} for n in disponibles}
        etims_de[(w, pk)] = etims
        for b in xs:
            b[K.ETIM_ORIGEN] = "pendent"
            # 0. decisió manual (memoria\\flexions_manual.xlsx)
            m = manual.get((text, pos, "; ".join(cats_de(b))))
            if m:
                fila_m = {"id": b[K.ID], "eng_text": text, "POS": pos, "etim": m, "traduccions": "; ".join(cats_de(b))}
                if m in {str(n) for n in disponibles}:
                    b[K.ETIM], b[K.ETIM_ORIGEN] = m, "manual"
                else:
                    b[K.ETIM_ORIGEN] = "cap"
                    files["cap"].append({**{k: v for k, v in fila_m.items() if k != "etim"}, "motiu": "decisió manual: cap"})
                files["manual"].append(fila_m)
                continue
            # 1. memòria v4
            d = per_contingut.get(clau_contingut(text, pos, cats_de(b)))
            if d is None:
                d2 = per_id.get(b[K.ID])
                if d2 and d2["eng_text"] == text and d2["POS_eng"] == pos:
                    d = d2
            if d and d["etim"] is not None:
                b[K.ETIM], b[K.ETIM_ORIGEN] = d["etim"], "v4"
                files["v4"].append({"id": b[K.ID], "eng_text": text, "POS": pos, "etim": d["etim"],
                                    "traduccions": "; ".join(cats_de(b))})
                continue
            # 2. encaix
            e, per_que, empat = encaix(cats_de(b), etims)
            if e:
                b[K.ETIM], b[K.ETIM_ORIGEN] = e, "encaix"
                files["encaix"].append({"id": b[K.ID], "eng_text": text, "POS": pos, "etim": e,
                                        "traduccions": "; ".join(cats_de(b)), "per_que": per_que})
                continue
            if empat:
                files["empats"].append({"id": b[K.ID], "eng_text": text, "POS": pos,
                                        "traduccions": "; ".join(cats_de(b)), "punts": empat})
            pendents[(w, pk)].append(b)

    # 3. IA
    def clau_ia(b):
        return clau_contingut(b[K.ENG_TEXT], b[K.POS_ENG], cats_de(b))

    falten = {k: [b for b in v if clau_ia(b) not in mem_ia["respostes"]] for k, v in pendents.items()}
    falten = {k: v for k, v in falten.items() if v}
    n_falten = sum(len(v) for v in falten.values())
    print(f"Blocs per a la IA: {sum(len(v) for v in pendents.values())} "
          f"({n_falten} sense resposta desada, {len(falten)} paraules)")
    if falten and not sense_ia:
        if not clau_api:
            print("No trobo la clau. Escriu primer, a aquesta mateixa finestra:")
            print("  $env:ANTHROPIC_API_KEY = (Get-Content C:\\dick_v4\\claude_api_key.txt -Raw).Trim()")
            print("(o executa amb --sense-ia per fer només la part sense IA)")
            sys.exit(1)
        claus = list(falten)
        for i in range(0, len(claus), PARAULES_PER_CONSULTA):
            tros = claus[i:i + PARAULES_PER_CONSULTA]
            text, per_id_bloc = [], {}
            for w, pk in tros:
                text.append(f"PARAULA: {w} ({pk})\n{text_etims(etims_de[(w, pk)])}\n  SENTITS:")
                for b in falten[(w, pk)]:
                    ex = [(x["eng"], x["cat"]) for cat in b[K.CATS] for x in cat.get(K.EXEMPLES, [])]
                    text.append(text_bloc(b, per_e[b[K.ID_E]], ex))
                    per_id_bloc[b[K.ID]] = b
                text.append("")
            print(f"  consulta {i // PARAULES_PER_CONSULTA + 1} de {(len(claus) - 1) // PARAULES_PER_CONSULTA + 1}")
            for r in consulta(clau_api, "\n".join(text)):
                b = per_id_bloc.get(str(r.get("id")))
                if b is None:
                    continue
                e = r.get("etim")
                e = str(e) if e not in (None, "", "null") else None
                mem_ia["respostes"][clau_ia(b)] = {"etim": e, "motiu": r.get("motiu", ""), "model": MODEL,
                                                    "id_v5": b[K.ID]}
            MEM_IA.write_text(json.dumps(mem_ia, ensure_ascii=False, indent=0), encoding="utf-8")

    no_valids = []
    for (w, pk), xs in pendents.items():
        for b in xs:
            r = mem_ia["respostes"].get(clau_ia(b))
            fila = {"id": b[K.ID], "eng_text": b[K.ENG_TEXT], "POS": b[K.POS_ENG],
                    "traduccions": "; ".join(cats_de(b))}
            if r and r["etim"] and r["etim"] in etims_de[(w, pk)]:
                b[K.ETIM], b[K.ETIM_ORIGEN] = r["etim"], "ia"
                files["ia"].append({**fila, "etim": r["etim"], "motiu": r["motiu"]})
            else:
                if r and r["etim"]:
                    no_valids.append({**fila, "etim": r["etim"]})
                b[K.ETIM_ORIGEN] = "cap" if r or sense_ia is False else "pendent_ia"
                files["cap"].append({**fila, "motiu": (r or {}).get("motiu", "sense resposta de la IA")})

    # 4. DERIVADES (30/11, cas 22: banking = banca ← bank² / inclinació ← bank¹). Paraules sense etim,
    # d'un sol mot, amb sentits de diversos <e>, que semblen derivades d'una base amb diversos etims.
    # La IA diu de quin etim de la base ve cada sentit; només si en surten dos o més, l'entrada es parteix.
    etims_base = defaultdict(lambda: defaultdict(list))        # base → etim → traduccions
    for b in blocs:
        if b[K.ETIM]:
            for t in cats_de(b):
                ll = etims_base[b[K.ENG_TEXT].lower()][str(b[K.ETIM])]
                if t not in ll:
                    ll.append(t)
    # i els etims de la base segons el Wiktionary (tots els POS: spell² «lletrejar» és del verb)
    for pk_, gl in glosses.items():
        for base_w, ets in gl.items():
            if len(ets) < 2:
                continue
            for e_, v in ets.items():
                ll = etims_base[base_w][str(e_)]
                for g_ in list(dict.fromkeys(v.get("glosses", [])))[:2]:
                    g_ = f"({pk_}) {g_[:90]}"
                    if g_ not in ll:
                        ll.append(g_)
    mem_d = json.loads(MEM_DERIV.read_text(encoding="utf-8")) if MEM_DERIV.exists() else {"respostes": {}}
    derivades = []                                              # (text, pos, base, blocs)
    for (text, pos), xs in grups.items():
        if " " in text.strip() or any(x[K.ETIM] for x in xs) or len({x[K.ID_E] for x in xs}) < 2:
            continue
        base = next((bs for bs in bases_de(text.lower()) if len(etims_base.get(bs, {})) >= 2), None)
        if base:
            derivades.append((text, pos, base, xs))

    def clau_d(b, base):
        return clau_ia(b) + "|base:" + base
    falten_d = [d for d in derivades if any(clau_d(b, d[2]) not in mem_d["respostes"] for b in d[3])]
    print(f"Derivades d'una base amb diversos etims: {len(derivades)} ({len(falten_d)} sense resposta desada)")
    n_resp_abans = len(mem_d["respostes"])
    if falten_d and not sense_ia:
        if not clau_api:
            sys.exit("No trobo la clau (per a les derivades). Escriu primer:\n"
                     "  $env:ANTHROPIC_API_KEY = (Get-Content C:\\dick_v4\\claude_api_key.txt -Raw).Trim()")
        N = 12                                  # 30/11: 40 feien respostes massa llargues
        for i in range(0, len(falten_d), N):
            text, q_ = [], {}
            for t_, p_, base, xs in falten_d[i:i + N]:
                text.append(f"DERIVADA: {t_} ({p_}) · BASE: {base}\n  ETIMS DE LA BASE:")
                for e_, tr in sorted(etims_base[base].items()):
                    text.append(f"    {e_}: {'; '.join(tr[:8])}")
                text.append("  SENTITS:")
                for b in xs:
                    text.append(f"    id {b[K.ID]}: {'; '.join(cats_de(b))}" +
                                (f" ({b[K.DEF_ENG]})" if b.get(K.DEF_ENG) else ""))
                    q_[b[K.ID]] = (b, base)
                text.append("")
            print(f"  derivades: consulta {i // N + 1} de {(len(falten_d) - 1) // N + 1}")
            for r in consulta(clau_api, "\n".join(text), PROMPT_DERIV):
                q = q_.get(str(r.get("id")))
                if not q:
                    continue
                e_ = r.get("etim")
                e_ = str(e_) if e_ not in (None, "", "null") else None
                mem_d["respostes"][clau_d(*q)] = {"etim": e_, "motiu": r.get("motiu", ""), "model": MODEL,
                                                 "id_v5": q[0][K.ID]}
            MEM_DERIV.write_text(json.dumps(mem_d, ensure_ascii=False, indent=0), encoding="utf-8")
    if falten_d and not sense_ia and len(mem_d["respostes"]) == n_resp_abans:
        sys.exit("ATENCIÓ: la IA no ha tornat cap resposta per a les derivades. No continuïs: avisa'n el Claude.")
    files["derivades"] = []
    n_partides = 0
    for t_, p_, base, xs in derivades:
        resp = {b[K.ID]: (mem_d["respostes"].get(clau_d(b, base)) or {}) for b in xs}
        diferents = {r.get("etim") for r in resp.values() if r.get("etim") in etims_base[base]}
        if len(diferents) < 2:
            continue
        if t_.lower() in NO_PARTIR:
            files["derivades"] += [{"id": b[K.ID], "eng_text": t_, "POS": p_, "base": base, "etim": "",
                                    "traduccions": "; ".join(cats_de(b)),
                                    "motiu": "NO ES PARTEIX (llista NO_PARTIR): " + resp[b[K.ID]].get("motiu", "")}
                                   for b in xs]
            continue
        n_partides += 1
        for b in xs:
            r = resp[b[K.ID]]
            if r.get("etim") in etims_base[base]:
                b[K.ETIM], b[K.ETIM_ORIGEN] = r["etim"], "derivada_ia"
            files["derivades"].append({"id": b[K.ID], "eng_text": t_, "POS": p_, "base": base,
                                       "etim": r.get("etim") or "", "traduccions": "; ".join(cats_de(b)),
                                       "motiu": r.get("motiu", "")})
    c.resum("derivades d'una base amb diversos etims (preguntades a la IA)", None, len(derivades))
    c.resum("   partides en dos etims o més (banking¹ / banking²)", None, n_partides, "full 'derivades'")

    # ── control ──
    origen = Counter(b[K.ETIM_ORIGEN] for b in blocs)
    necessiten = sum(v for k, v in origen.items() if k != "no_cal")
    c.resum("blocs que necessiten etim = manual + v4 + encaix + IA + derivades + sense etim", necessiten,
            origen["manual"] + origen["v4"] + origen["encaix"] + origen["ia"] + origen["derivada_ia"]
            + origen["cap"] + origen["pendent_ia"])
    for k in ("manual", "v4", "encaix", "ia", "derivada_ia", "cap", "pendent_ia", "no_cal"):
        c.resum(f"etim_origen = {k}", None, origen[k])
    c.resum("respostes de la IA amb un etim que no existeix (→ sense etim)", 0, len(no_valids), "full 'ia_no_valides'")
    c.resum("empats de l'encaix (van a la IA)", None, len(files["empats"]), "full 'empats'")
    # conciliació: una columna per origen de l'etim (les claus etim i etim_origen són noves d'aquest pas)
    per_origen = defaultdict(list)
    for b in blocs:
        per_origen[b[K.ETIM_ORIGEN]].append(b)
    for orig in ["manual", "v4", "encaix", "ia", "derivada_ia", "cap", "pendent_ia", "no_cal"] + sorted(set(per_origen) - {
            "manual", "v4", "encaix", "ia", "derivada_ia", "cap", "pendent_ia", "no_cal"}):
        if orig not in per_origen:
            continue
        f = foto(per_origen[orig])
        mov = c.moviments.setdefault(f"etim: {orig}", Counter())
        for k, v in f.items():
            if k[1].startswith((K.ETIM + ":", K.ETIM_ORIGEN)) or k[1] == K.ETIM:
                mov[k] += v
    c.final(blocs)
    cols = ["id", "eng_text", "POS", "etim", "traduccions"]
    c.full("v4", cols, files["v4"])
    c.full("encaix", cols + ["per_que"], files["encaix"])
    c.full("ia", cols + ["motiu"], files["ia"])
    c.full("sense_etim", ["id", "eng_text", "POS", "traduccions", "motiu"], files["cap"])
    c.full("empats", ["id", "eng_text", "POS", "traduccions", "punts"], files["empats"])
    c.full("ia_no_valides", cols, no_valids)
    c.full("manual", cols, files["manual"])
    c.full("derivades", ["id", "eng_text", "POS", "base", "etim", "traduccions", "motiu"], files["derivades"])

    with open(SORTIDA, "w", encoding="utf-8") as f:
        json.dump(blocs, f, ensure_ascii=False, separators=(",", ":"))
    ruta_c = c.desa()
    print(f"{len(blocs)} blocs → {SORTIDA}")
    print("  " + " · ".join(f"{k}: {origen[k]}" for k in ("manual", "v4", "encaix", "ia", "cap", "pendent_ia", "no_cal")))
    print(f"Control: {ruta_c}  ·  {'TOT QUADRA' if c.tot_quadra() else 'HI HA DIFERÈNCIES: mira el full resum'}")


if __name__ == "__main__":
    main()
