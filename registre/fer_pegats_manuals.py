"""
fer_pegats_manuals.py — les correccions del full «a mà» (pegats.xlsx), decidides el 23/11/2026
amb el Salvador, escrites com a pegats exactes → registre\\pegats_manuals.json.
S'escriu sobre l'estat dels XML DESPRÉS dels pegats automàtics (pegats.json), amb els números de línia
de xml_font. Només cal tornar-lo a fer si canvien els XML de Softcatalà o el registre.
"""
import json
import re
import sys
from pathlib import Path

ARREL = Path(__file__).resolve().parent.parent
FONT = ARREL / "xml_font"
auto = json.loads((ARREL / "registre" / "pegats.json").read_text(encoding="utf-8"))
L = {}


def fitxer(f):
    if f not in L:
        L[f] = (FONT / f).read_text(encoding="utf-8").split("\n")
        for p in auto:
            if p["fitxer"] == f:
                L[f][int(p["linia"]) - 1] = p["nova"]
    return L[f]


out = []


ja_fets = []


def troba(f, patro, prop=None):
    """El número de línia (1…) de l'única línia que conté el patró (la més propera a prop, si n'hi ha més)."""
    ls = fitxer(f)
    ns = [i + 1 for i, l in enumerate(ls) if l is not None and patro in l]
    if prop and len(ns) > 1:
        ns = [min(ns, key=lambda n: abs(n - prop))]
    if len(ns) != 1:
        sys.exit(f"{f}: «{patro}» surt {len(ns)} vegades")
    return ns[0]


def canvia(ids, tipus, f, patro, fn, que, prop=None, potser_fet=False):
    if potser_fet and not any(l is not None and patro in l for l in fitxer(f)):
        ja_fets.append(ids)                     # ja ho ha fet un pegat automàtic (una altra fila del registre)
        return
    n = troba(f, patro, prop)
    ls = fitxer(f)
    vella = ls[n - 1]
    nova = fn(vella)
    if nova == vella:
        sys.exit(f"{f}:{n} no canvia: {que}")
    ls[n - 1] = nova
    out.append({"id": ids, "tipus": tipus, "fitxer": f, "linia": n, "vella": vella, "nova": nova, "que": que})


def subst(a, b):
    return lambda l: l.replace(a, b)


def treu(_):
    return None


def mou_a_cat(f, patro, cat_xml, ids, prop=None):
    """Un <eng> que és català: es treu i s'afegeix com a <cat> després de l'última <cat> del mateix <e>."""
    n = troba(f, patro, prop)
    ls = fitxer(f)
    i = n
    while "</e>" not in (ls[i] or ""):
        i += 1
    ultima = max(j for j in range(n, i) if ls[j] and "<cat" in ls[j]) + 1
    canvia(ids, "D04 llengua", f, patro, treu, "treure l'<eng> (és català)", prop)
    sang = re.match(r"\s*", ls[ultima - 1]).group(0)
    vella = ls[ultima - 1]
    ls[ultima - 1] = vella + "\n" + sang + cat_xml
    out.append({"id": ids, "tipus": "D04 llengua", "fitxer": f, "linia": ultima, "vella": vella,
                "nova": ls[ultima - 1], "que": "afegir-lo com a <cat>"})


