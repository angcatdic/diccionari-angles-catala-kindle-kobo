"""
grups_prudent_v6.py — traduccions de grup que no encaixen: la versió PRUDENT (21/12/2026)
═══════════════════════════════════════════════════════════════════════════════
La primera mesura (mesura_grups_v6.py) va bé per veure el problema, però la IA s'equivoca quan una
paraula té un sentit poc conegut o tècnic (dried → «secalló» per a les fruites; joint → «joc», sinònim
complementari del TERMCAT; to operate → «controlar» amb la definició «fer funcionar»). Per això:
  1. PRIMERA PASSADA, més exigent: «no» només si la IA està SEGURA que la traducció no pot traduir mai
     aquella paraula en el sentit del bloc (tenint en compte sentits poc habituals, la terminologia, el
     català de sempre i la definició que es veurà a l'entrada);
  2. SEGONA OPINIÓ: per a cada «no», una pregunta a part: «hi ha algun context en què…?». Només queda
     «no» si les dues vegades diu que no;
  3. DECIDIT EL 21/12 (opció B): TOTS els «no» confirmats s'amaguen (a l'entrada d'aquella paraula), siguin
     de grups petits o grans; i tots van a la llista per a Softcatalà (als grups grans, proposta: partir el bloc).
Fa servir la mateixa mostra de 300 <e> que mesura_grups_v6.py (mateixa llavor), per poder comparar.
No canvia res del diccionari: només fa la llista. Les respostes es desen a memoria\\grups_prudent_v6.json.

CLAU: $env:ANTHROPIC_API_KEY = (Get-Content C:\\ClausAI\\claude_api_key.txt -Raw).Trim()
ÚS (des de C:\\dicK):   python scripts\\grups_prudent_v6.py         (--tots: totes les <e>, no només la mostra)
23/12: --tots --repetir-pas2 torna a fer la segona opinió dels «pot» amb l'enunciat corregit (l'agrupació no és argument).
22/12: només blocs amb 2+ traduccions; 10 blocs per consulta (amb 20 se n'escapaven casos). Amb --tots fa servir el MODE PER LOTS
d'Anthropic (Batch API: la meitat de preu, respon en unes hores): la 1a vegada envia les consultes i
s'acaba; torna-ho a executar més tard per recollir-les (i enviar la segona opinió); i una 3a vegada per
recollir la segona opinió i fer l'Excel. Es pot executar tantes vegades com calgui: fa el que falta.
ENTRADA: xml\\*.xml · memoria\\mesura_grups_v6.json i grups_prudent_v6.json (proves anteriors, per comparar)
SORTIDA: memoria\\grups_prudent_v6c.json (mostra) o grups_prudent_tots.json (--tots) · control\\grups_prudent_v6.xlsx
         amb --tots, quan ha acabat: memoria\\grups_amagar_v6.json (la llista que fa servir el pas 03)
"""
from __future__ import annotations

import json
import os
import threading
from concurrent.futures import ThreadPoolExecutor, as_completed
import random
import re
import sys
import time
import urllib.error
import urllib.request
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from mesura_grups_v6 import blocs_xml, LLAVOR, ARREL      # noqa: E402

MEM = ARREL / "memoria" / "grups_prudent_v6c.json"          # 22/12: Sonnet, 20 blocs per consulta (mostra)
MEM_TOTS = ARREL / "memoria" / "grups_prudent_tots.json"    # --tots: tot el diccionari, en mode per lots
AMAGAR_JSON = ARREL / "memoria" / "grups_amagar_v6.json"    # --tots: la llista per al pas 03
MEM_SONNET = ARREL / "memoria" / "grups_prudent_v6.json"    # la prova del 21/12 (tot amb Sonnet), per comparar
MEM_V1 = ARREL / "memoria" / "mesura_grups_v6.json"
SORTIDA = ARREL / "control" / "grups_prudent_v6.xlsx"
MODEL_1 = "claude-sonnet-5-5"           # primera passada (22/12: Haiku s'escapava 21 dels 25 casos bons)
MODEL_2 = "claude-sonnet-5-5"           # segona opinió: decideix
MOSTRA = 300
PER_CONSULTA = 10                       # 22/12: amb 20 se n'escapaven 5 de 25; amb 10, cap
PETIT_ENG, PETIT_CAT = 3, 4            # grup petit: fins a 3 <eng> i fins a 4 <cat>
FILS = 4                               # consultes alhora (com ordre_ia.py)

