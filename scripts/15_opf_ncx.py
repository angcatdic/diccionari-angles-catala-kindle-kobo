"""
15_opf_ncx.py — PAS 15 de la v6: el que falta perquè el kindlegen faci el .mobi
═══════════════════════════════════════════════════════════════════════════════
Escriu a mobi\\ la portada (cover.xhtml), la introducció (frontmatter.xhtml), els
crèdits i la llicència (backmatter.xhtml), l'OPF i l'NCX. Fa com la v4
(10_crear_opf.py i 11_crear_ncx.py), amb:
  - TÍTOL I UUID NOUS (el Kindle no veu un diccionari nou si porta el mateix
    UUID que el vell: treure el vell → reiniciar → posar el nou);
  - els crèdits i les llicències de totes les fonts (decidit l'1/11): Softcatalà
    (dades CC-BY 4.0), Wiktionary a través de kaikki.org (CC-BY-SA), VarCon
    (avís de Kevin Atkinson), wordfreq (CC-BY-SA); el conjunt, CC-BY-SA 4.0;
  - sense el nom de l'autor de l'adaptació (per ara); el contacte, quan hi hagi
    l'adreça (CONTACTE, a sota: si és buit, no surt).
Abans d'escriure comprova que hi siguin el Cover.jpg, el SClogo.png, el styles.css i els 27
XHTML; si en falta algun, s'atura.

ÚS (des de C:\\dicK):   python scripts\\15_opf_ncx.py
DESPRÉS:  kindlegen mobi\\Diccionari.opf -c1 -dont_append_source -o DicK_v6.mobi
SORTIDA:  mobi\\cover.xhtml · frontmatter.xhtml · backmatter.xhtml · style.css ·
          Diccionari.opf · toc.ncx
"""
from __future__ import annotations

import datetime
import string
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import esquema as E                      # noqa: E402
from control import ARREL                # noqa: E402

DIR_MOBI = ARREL / "mobi"
TITOL = "Diccionari Anglès Català v6"
NOM_CURT = "English-Catalan v6"
NOM_LLARG = "English Catalan Dictionary v6"
UUID = "urn:uuid:2c6fb008-e176-483f-847c-7540516c07af"      # nou per a la v6 (la v5: c9460eff-…, la v4: a4c0e845-…)
AUTOR = "Dades: Softcatalà · Edició: angcatdic"            # 8/12: que quedi clar que no és un producte de Softcatalà
CONTACTE = "angcatdic@gmail.com"                                               # p. ex. "nom@gmail.com" (quan existeixi)
SECCIONS = list(string.ascii_lowercase) + ["zz"]

CAP = """<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE html PUBLIC "-//W3C//DTD XHTML 1.0 Strict//EN" "http://www.w3.org/TR/xhtml1/DTD/xhtml1-strict.dtd">
<html xmlns="http://www.w3.org/1999/xhtml" xml:lang="ca" lang="ca">
<head>
    <title>{titol}</title>
    <meta http-equiv="Content-Type" content="text/html; charset=UTF-8" />
    <link rel="stylesheet" type="text/css" href="styles.css" />
</head>
<body>
{cos}
</body>
</html>
"""

COVER = """    <div>
        <img src="Cover.jpg" alt="Coberta" />
    </div>"""