T = "a mà (23/11)"
# ── after/before repetit a la capçalera (D15) ──
canvia("R0001 R0031", T, "adjectives-0.xml", '>unrelated to</eng>', subst(">unrelated to<", ">unrelated<"), "unrelated (after=to)")
canvia("R0002", T, "adjectives-0.xml", 'feminine="abocada">abocat a</cat>', subst(">abocat a<", ">abocat<"), "abocat (after=a)", 64096)
canvia("R0002", T, "adjectives-0.xml", 'feminine="abocada">abocat a</cat>', subst(">abocat a<", ">abocat<"), "abocat (after=a + infinitiu)", 64102)
canvia("R0162", T, "expressions.xml", '>cada detall de</cat>', subst(">cada detall de<", ">cada detall<"), "cada detall (after=de)")
canvia("R0636", T, "verbs-done.xml", '>anteposar-se a</cat>', subst(">anteposar-se a<", ">anteposar-se<"), "anteposar-se (after=a)")
for ids, f, pat, nou, after, que in (("R0403", "nouns-common-2.xml", ">lira turca</cat>", "lira", "turca", "lira (after=turca)"),
                                     ("R0585", "verbs-common-2.xml", ">to ask humbly</eng>", "to ask", "humbly", "to ask (after=humbly)")):
    def fn(l, nou=nou, after=after, pat=pat):
        l = l.replace(pat, f">{nou}</{pat.split('</')[1]}")
        if 'after="' in l:
            return l
        return re.sub(r"<(cat|eng) ", lambda m: f'<{m.group(1)} after="{after}" ', l, count=1)
    canvia(ids, T, f, pat, fn, que)
# full lips: es queda «full lips», pl_n (decidit el 18/11), sense l'after que sobra
canvia("R0517 R0534", T, "nouns-to-check.xml", '>full lips</eng>',
       lambda l: l.replace(' after="lips"', "").replace('class="n_p"', 'class="pl_n"'), "full lips: pl_n, sense after")
# ── POS ──
canvia("R0015", T, "adjectives-0.xml", '<eng class="adj">swarming</eng>', subst('class="adj"', 'class="n"'), "swarming adj → n", 5930)
for ids, f, pat, prop in (("R0030", "adjectives-0.xml", '<eng class="n">expert</eng>', 10903),
                          ("R0040", "adjectives-0.xml", '<eng class="n">lead</eng>', 18573),
                          ("R0145", "adjectives-to-check-3.xml", '<eng class="n">stick</eng>', 17898),
                          ("R0318", "nouns-common-1.xml", '<eng class="n">centenarian</eng>', 30608)):
    canvia(ids, T, f, pat, subst('class="n">', 'class="n" tags="attributive">'), "+ attributive", prop)
canvia("R0034", T, "adjectives-0.xml", '>arrebossat</cat>', subst('class="adv"', 'class="adj"'), "arrebossat adv → adj", 15623)
canvia("R0048", T, "adjectives-0.xml", 'feminine="inspiradora">inspirador</cat>', subst('class="m"', 'class="adj"'), "inspirador m → adj", 28662)
canvia("R0071", T, "adjectives-0.xml", '<eng class="adj">past perfect</eng>', subst('class="adj"', 'class="n"'), "past perfect adj → n", 48891)
canvia("R0071", T, "adjectives-0.xml", '<eng class="adj">pluperfect</eng>', subst('class="adj"', 'class="n"'), "pluperfect adj → n", 48891)
canvia("R0244", T, "nouns-common-1.xml", '>Nebiim</eng>', subst('class="n"', 'class="prop_n"'), "Nebiim n → prop_n")
for ids, prop, cat in (("R0120", 15322, "efectiu"), ("R0121", 15337, "viu")):
    canvia(ids, T, "adjectives-to-check-3.xml", '<eng class="n">real</eng>', subst('class="n"', 'class="adj"'), "real n → adj", prop)
    canvia(ids, T, "adjectives-to-check-3.xml", f'>{cat}</cat>', subst('class="m"', 'class="adj"'), f"{cat} m → adj", prop)
