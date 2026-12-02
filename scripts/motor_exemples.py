"""
motor_exemples.py — el motor de cerca dels exemples, copiat TAL QUAL de la v4
═══════════════════════════════════════════════════════════════════════════════
Origen: 4_baixar_exemples.py de la v4 (línies 51–745): normalització, variants
de gènere i nombre, conjugació anglesa i catalana, contraccions, placeholders,
comparatius, cerca flexible. No s'hi ha canviat res: el fa servir el pas 06.
Sobre els XML de la v5 assigna el 97,8 % dels exemples (mesurat el 28/10).
"""
import re
import unicodedata
from difflib import SequenceMatcher

LLINDAR_TYPO = 0.78  # similitud minima per considerar-ho un possible typo

# ==============================================================================
# NORMALITZACIO
# ==============================================================================
def normalitzar(text):
    """Normalitza text per a la cerca: minuscules, sense puntuacio."""
    return re.sub(r'[^\w\s]', ' ', text.lower()).strip()

# ==============================================================================
# VARIANTS DE GENERE/NOMBRE (catala)
# ==============================================================================
IRREGULARS = {
    'nou': ['nova', 'noves'], 'meu': ['meva', 'meves'], 'teu': ['teva', 'teves'],
    'seu': ['seva', 'seves'], 'viu': ['viva', 'vives'],
    # determinants/quantificadors d'ús freqüent (classe tancada, val la pena fixar-los)
    'uns': ['unes'], 'alguns': ['algunes'], 'tants': ['tantes'],
    'molts': ['moltes'], 'quants': ['quantes'],
}

# ==============================================================================
# CONJUGACIO VERBAL ANGLESA (mirall del problema de verbs catalans, pero
# aqui es per l'ENG: "to give up" no fa match amb "gave up" sense aixo)
# ==============================================================================
IRREGULAR_VERBS_EN = {
    'be': ['am','is','are','was','were','been','being'],
    'do': ['does','did','done','doing'],
    'go': ['goes','went','gone','going'],
    'give': ['gives','gave','given','giving'],
    'break': ['breaks','broke','broken','breaking'],
    'dig': ['digs','dug','digging'],
    'feel': ['feels','felt','feeling'],
    'get': ['gets','got','gotten','getting'],
    'have': ['has','had','having'],
    'bring': ['brings','brought','bringing'],
    'run': ['runs','ran','running'],
    'come': ['comes','came','coming'],
    'take': ['takes','took','taken','taking'],
    'shake': ['shakes','shook','shaken','shaking'],
    'cast': ['casts','casting'],
    'shed': ['sheds','shedding'],
    'think': ['thinks','thought','thinking'],
    'let': ['lets','letting'],
    'cost': ['costs','costing'],
    'feed': ['feeds','fed','feeding'],
    'bear': ['bears','bore','born','borne','bearing'],
    'see': ['sees','saw','seen','seeing'],
    'know': ['knows','knew','known','knowing'],
    'make': ['makes','made','making'],
    'mean': ['means','meant','meaning'],
    'say': ['says','said','saying'],
    'tell': ['tells','told','telling'],
    'find': ['finds','found','finding'],
    'keep': ['keeps','kept','keeping'],
    'leave': ['leaves','left','leaving'],
    'meet': ['meets','met','meeting'],
    'write': ['writes','wrote','written','writing'],
    'speak': ['speaks','spoke','spoken','speaking'],
    'buy': ['buys','bought','buying'],
    'catch': ['catches','caught','catching'],
    'cut': ['cuts','cutting'],
    'teach': ['teaches','taught','teaching'],
    'fight': ['fights','fought','fighting'],
    'seek': ['seeks','sought','seeking'],
    'sell': ['sells','sold','selling'],
    'stand': ['stands','stood','standing'],
    'understand': ['understands','understood','understanding'],
    'hold': ['holds','held','holding'],
    'lead': ['leads','led','leading'],
    'sit': ['sits','sat','sitting'],
    'win': ['wins','won','winning'],
    'stick': ['sticks','stuck','sticking'],
    'strike': ['strikes','struck','striking'],
    'hang': ['hangs','hung','hanging'],
    'sing': ['sings','sang','sung','singing'],
    'ring': ['rings','rang','rung','ringing'],
    'drink': ['drinks','drank','drunk','drinking'],
    'begin': ['begins','began','begun','beginning'],
    'blow': ['blows','blew','blown','blowing'],
    'choose': ['chooses','chose','chosen','choosing'],
    'freeze': ['freezes','froze','frozen','freezing'],
    'wear': ['wears','wore','worn','wearing'],
    'tear': ['tears','tore','torn','tearing'],
    'steal': ['steals','stole','stolen','stealing'],
    'wake': ['wakes','woke','woken','waking'],
    'forget': ['forgets','forgot','forgotten','forgetting'],
    'forgive': ['forgives','forgave','forgiven','forgiving'],
    'hide': ['hides','hid','hidden','hiding'],
    'bite': ['bites','bit','bitten','biting'],
    'fall': ['falls','fell','fallen','falling'],
    'grow': ['grows','grew','grown','growing'],
    'throw': ['throws','threw','thrown','throwing'],
    'fly': ['flies','flew','flown','flying'],
    'draw': ['draws','drew','drawn','drawing'],
    'drive': ['drives','drove','driven','driving'],
    'ride': ['rides','rode','ridden','riding'],
    'rise': ['rises','rose','risen','rising'],
    'swim': ['swims','swam','swum','swimming'],
    'spin': ['spins','spun','spinning'],
    'swing': ['swings','swung','swinging'],
    'sink': ['sinks','sank','sunk','sinking'],
}