FRONT = f"""    <h1>{NOM_LLARG}</h1>
    <p>
        <b>Versió:</b> v6<br/>
        <b>Dades:</b> diccionari anglès-català de Softcatalà, versió del 7 de desembre de 2026 ({E.COMMIT_SOFTCATALA})<br/>
        <b>Generat:</b> {{data}}
    </p>
    <p>
        Les entrades i les traduccions són del <b>diccionari anglès-català de Softcatalà</b>. Aquesta edició
        per al Kindle i el Kobo <b>no és un producte de Softcatalà ni la distribueix Softcatalà</b>: només
        n'adapta les dades.
    </p>

    <h2>Com fer-lo servir al Kindle</h2>
    <p>
        Mentre llegeixes en anglès, toca una paraula i el Kindle et mostra l'entrada.
        El diccionari reconeix les formes flexionades: <i>went</i> porta a <i>go</i>, <i>children</i> a <i>child</i>,
        <i>coloured</i> a <i>color</i>. Si selecciones una locució sencera (<i>in the long run</i>), la troba dins
        l'entrada on és.
    </p>

    <h2>Com és una entrada</h2>
    <p>
        <b>Primera línia:</b> la paraula; el número petit (<i>bank</i><sup>1</sup>, <i>bank</i><sup>2</sup>) separa
        paraules que s'escriuen igual però són d'origen o de categoria diferents.<br/>
        <b>Segona línia:</b> la categoria (n, v, adj…), la pronúncia (americana i britànica: <i>US</i> /hɑrt/ ·
        <i>UK</i> /hɑːt/; si és la mateixa, una sola vegada), les formes flexionades entre parèntesis i, si cal,
        la regió (US, UK, AU) i el registre (slang). La pronúncia és la de Softcatalà; on no n'hi ha, la del
        Wiktionary o, si tampoc, una de feta amb IA. Les locucions no en porten.<br/>
        <b>Tercera línia:</b> les altres maneres d'escriure-la (<i>UK:</i> harbour) o, als números, les xifres
        (100 · C · a hundred).<br/>
        <b>Accepcions:</b> numerades, de la més usual a la menys usual. Al davant, en lletra petita, la definició
        anglesa i catalana, l'àrea (economia, nàutica…) i les marques.<br/>
        <b>•</b> marca cada traducció; a sota, en petit, com es fa servir i els exemples.<br/>
        <b>Locucions:</b> al final de l'entrada, en negreta i en ordre alfabètic.<br/>
        <b>see →</b> porta a una altra entrada: les sigles i formes curtes (<i>ft</i> → <i>foot</i>) i les formes
        flexionades que també són una paraula (<i>abandoned</i><sup>2</sup> → <i>abandon</i>, al costat de
        l'adjectiu <i>abandoned</i><sup>1</sup>). A la finestra petita del Kindle l'enllaç pot no funcionar; amb
        el diccionari obert, sí.
    </p>
"""