canvia("23/11 prefix", T, "affixes.xml", '<eng class="prefix">anti-</eng>', subst('"prefix"', '"pfx"'), "prefix → pfx (com la resta)")
canvia("23/11 prefix", T, "affixes.xml", '<cat class="prefix">anti-</cat>', subst('"prefix"', '"pfx"'), "prefix → pfx (com la resta)")
# ── femenins ──
canvia("R0035", T, "adjectives-0.xml", 'feminine="morta">mort en combat<', subst('feminine="morta"', 'feminine="morta en combat"'), "morta en combat")
canvia("R0036", T, "adjectives-0.xml", 'feminine="desapareguda">desaparegut en combat<', subst('feminine="desapareguda"', 'feminine="desapareguda en combat"'), "desapareguda en combat")
canvia("R0057", T, "adjectives-0.xml", 'after="atrevida">atrevit<', subst('after="atrevida"', 'feminine="atrevida"'), "after → feminine")
canvia("R0057", T, "adjectives-0.xml", 'after="agosarada">agosarat<', subst('after="agosarada"', 'feminine="agosarada"'), "after → feminine")
canvia("R0100", T, "adjectives-to-check-3.xml", 'after="somorta"', subst('after="somorta"', 'feminine="somorta"'), "after → feminine")
canvia("R0253", T, "nouns-common-1.xml", 'feminine="adulteress adultress"', subst('"adulteress adultress"', '"adulteress; adultress"'), "punt i coma")
canvia("R0269", T, "nouns-common-1.xml", 'feminine="aviatress aviatrix"', subst('"aviatress aviatrix"', '"aviatress; aviatrix"'), "punt i coma")
canvia("R0472", T, "nouns-common-2.xml", 'feminine="right hand woman"', subst('"right hand woman"', '"right-hand woman"'), "right-hand woman")
# ── tags i atributs ──
for ids, f, pat in (("R0061", "adjectives-0.xml", 'tags="argot UK">knackered</eng>'), ("R0166", "expressions.xml", '>to go ballistic</eng>'),
                    ("R0171", "interjections.xml", '>yep</eng>'), ("R0172", "interjections.xml", '>uh-huh</eng>')):
    canvia(ids, T, f, ('tags="argot"' + pat) if ids != "R0061" else pat, lambda l: re.sub(r'(tags="[^"]*)\bargot\b', r"\1slang", l),
           "argot → slang", potser_fet=True)
for ids, f, a in (("R0111", "adjectives-to-check-3.xml", "medicina_"), ("R0235", "nouns-0.xml", "biologia_"),
                  ("R0523", "nouns-to-check.xml", "humanitats_")):
    canvia(ids, T, f, f'area="{a}"', subst(f'area="{a}"', f'area="{a[:-1]}"'), "àrea sense guió baix")
canvia("R0590", T, "verbs-common-2.xml", 'tags="inform,al"', subst("inform,al", "informal"), "informal")
canvia("R0268", T, "nouns-common-1.xml", '>avail</eng>', lambda l: l.replace("&lt;i&gt;", ""), "treure les <i> mal tancades del remark")
canvia("R0438", T, "nouns-common-2.xml", 'remark="lluitalluitalluita"', subst("lluitalluitalluita", "lluita"), "lluita")
canvia("R0567", T, "verbs-common-1.xml", 'after="de ">resultar<', subst('after="de "', 'after="de"'), "espai sobrer")
canvia("R0613", T, "verbs-common-2.xml", "d'alǵu", subst("d'alǵu", "d'algú"), "d'algú")
canvia("R0276", T, "nouns-common-1.xml", "de lllum", subst("de lllum", "de llum"), "de llum")
canvia("R0596…R0605 R0640", T, "verbs-common-2.xml", 'before="algú" after="something">to miss<', subst('before="algú"', 'before="someone"'), "before en anglès")
canvia("R0695", T, "verbs-done.xml", 'def_eng="To come as a logical conseqüència."', subst("logical conseqüència.", "logical consequence."), "consequence")
canvia("R0701", T, "verbs-notcommon.xml", 'def_eng="To come as a logical conseqüència."', subst("logical conseqüència.", "logical consequence."), "consequence")
canvia("R0516", T, "nouns-termcat.xml", 'sent_eng="brandada de bacallà"',
       subst('sent_eng="brandada de bacallà" sent_cat="cod brandade"', 'sent_eng="cod brandade" sent_cat="brandada de bacallà"'), "exemple: anglès ↔ català")
