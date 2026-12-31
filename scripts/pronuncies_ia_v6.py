"""
pronuncies_ia_v6.py — eina de preparació (no és un pas): demana a la IA la
pronúncia (US i UK) de les entrades d'UNA paraula (també amb guionet) que no en
tenen ni de Softcatalà ni del Wiktionary. Decidit el 29/12/2026: la prova de
compondre-les a partir de les parts s'equivocava en 1 de cada 4.

NO TOCA EL DICCIONARI: desa les respostes a memoria\\pronuncies_ia_v6.json
(clau «paraula|POS|etim»), i el muntatge (pas 13) les fa servir en últim lloc:
Softcatalà > Wiktionary > IA. Mai no es pregunta dues vegades la mateixa.

ÚS (des de C:\\dicK, després del pas 13):
  python scripts\\pronuncies_ia_v6.py --prova   50 paraules a l'atzar, ara mateix,
                                                  i un Excel per revisar-les
  python scripts\\pronuncies_ia_v6.py --tots    la resta en MODE PER LOTS (meitat
          de preu): la 1a vegada envia; tornar-lo a executar unes hores després
          per recollir les respostes
CLAU: $env:ANTHROPIC_API_KEY = (Get-Content C:\\ClausAI\\claude_api_key.txt -Raw).Trim()
ENTRADA: json\\13_muntatge.json · wiktionary\\pronuncies_kaikki.json
SORTIDA: memoria\\pronuncies_ia_v6.json · control\\pronuncies_ia_v6.xlsx
"""
import json
import os
import random
import re
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

ARREL = Path(__file__).resolve().parent.parent
ENTRADA = ARREL / "json" / "13_muntatge.json"
KAIKKI = ARREL / "wiktionary" / "pronuncies_kaikki.json"
MEM = ARREL / "memoria" / "pronuncies_ia_v6.json"
CONTROL = ARREL / "control" / "pronuncies_ia_v6.xlsx"
MODEL = "claude-sonnet-5-5"
PER_CONSULTA = 100
URL = "https://api.anthropic.com/v1/messages"
URL_LOTS = "https://api.anthropic.com/v1/messages/batches"
POS_KAIKKI = {"n": "noun", "pl_n": "noun", "v": "verb", "adj": "adj", "adv": "adv", "prep": "prep",
              "pron": "pron", "conj": "conj", "ij": "intj", "det": "det", "num": "num", "prop_n": "name"}

PROMPT = """Ets un fonetista anglès. Per a cada paraula anglesa de la llista (amb la categoria i unes traduccions catalanes, perquè sàpigues quin sentit és: tear «llàgrima» ≠ tear «estrip»), dona la pronúncia en IPA FONOLÒGICA (ampla, com els diccionaris Oxford/Cambridge), americana (US) i britànica (UK).

ESTIL (és el que ja fem servir al diccionari; segueix-lo exactament):
- Accent primari ˈ i secundari ˌ davant de la síl·laba. Sense barres / /, sense punts de síl·laba, sense lligadures (tʃ, dʒ), r i no ɹ, e i no ɛ.
- US: dictionary ˈdɪkʃəˌneri · water ˈwɔtər · hot hɑt · thought θɔt · nurse nɜːrs · idea aɪˈdiə · hair her · car kɑr · go ɡoʊ · happy ˈhæpi
- UK: dictionary ˈdɪkʃənəri · water ˈwɔːtə · hot hɒt · thought θɔːt · nurse nɜːs · idea aɪˈdɪə · hair heə · car kɑː · go ɡəʊ · happy ˈhæpi
- Si hi ha dues pronúncies molt corrents, separa-les amb coma (either: US ˈiðər, ˈaɪðər). Normalment, només una.
- Si és una SIGLA o una ABREVIATURA que es lletreja o que no es pronuncia com a paraula (Rx, SP, kg), o si no la coneixes, deixa "us" i "uk" buits: no t'inventis res.

Respon NOMÉS amb una llista JSON: [{"n": 1, "us": "...", "uk": "..."}, ...], una per paraula, amb el mateix número.

PARAULES:
"""


def api(clau_api, metode, url, cos=None):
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


def llista_json(txt):
    m = re.search(r"\[.*\]", txt, re.S)
    try:
        return json.loads(m.group(0)) if m else []
    except json.JSONDecodeError:
        return []


def pendents():
    """Les entrades d'una paraula sense pronúncia de Softcatalà ni del Wiktionary (mateix POS)."""
    es = json.loads(ENTRADA.read_text(encoding="utf-8"))
    kk = json.loads(KAIKKI.read_text(encoding="utf-8"))["pronuncies"] if KAIKKI.exists() else {}
    wk = {(k.split("|")[0].lower(), k.split("|")[1]) for k in kk}
    out, vistes = [], set()
    for e in es:
        w = e["paraula"]
        if e.get("ghost") or e.get("pron") or " " in w.strip():
            continue
        if (w.lower(), POS_KAIKKI.get(e["pos"], "")) in wk:
            continue                                     # el muntatge farà servir la del Wiktionary
        clau = f"{w}|{e['pos']}|{e.get('etim') or ''}"
        if clau in vistes:
            continue
        vistes.add(clau)
        trad = []
        for a in e.get("accepcions") or []:
            for t in a.get("traduccions") or []:
                if t["text"] not in trad:
                    trad.append(t["text"])
        out.append((clau, f"{w} ({e['pos']}) «{'; '.join(trad[:4])}»"))
    return out