PROMPT_1 = """Ets un lexicògraf català expert, prudent i rigorós, d'un diccionari anglès-català per a lectors de novel·les en anglès.

El diccionari de Softcatalà agrupa en un mateix bloc diverses paraules angleses amb les mateixes traduccions catalanes. El nostre diccionari en fa una ENTRADA PER A CADA PARAULA ANGLESA amb TOTES les traduccions del bloc, i a l'entrada s'hi veuen també la definició i l'àrea del bloc. Volem trobar les traduccions que són INCORRECTES per a alguna paraula del bloc, per amagar-les NOMÉS a l'entrada d'aquella paraula.

Per a cada parella (paraula anglesa, traducció) del bloc, respon "no" NOMÉS si estàs SEGUR que aquella traducció no pot traduir mai aquella paraula en el sentit del bloc. Abans de dir "no", pensa:
- en els sentits poc habituals, tècnics o antics de totes dues paraules (p. ex. «secalló» també es diu de les fruites seques; «joc» és sinònim d'«articulació» en anatomia, segons el TERMCAT);
- en el català de sempre i el col·loquial, no només el més estàndard;
- en la definició i l'àrea del bloc: amb la definició «fer funcionar», «controlar» pot traduir «to operate».
Si tens el més petit dubte, NO la posis. Exemple de "no" segur: bloc {hail; hailstone; hailstorm} → «pedregada» (la tempesta) no pot traduir «hailstone» (un sol gra de calamarsa).

Respon NOMÉS amb una llista JSON de les parelles "no" (cap altra):
[{"bloc": "id", "eng": "paraula anglesa", "cat": "traducció", "motiu": "explicació breu en català"}, ...]
Si no n'hi ha cap, respon [].

"""

PROMPT_2 = """Ets un lexicògraf català expert. Una altra persona diu que, en aquests blocs d'un diccionari anglès-català, la traducció indicada NO pot traduir la paraula anglesa indicada en el sentit del bloc. Fes de segona opinió, imparcial.

MOLT IMPORTANT: el bloc agrupa diverses paraules angleses i diverses traduccions, i justament estem comprovant si aquesta agrupació és correcta per a cada paraula. Per tant, el fet que el bloc les agrupi NO és cap argument a favor: no diguis mai «pot» perquè «el bloc ho agrupa» o perquè una altra paraula del bloc sí que ho vol dir.

Respon "pot" NOMÉS si aquella traducció catalana ES FA SERVIR DE DEBÒ per dir el que vol dir aquella paraula anglesa en el sentit del bloc: en la llengua general, en un registre col·loquial, antic o regional, o en una terminologia (p. ex. «secalló» de les fruites seques; «joc» d'«articulació» en anatomia). Una possibilitat remota o forçada («potser en algun context figurat») és "mai".

Respon NOMÉS amb una llista JSON, un element per a cada parella:
[{"n": número, "veredicte": "pot" o "mai", "motiu": "explicació breu en català"}, ...]

"""


def consulta(clau_api: str, prompt: str, model: str) -> list:
    cos = json.dumps({"model": model, "max_tokens": 6000,
                      "messages": [{"role": "user", "content": prompt}]}).encode("utf-8")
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
    raise RuntimeError("La IA no respon. Torna a executar més tard: el que ja s'ha fet és desat.")