def variants_conjugacio_angles(arrel):
    """Formes conjugades d'un verb angles. Taula d'irregulars + sufixos regulars."""
    a = arrel.lower()
    if a in IRREGULAR_VERBS_EN:
        return set(IRREGULAR_VERBS_EN[a])
    variants = set()
    # 3a persona present
    if a.endswith(('s','x','z','ch','sh')):
        variants.add(a + 'es')
    elif a.endswith('y') and len(a) > 1 and a[-2] not in 'aeiou':
        variants.add(a[:-1] + 'ies')
    else:
        variants.add(a + 's')
    # passat/participi (-ed)
    if a.endswith('e'):
        variants.add(a + 'd')
    elif a.endswith('y') and len(a) > 1 and a[-2] not in 'aeiou':
        variants.add(a[:-1] + 'ied')
    else:
        variants.add(a + 'ed')
    # gerundi (-ing)
    if a.endswith('e') and not a.endswith('ee'):
        variants.add(a[:-1] + 'ing')
    else:
        variants.add(a + 'ing')
    # verbs curts consonant-vocal-consonant (trip->tripped/tripping, no triped/triping)
    # es genera com a candidat extra, sense saber segur si toca (depen de la sillaba
    # tonica) -- inofensiu si no encaixa, evita el fals negatiu si sí que toca
    if (len(a) >= 3 and a[-1] not in 'aeiouwxy' and a[-2] in 'aeiou' and a[-3] not in 'aeiou'):
        variants.add(a + a[-1] + 'ed')
        variants.add(a + a[-1] + 'ing')
    return variants

PARTICULES_ANGLESES = {'up','in','on','off','out'}

def variants_comparatiu_angles(paraula):
    """Formes de comparatiu/superlatiu regular (-er/-est). Complementa
    variants_conjugacio_angles, que ja cobreix el plural/3a pers. -s/-es/-ies
    i el passat -ed (reutilitzat aqui tambe per a noms/adjectius, no nomes
    verbs)."""
    a = paraula.lower()
    variants = set()
    if a.endswith('y') and len(a) > 2 and a[-2] not in 'aeiou':
        arrel = a[:-1] + 'i'
        variants.update([arrel + 'er', arrel + 'est'])
    elif a.endswith('e'):
        variants.update([a + 'r', a + 'st'])
    else:
        variants.update([a + 'er', a + 'est'])
    return variants

def _mot_a_la_frase(paraula, nt):
    """Comprovacio amb limit de paraula (evita que 'in' encaixi dins 'finish')."""
    return f' {paraula} ' in f' {nt} '

CONTRACCIONS_BE_S = {'it', 'he', 'she', 'that', 'there', 'here', 'what', 'who'}
CONTRACCIONS_BE_M = {'i'}
CONTRACCIONS_BE_RE = {'we', 'you', 'they'}
PLACEHOLDER_UNA_PARAULA = {'oneself'}

# Articles que poden variar gramaticalment sense canviar l'expressio fixa
# ("make A dent" / "didn't make ANY dent" / "make NO dent"): dins d'una frase
# mes llarga no cal que hi siguin literalment, nomes les paraules de
# contingut. Nomes se salten quan n'hi ha d'altres al costat -- si l'eng_text
# fos NOMES "a", si que ha de comprovar-se (sino repetiriem el bug de "as").
ARTICLES_ANGLESOS = {'a', 'an', 'the'}

