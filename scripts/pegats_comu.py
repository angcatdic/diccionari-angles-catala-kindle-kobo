"""
pegats_comu.py — el que comparteixen el pas 00 i la conversió dels pegats a la v6
═══════════════════════════════════════════════════════════════════════════════
LÍNIA NORMALITZADA: per comparar línies de l'XML sense que hi influeixin la IPA
(ipa_uk, ipa_us), l'ordre dels atributs ni la indentació. Així un pegat fet abans
de la IPA continua trobant la seva línia.

BLOCS: cada <e> … </e> d'un fitxer, amb les seves línies.
"""
from __future__ import annotations

import re

RE_IPA = re.compile(r'\s+ipa_(?:uk|us)="[^"]*"')
RE_LINIA = re.compile(r'<(\w+)((?:\s+[\w:]+="[^"]*")*)\s*(/?)>(.*)$')
RE_ATR = re.compile(r'([\w:]+)="([^"]*)"')


def nl(linia: str) -> str:
    """La línia normalitzada: sense IPA, sense indentació, amb els atributs en ordre alfabètic."""
    l = RE_IPA.sub("", linia.strip())
    m = RE_LINIA.match(l)
    if not m:
        return l
    atrs = sorted(RE_ATR.findall(m.group(2)))
    return "<" + m.group(1) + "".join(f' {a}="{v}"' for a, v in atrs) + m.group(3) + ">" + m.group(4)


def es_inici(l: str) -> bool:
    s = l.strip()
    return s.startswith("<e ") or s == "<e>"


def blocs(linies: list) -> list:
    """[(inici, final)] de cada <e> (índexs de línia, inclosos)."""
    out, i = [], 0
    while i < len(linies):
        if linies[i] is not None and es_inici(linies[i]):
            j = i
            while j < len(linies) and (linies[j] is None or "</e>" not in linies[j]):
                j += 1
            out.append((i, j))
            i = j + 1
        else:
            i += 1
    return out


def amb_ipa(nova: str, actual: str) -> str:
    """La línia nova amb la indentació i la IPA de la línia que substitueix."""
    sagnat = actual[:len(actual) - len(actual.lstrip())]
    ipa = "".join(RE_IPA.findall(actual))
    if ipa and nova.startswith("<") and "ipa_u" not in nova:
        m = re.match(r"(<\w+(?:\s+[\w:]+=\"[^\"]*\")*)(\s*/?>.*)$", nova)
        if m:
            nova = m.group(1) + ipa + m.group(2)
    return sagnat + nova
