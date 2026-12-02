"""
ordre_ia.py — eina de preparació (no és un pas): demana a la IA l'ORDRE D'ÚS
  1. de les accepcions de cada entrada amb 3 o més accepcions (bank: «banc» abans
     que «biobanc»; run: «córrer» abans que la carrera de beisbol);
  2. dels homògrafs d'un mateix POS (date: «data» abans que «dàtil»).
Decidit l'1/11: l'ordre de l'XML entre accepcions no diu res, el número d'etim del
Wiktionary tampoc, i l'encaix amb els sentits del Wiktionary encerta només de vegades.

Les respostes es desen a memoria\\ordre_ia_v5.json a mesura que arriben (si es
talla, continua on era; no es pregunta mai dues vegades el mateix). El muntatge
(pas 13) les fa servir; on no n'hi ha, ordena amb les regles simples.

CLAU: $env:ANTHROPIC_API_KEY = (Get-Content C:\\dick_v4\\claude_api_key.txt -Raw).Trim()
ÚS (des de C:\\dicK):   python scripts\\ordre_ia.py            (--prova N: només N consultes)
ENTRADA: json\\12_amfitrio.json
SORTIDA: memoria\\ordre_ia_v5.json · control\\ordre_ia_errors.txt (les respostes que no s'han pogut fer servir)
"""
from __future__ import annotations

import json
import os
import re
import sys
import threading
import time
import urllib.error
import urllib.request
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

ARREL = Path(__file__).resolve().parent.parent
ENTRADA = ARREL / "json" / "12_amfitrio.json"
MEM = ARREL / "memoria" / "ordre_ia_v5.json"
MODEL = "claude-sonnet-5-5"
FILS = 4
MAX_ACC_PER_CONSULTA = 60

PROMPT_ACC = """Ets un lexicògraf d'un diccionari anglès-català per a lectors de novel·les i de textos generals.
Per a cada PARAULA anglesa tens les seves ACCEPCIONS (cadascuna amb un identificador, les traduccions catalanes i, si n'hi ha, l'àrea, la definició i les marques).
Ordena-les de la MÉS USUAL a la MENYS USUAL en l'anglès corrent: primer el sentit que un lector trobarà més sovint; els sentits tècnics, d'una àrea especialitzada, rars, antics o d'argot, al final.
Has de retornar TOTS els identificadors de cada paraula, cadascun una sola vegada.

Respon NOMÉS amb una llista JSON:
[{"paraula": "clau exacta", "ordre": ["id1", "id2", ...]}, ...]

"""
PROMPT_HOM = """Ets un lexicògraf d'un diccionari anglès-català per a lectors de novel·les.
Cada PARAULA anglesa té diversos HOMÒGRAFS del mateix POS (paraules d'origen diferent que s'escriuen igual). Ordena'ls de l'homògraf MÉS USUAL al menys usual en l'anglès corrent (date: «data» abans que «dàtil»).
Has de retornar TOTS els identificadors de cada paraula.

Respon NOMÉS amb una llista JSON:
[{"paraula": "clau exacta", "ordre": ["id1", "id2", ...]}, ...]

"""


REGISTRE_ERRORS = ARREL / "control" / "ordre_ia_errors.txt"
_pany_err = threading.Lock()


def apunta_error(motiu: str, txt: str):
    with _pany_err:
        REGISTRE_ERRORS.parent.mkdir(exist_ok=True)
        with open(REGISTRE_ERRORS, "a", encoding="utf-8") as f:
            f.write(f"=== {time.strftime('%H:%M:%S')} {motiu}\n{txt[:1500]}\n\n")


def llegeix_llista(txt: str) -> list:
    """La primera llista JSON vàlida del text (encara que després hi hagi més text amb claudàtors)."""
    dec = json.JSONDecoder()
    for i, c in enumerate(txt):
        if c == "[":
            try:
                obj, _ = dec.raw_decode(txt[i:])
                if isinstance(obj, list):
                    return obj
            except json.JSONDecodeError:
                continue
    return []