def cerca_flexible_eng(eng_text, sent_eng):
    """
    Cerca eng_text dins sent_eng, gestionant:
      - '∅' (headword buit expres) -> match automatic
      - conjugacio verbal ('to give up' -> 'gave up')
      - contraccions de 'to be' (it's/I'm/we're... -> 'is'/'am'/'are')
      - placeholders possessius/reflexius (someone's/one's/oneself -> qualsevol forma real)
      - particules fraseals curtes (up/in/on/off/out) amb limit de paraula
    Retorna (True/False, tipus).
    """
    if eng_text.strip() == '∅':
        return True, 'buit'

    nc = normalitzar(eng_text)
    nt = normalitzar(sent_eng)
    if not nc:
        return False, None
    if _mot_a_la_frase(nc, nt):
        return True, 'directe'

    paraules = nc.split()
    if not paraules:
        return False, None

    tipus_final = 'directe'

    if paraules[0] == 'to' and len(paraules) > 1:
        verb_arrel, resta = paraules[1], paraules[2:]
        formes_ok = _mot_a_la_frase(verb_arrel, nt) or verb_arrel in nt.split()
        if not formes_ok:
            formes = variants_conjugacio_angles(verb_arrel)
            formes_ok = any(_mot_a_la_frase(f, nt) for f in formes)
            if formes_ok:
                tipus_final = 'conjugat'
            elif verb_arrel == 'be':
                # contraccions: "it's"->"it s", "I'm"->"i m", "we're"->"we re"
                mots_nt = nt.split()
                for i, w in enumerate(mots_nt[:-1]):
                    seguent = mots_nt[i+1]
                    if ((w in CONTRACCIONS_BE_S and seguent == 's') or
                        (w in CONTRACCIONS_BE_M and seguent == 'm') or
                        (w in CONTRACCIONS_BE_RE and seguent == 're')):
                        formes_ok = True
                        break
                if formes_ok:
                    tipus_final = 'conjugat'
        if not formes_ok:
            return False, None
    else:
        resta = paraules

    PLACEHOLDER_TOKENS = {('someone','s'), ('somebody','s'), ('one','s')}
    i = 0
    a_comprovar = []
    while i < len(resta):
        if i+1 < len(resta) and (resta[i], resta[i+1]) in PLACEHOLDER_TOKENS:
            tipus_final = 'placeholder'
            i += 2
            continue
        a_comprovar.append(resta[i])
        i += 1

    for p in a_comprovar:
        if p in PLACEHOLDER_UNA_PARAULA:
            tipus_final = 'placeholder'
            continue
        if p in ARTICLES_ANGLESOS and len(a_comprovar) > 1:
            tipus_final = 'article_saltat' if tipus_final == 'directe' else tipus_final
            continue
        if len(p) > 2:
            if not _mot_a_la_frase(p, nt):
                # ni la paraula literal ni res -- prova variants regulars
                # (plural/3a pers. -s/-es/-ies, passat -ed, comparatiu -er/-est)
                # abans de descartar. variants_conjugacio_angles ja genera el
                # mateix patro de sufixos que un plural regular angles, no
                # nomes per a verbs -- es reutilitza aqui per a qualsevol
                # paraula amb contingut, no nomes arrels de "to VERB".
                variants = variants_conjugacio_angles(p) | variants_comparatiu_angles(p)
                if not any(_mot_a_la_frase(v, nt) for v in variants):
                    return False, None
        else:
            # abans nomes es comprovaven amb limit de paraula les 5 particules
            # d'aquesta llista (up/in/on/off/out); qualsevol altra paraula
            # curta (as, if, or, so...) es descartava SENSE comprovar-se, cosa
            # que fa que un eng_text fet nomes d'una d'aquestes paraules faci
            # match amb qualsevol frase, l'usi o no. Ara totes les paraules
            # curtes exigeixen limit de paraula igualment.
            if not _mot_a_la_frase(p, nt):
                return False, None
        # altres paraules curtes (articles, etc.) ara tambe es comproven amb
        # limit de paraula -- ja no es descarten sense verificar

    return True, tipus_final

def variants_genere_nombre(paraula):
    """Genera formes plausibles de genere/nombre catala per a `paraula`."""
    p = paraula
    variants = set()

    if p in IRREGULARS:
        variants.update(IRREGULARS[p])

    if p.endswith('iu') and len(p) > 3:
        arrel = p[:-2]
        variants.update([arrel + 'iva', arrel + 'ives', p + 's'])
    if p.endswith('ari') and len(p) > 4:
        arrel = p[:-3]
        variants.update([arrel + 'ària', arrel + 'àries'])
    if p.endswith('ori') and len(p) > 4:
        arrel = p[:-3]
        variants.update([arrel + 'òria', arrel + 'òries'])
    if p.endswith('à'):
        arrel = p[:-1]
        variants.update([arrel + 'ana', arrel + 'anes', arrel + 'ans'])
    if p.endswith('í') and len(p) > 2:
        arrel = p[:-1]
        variants.update([arrel + 'ina', arrel + 'ines', arrel + 'ins'])
    if p.endswith('i') and not p.endswith('í') and len(p) > 3:
        variants.add(p + 'a')          # ampli->amplia (accent real: àmplia, cobert per comparacio sense accents)
    if p.endswith('è') and len(p) > 2:
        arrel = p[:-1]
        variants.update([arrel + 'ena', arrel + 'enes', arrel + 'ens'])
    if p.endswith('ès'):
        arrel = p[:-2]
        variants.update([arrel + 'esa', arrel + 'eses', arrel + 'esos'])
    if p.endswith('ós'):
        arrel = p[:-2]
        variants.update([arrel + 'osa', arrel + 'oses', arrel + 'osos'])
    if p.endswith('ió') and len(p) > 3:
        arrel = p[:-2]
        variants.add(arrel + 'ions')
    if p.endswith('at') and len(p) > 3:
        arrel = p[:-2]
        variants.update([arrel + 'ada', arrel + 'ades'])
    elif p.endswith('t'):
        arrel = p[:-1]
        variants.update([arrel + 'da', arrel + 'des'])
    if p.endswith('c') and len(p) > 2:
        variants.update([p + 'a', p[:-1] + 'ques'])
    if p.endswith('e') and len(p) > 3:
        variants.add(p[:-1] + 'a')
    if p.endswith('a') and len(p) > 3:
        variants.add(p[:-1] + 'es')
    if p.endswith('ts') and len(p) > 3:
        variants.add(p[:-1] + 'es')
    if p.endswith('ns') and len(p) > 3:
        variants.add(p[:-1] + 'es')
    if p.endswith('os') and not p.endswith('ós') and len(p) > 3:
        variants.add(p[:-2] + 'es')
    if not p.endswith('s'):
        variants.add(p + 's')

    return variants