BACK = f"""    <h1>Crèdits i llicència</h1>

    <h2>Les dades</h2>
    <p class="logo"><img src="SClogo.png" alt="Softcatalà" width="120" /></p>
    <p>
        Les entrades i les traduccions són del <b>diccionari anglès-català de Softcatalà</b>
        (David Cànovas, Jaume Ortolà, Marc Riera), publicat amb la llicència Creative Commons
        Reconeixement 4.0 (CC-BY 4.0):<br/>
        <a href="https://github.com/Softcatala/diccionari-angles-catala">https://github.com/Softcatala/diccionari-angles-catala</a><br/>
        Softcatalà, al seu torn, hi incorpora dades revisades del Wiktionary, el Catalan Dictionary, el TERMCAT
        (terminologia oberta), l'Open English Wordnet i la llista de Xavier Pàmies.<br/>
        Moltes gràcies a Softcatalà per la feina i per publicar-les.
    </p>
    <p>
        Aquesta edició per al Kindle i el Kobo <b>no és un producte de Softcatalà ni la distribueix Softcatalà</b>:
        només n'adapta les dades. Els errors que s'hi puguin haver introduït són de l'adaptació.
    </p>

    <h2>Altres fonts</h2>
    <p>
        <b>Wiktionary</b>, a través de <b>kaikki.org</b> (Wiktextract, Tatu Ylonen): les formes flexionades, els
        orígens de les paraules, l'ordre dels sentits i algunes pronúncies (sobretot les de paraules que
        s'escriuen igual i es pronuncien diferent: <i>tear</i> «llàgrima» /tɪr/ i «estrip» /ter/). Dades amb
        llicència CC-BY-SA i GFDL.<br/>
        <a href="https://kaikki.org/">https://kaikki.org/</a> · <a href="https://en.wiktionary.org/">https://en.wiktionary.org/</a>
    </p>
    <p>
        <b>VarCon</b> (Kevin Atkinson): les parelles de grafies americanes i britàniques.<br/>
        <small>Copyright 2000-2026 by Kevin Atkinson. Permission to use, copy, modify, distribute, and sell any part
        of the English Speller Database (ESDB, previously known as SCOWLv2), or word lists created from it, is
        hereby granted without fee, provided that the above copyright notice appears in all copies and that both
        the above copyright notice and this notice appear in supporting documentation. Kevin Atkinson makes no
        representations about the suitability of this database for any purpose. It is provided "as is" without
        express or implied warranty.</small>
    </p>
    <p>
        <b>wordfreq</b> (Robyn Speer i altres), dades CC-BY-SA 4.0: la freqüència de les paraules catalanes, que
        ajuda a ordenar les accepcions.
    </p>

    <h2>Com s'ha fet</h2>
    <p>
        Aquesta edició reorganitza les dades de Softcatalà per a la lupa del Kindle (i del Kobo): hi afegeix les formes
        flexionades, ajunta les entrades i les locucions, ordena les accepcions de la més usual a la menys usual
        i corregeix alguns errors evidents de les dades. No hi afegeix traduccions pròpies.
        Una IA (Claude, d'Anthropic) ha proposat l'ordre de les accepcions i, en els casos dubtosos, l'origen
        d'algunes paraules i l'entrada on va alguna locució. També ha assenyalat les traduccions d'un grup de
        Softcatalà que no van bé amb una de les paraules del grup (només s'amaguen a l'entrada d'aquella paraula)
        i ha fet la pronúncia de les unes 8.000 paraules que no en tenien. Les decisions s'han revisat a mà, sovint
        amb mostres.
    </p>
    <p>
        Els programes (scripts de Python) que fan el diccionari a partir de les dades de Softcatalà s'han escrit
        amb <b>Claude</b> (Anthropic). En les versions anteriors s'hi van fer proves i s'hi van aportar idees amb
        <b>Windsurf</b>, <b>Gemini</b>, <b>Grok</b> i <b>ChatGPT</b>.
    </p>

    <h2>Llicència</h2>
    <p>
        Aquest diccionari es publica amb la llicència Creative Commons Reconeixement-CompartirIgual 4.0
        (CC-BY-SA 4.0): el pots copiar, compartir i modificar, també amb finalitat comercial, sempre que
        en reconeguis les fonts i el comparteixis amb la mateixa llicència.<br/>
        <a href="https://creativecommons.org/licenses/by-sa/4.0/deed.ca">https://creativecommons.org/licenses/by-sa/4.0/deed.ca</a>
    </p>
{{contacte}}"""


def opf(data: str) -> str:
    items = "\n".join(f'    <item id="html{i}" href="xhtml/{s}.xhtml" media-type="application/xhtml+xml" />'
                      for i, s in enumerate(SECCIONS, 1))
    refs = "\n".join(f'    <itemref idref="html{i}" />' for i in range(1, len(SECCIONS) + 1))
    return f"""<?xml version='1.0' encoding='utf-8'?>
<package xmlns="http://www.idpf.org/2007/opf" version="2.0" unique-identifier="bookid">
  <metadata xmlns:dc="http://purl.org/dc/elements/1.1/" xmlns:opf="http://www.idpf.org/2007/opf">
    <dc:title>{TITOL}</dc:title>
    <dc:creator opf:role="aut">{AUTOR}</dc:creator>
    <dc:language>en</dc:language>
    <dc:identifier id="bookid" opf:scheme="UUID">{UUID}</dc:identifier>
    <dc:date>{data}</dc:date>
    <dc:rights>CC-BY-SA 4.0</dc:rights>
    <meta name="cover" content="cover" />
    <meta name="book-type" content="dictionary" />
    <x-metadata>
      <DictionaryInLanguage>en</DictionaryInLanguage>
      <DictionaryOutLanguage>ca</DictionaryOutLanguage>
      <EmbeddedCover>Cover.jpg</EmbeddedCover>
    </x-metadata>
    <meta name="primary-index-type" content="dictionary" />
    <meta name="DictionaryShortName" content="{NOM_CURT}" />
    <meta name="DictionaryLongName" content="{NOM_LLARG}" />
  </metadata>
  <manifest>
    <item id="ncx" href="toc.ncx" media-type="application/x-dtbncx+xml" />
    <item id="cover" href="Cover.jpg" media-type="image/jpeg" properties="cover-image" />
    <item id="sclogo" href="SClogo.png" media-type="image/png" />
    <item id="coverpage" href="cover.xhtml" media-type="application/xhtml+xml" />
    <item id="frontmatter" href="frontmatter.xhtml" media-type="application/xhtml+xml" />
    <item id="backmatter" href="backmatter.xhtml" media-type="application/xhtml+xml" />
    <item id="css" href="styles.css" media-type="text/css" />
{items}
  </manifest>
  <spine toc="ncx">
    <itemref idref="coverpage" />
    <itemref idref="frontmatter" />
{refs}
    <itemref idref="backmatter" />
  </spine>
  <guide>
    <reference type="cover" title="Coberta" href="cover.xhtml" />
    <reference type="text" title="Introducció" href="frontmatter.xhtml" />
    <reference type="dictionary" title="Dictionary" href="xhtml/a.xhtml" />
  </guide>
</package>
"""