# ── textos de la capçalera ──
for ids, f, a, b, prop in (
        ("R0155", "adverbs.xml", ">at the slightless<", ">at the slightest<", None),
        ("R0156", "adverbs.xml", ">an the following ones<", ">and the following ones<", None),
        ("R0160", "adverbs.xml", ">at a appropriate time<", ">at an appropriate time<", None),
        ("18/11", "adverbs.xml", ">on a large-scale<", ">on a large scale<", None),
        ("R0226", "nouns-0.xml", ">trial baloon<", ">trial balloon<", None),
        ("R0289", "nouns-common-1.xml", ">striped wrass<", ">striped wrasse<", None),
        ("R0341", "nouns-common-1.xml", ">RCD Espanyol suppoter<", ">RCD Espanyol supporter<", None),
        ("R0363", "nouns-common-1.xml", ">dead branch still attamerched to pine tree<", ">dead branch still attached to pine tree<", None),
        ("R0390", "nouns-common-1.xml", '<eng class="n">tree</eng>', '<eng class="n">three</eng>', 60702),
        ("R0399", "nouns-common-1.xml", ">of Atlantis<", ">Atlantean<", None),
        ("R0432", "nouns-common-2.xml", ">undeliverable as adressed<", ">undeliverable as addressed<", None),
        ("R0581", "verbs-common-1.xml", ">to bothered<", ">to be bothered<", None),
        ("R0582", "verbs-common-1.xml", ">to pissed off<", ">to be pissed off<", None),
        ("R0630", "verbs-common-2.xml", ">to markup<", ">to mark up<", None),
        ("R0633", "verbs-common-2.xml", ">to pocekt<", ">to pocket<", None),
        ("R0553 R0609 R0610", "verbs-common-2.xml", ">to might<", ">might<", None),
        ("R0704", "nouns-common-2.xml", ">resquest<", ">request<", None),
        ("R0705", "nouns-0.xml", ">revanch<", ">revanche<", None),
        ("R0295", "nouns-common-1.xml", '>saltation"<', ">saltation<", None),
        ("R0536", "numerals.xml", '>LXXII</eng>', '>LXXIII</eng>', 628),
        ("R0542", "numerals.xml", '<eng class="adj">2nd</eng>', '<eng class="adj">3rd</eng>', 1882)):
    canvia(ids, T, f, a, subst(a, b), f"{a.strip('<>')} → {b.strip('<>')}", prop, potser_fet=True)
for n in (5163, 5164, 5169, 5170, 5176, 5177, 5181, 5182):
    ls = fitxer("verbs-done.xml")
    if ls[n - 1] and "cannnibali" in ls[n - 1]:
        vella = ls[n - 1]
        ls[n - 1] = vella.replace("cannnibali", "cannibali")
        out.append({"id": "R0674…R0677", "tipus": T, "fitxer": "verbs-done.xml", "linia": n, "vella": vella,
                    "nova": ls[n - 1], "que": "cannnibal- → cannibal-"})
for n in range(1800, 1815):
    ls = fitxer("numerals.xml")
    if ls[n - 1] and "octilion" in ls[n - 1]:
        vella = ls[n - 1]
        ls[n - 1] = vella.replace("octilion", "octillion")
        out.append({"id": "R0540", "tipus": T, "fitxer": "numerals.xml", "linia": n, "vella": vella,
                    "nova": ls[n - 1], "que": "octillion"})
canvia("R0543", T, "numerals.xml", 'feminine="59a">59è<', subst('feminine="59a">59è<', 'feminine="69a">69è<'), "59è → 69è", 2133)
# l'escala del 10²¹: billiard (llarga) → trilliard, quadrillion (curta) → sextillion
for n in range(1770, 1786):
    ls = fitxer("numerals.xml")
    l = ls[n - 1]
    if l and ('remark="long scale"' in l and "billiard" in l or 'remark="short scale"' in l and "quadrillion" in l):
        ls[n - 1] = l.replace("billiard", "trilliard").replace("quadrillion", "sextillion")
        out.append({"id": "R0537 R0538 R0539", "tipus": T, "fitxer": "numerals.xml", "linia": n, "vella": l,
                    "nova": ls[n - 1], "que": "escala del 10²¹"})