# ==============================================================================
# DETECCIO DE VERBS (infinitiu) - per NO barrejar-los amb typos
# ==============================================================================
def es_forma_infinitiva(text):
    """
    Retorna True si `text` (una traduccio catalana) sembla contenir un
    infinitiu verbal, mirant la primera i l'ultima paraula (portar la batuta,
    arribar el moment, acostumar-se, circular...). Deteccio aproximada nomes
    per apartar aquests casos dels typos, NO per resoldre la conjugacio.
    """
    if not text:
        return False
    paraules = text.strip().split()
    if not paraules:
        return False
    candidates = {paraules[0].lower(), paraules[-1].lower()}
    for paraula in candidates:
        p = paraula
        for suf in ("-se", "'s"):
            if p.endswith(suf):
                p = p[:-len(suf)]
                break
        if len(p) > 2 and re.search(r'(ar|er|ir|re)$', p):
            return True
    return False

# ==============================================================================
# CONJUGACIO VERBAL CATALANA (per a CAT: 'portar' no fa match amb 'porta',
# 'augmentar' no fa match amb 'augmenta'...). Mateix patro que l'angles:
# taula d'irregulars + sufixos pels regulars + arrel-com-a-prefix de reserva.
# NOTA: el preterit perifrastic (vaig/vas/va + infinitiu) NO cal tractar-lo
# aqui, ja fa match directe perque conte l'infinitiu intacte ("vaig parlar").
# ==============================================================================
IRREGULAR_VERBS_CAT = {
    'ser': ['sóc','ets','és','som','sou','són','era','eres','erem','éreu','eren',
            'sent','estat','estada','estats','estades','sigui','siguis','siguem','sigueu','siguin',
            'seré','seràs','serà','serem','sereu','seran',
            'seria','series','seríem','seríeu','serien'],
    'ésser': ['sóc','ets','és','som','sou','són','era','eres','erem','éreu','eren',
              'sent','estat','sigui','siguis','siguem','sigueu','siguin'],
    'estar': ['estic','estàs','està','estem','esteu','estan','estava','estaves','estàvem','estàveu','estaven',
              'estant','estat','estada','estats','estades','estigui','estiguis','estigueu','estiguin',
              'estaré','estaràs','estarà','estarem','estareu','estaran',
              'estaria','estaries','estaríem','estaríeu','estarien'],
    'tenir': ['tinc','tens','té','tenim','teniu','tenen','tenia','tenies','teníem','teníeu','tenien',
              'tenint','tingut','tinguda','tinguts','tingudes','tingui','tinguis','tinguem','tingueu','tinguin',
              'tindré','tindràs','tindrà','tindrem','tindreu','tindran',
              'tindria','tindries','tindríem','tindríeu','tindrien'],
    'fer': ['faig','fas','fa','fem','feu','fan','feia','feies','fèiem','fèieu','feien',
            'fent','fet','feta','fets','fetes','faci','facis','facin',
            'faré','faràs','farà','farem','fareu','faran',
            'faria','faries','faríem','faríeu','farien'],
    'poder': ['puc','pots','pot','podem','podeu','poden','podia','podies','podíem','podíeu','podien',
              'podent','pogut','pogué','puguem','pugueu','pugui','puguis','puguin',
              'podré','podràs','podrà','podrem','podreu','podran',
              'podria','podries','podríem','podríeu','podrien'],
    'saber': ['sé','saps','sap','sabem','sabeu','saben','sabia','sabies','sabíem','sabíeu','sabien',
              'sabent','sabut','sàpiga','sàpigues','sapigueu','sapiguen',
              'sabré','sabràs','sabrà','sabrem','sabreu','sabran',
              'sabria','sabries','sabríem','sabríeu','sabrien'],
    'anar': ['vaig','vas','va','anem','aneu','van','anava','anaves','anàvem','anàveu','anaven',
             'anant','anat','anada','vagi','vagis','vagin',
             'aniré','aniràs','anirà','anirem','anireu','aniran',
             'aniria','aniries','aniríem','aniríeu','anirien'],
    'haver': ['he','has','ha','hem','heu','han','havia','havies','havíem','havíeu','havien',
              'havent','hagut','haguda','hagi','hagis','hàgim','hàgiu','hagin',
              'hauré','hauràs','haurà','haurem','haureu','hauran',
              'hauria','hauries','hauríem','hauríeu','haurien'],
    'voler': ['vull','vols','vol','volem','voleu','volen','volia','volies','volíem','volíeu','volien',
              'volent','volgut','volguda','vulgui','vulguis','vulguem','vulgueu','vulguin',
              'voldré','voldràs','voldrà','voldrem','voldreu','voldran',
              'voldria','voldries','voldríem','voldríeu','voldrien'],
    'caldre': ['cal','calia','caldrà','calgui','caldria'],
    'deure': ['dec','deus','deu','devem','deveu','deuen','devia','devies','devíem','devíeu','devien',
              'degut','deguda','deuré','deuràs','deurà','deurem','deureu','deuran',
              'deuria','deuries','deuríem','deuríeu','deurien'],
    'dir': ['dic','dius','diu','diem','dieu','diuen','deia','deies','dèiem','dèieu','deien',
            'dient','dit','dita','dits','dites','digui','diguis','diguem','digueu','diguin',
            'diré','diràs','dirà','direm','direu','diran',
            'diria','diries','diríem','diríeu','dirien'],
    'soler': ['solc','sols','sol','solem','soleu','solen','solia','solies','solíem','solíeu','solien'],
    'entendre': ['entenc','entens','entén','entenem','enteneu','entenen',
                 'entenia','entenies','enteníem','enteníeu','entenien',
                 'entenent','entès','entesa','entesos','enteses',
                 'entendré','entendràs','entendrà','entendrem','entendreu','entendran',
                 'entendria','entendries','entendríem','entendríeu','entendrien',
                 'entengui','entenguis','entenguem','entengueu','entenguin'],
    'comprendre': ['comprenc','comprens','comprèn','comprenem','compreneu','comprenen',
                   'comprenia','comprenies','compreníem','compreníeu','comprenien',
                   'comprenent','comprès','compresa',
                   'comprendré','comprendràs','comprendrà','comprendrem','comprendreu','comprendran',
                   'comprendria','comprendries','comprendríem','comprendríeu','comprendrien',
                   'comprengui','comprenguis','comprenguem','comprengueu','comprenguin'],
    'prendre': ['prenc','prens','pren','prenem','preneu','prenen',
                'prenia','prenies','preníem','preníeu','prenien',
                'prenent','pres','presa','presos','preses',
                'prendré','prendràs','prendrà','prendrem','prendreu','prendran',
                'prendria','prendries','prendríem','prendríeu','prendrien',
                'prengui','prenguis','prenguem','prengueu','prenguin'],
    'pondre': ['pono','pons','pon','ponem','poneu','ponen',
               'ponia','ponies','poníem','poníeu','ponien',
               'ponent','post','posta','postos','postes',
               'pondré','pondràs','pondrà','pondrem','pondreu','pondran',
               'pondria','pondries','pondríem','pondríeu','pondrien'],
    'seguir': ['segueixo','segueixes','segueix','seguim','seguiu','segueixen',
               'seguia','seguies','seguíem','seguíeu','seguien','seguint','seguit','seguida',
               'seguiré','seguiràs','seguirà','seguirem','seguireu','seguiran',
               'seguiria','seguiries','seguiríem','seguiríeu','seguirien'],
    'venir': ['vinc','véns','ve','venim','veniu','vénen','venia','venies','veníem','veníeu','venien',
              'vinent','vingut','vinguda',
              'vindré','vindràs','vindrà','vindrem','vindreu','vindran',
              'vindria','vindries','vindríem','vindríeu','vindrien'],
    'veure': ['veig','veus','veu','veiem','veieu','veuen','veia','veies','vèiem','vèieu','veien',
              'veient','vist','vista',
              'veuré','veuràs','veurà','veurem','veureu','veuran',
              'veuria','veuries','veuríem','veuríeu','veurien'],
    'creure': ['crec','creus','creu','creiem','creieu','creuen','creia','creies','crèiem','crèieu','creien',
               'creient','cregut','creguda',
               'creuré','creuràs','creurà','creurem','creureu','creuran',
               'creuria','creuries','creuríem','creuríeu','creurien'],
    'dur': ['duc','duus','du','duem','dueu','duen','duia','duies','duíem','duíeu','duien','duent','dut','duta',
            'duré','duràs','durà','durem','dureu','duran',
            'duria','duries','duríem','duríeu','durien'],
}

