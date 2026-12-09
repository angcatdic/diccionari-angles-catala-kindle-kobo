# Diccionari anglès-català per al Kindle i el Kobo

Un diccionari **anglès → català** per a la lupa del **Kindle** i del **Kobo**: llegint un llibre en anglès, toques una paraula i en surt la traducció catalana. També troba les formes flexionades: *went* → **go**, *mice* → **mouse**, *better* → **good**.

Les entrades i les traduccions són del [**Diccionari anglès-català de Softcatalà**](https://www.softcatala.org/diccionari-angles-catala/). Aquesta edició només les reorganitza per al lector electrònic i no hi afegeix traduccions pròpies.

> **Aquesta edició no és un producte de Softcatalà ni la distribueix Softcatalà.** Les entrades i les traduccions són obra de Softcatalà; aquí només s'adapten per al Kindle i el Kobo. Si hi trobes errors, escriu a l'adreça de l'apartat «Errors i suggeriments»: els que vinguin de l'adaptació són nostres.

- Unes 60.000 entrades, amb accepcions, definicions, exemples, locucions i variants britàniques i americanes.
- Les accepcions, de la més usual a la menys usual.
- Les entrades separades per origen quan cal: *bank* «riba, marge» i *bank* «banc» són dues entrades.

## Descàrrega

A l'apartat **[Releases](../../releases)** hi ha els dos fitxers:

| fitxer | per a |
|---|---|
| `DicK_v5.mobi` | Kindle |
| `dicthtml-en-ca.zip` | Kobo |

## Instal·lació

### Kindle

1. Connecta el Kindle a l'ordinador amb el cable USB.
2. Copia `DicK_v5.mobi` a la carpeta **`documents/dictionaries`** del Kindle (si no hi és, a `documents`).
3. Desconnecta'l. Obre un llibre en anglès, mantén el dit sobre una paraula i, a la finestra del diccionari, tria **Diccionari Anglès Català v5**.

Per a les locucions i els verbs amb partícula (*put up with*, *to rain cats and dogs*), selecciona totes les paraules de la locució. També són dins l'entrada de la paraula principal.

### Kobo

1. Connecta el Kobo a l'ordinador amb el cable USB.
2. Copia `dicthtml-en-ca.zip` a la carpeta **`.kobo/custom-dict`** del Kobo (la carpeta `.kobo` és oculta: cal veure els fitxers ocults; si `custom-dict` no hi és, crea-la).
3. Desconnecta'l. Obre un llibre en anglès, mantén el dit sobre una paraula i tria el diccionari anglès-català.

Per a les locucions i els verbs amb partícula (*put up with*, *to rain cats and dogs*): selecciona totes les paraules de la locució; el Kobo les marca en groc; torna-hi a tocar i surt la locució. També són dins l'entrada de la paraula principal.

Al Kobo, les remissions (*vegeu*) surten en negreta però no fan d'enllaç.

## Errors i suggeriments

Si hi trobes errors o tens suggeriments, obre una [*issue*](../../issues) o escriu a **angcatdic@gmail.com**.

Els errors que hem trobat a les dades originals els hem comunicat a Softcatalà.

## Com es fa

El diccionari es construeix amb una sèrie de scripts de Python (carpeta `scripts`), un pas darrere l'altre, a partir dels XML de Softcatalà: correccions, femenins, exemples, formes curtes, variants britàniques i americanes, orígens, formes flexionades, locucions i, al final, els fitxers del Kindle i del Kobo. Cada pas fa un control de quadratura perquè no es perdi res. L'explicació pas per pas és a **[COM_FUNCIONA.md](COM_FUNCIONA.md)**.

En alguns passos s'ha fet servir una IA (Claude, d'Anthropic): per a l'ordre de les accepcions i, en els casos dubtosos, per a l'origen d'algunes paraules i l'entrada on va alguna locució. Les respostes es desen a `memoria/`, i les decisions s'han revisat a mà.

### Per refer-lo

Cal Python 3 amb `openpyxl`, `anthropic` i `marisa-trie` (aquest, només per al Kobo), i el KindleGen d'Amazon per fer el `.mobi`. Les dades que no són aquí s'han de descarregar a part:

- `xml_font/`: els XML de la carpeta `diccionari` del [repositori de Softcatalà](https://github.com/Softcatala/diccionari-angles-catala) (commit `2e3ea9f`).
- `wiktionary/`: el Wiktionary anglès en JSON de [kaikki.org](https://kaikki.org/dictionary/English/), d'on els scripts `formes_kaikki.py` i `sentits_kaikki.py` treuen el que fan servir els passos 10 i 11.

Les respostes de la IA ja són a `memoria/`; la clau de l'API d'Anthropic (variable `ANTHROPIC_API_KEY`) només cal si hi ha paraules noves per consultar.

## Crèdits

- **Dades:** [Diccionari anglès-català de Softcatalà](https://github.com/Softcatala/diccionari-angles-catala) (David Cànovas, Jaume Ortolà, Marc Riera), CC-BY 4.0. Softcatalà hi incorpora dades revisades del Wiktionary, el Catalan Dictionary, el TERMCAT (terminologia oberta), l'Open English Wordnet i la llista de Xavier Pàmies.
- **Wiktionary**, a través de [kaikki.org](https://kaikki.org/) (Wiktextract, Tatu Ylonen): formes flexionades, orígens i ordre dels sentits. CC-BY-SA i GFDL.
- **VarCon** (Kevin Atkinson): parelles de grafies americanes i britàniques.
- **wordfreq** (Robyn Speer i altres), CC-BY-SA 4.0: freqüència de les paraules catalanes.
- Els scripts s'han escrit amb **Claude** (Anthropic). En les versions anteriors s'hi van fer proves i s'hi van aportar idees amb Windsurf, Gemini, Grok i ChatGPT.

## Llicència

- **El diccionari** (els fitxers `.mobi` i `.zip`) i les dades d'aquest repositori (`registre/*.json`, `memoria/`): [CC-BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/deed.ca).
- **Els scripts:** llicència MIT. Vegeu `LICENSE`.

---

**English:** An English → Catalan dictionary for the Kindle and Kobo lookup feature, adapted (not made or distributed by Softcatalà) from the [Softcatalà English-Catalan Dictionary](https://github.com/Softcatala/diccionari-angles-catala) data (CC-BY 4.0), with inflected forms from Wiktionary. Download it from [Releases](../../releases). Dictionary: CC-BY-SA 4.0.