# ── regions i gèneres (18/11 i 23/11) ──
canvia("18/11 moult", T, "nouns-common-2.xml", '<eng class="n" tags="UK">molting</eng>', subst('"UK"', '"US"'), "molting UK → US", potser_fet=True)
canvia("18/11 moult", T, "nouns-common-2.xml", '<eng class="n" tags="US">moult</eng>', subst('"US"', '"UK"'), "moult US → UK", potser_fet=True)
canvia("R0699", T, "verbs-done.xml", '<eng class="v" grammar="tr" tags="UK">to subtilize</eng>', subst(">to subtilize<", ">to subtilise<"), "to subtilise (UK)", 9451)
canvia("R0703", T, "verbs-notcommon.xml", '<eng class="v" grammar="tr" tags="UK">to subtilize</eng>', subst(">to subtilize<", ">to subtilise<"), "to subtilise (UK)", 2919)
canvia("23/11 ayah", T, "nouns-0.xml", '<cat class="m">criada</cat>', subst('class="m"', 'class="f"'), "criada m → f", 12053, potser_fet=True)
canvia("23/11 maisonette", T, "nouns-0.xml", '<cat class="m">caseta</cat>', subst('class="m"', 'class="f"'), "caseta m → f", 50113, potser_fet=True)
# ── elements que sobren o que cal partir ──
canvia("R0570", T, "verbs-common-1.xml", '>to parlance</eng>', treu, "treure «to parlance»")
canvia("R0671", T, "verbs-done.xml", '<eng class="v" grammar="intr">retaliate</eng>', treu, "treure el duplicat sense «to»")
canvia("R0513", T, "nouns-common-2.xml", '<eng class="n">write off</eng>', treu, "treure «write off» (ja hi ha write-off)")
canvia("R0374", T, "nouns-common-1.xml", '<eng class="n">push off</eng>', subst(">push off<", ">push-off<"), "push-off", 55219)
canvia("R0451", T, "nouns-common-2.xml", '<eng class="n">push off</eng>', subst(">push off<", ">push-off<"), "push-off", 35429)
canvia("R0411", T, "nouns-common-2.xml", '>talking to</eng>', subst(">talking to<", ">talking-to<"), "talking-to")
canvia("R0243", T, "nouns-common-1.xml", '>Nor/Tagbo/Tongbo/Torbi</eng>',
       lambda l: "\n".join(l.replace("Nor/Tagbo/Tongbo/Torbi", w) for w in ("Nor", "Tagbo", "Tongbo", "Torbi")), "quatre <eng>")
# políticament → políticament: és el politically → políticament picat malament. NO es treu l'<e> (canviaria els
# números de tots els <e> de després i les memòries que hi van lligades): l'anglès passa a «politically» i el
# pas 13 l'ajunta amb l'altre (mateixes claus, mateixa traducció).
canvia("R0161", T, "adverbs.xml", '<eng class="adv">políticament</eng>', subst(">políticament<", ">politically<"),
       "políticament → politically (es fusiona amb l'<e> bo)")
# paraules catalanes a la banda anglesa → <cat>
mou_a_cat("adverbs.xml", '<eng class="expr">en poques paraules</eng>', '<cat class="expr">en poques paraules</cat>', "R0153")
mou_a_cat("adverbs.xml", '<eng class="adv">per alguna raó</eng>', '<cat class="adv">per alguna raó</cat>', "R0159")
mou_a_cat("nouns-common-1.xml", '<eng class="n">grup empresarial</eng>', '<cat class="m">grup empresarial</cat>', "R0304")
mou_a_cat("nouns-common-1.xml", '<eng class="n">devastació</eng>', '<cat class="f">devastació</cat>', "R0370")
mou_a_cat("nouns-common-1.xml", '<eng class="n" feminine="fitòloga">fitòleg</eng>', '<cat class="m" feminine="fitòloga">fitòleg</cat>', "R0388")

