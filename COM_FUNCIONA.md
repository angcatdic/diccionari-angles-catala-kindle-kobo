# Com funciona

El diccionari surt dels XML de Softcatalà després de 16 passos, un script per pas (carpeta `scripts`). Cada pas llegeix el JSON del pas anterior i en deixa un de nou a `json/`. També escriu un Excel de control a `control/` que comprova que tot quadra: el que entra, més el que es crea, menys el que es treu, ha de ser igual al que surt. No es perd res pel camí.

Les traduccions són sempre les de Softcatalà. Els passos només corregeixen errors, reorganitzen les dades i hi afegeixen el que necessita la lupa (les formes flexionades).

| pas | script | què fa | exemple |
|---|---|---|---|
| 00 | `00_pegats.py` | Aplica les correccions (`registre/pegats_v6.json` i `pegats_v6_nous.json`) a una còpia dels XML. Cada correcció busca el text de la línia (i les del voltant), no el número de línia: si no la troba, no s'aplica i surt al control. | *govenrment* → *government*; *brisa* m → f |
| 01 | `01_llegir_xml.py` | Llegeix els 30 XML tal com són, amb la pronúncia (`ipa_us`, `ipa_uk`). Dona un número a cada `<e>`, `<eng>` i `<cat>` per poder seguir-los fins al final. | |
| 02 | `02_desplegar.py` | Cada `<eng>` passa a ser un bloc, amb totes les traduccions i els exemples del seu `<e>`. | |
| 03 | `03_normalitzar.py` | Posa en una sola forma el que l'XML escriu de diverses maneres: llistes de femenins i plurals, verbs sense *grammar* (→ transitiu), notes internes que no s'han de veure. Amaga, només a l'entrada d'aquella paraula, les traduccions d'un grup que no hi van bé (`memoria/grups_amagar_v6.json`, fet amb `scripts/grups_prudent_v6.py`). | *hailstone* no és «pedregada» |
| 04 | `04_femenins.py` | El femení anglès fa un bloc propi i es reparteixen les traduccions. | *aviator* → aviador · *aviatrix* → aviadora; *brother and sister* → germans |
| 05 | `05_usage.py` | Uneix el text amb l'*after* i el *before*, a les dues bandes. | *to light* + «a pipe» → *to light a pipe* |
| 06 | `06_exemples.py` | Els exemples són de tot l'`<e>`: cada un va a la paraula anglesa que hi surt i a la traducció que hi correspon. | |
| 07 | `07_formes_curtes.py` | Les sigles, abreviatures i símbols remeten a la forma sencera. | *kg* → *kilogram*; *Hg* → *mercury* |
| 08 | `08_regions.py` | Marques UK/US/AU… i les grafies d'una mateixa paraula com a variants d'una sola entrada (llista VarCon i terminacions regulars). | *colour* / *color*; *O.K.* / *OK* |
| 09 | `09_numerals.py` | Els numerals en xifres, romans i lletres s'agrupen en una entrada. | *33*, *XXXIII*, *thirty-three* |
| 10 | `10_etims.py` | Quan la mateixa paraula té orígens diferents, en fa entrades separades, segons el Wiktionary. Els casos dubtosos els decideix la IA i queden desats a `memoria/`. | *bank*¹ «riba» · *bank*² «banc» |
| 11 | `11_flexions.py` | Les formes flexionades de cada entrada, del Wiktionary. Unes es veuen a la capçalera i totes serveixen per a la lupa. | *went*, *gone* → *go*; *mice* → *mouse* |
| 12 | `12_amfitrio.py` | Les locucions de tres o més paraules, i les de dues de la llista `memoria/locucions_2_paraules_v6.xlsx`, van dins d'una altra entrada: els verbs frasals al verb, «X of Y», «X prep Y» i «X and Y» a la X, les frases fetes a la paraula plena. | *to put up with* → *put*; *to catch fire* → *fire*; *bread and butter* → *bread* |
| 13 | `13_muntatge.py` | Munta les entrades (paraula + categoria + origen). Ordena les accepcions de la més usual a la menys usual, segons l'ordre que ha donat la IA (`scripts/ordre_ia.py`, desat a `memoria/`). Ajunta les que es repeteixen i hi posa les locucions, les variants i les remissions. Ordena les traduccions per registre i hi posa la pronúncia: la de Softcatalà; si no n'hi ha, la del Wiktionary (`pronuncies_kaikki.py`) o la de la IA (`pronuncies_ia_v6.py`). | *telly* → tele, televisor… |
| 14 | `14_generar_xhtml.py` | Escriu les entrades en el format del Kindle. | |
| 14k | `14k_kobo.py` | Escriu les mateixes entrades en el format del Kobo (`dicthtml-en-ca.zip`). | |
| 15 | `15_opf_ncx.py` | Escriu la portada, la introducció, els crèdits i els fitxers que necessita el KindleGen per fer el `.mobi`. | |

## Les carpetes

- `scripts/`: els passos, més `ordre_ia.py` (demana a la IA l'ordre d'ús de les accepcions; s'executa abans del 13), `esquema.py` (els noms de les dades), `control.py` (els controls) i `resum_controls.py` (un resum de tots els controls).
- `registre/`: les correccions a les dades de Softcatalà. `pegats.json` es genera amb `scripts/pegats_registre.py` i `pegats_manuals.json` amb `registre/fer_pegats_manuals.py`.
- `memoria/`: les respostes de la IA i les decisions fetes a mà (fitxers `*_manual.xlsx`). Un pas consulta la IA només per als casos que encara no hi són; les decisions manuals manen sobre tota la resta.

## Ordre d'execució

Des de la carpeta del projecte, que ha de tenir `xml_font/` i `wiktionary/`:

```
python scripts\00_pegats.py
python scripts\01_llegir_xml.py
…
python scripts\15_opf_ncx.py
kindlegen mobi\Diccionari.opf -c1 -dont_append_source -o DicK_v6.mobi
python scripts\14k_kobo.py
```