def text_consulta(tros):
    return PROMPT + "\n".join(f"{i}. {t}" for i, (_, t) in enumerate(tros, 1))


def desa_resp(mem, tros, resp):
    per_n = {int(x["n"]): x for x in resp if str(x.get("n", "")).isdigit()}
    n_ok = 0
    for i, (clau, _) in enumerate(tros, 1):
        x = per_n.get(i)
        if x is None:
            continue
        mem["respostes"][clau] = {"us": (x.get("us") or "").strip(" /"), "uk": (x.get("uk") or "").strip(" /"),
                                  "model": MODEL}
        n_ok += 1
    return n_ok


def excel(mem, claus):
    import openpyxl
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "pronuncies"
    ws.append(["paraula", "POS", "US", "UK", "bé? (deixa-ho buit si està bé; si no, escriu-hi la bona o «treure»)"])
    for c in claus:
        r = mem["respostes"].get(c)
        if r:
            w, p, _ = c.split("|")
            ws.append([w, p, r["us"], r["uk"], ""])
    for col, amp in zip("ABCDE", (24, 8, 28, 28, 40)):
        ws.column_dimensions[col].width = amp
    CONTROL.parent.mkdir(exist_ok=True)
    wb.save(CONTROL)
    print(f"Excel per revisar: {CONTROL}")


def main():
    if not ENTRADA.exists():
        sys.exit(f"No trobo {ENTRADA}: executa abans el pas 13.")
    mem = json.loads(MEM.read_text(encoding="utf-8")) if MEM.exists() else {"model": MODEL, "respostes": {}}

    def desa():
        MEM.write_text(json.dumps(mem, ensure_ascii=False, indent=0), encoding="utf-8")

    totes = pendents()
    falten = [x for x in totes if x[0] not in mem["respostes"]]
    print(f"Entrades d'una paraula sense pronúncia (ni Softcatalà ni Wiktionary): {len(totes)} "
          f"· ja respostes: {len(totes) - len(falten)} · falten: {len(falten)}")
    if "--prova" not in sys.argv and "--tots" not in sys.argv:
        sys.exit("Indica --prova (50 paraules ara) o --tots (la resta, per lots).")
    clau_api = os.environ.get("ANTHROPIC_API_KEY", "").strip()
    if not clau_api:
        sys.exit("No trobo la clau. Escriu primer:\n"
                 "  $env:ANTHROPIC_API_KEY = (Get-Content C:\\ClausAI\\claude_api_key.txt -Raw).Trim()")

    if "--prova" in sys.argv:
        mostra = random.Random(20261229).sample(totes, min(50, len(totes)))
        tros = [x for x in mostra if x[0] not in mem["respostes"]]
        if tros:
            r = json.loads(api(clau_api, "POST", URL, {"model": MODEL, "max_tokens": 8000,
                                                       "messages": [{"role": "user", "content": text_consulta(tros)}]}))
            txt = "".join(p.get("text", "") for p in r.get("content", []))
            print(f"Prova: {desa_resp(mem, tros, llista_json(txt))} respostes de {len(tros)}")
            desa()
        excel(mem, [c for c, _ in mostra])
        return

    # --tots: mode per lots
    estat = mem.get("lot")
    if not estat:
        if not falten:
            print("No en falta cap.")
            excel(mem, [c for c, _ in totes])
            return
        lots = [falten[i:i + PER_CONSULTA] for i in range(0, len(falten), PER_CONSULTA)]
        reqs = [{"custom_id": f"p-{k:05d}", "params": {"model": MODEL, "max_tokens": 12000,
                                                       "messages": [{"role": "user", "content": text_consulta(t)}]}}
                for k, t in enumerate(lots, 1)]
        r = json.loads(api(clau_api, "POST", URL_LOTS, {"requests": reqs}))
        mem["lot"] = {"id": r["id"], "trossos": {f"p-{k:05d}": [c for c, _ in t] for k, t in enumerate(lots, 1)},
                      "textos": {f"p-{k:05d}": [x for _, x in t] for k, t in enumerate(lots, 1)}}
        desa()
        print(f"Enviades {len(reqs)} consultes en mode per lots ({r['id']}).")
        print("Torna a executar aquest script (amb --tots) d'aquí unes hores per recollir-les.")
        return
    r = json.loads(api(clau_api, "GET", f"{URL_LOTS}/{estat['id']}"))
    if r.get("processing_status") != "ended":
        c = r.get("request_counts", {})
        print(f"Encara s'estan fent ({c.get('succeeded', 0)} fetes, {c.get('processing', 0)} pendents). "
              "Torna-ho a provar més tard.")
        return
    n_ok = n_resp = 0
    for linia in api(clau_api, "GET", r["results_url"]).splitlines():
        if not linia.strip():
            continue
        x = json.loads(linia)
        cid = x.get("custom_id")
        if x.get("result", {}).get("type") != "succeeded" or cid not in estat["trossos"]:
            continue
        txt = "".join(p.get("text", "") for p in x["result"]["message"].get("content", []))
        tros = list(zip(estat["trossos"][cid], estat["textos"][cid]))
        n_ok += desa_resp(mem, tros, llista_json(txt))
        n_resp += 1
    del mem["lot"]
    desa()
    print(f"Recollides {n_resp} consultes · {n_ok} pronúncies desades. Si en falten, torna a executar --tots.")
    excel(mem, [c for c, _ in totes])


if __name__ == "__main__":
    main()
