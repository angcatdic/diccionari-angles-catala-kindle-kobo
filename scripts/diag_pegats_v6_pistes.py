import json,re,glob,collections,openpyxl
from openpyxl.styles import Font, PatternFill
exec(open('diag_pegats.py').read().split('# índex de blocs')[0].split("IPA=re.compile")[0])  # carrega P, L5, T6, L6
IPA=re.compile(r' ipa_(?:uk|us)="[^"]*"')
def nl(l):
    l=IPA.sub('',l.strip())
    m=re.match(r'<(\w+)((?:\s+[\w:]+="[^"]*")*)\s*(/?)>(.*)$',l)
    if not m: return l
    at=sorted(re.findall(r'([\w:]+)="([^"]*)"',m.group(2)))
    return '<'+m.group(1)+''.join(f' {a}="{b}"' for a,b in at)+m.group(3)+'>'+m.group(4)
tot6=set(nl(l) for ls in L6.values() for l in ls)
txt6='\n'.join(T6.values())
d=json.load(open('diag2.json'))
ids=set((x['id'],x['fitxer'],x['linia']) for x in d)
for p in P:
    if (p['id'],p['fitxer'],p['linia']) not in ids: d.append(dict(p,resultat='no quadra amb la v5'))
def pista(x):
    r=x['resultat']
    if not r.startswith(('revisar','perdut','no quadra','multilínia: revisar')): return ''
    m=re.match(r'«(.+?)» → «(.+?)»',x.get('que',''))
    if m and x['tipus'].startswith('D03'):
        return 'arreglat (l\'error ja no hi és)' if m.group(1) not in txt6 else 'MIRAR: l\'error encara hi és'
    nova=x['nova']; vella=x['vella']
    if nova and '\n' not in nova and nl(nova) in tot6: return 'probablement arreglat (la línia bona hi és)'
    if nl(vella) in tot6: return 'MIRAR: la línia vella encara hi és'
    return 'MIRAR: Softcatalà ho ha canviat'
ordre=lambda x:(0 if x['pista'].startswith('MIRAR') else 1 if x['pista'] else 2 if 'aplicable' in x['resultat'] else 3)
for x in d: x['pista']=pista(x)
d.sort(key=lambda x:(ordre(x),x['pista'],x['tipus'],x.get('que','')))
print(collections.Counter(x['pista'] for x in d if x['pista']))
wb=openpyxl.Workbook(); ws=wb.active; ws.title='pegats'
cols=['pista','resultat','origen','id','tipus','que','fitxer','linia','vella','nova','decisio']
ws.append(cols)
for x in d: ws.append([str(x.get(c)) if x.get(c) is not None else '' for c in cols])
for c in ws[1]: c.font=Font(bold=True)
for w,c in zip([40,26,8,14,18,40,20,7,60,60,25],'ABCDEFGHIJK'): ws.column_dimensions[c].width=w
groc=PatternFill('solid',fgColor='FFF2A8'); blau=PatternFill('solid',fgColor='DDEBF7')
for r in ws.iter_rows(min_row=2):
    if r[0].value.startswith('MIRAR'):
        for c in r: c.fill=groc
    elif r[0].value: 
        for c in r: c.fill=blau
ws.freeze_panes='B2'; ws.auto_filter.ref=ws.dimensions
wb.save('/mnt/user-data/outputs/pegats_v5_contra_v6.xlsx'); print(len(d))

# ── columna «ara a la v6»: la línia del bloc més semblant que s'assembla més a la vella ──
import difflib
linies_eng=[l for l in tot6 if l.startswith(('<eng','<cat','<example'))]
def ara(x):
    if not x['pista'].startswith('MIRAR'): return ''
    v=nl(x['vella'])
    t=re.search(r'>([^<]+)<',v)
    cands=[l for l in linies_eng if t and t.group(1) in l][:400]
    m=difflib.get_close_matches(v,cands,n=1,cutoff=0.5)
    return m[0] if m else '(no trobo cap línia semblant)'
for x in d: x['ara_v6']=ara(x)
wb=openpyxl.load_workbook('/mnt/user-data/outputs/pegats_v5_contra_v6.xlsx'); ws=wb.active
ws.insert_cols(10); ws.cell(1,10,'ara a la v6').font=Font(bold=True); ws.column_dimensions['J'].width=60
for i,x in enumerate(d,2): ws.cell(i,10,x['ara_v6'])
wb.save('/mnt/user-data/outputs/pegats_v5_contra_v6.xlsx')
for x in [y for y in d if y['pista'].startswith('MIRAR')][:15]: print(x['que'][:40],'|',nl(x['vella'])[:70],'\n   ->',x['ara_v6'][:90])
