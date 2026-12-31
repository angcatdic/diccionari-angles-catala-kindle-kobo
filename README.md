# Diccionari anglès-català per al Kindle i el Kobo

Un diccionari **anglès-català gratuït** per a la lupa del **Kindle** i del **Kobo**: llegint un llibre en anglès, toques una paraula i en surt la traducció catalana, amb la pronúncia. També troba les formes flexionades: *went* → **go**, *mice* → **mouse**, *better* → **good**.

Les entrades i les traduccions són del [**Diccionari anglès-català de Softcatalà**](https://www.softcatala.org/diccionari-angles-catala/). Aquesta edició només les reorganitza per al lector electrònic i no hi afegeix traduccions pròpies.

> **Aquesta edició no és un producte de Softcatalà ni la distribueix Softcatalà.** Les entrades i les traduccions són obra de Softcatalà; aquí només s'adapten per al Kindle i el Kobo. Si hi trobes errors, escriu a l'adreça de l'apartat «Errors i suggeriments»: els que vinguin de l'adaptació són nostres.

- Unes 62.000 entrades, amb accepcions, definicions, exemples, locucions i variants britàniques i americanes.
- **Pronúncia** americana i britànica (*US* /hɑrt/ · *UK* /hɑːt/) a les paraules d'una sola paraula.
- Les accepcions, de la més usual a la menys usual; dins de cada accepció, primer les traduccions del mateix registre.
- Les entrades separades per origen quan cal: *bank* «riba, marge» i *bank* «banc» són dues entrades, i *tear* «llàgrima» /tɪr/ i *tear* «estrip» /ter/, també.

## Descàrrega

A l'apartat **[Releases](https://github.com/angcatdic/diccionari-angles-catala-kindle-kobo/releases/latest)** hi ha els dos fitxers:

| fitxer | per a |
|---|---|
| `DicK_v6.mobi` | Kindle |
| `dicthtml-en-ca.zip` | Kobo |

## Instal·lació

### Kindle

1. Connecta el Kindle a l'ordinador amb el cable USB.
2. Copia `DicK_v6.mobi` a la carpeta **`documents/dictionaries`** del Kindle (si no hi és, a `documents`).
3. Desconnecta'l. Obre un llibre en anglès, mantén el dit sobre una paraula i, a la finestra del diccionari, tria **Diccionari Anglès Català v6**. Si tenies la v5, esborra-la.

Per a les locucions i els verbs amb partícula (*put up with*, *to rain cats and dogs*), selecciona totes les paraules de la locució. També són dins l'entrada de la paraula principal (*catch fire* i *on fire* són a **fire**).

### Kobo

1. Connecta el Kobo a l'ordinador amb el cable USB.
2. Copia `dicthtml-en-ca.zip` a la carpeta **`.kobo/custom-dict`** del Kobo (la carpeta `.kobo` és oculta: cal veure els fitxers ocults; si `custom-dict` no hi és, crea-la).
3. Desconnecta'l. Obre un llibre en anglès, mantén el dit sobre una paraula i tria el diccionari anglès-català.

Per a les locucions i els verbs amb partícula (*put up with*, *to rain cats and dogs*): selecciona totes les paraules de la locució; el Kobo les marca en groc; torna-hi a tocar i surt la locució. També són dins l'entrada de la paraula principal.

Al Kobo, les remissions (*vegeu*) surten en negreta però no fan d'enllaç.

## Errors i suggeriments

Si hi trobes errors o tens suggeriments, obre una [*issue*](https://github.com/angcatdic/diccionari-angles-catala-kindle-kobo/issues) o escriu a **angcatdic@gmail.com**.

Els errors que hem trobat a les dades originals els hem comunicat a Softcatalà.

## Com es fa

El diccionari es construeix amb una sèrie de scripts de Python (carpeta `scripts`), un pas darrere l'altre, a partir dels XML de Softcatalà: correccions, femenins, exemples, formes curtes, variants britàniques i americanes, orígens, formes flexionades, locucions i, al final, els fitxers del Kindle i del Kobo. Cada pas fa un control de quadratura perquè no es perdi res. L'explicació pas per pas és a **[COM_FUNCIONA.md](COM_FUNCIONA.md)**.

En alguns passos s'ha fet servir una IA (Claude, d'Anthropic): per a l'ordre de les accepcions; en els casos dubtosos, per a l'origen d'algunes paraules i l'entrada on va alguna locució; per assenyalar les traduccions d'un grup que no van bé amb una de les paraules; i per a la pronúncia de les unes 8.000 paraules que no en tenien. Les respostes es desen a `memoria/`, i les decisions s'han revisat a mà, sovint amb mostres.

### Per refer-lo

Cal Python 3 amb `openpyxl`, `anthropic` i `marisa-trie` (aquest, només per al Kobo), i el KindleGen d'Amazon per fer el `.mobi`. Les dades que no són aquí s'han de descarregar a part:

- `xml_font/`: els XML de la carpeta `diccionari` del [repositori de Softcatalà](https://github.com/Softcatala/diccionari-angles-catala) (commit `1fd6ef2`, del 7 de desembre de 2026).
- `wiktionary/`: el Wiktionary anglès en JSON de [kaikki.org](https://kaikki.org/dictionary/English/), d'on els scripts `formes_kaikki.py`, `sentits_kaikki.py` i `pronuncies_kaikki.py` treuen el que fan servir els passos 10, 11 i 13.

Les respostes de la IA ja són a `memoria/`; la clau de l'API d'Anthropic (variable `ANTHROPIC_API_KEY`) només cal si hi ha paraules noves per consultar.

## Crèdits

- **Dades:** [Diccionari anglès-català de Softcatalà](https://github.com/Softcatala/diccionari-angles-catala) (David Cànovas, Jaume Ortolà, Marc Riera), CC-BY 4.0. Softcatalà hi incorpora dades revisades del Wiktionary, el Catalan Dictionary, el TERMCAT (terminologia oberta), l'Open English Wordnet i la llista de Xavier Pàmies.
- **Wiktionary**, a través de [kaikki.org](https://kaikki.org/) (Wiktextract, Tatu Ylonen): formes flexionades, orígens, ordre dels sentits i algunes pronúncies. CC-BY-SA i GFDL.
- **VarCon** (Kevin Atkinson): parelles de grafies americanes i britàniques.
- **wordfreq** (Robyn Speer i altres), CC-BY-SA 4.0: freqüència de les paraules catalanes.
- Els scripts s'han escrit amb **Claude** (Anthropic). En les versions anteriors s'hi van fer proves i s'hi van aportar idees amb Windsurf, Gemini, Grok i ChatGPT.

## Llicència

- **El diccionari** (els fitxers `.mobi` i `.zip`) i les dades d'aquest repositori (`registre/*.json`, `memoria/`): [CC-BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/deed.ca).
- **Els scripts:** llicència MIT. Vegeu `LICENSE`.

---

**English:** An English → Catalan dictionary for the Kindle and Kobo lookup feature, adapted (not made or distributed by Softcatalà) from the [Softcatalà English-Catalan Dictionary](https://github.com/Softcatala/diccionari-angles-catala) data (CC-BY 4.0), with inflected forms from Wiktionary and US/UK pronunciation. Free. Download it from [Releases](https://github.com/angcatdic/diccionari-angles-catala-kindle-kobo/releases/latest). Dictionary: CC-BY-SA 4.0.