# Arrels irregulars productives: molts verbs catalans son COMPOSTOS d'aquestes
# (mantenir=man+tenir, sorprendre=sor+prendre, convenir=con+venir...) i
# hereten la mateixa irregularitat. Ordenades de mes llarga a mes curta
# perque es comprovi primer la coincidencia mes especifica.
ARRELS_IRREGULARS_COMPOSTES = ['entendre', 'comprendre', 'prendre', 'pondre', 'tenir', 'venir', 'dir']

def variants_conjugacio_catalana(infinitiu):
    """Formes conjugades d'un verb catala. Taula d'irregulars + sufixos regulars +
    verbs composts que hereten d'una arrel irregular coneguda."""
    inf = infinitiu.lower()
    if inf.endswith('-se'):
        inf = inf[:-3]
    if inf in IRREGULAR_VERBS_CAT:
        return set(IRREGULAR_VERBS_CAT[inf])

    # verb compost (mantenir, sostenir, sorprendre, convenir, contradir...)
    for arrel_base in ARRELS_IRREGULARS_COMPOSTES:
        if inf.endswith(arrel_base) and inf != arrel_base and len(inf) > len(arrel_base):
            prefix = inf[:-len(arrel_base)]
            return {prefix + f for f in IRREGULAR_VERBS_CAT[arrel_base]}

    variants = set()
    if inf.endswith('ar') and len(inf) > 3:
        a = inf[:-2]
        variants.update([a+'o', a+'es', a+'a', a+'em', a+'eu', a+'en'])
        variants.update([a+'ava', a+'aves', a+'àvem', a+'àveu', a+'aven'])
        variants.update([a+'ant', a+'at', a+'ada', a+'ats', a+'ades'])
        variants.update([a+'i', a+'is', a+'in'])                            # subjuntiu present
        variants.update([a+'és', a+'essis', a+'éssim', a+'éssiu', a+'essin'])  # subjuntiu imperfet
        variants.update([a+'é', a+'às', a+'à', a+'em', a+'eu', a+'an'])     # futur
        variants.update([a+'ia', a+'ies', a+'íem', a+'íeu', a+'ien'])       # condicional
        # ortografia -car/-gar/-çar: c->qu, g->gu, ç->c davant e/i
        if a.endswith('c'):
            b = a[:-1] + 'qu'
            variants.update([b+'es', b+'em', b+'eu', b+'en', b+'i', b+'is', b+'in'])
        elif a.endswith('g'):
            b = a[:-1] + 'gu'
            variants.update([b+'es', b+'em', b+'eu', b+'en', b+'i', b+'is', b+'in'])
        elif a.endswith('ç'):
            b = a[:-1] + 'c'
            variants.update([b+'es', b+'em', b+'eu', b+'en', b+'i', b+'is', b+'in'])
        elif a.endswith('j'):
            b = a[:-1] + 'g'
            variants.update([b+'es', b+'em', b+'eu', b+'en', b+'i', b+'is', b+'in'])
    elif inf.endswith('ir') and len(inf) > 3:
        a = inf[:-2]
        variants.update([a+'o', a+'s', a, a+'im', a+'iu', a+'en'])          # patro pur
        variants.update([a+'eixo', a+'eixes', a+'eix', a+'eixen'])          # patro incoatiu (mes frequent)
        variants.update([a+'ia', a+'ies', a+'íem', a+'íeu', a+'ien'])
        variants.update([a+'int', a+'it', a+'ida', a+'its', a+'ides'])
        variants.update([a+'i', a+'is', a+'in', a+'eixi', a+'eixis', a+'eixin'])  # subjuntiu present
        variants.update([a+'ís', a+'issis', a+'íssim', a+'íssiu', a+'issin'])     # subjuntiu imperfet
        variants.update([a+'iré', a+'iràs', a+'irà', a+'irem', a+'ireu', a+'iran'])   # futur
        variants.update([a+'iria', a+'iries', a+'iríem', a+'iríeu', a+'irien'])      # condicional
    elif inf.endswith(('er','re')) and len(inf) > 3:
        a = inf[:-2]
        variants.update([a+'o', a+'em', a+'eu'])
        variants.update([a, a+'s', a+'en'])                                 # 2a/3a sing., 3a pl. (sense desinencia)
        variants.update([a+'ia', a+'ies', a+'íem', a+'íeu', a+'ien'])
        variants.update([a+'ent', a+'ut', a+'uda', a+'uts', a+'udes'])
        variants.update([a+'i', a+'is', a+'in'])                            # subjuntiu present
        variants.update([a+'eré', a+'eràs', a+'erà', a+'erem', a+'ereu', a+'eran'])  # futur (aproximat)
        variants.update([a+'eria', a+'eries', a+'eríem', a+'eríeu', a+'erien'])      # condicional (aproximat)
    return variants