def api(clau_api: str, metode: str, url: str, cos=None):
    req = urllib.request.Request(url, data=None if cos is None else json.dumps(cos).encode("utf-8"), method=metode,
                                 headers={"x-api-key": clau_api, "anthropic-version": "2023-06-01",
                                          "content-type": "application/json"})
    for intent in range(4):
        try:
            with urllib.request.urlopen(req, timeout=300) as r:
                return r.read().decode("utf-8")
        except urllib.error.HTTPError as e:
            detall = e.read().decode("utf-8", "replace")[:500]
            if 400 <= e.code < 500 and e.code != 429:
                raise RuntimeError(f"L'API diu {e.code}: {detall}")
            time.sleep(20 * (intent + 1))
        except (urllib.error.URLError, TimeoutError) as e:
            print(f"    error ({e}); torno a provar")
            time.sleep(10 * (intent + 1))
    raise RuntimeError("L'API no respon. Torna a executar més tard.")


URL_LOTS = "https://api.anthropic.com/v1/messages/batches"


def per_lots(clau_api, mem, etapa, peticions, desa):
    """Mode per lots. peticions: {custom_id: (prompt, model)}. Retorna {custom_id: llista JSON} quan el lot
    ha acabat, o None si encara s'ha d'esperar (o si l'acaba d'enviar)."""
    estat = mem.setdefault("lots", {}).get(etapa)
    if not estat:
        if not peticions:
            return {}
        reqs = [{"custom_id": cid, "params": {"model": model, "max_tokens": 8000,
                                              "messages": [{"role": "user", "content": prompt}]}}
                for cid, (prompt, model) in peticions.items()]
        r = json.loads(api(clau_api, "POST", URL_LOTS, {"requests": reqs}))
        mem["lots"][etapa] = {"id": r["id"], "peticions": sorted(peticions)}
        desa()
        print(f"  {etapa}: enviades {len(reqs)} consultes en mode per lots ({r['id']}).")
        print("  Torna a executar aquest script d'aquí unes hores per recollir-les.")
        return None
    r = json.loads(api(clau_api, "GET", f"{URL_LOTS}/{estat['id']}"))
    if r.get("processing_status") != "ended":
        c = r.get("request_counts", {})
        print(f"  {etapa}: encara s'estan fent ({c.get('succeeded', 0)} fetes, {c.get('processing', 0)} pendents). "
              "Torna-ho a provar més tard.")
        return None
    out = {}
    for linia in api(clau_api, "GET", r["results_url"]).splitlines():
        if not linia.strip():
            continue
        x = json.loads(linia)
        if x.get("result", {}).get("type") != "succeeded":
            continue                                   # les que han fallat es tornaran a enviar
        txt = "".join(p.get("text", "") for p in x["result"]["message"].get("content", []))
        m = re.search(r"\[.*\]", txt, re.S)
        try:
            out[x["custom_id"]] = json.loads(m.group(0)) if m else []
        except json.JSONDecodeError:
            pass
    del mem["lots"][etapa]                             # recollit: la propera vegada, si en falten, n'envia un de nou
    print(f"  {etapa}: recollides {len(out)} respostes de {len(estat['peticions'])}.")
    return out