def consulta(clau_api: str, prompt: str, text: str) -> list:
    cos = json.dumps({"model": MODEL, "max_tokens": 16000,
                      "messages": [{"role": "user", "content": prompt + text}]}).encode("utf-8")
    req = urllib.request.Request("https://api.anthropic.com/v1/messages", data=cos, method="POST",
                                 headers={"x-api-key": clau_api, "anthropic-version": "2023-06-01",
                                          "content-type": "application/json"})
    for intent in range(5):
        try:
            with urllib.request.urlopen(req, timeout=300) as r:
                resp = json.loads(r.read().decode("utf-8"))
            txt = "".join(p.get("text", "") for p in resp.get("content", []))
            res = llegeix_llista(txt)
            if not res:
                apunta_error(f"resposta sense llista (stop_reason {resp.get('stop_reason')})", txt)
            return res
        except urllib.error.HTTPError as e:
            detall = e.read().decode("utf-8", "replace")[:300]
            if 400 <= e.code < 500 and e.code != 429:
                raise RuntimeError(f"L'API diu {e.code}: {detall}")
            time.sleep(30 * (intent + 1))
        except (urllib.error.URLError, TimeoutError, ConnectionError) as e:
            time.sleep(15 * (intent + 1))
    apunta_error("cinc intents fallits", "")
    return []


def nucli(b) -> str:
    t = b["eng_text"]
    return re.sub(r"^(not )?to ", "", t) if b["POS_eng"] == "v" or b.get("to_infinitiu") else t


def desc(b) -> str:
    parts = ["; ".join(c["cat_text"] for c in b["cats"])[:150]]
    if b.get("area"):
        parts.append("àrea: " + " ".join(b["area"]))
    if b.get("def_eng"):
        parts.append("def: " + b["def_eng"][:120])
    marques = [t for t in (b.get("tags_eng") or [])] + ([b["grammar_eng"]] if b.get("grammar_eng") else [])
    if marques:
        parts.append("marques: " + " ".join(marques))
    if b.get("remark_eng"):
        parts.append("remark: " + b["remark_eng"][:80])
    return " | ".join(parts)