def ncx() -> str:
    punts = [("frontmatter", "Introducció", "frontmatter.xhtml")] + \
            [(s, s.upper() if s != "zz" else "Altres", f"xhtml/{s}.xhtml") for s in SECCIONS] + \
            [("backmatter", "Crèdits i llicència", "backmatter.xhtml")]
    nav = "\n".join(f"""    <navPoint id="navpoint-{i_}" playOrder="{n}">
      <navLabel>
        <text>{t}</text>
      </navLabel>
      <content src="{src}" />
    </navPoint>""" for n, (i_, t, src) in enumerate(punts, 1))
    return f"""<?xml version='1.0' encoding='utf-8'?>
<ncx xmlns="http://www.daisy.org/z3986/2005/ncx/" version="2005-1">
  <head>
    <meta name="dtb:uid" content="{UUID}" />
    <meta name="dtb:depth" content="1" />
    <meta name="dtb:totalPageCount" content="0" />
    <meta name="dtb:maxPageNumber" content="0" />
  </head>
  <docTitle>
    <text>{TITOL}</text>
  </docTitle>
  <navMap>
{nav}
  </navMap>
</ncx>
"""


def main():
    falten = [p for p in [DIR_MOBI / "Cover.jpg", DIR_MOBI / "SClogo.png", DIR_MOBI / "styles.css"] +
              [DIR_MOBI / "xhtml" / f"{s}.xhtml" for s in SECCIONS] if not p.exists()]
    if falten:
        sys.exit("Falten fitxers a mobi\\ (fes primer el pas 14 i posa-hi el Cover.jpg):\n  " +
                 "\n  ".join(str(p) for p in falten))
    avui = datetime.date.today()
    data = avui.isoformat()
    contacte = (f"    <h2>Contacte</h2>\n    <p>\n        Si hi trobes errors o tens suggeriments: "
                f"<a href=\"mailto:{CONTACTE}\">{CONTACTE}</a>\n    </p>\n") if CONTACTE else ""
    fitxers = {
        "cover.xhtml": CAP.format(titol="Coberta", cos=COVER),
        "frontmatter.xhtml": CAP.format(titol="Introducció", cos=FRONT.replace("{data}", f"{avui:%d/%m/%Y}")),
        "backmatter.xhtml": CAP.format(titol="Crèdits i llicència", cos=BACK.replace("{contacte}", contacte)),
        "Diccionari.opf": opf(data),
        "toc.ncx": ncx(),
    }
    for nom, text in fitxers.items():
        ET.fromstring(text.encode("utf-8"))           # si no és XML vàlid, s'atura aquí
        (DIR_MOBI / nom).write_text(text, encoding="utf-8")
    # la v4: sense style.css el kindlegen es queixa (tot i que no s'atura)
    (DIR_MOBI / "style.css").write_text((DIR_MOBI / "styles.css").read_text(encoding="utf-8"), encoding="utf-8")
    print(f"Escrits a {DIR_MOBI}: " + ", ".join(fitxers) + ", style.css")
    print(f"Títol: {TITOL} · UUID: {UUID}" + ("" if CONTACTE else " · contacte: encara no"))
    print("Ara:  kindlegen mobi\\Diccionari.opf -c1 -dont_append_source -o DicK_v6.mobi")


if __name__ == "__main__":
    main()