def _es_verb_infinitiu_catala(paraula):
    p = paraula[:-3] if paraula.endswith('-se') else paraula
    if p in IRREGULAR_VERBS_CAT:
        return True
    return len(paraula) > 3 and bool(re.search(r'(ar|er|ir|re)$', paraula))

def _arrel_com_a_prefix(infinitiu, nt):
    """Pla B: si cap forma generada encaixa, prova l'arrel (sense la desinencia
    d'infinitiu) com a PREFIX d'alguna paraula de la frase -- per pescar formes
    no generades explicitament (futur, condicional, altres persones...)."""
    inf = infinitiu[:-3] if infinitiu.endswith('-se') else infinitiu
    if len(inf) < 6:
        return False  # arrels massa curtes donarien massa falsos positius
    arrel = inf[:-2]
    if len(arrel) < 4:
        return False
    return any(w.startswith(arrel) for w in nt.split() if len(w) > len(arrel))

def _sense_accents(text):
    return ''.join(c for c in unicodedata.normalize('NFD', text) if unicodedata.category(c) != 'Mn')

def _mot_a_la_frase_sense_accent(paraula, nt):
    """Com _mot_a_la_frase pero ignorant accents -- util per a verbs composts
    on l'accent es dificil de predir (sorprendre->sorprèn pero prendre->pren)."""
    pn, pp = _sense_accents(nt), _sense_accents(paraula)
    return f' {pp} ' in f' {pn} '

# ==============================================================================
# CERCA FLEXIBLE (directa + genere/nombre)
# ==============================================================================
def _paraula_coincideix(paraula, nt, permetre_genere=True):
    """Retorna (True/False, 'directe'|'genere'|'conjugat_cat') per a una sola paraula dins nt."""
    if paraula in nt:
        return True, 'directe'
    if permetre_genere:
        for v in variants_genere_nombre(paraula):
            if v and (v in nt or _mot_a_la_frase_sense_accent(v, nt)):
                return True, 'genere'
    if _es_verb_infinitiu_catala(paraula):
        formes = variants_conjugacio_catalana(paraula)
        if any(_mot_a_la_frase(f, nt) or _mot_a_la_frase_sense_accent(f, nt) for f in formes):
            return True, 'conjugat_cat'
        if _arrel_com_a_prefix(paraula, nt):
            return True, 'conjugat_cat'
    return False, None

