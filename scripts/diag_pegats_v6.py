import json, re, collections
from pathlib import Path
U=Path('/mnt/user-data/uploads'); V5=U/'dicK_v5/xml_font'; V6=U/'dick/xml_font'
P=[dict(x,origen='auto') for x in json.load(open(U/'dick/registre/pegats.json'))]+[dict(x,origen='manual') for x in json.load(open(U/'dick/registre/pegats_manuals.json'))]
L5={f.name:f.read_text(encoding='utf-8').split('\n') for f in V5.glob('*.xml')}
T6={f.name:f.read_text(encoding='utf-8') for f in V6.glob('*.xml')}
L6={k:v.split('\n') for k,v in T6.items()}
def bloc(ls,i):
    a=i
    while a>0 and '<e ' not in ls[a] and '<e>' not in ls[a]: a-=1
    b=i
    while b<len(ls)-1 and '</e>' not in ls[b]: b+=1
    return a,b
# índex de blocs v6 per text (sense indentació)
IPA=re.compile(r' ipa_(?:uk|us)="[^"]*"')
def nl(l):
    l=IPA.sub('',l.strip())
    m=re.match(r'<(\w+)((?:\s+[\w:]+="[^"]*")*)\s*(/?)>(.*)$',l)
    if not m: return l
    at=sorted(re.findall(r'([\w:]+)="([^"]*)"',m.group(2)))
    return '<'+m.group(1)+''.join(f' {a}="{b}"' for a,b in at)+m.group(3)+'>'+m.group(4)
def norm(ls): return '\n'.join(nl(l) for l in ls)
blocs6=collections.defaultdict(list)
for f,ls in L6.items():
    i=0
    while i<len(ls):
        if '<e ' in ls[i] or ls[i].strip()=='<e>':
            a,b=bloc(ls,i); blocs6[norm(ls[a:b+1])].append((f,a,b)); i=b+1
        else: i+=1
linies6=collections.defaultdict(list)
for f,ls in L6.items():
    for i,l in enumerate(ls): linies6[nl(l)].append((f,i))
res=collections.Counter(); per=collections.defaultdict(list)
for p in P:
    ls=L5.get(p['fitxer']); i=int(p['linia'])-1
    if not ls or i>=len(ls) or ls[i]!=p['vella']:
        r='no quadra amb la v5'
    else:
        a,b=bloc(ls,i); k=norm(ls[a:b+1])
        vella=nl(p['vella']); nova=nl(p['nova']) if p['nova'] and '\n' not in p['nova'] else (p['nova'] or '')
        if k in blocs6:
            r='bloc idèntic a la v6 → aplicable' if len(blocs6[k])==1 else 'bloc idèntic però repetit'
        else:
            # bloc canviat: mirem la línia
            if nova and '\n' not in nova and nova in linies6 and vella not in linies6: r='ja aplicat (la línia nova hi és)'
            elif p['nova'] is None and vella not in linies6: r='ja aplicat? (la línia a treure no hi és)'
            elif vella in linies6: r='bloc canviat, línia vella hi és ('+('única' if len(linies6[vella])==1 else 'repetida')+')'
            else: r='bloc canviat, línia vella no hi és'
    res[(p['origen'],r)]+=1; per[r].append(p)
for k,v in sorted(res.items()): print(k,v)
json.dump({k:v for k,v in per.items()},open('/home/claude/v6/diag.json','w'),ensure_ascii=False,indent=1)

# ── segona passada: buscar el bloc de la v6 que s'assembla més al de la v5 ──
llista6=[(f,a,b,[nl(l) for l in L6[f][a:b+1]]) for k,v in blocs6.items() for f,a,b in v]
per_linia=collections.defaultdict(set)
for j,(f,a,b,ls) in enumerate(llista6):
    for l in ls:
        if l.startswith(('<eng','<cat')): per_linia[l].add(j)
res2=collections.Counter(); out=[]
for p in P:
    ls=L5.get(p['fitxer']); i=int(p['linia'])-1
    if not ls or i>=len(ls) or ls[i]!=p['vella']:
        res2[(p['origen'],'no quadra amb la v5')]+=1; continue
    a,b=bloc(ls,i); b5=[nl(l) for l in ls[a:b+1]]
    vella=nl(p['vella']); multi=p['nova'] is not None and '\n' in p['nova']
    nova=None if p['nova'] is None else ('\n'.join(nl(x) for x in p['nova'].split('\n')))
    altres=[l for l in b5 if l!=vella and l.startswith(('<eng','<cat'))]
    cand=collections.Counter(j for l in altres for j in per_linia.get(l,()))
    for j in per_linia.get(vella,()): cand[j]+=0.5
    if nova and not multi:
        for j in per_linia.get(nova,()): cand[j]+=0.5
    if not cand: r='perdut (no trobo el bloc)'
    else:
        top=cand.most_common(2); j,s=top[0]
        empat=len(top)>1 and top[1][1]==s
        f,a6,b6,l6=llista6[j]
        if multi: r='multilínia: '+('ja aplicat' if all(x in l6 for x in nova.split('\n')) else 'aplicable' if vella in l6 else 'revisar')
        elif nova is None: r='treure línia: '+('aplicable' if vella in l6 else 'ja aplicat')
        elif vella in l6 and nova not in l6: r='aplicable'
        elif nova in l6 and vella not in l6: r='ja aplicat'
        else: r='revisar (bloc canviat)'
        if empat: r+=' (empat de blocs)'
    res2[(p['origen'],r)]+=1; out.append(dict(p,resultat=r))
print('\n=== segona passada ===')
for k,v in sorted(res2.items()): print(k,v)
tot=collections.Counter(r.split(' (')[0] for (o,r),v in res2.items() for _ in range(v)); print(tot)
json.dump(out,open('diag2.json','w'),ensure_ascii=False,indent=1)