def main():
    tots = blocs_xml()
    blocs = tots if "--tots" in sys.argv else random.Random(LLAVOR).sample(tots, min(MOSTRA, len(tots)))
    # 22/12: els blocs amb UNA sola traducció no es miren: si no encaixa, no es pot amagar (l'entrada
    # quedaria buida). Estalvia un 40% de consultes.
    blocs = [b for b in blocs if len(b[4]) >= 2]
    per_id = {b[0]: b for b in blocs}
    lots = "--tots" in sys.argv
    global MEM
    if lots:
        MEM = MEM_TOTS
    mem = json.loads(MEM.read_text(encoding="utf-8")) if MEM.exists() else {"model_1": MODEL_1, "model_2": MODEL_2, "pas1": {}, "pas2": {}}
    # 23/12: la segona opinió feia servir l'agrupació com a argument («el bloc ho agrupa») i en va salvar massa
    # (hailstone → «pedregada», alderman → «ministre»). --repetir-pas2: es tornen a preguntar els «pot» amb
    # l'enunciat corregit (una sola vegada; els d'abans es guarden a pas2_v1).
    if "--repetir-pas2" in sys.argv and mem.get("pas2_versio", 1) < 2:
        mem["pas2_v1"] = {k: v for k, v in mem["pas2"].items() if v.get("veredicte") == "pot"}
        for k in mem["pas2_v1"]:
            del mem["pas2"][k]
        mem["pas2_versio"] = 2
        MEM.write_text(json.dumps(mem, ensure_ascii=False, indent=1), encoding="utf-8")
        print(f"Segona opinió: es tornen a preguntar {len(mem['pas2_v1'])} parelles que havia salvat («pot»).")
    clau_api = os.environ.get("ANTHROPIC_API_KEY", "").strip()

    def cal_clau():
        if not clau_api:
            sys.exit("No trobo la clau. Escriu primer:\n"
                     "  $env:ANTHROPIC_API_KEY = (Get-Content C:\\ClausAI\\claude_api_key.txt -Raw).Trim()")

    # ── 1. primera passada (prudent) ──
    falten = [b for b in blocs if b[0] not in mem["pas1"]]
    print(f"Blocs: {len(blocs)} · primera passada per fer: {len(falten)}")
    lock = threading.Lock()
    lots1 = [falten[i:i + PER_CONSULTA] for i in range(0, len(falten), PER_CONSULTA)]
    if lots1:
        cal_clau()
    desa = lambda: MEM.write_text(json.dumps(mem, ensure_ascii=False, indent=1), encoding="utf-8")
    if lots and (lots1 or mem.get("lots", {}).get("pas1")):
        cal_clau()
        peticions = {f"p1-{k:05d}": (PROMPT_1 + "\n\n".join(b[2] for b in t), MODEL_1) for k, t in enumerate(lots1, 1)}
        quins = {f"p1-{k:05d}": t for k, t in enumerate(lots1, 1)}
        estat = mem.get("lots", {}).get("pas1")
        if estat:                                      # els blocs del lot enviat (es tornen a calcular igual)
            quins = {cid: t for cid, t in quins.items() if cid in estat["peticions"]}
        res = per_lots(clau_api, mem, "pas1", peticions, desa)
        if res is None:
            return
        for cid, resp in res.items():
            for b in quins.get(cid, []):
                mem["pas1"][b[0]] = [r for r in resp if str(r.get("bloc")) == b[0]]
        desa()
        if len(mem["pas1"]) < len(blocs):
            print(f"  Falten {len(blocs) - len(mem['pas1'])} blocs (consultes que han fallat): torna-ho a executar.")
            return
        lots1 = []

    def fes1(k, tros):
        resp = consulta(clau_api, PROMPT_1 + "\n\n".join(b[2] for b in tros), MODEL_1)
        with lock:
            for b in tros:
                mem["pas1"][b[0]] = [r for r in resp if str(r.get("bloc")) == b[0]]
            MEM.write_text(json.dumps(mem, ensure_ascii=False, indent=1), encoding="utf-8")
            print(f"  pas 1: consulta {k} de {len(lots1)} feta")

    with ThreadPoolExecutor(max_workers=FILS) as ex:
        for f in as_completed([ex.submit(fes1, k, t) for k, t in enumerate(lots1, 1)]):
            f.result()

    # ── 2. segona opinió per a cada «no» ──
    nos = [(id_e, r) for id_e in per_id for r in mem["pas1"].get(id_e, [])]
    clau2 = lambda id_e, r: f"{id_e}|{r.get('eng')}|{r.get('cat')}"
    falten2 = [(id_e, r) for id_e, r in nos if clau2(id_e, r) not in mem["pas2"]]
    print(f"«No» de la primera passada: {len(nos)} · segona opinió per fer: {len(falten2)}")
    lots2 = [falten2[i:i + 15] for i in range(0, len(falten2), 15)]
    if lots2:
        cal_clau()
    if lots and (lots2 or mem.get("lots", {}).get("pas2")):
        cal_clau()
        def text2(tros):
            return PROMPT_2 + "\n\n".join(f"PARELLA {n}: paraula anglesa «{r.get('eng')}» — traducció «{r.get('cat')}»\n"
                                           f"{per_id[id_e][2]}" for n, (id_e, r) in enumerate(tros, 1))
        peticions = {f"p2-{k:05d}": (text2(t), MODEL_2) for k, t in enumerate(lots2, 1)}
        quins = {f"p2-{k:05d}": t for k, t in enumerate(lots2, 1)}
        res = per_lots(clau_api, mem, "pas2", peticions, desa)
        if res is None:
            return
        for cid, resp in res.items():
            rr = {int(x.get("n", 0)): x for x in resp if str(x.get("n", "")).isdigit()}
            for n, (id_e, r) in enumerate(quins.get(cid, []), 1):
                x = rr.get(n, {})
                mem["pas2"][clau2(id_e, r)] = {"veredicte": x.get("veredicte", "pot"), "motiu": x.get("motiu", "")}
        desa()
        if any(clau2(i, r) not in mem["pas2"] for i, r in nos):
            print("  Falten respostes de la segona opinió: torna-ho a executar.")
            return
        lots2 = []

    def fes2(k, tros):
        text = "\n\n".join(f"PARELLA {n}: paraula anglesa «{r.get('eng')}» — traducció «{r.get('cat')}»\n"
                            f"{per_id[id_e][2]}" for n, (id_e, r) in enumerate(tros, 1))
        resp = {int(x.get("n", 0)): x for x in consulta(clau_api, PROMPT_2 + text, MODEL_2) if str(x.get("n", "")).isdigit()}
        with lock:
            for n, (id_e, r) in enumerate(tros, 1):
                x = resp.get(n, {})
                mem["pas2"][clau2(id_e, r)] = {"veredicte": x.get("veredicte", "pot"), "motiu": x.get("motiu", "")}
            MEM.write_text(json.dumps(mem, ensure_ascii=False, indent=1), encoding="utf-8")
            print(f"  pas 2: consulta {k} de {len(lots2)} feta")

    with ThreadPoolExecutor(max_workers=FILS) as ex:
        for f in as_completed([ex.submit(fes2, k, t) for k, t in enumerate(lots2, 1)]):
            f.result()

    # ── resultats ──
    v1 = json.loads(MEM_V1.read_text(encoding="utf-8"))["respostes"] if MEM_V1.exists() else {}
    files, n = [], Counter()
    parelles = sum(len(b[3]) * len(b[4]) for b in blocs)
    for id_e, r in nos:
        b = per_id[id_e]
        petit = len(b[3]) <= PETIT_ENG and len(b[4]) <= PETIT_CAT
        s2 = mem["pas2"].get(clau2(id_e, r), {})
        confirmat = s2.get("veredicte") == "mai"
        if confirmat:
            que = "AMAGAR (grup petit)" if petit else "AMAGAR (grup gran: proposar a Softcatalà partir el bloc)"
        else:
            que = "es queda (la segona opinió diu que pot anar)"
        n[que] += 1
        abans = next((x.get("veredicte") for x in v1.get(id_e, []) if x.get("eng") == r.get("eng") and x.get("cat") == r.get("cat")), "bé")
        files.append({"que fem": que, "eng": r.get("eng"), "cat": r.get("cat"), "motiu 1": r.get("motiu", ""),
                      "segona opinió": s2.get("veredicte", ""), "motiu 2": s2.get("motiu", ""),
                      "1a mesura": abans, "totes les eng": " | ".join(b[3]), "totes les cat": " | ".join(b[4]),
                      "id_e": id_e, "revisio": ""})
    if lots:                                           # la llista que fa servir el pas 03
        amagar = [{"grup": per_id[f["id_e"]][3], "eng": f["eng"], "cat": f["cat"], "motiu": f["motiu 1"]}
                  for f in files if f["que fem"].startswith("AMAGAR")]
        AMAGAR_JSON.write_text(json.dumps({"descripcio": "Traduccions de grup que no encaixen amb una paraula del grup "
                                           "(grups_prudent_v6.py, Sonnet dues vegades). Les treu el pas 03, només del "
                                           "bloc d'aquella paraula.", "amagar": amagar}, ensure_ascii=False, indent=1),
                               encoding="utf-8")
        print(f"→ {AMAGAR_JSON} ({len(amagar)} traduccions per amagar; les treu el pas 03)")
    no_v1 = sum(1 for id_e in per_id for x in v1.get(id_e, []) if x.get("veredicte") == "no")
    from openpyxl import Workbook
    from openpyxl.styles import Font
    wb = Workbook()
    ws = wb.active
    ws.title = "resum"
    for fila in [["", "quantes"], ["blocs", len(blocs)], ["parelles (paraula × traducció)", parelles],
                 ["«no» a la 1a mesura (mesura_grups_v6)", no_v1],
                 ["«no» a la primera passada prudent", len(nos)]] + [[k, v] for k, v in n.most_common()]:
        ws.append(fila)
    ws.column_dimensions["A"].width = 50
    ws2 = wb.create_sheet("parelles")
    cols = ["que fem", "eng", "cat", "motiu 1", "segona opinió", "motiu 2", "1a mesura", "totes les eng",
            "totes les cat", "id_e", "revisio"]
    ws2.append(cols)
    for f in sorted(files, key=lambda x: (x["que fem"], x["id_e"])):
        ws2.append([f[c] for c in cols])
    for c, w in zip("ABCDEFGHIJK", [38, 24, 22, 50, 10, 50, 10, 45, 45, 14, 18]):
        ws2.column_dimensions[c].width = w
    for w_ in (ws, ws2):
        for c in w_[1]:
            c.font = Font(bold=True)
    ws2.freeze_panes = "B2"
    ws2.auto_filter.ref = ws2.dimensions
    if MEM_SONNET.exists() and "--tots" not in sys.argv:
        ms = json.loads(MEM_SONNET.read_text(encoding="utf-8"))
        conf = lambda m: {k for k, v in m.get("pas2", {}).items() if v.get("veredicte") == "mai"
                          and k.split("|")[0] in per_id}
        a, b_ = conf(ms), conf(mem)
        ws3 = wb.create_sheet("comparació")
        ws3.append(["", "quantes"])
        ws3.append(["«no» confirmats amb Sonnet (21/12)", len(a)])
        ws3.append(["«no» confirmats ara (Haiku + Sonnet)", len(b_)])
        ws3.append(["a tots dos", len(a & b_)])
        ws3.append(["només Sonnet (Haiku se'ls ha escapat)", len(a - b_)])
        ws3.append(["només ara (nous)", len(b_ - a)])
        ws3.append([])
        for etiq, conj in (("només Sonnet", a - b_), ("només ara", b_ - a)):
            for k in sorted(conj):
                ws3.append([etiq, k])
        ws3.column_dimensions["A"].width = 45
        ws3.column_dimensions["B"].width = 70
        print(f"Comparació amb el 21/12: Sonnet {len(a)} · ara {len(b_)} · a tots dos {len(a & b_)} · "
              f"escapats {len(a - b_)} · nous {len(b_ - a)}")
    wb.save(SORTIDA)
    print(f"{len(blocs)} blocs, {parelles} parelles · «no» abans: {no_v1} · ara (pas 1): {len(nos)}")
    for k, v in n.most_common():
        print(f"  {k}: {v}")
    print(f"→ {SORTIDA}")


if __name__ == "__main__":
    main()