# ══ 27/11: exemples, usages i tommyrot (revisió dels exemples amb el corrector; decidit amb el Salvador) ══
def canvia_tots(ids, f, a, b, n, que):
    """Canvia «a» per «b» a TOTES les línies del fitxer que el porten; n = quantes n'hi ha d'haver."""
    ls = fitxer(f)
    ns = [i + 1 for i, l in enumerate(ls) if l is not None and a in l]
    if len(ns) != n:
        sys.exit(f"{f}: «{a}» surt {len(ns)} vegades (n'esperava {n})")
    for k in ns:
        vella = ls[k - 1]
        ls[k - 1] = vella.replace(a, b)
        out.append({"id": ids, "tipus": "exemples (27/11)", "fitxer": f, "linia": k, "vella": vella,
                    "nova": ls[k - 1], "que": que})


X = "27/11 exemple"
for f, a, b, n in (
        # typos (corrector ortogràfic i revisió)
        ("adjectives-0.xml", '"high-spped film"', '"high-speed film"', 1),
        ("adjectives-to-check-3.xml", '"a warn winter"', '"a warm winter"', 1),
        ("nouns-0.xml", '"rifle frontsight"', '"rifle front sight"', 1),
        ("nouns-common-1.xml", '"the task at a', '"the desk at a', 2),
        ("nouns-common-1.xml", '"the last fragmanets of the spring"', '"the last fragments of the spring"', 1),
        ("verbs-common-2.xml", "wanted to rake revenge", "wanted to take revenge", 1),
        ("adjectives-0.xml", '"vanishing small probability" sent_cat="probabilitat íntima"',
         '"vanishingly small probability" sent_cat="probabilitat ínfima"', 1),
        ("verbs-notcommon.xml", '"It aches me to them argue."', '"It aches me to see them argue."', 1),
        ("verbs-done.xml", '"It aches me to them argue."', '"It aches me to see them argue."', 1),
        ("adjectives-0.xml", '"addressable registres"', '"addressable registers"', 1),
        ("adjectives-0.xml", '"turbulent instint"', '"turbulent instinct"', 1),
        ("adjectives-0.xml", '"lead sprano"', '"lead soprano"', 2),
        ("adjectives-0.xml", '"a corking opotunity"', '"a corking opportunity"', 1),
        ("adjectives-to-check-3.xml", '"compound fractura"', '"compound fracture"', 1),
        ("adjectives-to-check-3.xml", '"a fancy neibourhood"', '"a fancy neighbourhood"', 1),
        ("adjectives-to-check-3.xml", '"an exclusiva agreement"', '"an exclusive agreement"', 1),
        ("nouns-common-1.xml", '"carton of cigarrettes"', '"carton of cigarettes"', 1),
        ("nouns-common-1.xml", '"huddles of childrens"', '"huddles of children"', 1),
        ("nouns-common-2.xml", '"Paremsan shavings"', '"Parmesan shavings"', 1),
        ("nouns-common-2.xml", '"coffe pod"', '"coffee pod"', 1),
        ("prepositions.xml", '"Next to coffe,', '"Next to coffee,', 1),
        ("nouns-common-2.xml", '"prowess in batlle"', '"prowess in battle"', 1),
        ("nouns-common-2.xml", '"ADN replication"', '"DNA replication"', 1),
        ("nouns-common-2.xml", '"Acording to one stat', '"According to one stat', 1),
        ("nouns-common-2.xml", '"strand of knowdledge"', '"strand of knowledge"', 4),
        ("nouns-common-2.xml", '"cementery superintendent"', '"cemetery superintendent"', 1),
        ("nouns-common-2.xml", '"cicycle tray"', '"bicycle tray"', 1),
        ("nouns-common-2.xml", "in a resturant's menu", "in a restaurant's menu", 1),
        ("verbs-common-2.xml", ' festivty"', ' festivity"', 2),
        ("verbs-common-2.xml", "The government featherbeded", "The government featherbedded", 1),
        ("verbs-done.xml", '"to ride a motorcicle"', '"to ride a motorcycle"', 2),
        ("adjectives-0.xml", '"The Cardassian are ', '"The Cardassians are ', 1),
        ("adjectives-0.xml", '"a weak gintonic"', '"a weak gin and tonic"', 1),
        ("adjectives-0.xml", "career in biomedics.", "career in biomedicine.", 1),
        ("adjectives-0.xml", '"The dominicans are from Dominica."', '"Dominicans are from Dominica."', 1),
        ("adjectives-0.xml", 'sent_cat="Tenía una veu', 'sent_cat="Tenia una veu', 1),
        ("adjectives-0.xml", '"teleon sense fil"', '"telèfon sense fil"', 1),
        ("adjectives-0.xml", '"ana elecció desafortunada"', '"una elecció desafortunada"', 1),
        ("nouns-0.xml", 'sent_cat="Anthorpic està', 'sent_cat="Anthropic està', 1),
        ("nouns-0.xml", "amb herois i villans clars", "amb herois i vilans clars", 1),
        # l'exemple no fa servir la paraula de l'entrada (la correcció és evident)
        ("adjectives-0.xml", '"an horrible nightmare"', '"a terrible nightmare"', 1),
        ("adjectives-0.xml", '"faint color" sent_cat="color pàl·lid"', '"fair color" sent_cat="color pàl·lid"', 1),
        ("adjectives-0.xml", '"the fringe benefits of failure" sent_cat="els beneficis ocults del fracàs"',
         '"the hidden benefits of failure" sent_cat="els beneficis ocults del fracàs"', 1),
        ("adjectives-0.xml", '"abhorrence hostility"', '"rampant hostility"', 1),
        ("adjectives-0.xml", '"chilly breeze"', '"cool breeze"', 1),
        ("adjectives-0.xml", '"a 300-odd pages"', '"a 300-odd-page book"', 2)):
    canvia_tots(X, f, a, b, n, f"{a.strip(chr(34))[:40]} → {b.strip(chr(34))[:40]}")
