"""
remapejar_ordre_v6.py — l'ordre d'ús de la IA (memoria\\ordre_ia_v5.json) amb els ids nous de la v6
═══════════════════════════════════════════════════════════════════════════════
Es fa UNA SOLA VEGADA, després del pas 12 de la v6 (20/12/2026). La memòria de l'ordre guarda les
accepcions pels ids dels blocs (fitxer_e_eng), i a la v6 han canviat quasi tots perquè Softcatalà
ha afegit entrades: sense això, ordre_ia.py tornaria a preguntar ~9.600 entrades i el pas 13
ordenaria quasi tot amb les regles simples.

Per a cada entrada de la memòria (paraula|POS|etim): agafa els blocs de la v5 (C:\\dicK_v5\\json)
i els de la v6 de la mateixa entrada, i els aparella PEL CONTINGUT (traduccions, definició,
àrea, grammar, tags…). Si TOTS els blocs de la v6 tenen parella, l'ordre es tradueix als ids nous;
si n'hi ha de nous o de canviats, l'entrada es treu de la memòria i ordre_ia.py la tornarà a preguntar.
Els homògrafs (paraula|POS) van per número d'etim: no cal tocar-los.

Abans de res fa una còpia: memoria\\ordre_ia_v5_abans_v6.json.

ÚS (des de C:\\dicK):   python scripts\\remapejar_ordre_v6.py
ENTRADA: C:\\dicK_v5\\json\\12_amfitrio.json · json\\12_amfitrio.json · memoria\\ordre_ia_v5.json
SORTIDA: memoria\\ordre_ia_v5.json (actualitzat) · control\\remapejar_ordre_v6.txt
"""
from __future__ import annotations

import json
import re
import shutil
from collections import Counter, defaultdict
from pathlib import Path

ARREL = Path(__file__).resolve().parent.parent
V5 = ARREL.parent / "dicK_v5" / "json" / "12_amfitrio.json"
V6 = ARREL / "json" / "12_amfitrio.json"
MEM = ARREL / "memoria" / "ordre_ia_v5.json"
COPIA = ARREL / "memoria" / "ordre_ia_v5_abans_v6.json"
INFORME = ARREL / "control" / "remapejar_ordre_v6.txt"


def nucli(b):
    t = b["eng_text"]
    return re.sub(r"^to ", "", t) if (b.get("POS_eng") == "v" or b.get("to_infinitiu")) else t


def entrades(blocs):
    out = defaultdict(list)
    for b in blocs:
        if b.get("amfitrio") or b.get("variant_de") or b.get("see"):
            continue
        pos = "v" if b.get("to_infinitiu") else b["POS_eng"]
        out[f"{nucli(b)}|{pos}|{b.get('etim') or ''}"].append(b)
    return out


def contingut(b) -> str:
    """El que fa que una accepció sigui aquella accepció (sense ids ni pronúncia)."""
    cats = sorted((c.get("cat_text") or "", c.get("POS_cat") or "") for c in b.get("cats") or [])
    return json.dumps([b.get("eng_text"), cats, b.get("def_eng") or "", b.get("def_cat") or "",
                       sorted(b.get("area") or []), b.get("grammar_eng") or "", sorted(b.get("tags_eng") or []),
                       b.get("remark_eng") or "", b.get("scientific_name") or ""], ensure_ascii=False)


def main():
    v5 = entrades(json.loads(V5.read_text(encoding="utf-8")))
    v6 = entrades(json.loads(V6.read_text(encoding="utf-8")))
    mem = json.loads(MEM.read_text(encoding="utf-8"))
    shutil.copyfile(MEM, COPIA)
    n, tretes = Counter(), []
    for clau, r in list(mem["accepcions"].items()):
        xs5, xs6 = v5.get(clau, []), v6.get(clau, [])
        if not xs6:
            n["l'entrada ja no existeix a la v6 (es deixa)"] += 1
            continue
        sig6 = "|".join(sorted(b["id"] for b in xs6))
        if r.get("sig") == sig6:
            n["igual (no cal fer res)"] += 1
            continue
        per_cont5 = defaultdict(list)
        for b in xs5:
            per_cont5[contingut(b)].append(b["id"])
        de5a6, lliures = {}, defaultdict(list)
        for b in xs6:
            lliures[contingut(b)].append(b["id"])
        ok = True
        for cont, ids6 in lliures.items():
            ids5 = per_cont5.get(cont, [])
            if len(ids5) != len(ids6):
                ok = False
                break
            de5a6.update(zip(sorted(ids5), sorted(ids6)))
        if ok and all(i in de5a6 for i in r["ordre"]) and len(r["ordre"]) == len(xs6):
            r["ordre"] = [de5a6[i] for i in r["ordre"]]
            r["sig"] = sig6
            n["traduïda als ids nous"] += 1
        else:
            del mem["accepcions"][clau]
            tretes.append(clau)
            n["canviada: es torna a preguntar"] += 1
    MEM.write_text(json.dumps(mem, ensure_ascii=False, indent=0), encoding="utf-8")
    INFORME.parent.mkdir(exist_ok=True)
    INFORME.write_text("\n".join(f"{k}: {v}" for k, v in n.most_common()) +
                       "\n\nTretes (es tornaran a preguntar):\n" + "\n".join(tretes), encoding="utf-8")
    for k, v in n.most_common():
        print(f"  {k}: {v}")
    print(f"→ {MEM} (còpia: {COPIA.name}) · informe: {INFORME}")


if __name__ == "__main__":
    main()