MOTS_CURTS_SIGNIFICATIUS = {'no', 'ni', 'mai', 'cap', 'tan', 'poc', 'ja'}

# Particules catalanes invariables: mai tenen variant de genere/nombre/conjugacio
# de veritat (el "+s" generic de variants_genere_nombre no compta -- es un
# artefacte del generador, no una flexio real d'aquestes paraules).
# Serveixen per formar locucions conjuntives/preposicionals FIXES ("ja que",
# "com que", "atès que", "a causa que"...). Si TOTA la locucio nomes conte
# paraules d'aquesta llista, no te sentit el mode de reserva "en qualsevol
# posicio" -- nomes pot generar falsos positius (ex: "ja"+"que" trobats en
# llocs diferents d'una frase amb "com que").
FUNCIONALS_INVARIANTS = {
    'que', 'qui', 'què', 'perquè', 'però', 'si', 'com', 'ja',
    'doncs', 'puix', 'car', 'atès', 'vist', 'donat',
    'mentre', 'ans', 'llavors', 'aleshores', 'així', 'tal',
    'a', 'de', 'en', 'amb', 'per', 'sense', 'sota', 'sobre', 'entre',
    'fins', 'des', 'envers', 'vers', 'malgrat', 'segons', 'contra',
    'causa', 'fet', 'manera', 'mesura', 'cas', 'moment', 'condició',
    'tant', 'no', 'ni', 'mai', 'poc', 'gens',
    'el', 'la', 'els', 'les', 'aquest', 'aquesta', 'això', 'allò',
}

# Contraccions catalanes de preposicio+article ("a"+"el"="al", etc.). Sense
# aixo, un exemple que usi la forma contreta ("Pren-te dues pastilles al
# dia") no fa match amb la preposicio sola ("a") encara que sigui la mateixa
# paraula gramaticalment -- cau a revisio en lloc d'assignar-se.
CONTRACCIONS_PREP = {
    'a':   ['al', 'als'],
    'de':  ['del', 'dels'],
    'per': ['pel', 'pels'],
}

def cerca_flexible(text_cerca, text_contenidor):
    """
    Cerca text_cerca dins text_contenidor.
    Retorna (True/False, tipus) on tipus es 'directe', 'genere', 'conjugat_cat'
    o 'directe_disjunt' (match nomes trobat paraula-a-paraula, sense contigüitat
    -- fiable si almenys una paraula necessitava genere/conjugacio, mes dubtos
    si totes haurien pogut trobar-se soles).
    """
    nc = normalitzar(text_cerca)
    nt = normalitzar(text_contenidor)
    if not nc:
        return False, None
    if _mot_a_la_frase(nc, nt):
        return True, 'directe'

    # Contraccio preposicio+article (a->al/als, de->del/dels, per->pel/pels).
    # Aplica tant si tot el cat_text es la preposicio sola ("a") com si la
    # preposicio es l'ultima paraula d'una frase mes llarga ("per sobre de").
    paraules_nc = nc.split()
    if paraules_nc and paraules_nc[-1] in CONTRACCIONS_PREP:
        arrel = paraules_nc[:-1]
        for contraccio in CONTRACCIONS_PREP[paraules_nc[-1]]:
            variant = ' '.join(arrel + [contraccio])
            if _mot_a_la_frase(variant, nt):
                return True, 'contraccio'

    paraules = [p for p in nc.split()
                if len(p) > 2 or p in MOTS_CURTS_SIGNIFICATIUS]
    if not paraules:
        return False, None

    # Locucio feta nomes de particules invariables i no trobada contigua ->
    # bloquejar. El mode de reserva nomes te sentit per capturar flexio real.
    # EXCEPCIO: si el text original porta "..." es un buit intencionat
    # (correlatius com "tant ... com" / "both ... and"), no un match d'atzar
    # -- aqui SI que interessa trobar les paraules disperses, amb contingut
    # entre mig.
    if len(paraules) > 1 and all(p in FUNCIONALS_INVARIANTS for p in paraules) \
            and '...' not in text_cerca:
        return False, None

    tipus_final = 'directe'
    for p in paraules:
        ok, tipus = _paraula_coincideix(p, nt)
        if not ok:
            return False, None
        if tipus in ('genere', 'conjugat_cat'):
            tipus_final = tipus

    # Si ha calgut el mode de reserva (no contigu) i cap paraula ha necessitat
    # flexio de veritat, es un match "directe" pero DISJUNT -- mateix risc que
    # el cas "ja que"/"com que", nomes que aqui no el bloquegem (podria ser
    # una frase amb contingut lexic real reordenat). Es marca per revisar-lo.
    if tipus_final == 'directe' and len(paraules) > 1:
        tipus_final = 'directe_disjunt'
    return True, tipus_final