# usages: paraula repetida o llengua equivocada
canvia_tots("27/11 usage", "verbs-common-2.xml", 'after="into something">to crash into<', 'after="into something">to crash<', 1, "crash (after=into something)")
canvia_tots("27/11 usage", "verbs-done.xml", 'after="from something">to result from<', 'after="from something">to result<', 1, "result (after=from something)")
canvia_tots("27/11 usage", "verbs-common-2.xml", 'after="algú">to spell<', 'after="someone">to spell<', 1, "after en anglès")
canvia_tots("27/11 usage", "nouns-common-1.xml", '<cat class="f" after="of animals">bandada<', '<cat class="f" after="d\'animals">bandada<', 1, "after en català")
canvia_tots("27/11 usage", "verbs-common-2.xml", '<cat class="v" grammar="intr" before="something">sortir<', '<cat class="v" grammar="intr" before="alguna cosa">sortir<', 1, "before en català")
# tommyrot: el mateix <eng> dues vegades al mateix <e> (tags en un altre ordre)
canvia("27/11 tommyrot", "a mà (23/11)", "nouns-common-1.xml", '<eng class="n" tags="old informal">tommyrot</eng>', treu, "treure el segon tommyrot")

# 28/11: el bucle de més amunt només trobava les línies UK (to cannnibalise); les US (to cannnibalize) també
canvia_tots("R0674…R0677", "verbs-done.xml", ">to cannnibalize<", ">to cannibalize<", 4, "cannnibalize → cannibalize")

# 30/11 (cas 23): light n «Brillantorbrillantor.»
canvia_tots("30/11 light", "nouns-common-2.xml", 'def_cat="Brillantorbrillantor."', 'def_cat="Brillantor."', 1, "Brillantor.")

# 30/11: in broad day light → in broad daylight
canvia_tots("30/11 daylight", "adverbs.xml", ">in broad day light<", ">in broad daylight<", 1, "in broad daylight")

# 10/12 (Softcatalà): terròs, com a insult (blockhead), no té femení
canvia_tots("10/12 terròs", "nouns-common-2.xml", '<cat class="m" feminine="terrossa">terròs<', '<cat class="m">terròs<', 1, "terròs sense femení")

(ARREL / "registre" / "pegats_manuals.json").write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
print(f"{len(out)} pegats manuals → registre\\pegats_manuals.json · ja fets pels automàtics: {ja_fets}")
