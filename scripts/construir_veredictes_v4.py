"""Construeix memoria/veredictes_v4.json: per a cada paraula amb veredicte manual a la v4
(noms, grafies, verbs, adjectius), les formes finals de la v4 (visibles i lupa) i les que s'han de
treure. Eina d'un sol ús (no és un pas): les dades surten de C:\\dick_v4."""
import json, runpy, sys, collections
M = sys.argv[1]            # carpeta memoria/v4
J18 = sys.argv[2]          # json9/json/json_18.json de la v4
OUT = sys.argv[3]
n = runpy.run_path(M + '/flex_n/scripts/veredictes_noms.py')['VEREDICTES']
g = runpy.run_path(M + '/flex_n/scripts/veredictes_grafies.py')
v = runpy.run_path(M + '/flex_v/scripts/veredictes_verbs.py')['VEREDICTES']
a = runpy.run_path(M + '/flex_a/scripts/veredictes_adjectius.py')
motius = collections.defaultdict(list)
for w, (ver, f, m) in n.items(): motius[('n', w)].append(f"noms {ver}: {m}")
for d in ('NOMES_LUPA', 'VISIBLE', 'ESBORRAR', 'EXTRES_NOMES_LUPA'):
    for (w, forma), m in g[d].items(): motius[('n', w)].append(f"grafies {d} {forma}: {m}")
for w, (ver, m) in v.items(): motius[('v', w)].append(f"verbs {ver}: {m}")
for w, (ver, f, m) in a['VEREDICTES'].items(): motius[('adj', w)].append(f"adjectius {ver}: {m}")
for w, m in a['_COLISIONS_A_LA_LUPA'].items(): motius[('adj', w)].append(f"adjectius COL·LISIÓ: {m}")
for w, (f, m) in a['_JA_COMPARATIUS'].items(): motius[('adj', w)].append(f"adjectius JA COMPARATIU: {m}")
fora = collections.defaultdict(set)
for (w, forma), m in g['ESBORRAR'].items(): fora[('n', w)].add(forma)
# col·lisions: fora del tot (decidit el 31/10): number de numb, archer d'arch…
COL = {'arch': ['archer', 'archest'], 'bluff': ['bluffer', 'bluffest'], 'level': ['leveler', 'levelest', 'leveller', 'levellest'],
       'numb': ['number', 'numbest'], 'rank': ['ranker', 'rankest']}
for w in a['_COLISIONS_A_LA_LUPA']:
    for f in COL.get(w, []): fora[('adj', w)].add(f)
# PER SENTIT (verbs): les formes de l'altre sentit són FALSES en aquest i es treuen (veredicte 28/09)
PER_SENTIT_FORA = {('v', 'wind', '1'): ['wound'], ('v', 'wind', '2'): ['winded'],
                   ('v', 'spit', '1'): ['spat', 'spit'], ('v', 'spit', '2'): ['spitted']}
v4 = json.load(open(J18)); E = v4[list(v4)[0]]
out = {}
CAS = ('plural', 'persona3', 'passat', 'participi', 'gerundi', 'comparatiu', 'superlatiu')
for e in E:
    k = (e['POS'], e['text_homograf'])
    if k not in motius: continue
    f = e.get('flexions') or {}
    caselles = {c: list(f.get(c) or []) for c in CAS if f.get(c)}
    lupa = list(f.get('nomes_lupa') or [])
    clau = f"{k[1]}|{k[0]}|{e['etym'] or ''}"
    if clau in out:                               # dues entrades v4 amb la mateixa clau: s'ajunten
        for c, l in caselles.items():
            out[clau]['visibles'].setdefault(c, [])
            out[clau]['visibles'][c] += [x for x in l if x not in out[clau]['visibles'][c]]
        out[clau]['nomes_lupa'] += [x for x in lupa if x not in out[clau]['nomes_lupa']]
        continue
    fs = set(fora.get(k, [])) | set(PER_SENTIT_FORA.get((k[0], k[1], str(e['etym'] or '')), []))
    out[clau] = {'visibles': caselles, 'nomes_lupa': [x for x in lupa if x not in fs], 'fora': sorted(fs), 'motius': motius[k]}
for k in motius:
    if not any(c.split('|')[0] == k[1] and c.split('|')[1] == k[0] for c in out):
        out[f"{k[1]}|{k[0]}|"] = {'visibles': {}, 'nomes_lupa': [], 'fora': sorted(fora.get(k, [])), 'motius': motius[k],
                                  'sense_entrada_v4': True}
json.dump({'font': "veredictes manuals a la v4 (veredictes_noms/grafies/verbs/adjectius.py) amb les formes finals que van "
                   "quedar a la v4 (json9/json_18). Al pas 11 manen per sobre de totes les fonts: les visibles són la capçalera; "
                   "les de nomes_lupa, només la lupa; les de fora, es treuen.",
           'veredictes': out}, open(OUT, 'w'), ensure_ascii=False, indent=0)
print(len(out), 'claus ·', len(motius), 'paraules amb veredicte')