# ==============================================================================
# DETECCIO DE TYPOS
# ==============================================================================
def es_possible_typo(text_cerca, text_contenidor, llindar=LLINDAR_TYPO):
    """
    Retorna True si totes les paraules de text_cerca tenen una paraula molt
    semblant (pero no identica) dins text_contenidor -> probable error
    tipografic a l'XML origen, no una paraula diferent de veritat.
    """
    paraules_cerca = [p for p in normalitzar(text_cerca).split() if len(p) > 2]
    paraules_cont  = [p for p in normalitzar(text_contenidor).split() if len(p) > 2]
    if not paraules_cerca or not paraules_cont:
        return False, []

    detall = []
    for p in paraules_cerca:
        if p in paraules_cont:
            continue
        millor_ratio, millor_paraula = 0.0, ''
        for q in paraules_cont:
            r = SequenceMatcher(None, p, q).ratio()
            if r > millor_ratio:
                millor_ratio, millor_paraula = r, q
        if millor_ratio >= llindar:
            detall.append(f"{p}~{millor_paraula}")
        else:
            return False, []
    return True, detall

def diferencies_entre_cats(cats):
    """
    Compara els diccionaris sencers d'un grup de cats (que han coincidit totes
    amb el mateix exemple) i retorna quines claus tenen valors diferents entre
    elles -- sense assumir cap nom de clau concret (after, feminine_cat...).
    Ignora claus purament posicionals/generades (f_e_eng_cN, cat_num).
    """
    IGNORAR = {'f_e_eng_cN', 'cat_num'}
    totes_claus = set()
    for c in cats:
        totes_claus.update(c.keys())
    totes_claus -= IGNORAR
    diffs = {}
    for k in totes_claus:
        valors = [c.get(k) for c in cats]
        if len(set(map(str, valors))) > 1:
            diffs[k] = valors
    return diffs



# ==============================================================================
# AMPLIACIÓ DE LA v5 (29/10/2026) — verbs irregulars anglesos que la taula de la
# v4 no tenia (p. ex. "I have heard" no trobava "to hear"). Formes: 3a persona,
# passat, participi, gerundi. És l'únic canvi al motor de la v4.
# ==============================================================================
_IRREG_V5 = """
arise arises arose arisen arising|awake awakes awoke awoken awaking|beat beats beat beaten beating
become becomes became become becoming|bend bends bent bent bending|bet bets bet bet betting
bind binds bound bound binding|bleed bleeds bled bled bleeding|breed breeds bred bred breeding
broadcast broadcasts broadcast broadcast broadcasting|build builds built built building
burn burns burnt burned burnt burning|burst bursts burst burst bursting|cling clings clung clung clinging
creep creeps crept crept creeping|deal deals dealt dealt dealing|dive dives dove dived diving
dream dreams dreamt dreamed dreaming|dwell dwells dwelt dwelled dwelling|flee flees fled fled fleeing
fling flings flung flung flinging|forbid forbids forbade forbidden forbidding|forecast forecasts forecast forecasting
foresee foresees foresaw foreseen foreseeing|forsake forsakes forsook forsaken forsaking
grind grinds ground ground grinding|hear hears heard heard hearing|hit hits hit hit hitting
hurt hurts hurt hurt hurting|kneel kneels knelt kneeled kneeling|knit knits knit knitted knitting
lay lays laid laid laying|lean leans leant leaned leaning|leap leaps leapt leaped leaping
learn learns learnt learned learning|lend lends lent lent lending|lie lies lay lain lied lying
light lights lit lighted lighting|lose loses lost lost losing|overcome overcomes overcame overcome overcoming
overtake overtakes overtook overtaken overtaking|pay pays paid paid paying|prove proves proved proven proving
put puts put put putting|quit quits quit quitted quitting|read reads read read reading|rid rids rid ridding
send sends sent sent sending|set sets set set setting|sew sews sewed sewn sewing|shine shines shone shined shining
shoot shoots shot shot shooting|show shows showed shown showing|shrink shrinks shrank shrunk shrinking
shut shuts shut shut shutting|slay slays slew slain slaying|sleep sleeps slept slept sleeping
slide slides slid slid sliding|sling slings slung slung slinging|slit slits slit slit slitting
smell smells smelt smelled smelling|sow sows sowed sown sowing|spell spells spelt spelled spelling
spend spends spent spent spending|spill spills spilt spilled spilling|spit spits spat spit spitting
split splits split split splitting|spoil spoils spoilt spoiled spoiling|spread spreads spread spread spreading
spring springs sprang sprung springing|sting stings stung stung stinging|stink stinks stank stunk stinking
stride strides strode stridden striding|strive strives strove striven striving|swear swears swore sworn swearing
sweep sweeps swept swept sweeping|swell swells swelled swollen swelling|thrive thrives throve thrived thriving
tread treads trod trodden treading|undergo undergoes underwent undergone undergoing
undertake undertakes undertook undertaken undertaking|upset upsets upset upset upsetting
weave weaves wove woven weaving|weep weeps wept wept weeping|wind winds wound wound winding
withdraw withdraws withdrew withdrawn withdrawing|wring wrings wrung wrung wringing
"""
for _linia in _IRREG_V5.replace("\n", "|").split("|"):
    _f = _linia.split()
    if _f and _f[0] not in IRREGULAR_VERBS_EN:
        IRREGULAR_VERBS_EN[_f[0]] = _f[1:]


def sense_accents(text: str) -> str:
    """Per a la cerca anglesa: solfège = solfege (ampliació de la v5)."""
    return "".join(ch for ch in unicodedata.normalize("NFD", text) if unicodedata.category(ch) != "Mn")