def main():
    global MODEL
    prova = int(sys.argv[sys.argv.index("--prova") + 1]) if "--prova" in sys.argv else None
    if "--model" in sys.argv:
        MODEL = sys.argv[sys.argv.index("--model") + 1]
    clau_api = os.environ.get("ANTHROPIC_API_KEY", "").strip()
    blocs = json.loads(ENTRADA.read_text(encoding="utf-8"))
    mem = json.loads(MEM.read_text(encoding="utf-8")) if MEM.exists() else {"accepcions": {}, "homografs": {}}

    entrades = defaultdict(list)
    for b in blocs:
        if b.get("amfitrio") or b.get("variant_de") or b.get("see"):
            continue
        pos = "v" if b.get("to_infinitiu") else b["POS_eng"]
        entrades[(nucli(b), pos, b.get("etim") or "")].append(b)

    def sig(xs):
        return "|".join(sorted(x["id"] for x in xs))

    # 1. accepcions
    feina_acc = []
    for (w, pos, e), xs in entrades.items():
        if len(xs) < 3:
            continue
        clau = f"{w}|{pos}|{e}"
        if mem["accepcions"].get(clau, {}).get("sig") == sig(xs):
            continue
        feina_acc.append((clau, xs))
    # 2. homògrafs (mateixa grafia i POS, etims diferents)
    per_wp = defaultdict(dict)
    for (w, pos, e), xs in entrades.items():
        per_wp[(w, pos)][e] = xs
    feina_hom = []
    for (w, pos), ets in per_wp.items():
        if len(ets) < 2:
            continue
        clau = f"{w}|{pos}"
        s = "|".join(sorted(f"{e}:{len(xs)}" for e, xs in ets.items()))
        if mem["homografs"].get(clau, {}).get("sig") == s:
            continue
        feina_hom.append((clau, ets, s))

    # lots
    lots = []
    lot, n = [], 0
    for clau, xs in sorted(feina_acc, key=lambda t: len(t[1])):
        if lot and n + len(xs) > MAX_ACC_PER_CONSULTA:
            lots.append(("acc", lot))
            lot, n = [], 0
        lot.append((clau, xs))
        n += len(xs)
    if lot:
        lots.append(("acc", lot))
    for i in range(0, len(feina_hom), 25):
        lots.append(("hom", feina_hom[i:i + 25]))
    if prova:
        lots = lots[:prova]
    print(f"Accepcions: {len(feina_acc)} entrades per preguntar · homògrafs: {len(feina_hom)} paraules · "
          f"{len(lots)} consultes ({FILS} alhora)")
    if not lots:
        return
    if not clau_api:
        sys.exit("No trobo la clau. Escriu primer:\n"
                 "  $env:ANTHROPIC_API_KEY = (Get-Content C:\\dick_v4\\claude_api_key.txt -Raw).Trim()")

    pany = threading.Lock()
    fetes = [0]

    def fes(tipus, lot, fondaria=0):
        """Pregunta un lot; el que no torni bé es torna a preguntar en lots més petits (fins a 3 vegades)."""
        _fes(tipus, lot)
        desat = mem["accepcions"] if tipus == "acc" else mem["homografs"]
        falten = [t for t in lot if t[0] not in desat]
        if falten and fondaria < 3:
            if len(falten) > 1:
                mig = len(falten) // 2
                fes(tipus, falten[:mig], fondaria + 1)
                fes(tipus, falten[mig:], fondaria + 1)
            else:
                fes(tipus, falten, fondaria + 1)
        elif falten:
            apunta_error("sense resposta completa després de 3 intents", ", ".join(t[0] for t in falten))
        if fondaria == 0:
            with pany:
                fetes[0] += 1
                print(f"  consulta {fetes[0]} de {len(lots)}")

    def _fes(tipus, lot):
        if tipus == "acc":
            text = []
            for clau, xs in lot:
                text.append(f"PARAULA «{clau}»:\n" + "\n".join(f"  {x['id']}: {desc(x)}" for x in xs))
            res = consulta(clau_api, PROMPT_ACC, "\n\n".join(text))
            with pany:
                for r in res:
                    clau = r.get("paraula")
                    xs = dict(lot).get(clau)
                    if xs is None:
                        continue
                    ids = [i for i in r.get("ordre", []) if i in {x["id"] for x in xs}]
                    if len(set(ids)) == len(xs):
                        mem["accepcions"][clau] = {"ordre": ids, "sig": sig(xs), "model": MODEL}
        else:
            text = []
            for clau, ets, _ in lot:
                linies = []
                for e, xs in ets.items():
                    hid = f"etim{e or '-'}"
                    linies.append(f"  {hid}: " + " / ".join("; ".join(c["cat_text"] for c in x["cats"])[:60]
                                                          for x in xs[:5]))
                text.append(f"PARAULA «{clau}»:\n" + "\n".join(linies))
            res = consulta(clau_api, PROMPT_HOM, "\n\n".join(text))
            with pany:
                for r in res:
                    m = next((t for t in lot if t[0] == r.get("paraula")), None)
                    if not m:
                        continue
                    clau, ets, s = m
                    valids = {f"etim{e or '-'}" for e in ets}
                    ids = [i for i in r.get("ordre", []) if i in valids]
                    if len(set(ids)) == len(valids):
                        mem["homografs"][clau] = {"ordre": [i[4:] if i != "etim-" else "" for i in ids],
                                                  "sig": s, "model": MODEL}
        with pany:
            MEM.write_text(json.dumps(mem, ensure_ascii=False), encoding="utf-8")

    with ThreadPoolExecutor(max_workers=FILS) as ex:
        for f in as_completed([ex.submit(fes, t, l) for t, l in lots]):
            f.result()
    print(f"Desat: {len(mem['accepcions'])} entrades i {len(mem['homografs'])} paraules amb homògrafs → {MEM}")


if __name__ == "__main__":
    main()
