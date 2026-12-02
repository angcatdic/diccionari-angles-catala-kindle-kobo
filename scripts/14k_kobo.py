"""
14k_kobo.py — PAS 14 per al KOBO: el diccionari en format dicthtml (dicthtml-en-ca.zip)
═══════════════════════════════════════════════════════════════════════════════
Llegeix el mateix JSON del pas 13 que el Kindle i pinta cada entrada amb el mateix Pintor del pas 14
(capçalera, línia 2, línia 3, accepcions, locucions). Només canvia l'embolcall:

  Kindle:  <idx:entry> <idx:orth value=…><idx:infl><idx:iform …/>…  (lupa)  … </idx:entry>
  Kobo:    <w><a name="paraula" /><var><variant name="forma"/>…</var> … </w>

Format (documentat a pgaskin.net/dictutil, «dicthtml v2», firmware 4.7.10364+):
  - un fitxer per prefix (les dues primeres lletres en minúscula: «ba.html», «11.html» per a la resta),
    comprimit amb gzip; una entrada va a cada fitxer del prefix de la paraula i de les seves formes;
  - «words»: un índex marisa-trie amb totes les paraules i formes (per a la cerca i l'autocompletar);
  - les formes (variants) en minúscula; el Kobo les busca en minúscula.
El Kobo no llegeix fulls d'estil: els dos estils del Kindle (exemples i usages) van posats a cada línia.
Els «see» del Kindle són enllaços; aquí, text subratllat (els enllaços entre fitxers no van al Kobo).

ÚS (des de C:\\dicK):   python scripts\\14k_kobo.py
ENTRADA: json\\13_muntatge.json
SORTIDA: kobo\\dicthtml-en-ca.zip
INSTAL·LAR: copiar-lo a la carpeta .kobo\\custom-dict\\ del Kobo (carpeta amagada).
"""
from __future__ import annotations

import gzip
import importlib.util
import json
import re
import sys
import unicodedata
import zipfile
from collections import Counter, defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from esquema import M                     # noqa: E402
from control import Control, ARREL       # noqa: E402

try:
    import marisa_trie
except ImportError:
    sys.exit("Cal la llibreria marisa-trie. Escriu:  pip install marisa-trie")

NOM_PAS = "14k_kobo"
ENTRADA = ARREL / "json" / "13_muntatge.json"
SORTIDA = ARREL / "kobo" / "dicthtml-en-ca.zip"

_spec = importlib.util.spec_from_file_location("pas14", Path(__file__).resolve().parent / "14_generar_xhtml.py")
_p14 = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_p14)

ESTILS = {"sent_line": "display:block;margin-left:2.2em",
          "usage_line": "display:block;margin-left:3.2em"}


def prefix(w: str) -> str:
    """El prefix del fitxer, com el calcula el Kobo (dictutil, kobodict.WordPrefix)."""
    p = list(w.split("\x00")[0][:2].lower())
    while p and p[0].isspace():
        p.pop(0)
    while p and p[-1].isspace():
        p.pop()
    if not p:
        return "11"
    if "CYRILLIC" in unicodedata.name(p[0], ""):
        return "".join(p)
    while len(p) < 2:
        p.append("a")
    if not (p[0].isalpha() and p[1].isalpha()):
        return "11"
    return "".join(p)


def per_al_kobo(html: str) -> str:
    """El cos pintat per al Kindle → per al Kobo: estils a la línia, sense enllaços, sense salts de línia."""
    for cl, st in ESTILS.items():
        html = html.replace(f"class='{cl}'", f"class='{cl}' style='{st}'").replace(f'class="{cl}"', f'class="{cl}" style="{st}"')
    html = re.sub(r"<a href='[^']*' class='target'>(.*?)</a>", r"<b>\1</b>", html)
    html = re.sub(r"<a id='[^']*'></a>", "", html)
    return re.sub(r"\s*\n\s*", " ", html).strip()


def nom(t: str) -> str:
    return t.strip().replace('"', "&quot;")


def main():
    entrades = json.loads(ENTRADA.read_text(encoding="utf-8"))
    p = _p14.Pintor(entrades)
    c = Control(NOM_PAS)
    per_prefix = defaultdict(list)
    paraules = set()
    n = Counter()
    for e in entrades:
        cap = p.capcalera(e)
        cos = " ".join(p.accepcio(a) for a in e[M.ACCEPCIONS])
        locs = " ".join(p.locucio(l) for l in e[M.LOCUCIONS])
        idx = e[M.IDX]
        cap_w = idx[M.ORTH][0] if idx[M.ORTH] else e[M.PARAULA]
        formes = []
        for f in idx[M.ORTH][1:] + idx[M.IFORM]:
            f = f.strip().lower()
            if f and f != cap_w.lower() and f not in formes:
                formes.append(f)
        w = (f'<w><a name="{nom(cap_w)}" /><var>'
             + "".join(f'<variant name="{nom(f)}"/>' for f in formes)
             + "</var>" + per_al_kobo(f"<div class='entry-content'>{cap} {cos} {locs}</div>") + "</w>")
        pfx = {prefix(cap_w)} | {prefix(f) for f in formes}
        for x in pfx:
            per_prefix[x].append(w)
        paraules.add(cap_w.strip())
        paraules.update(formes)
        n["entrades"] += 1
        n["ghosts"] += bool(e[M.GHOST])
        n["formes"] += len(formes)
        n["còpies per prefix"] += len(pfx)

    SORTIDA.parent.mkdir(parents=True, exist_ok=True)
    trie = marisa_trie.Trie(sorted(paraules))
    words = trie.tobytes()                     # el mateix format que marisa::Trie::save
    with zipfile.ZipFile(SORTIDA, "w", zipfile.ZIP_STORED) as z:
        for x in sorted(per_prefix):
            html = "<html>" + "".join(per_prefix[x]) + "</html>"
            z.writestr(f"{x}.html", gzip.compress(html.encode("utf-8")))
        z.writestr("words", words)

    # comprovació: es torna a obrir i es compta
    with zipfile.ZipFile(SORTIDA) as z:
        noms = z.namelist()
        llegides = set()
        for nm in noms:
            if nm.endswith(".html"):
                h = gzip.decompress(z.read(nm)).decode("utf-8")
                llegides.update(re.findall(r'<a name="([^"]*)" />', h))
        t2 = marisa_trie.Trie()
        t2.frombytes(z.read("words"))
    c.resum("entrades del pas 13 (amb els ghosts)", len(entrades), n["entrades"])
    c.resum("paraules de capçalera diferents que es troben als fitxers", len({e[M.IDX][M.ORTH][0].strip() if e[M.IDX][M.ORTH] else e[M.PARAULA].strip() for e in entrades}),
            len({x.replace("&quot;", '"') for x in llegides}))
    c.resum("paraules a l'índex «words» (capçaleres + formes)", len(paraules), len(t2))
    c.resum("fitxers de prefix", None, sum(1 for x in noms if x.endswith(".html")))
    c.resum("formes per a la cerca (variants)", None, n["formes"])
    c.resum("ghosts", None, n["ghosts"])
    ruta_c = c.desa()
    print(f"{n['entrades']} entrades · {len(per_prefix)} fitxers · {len(paraules)} paraules a l'índex → {SORTIDA}")
    print(f"  mida: {SORTIDA.stat().st_size / 1e6:.1f} MB")
    print(f"Control: {ruta_c}  ·  {'TOT QUADRA' if c.tot_quadra() else 'HI HA DIFERÈNCIES: mira el full resum'}")


if __name__ == "__main__":
    main()
