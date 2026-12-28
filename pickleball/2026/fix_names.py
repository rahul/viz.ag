#!/usr/bin/env python3
"""Applies Rahul's "Names to fix" CSV, then rebuilds the site.
python3 pickleball/2026/fix_names.py names.csv --ids ids.json [--merge p46=p102 ...] [--dry]
Uses the columns "Correct full name" and "Key". Lists players given the same name: merge them with --merge OLD=KEEP once Rahul agrees."""
import argparse,collections,csv,json,subprocess,sys
from pathlib import Path
H=Path(__file__).parent;a=argparse.ArgumentParser();a.add_argument('csv');a.add_argument('--ids',required=True);a.add_argument('--data',default=H/'data.json');a.add_argument('--merge',nargs='*',default=[]);a.add_argument('--dry',action='store_true');o=a.parse_args()
D=json.loads(Path(o.data).read_text());I=json.loads(Path(o.ids).read_text());N=D['players']
full=lambda v:(v.split('|')+['',''])[2] or ' '.join(v.split('|')[:2]).strip()
for x in csv.DictReader(open(o.csv,encoding='utf-8-sig')):
    new,k=' '.join((x.get('Correct full name') or '').split()),(x.get('Key') or '').strip()
    if not new: continue
    k=k if k in N else I.get((x.get('DUPR ID') or '').split(' ')[0],k)
    if k not in N: print('  UNKNOWN KEY',k,new);continue
    if new.lower()==full(N[k]).lower(): continue
    f,l=N[k].split('|')[:2];w=new.split()
    # keep the known first and last name if both are still in the new full name
    v=f'{f}|{l}|{new}' if l and all(t.lower() in new.lower().split() for t in (f+' '+l).split()) else ' '.join(w[:-1] or w)+'|'+(w[-1] if len(w)>1 else '')
    print(f'  {k}: {full(N[k])} -> {v}');N[k]=v
for m in o.merge:
    old,keep=m.split('=');both=sum(old in g[1]+g[2] and keep in g[1]+g[2] for e in D['events'] for g in e['matches'])
    if both or old not in N or keep not in N: sys.exit(f'Cannot merge {m}: same match {both} times, or unknown key')
    for e in D['events']:
        for g in e['matches']: g[1]=[keep if p==old else p for p in g[1]];g[2]=[keep if p==old else p for p in g[2]]
    I.update({i:keep for i,p in I.items() if p==old});print(f'  merged {N.pop(old)} into {N[keep]}')
same=collections.defaultdict(list)
for k,v in N.items(): same[full(v).lower()].append(k)
for n,k in same.items():
    if len(k)>1: print('  SAME NAME, ask Rahul before merging:',n,k)
if o.dry: sys.exit()
J=lambda v:json.dumps(v,ensure_ascii=False,separators=(',',':'))
Path(o.data).write_text('{"players":'+J(N)+',\n"events":[\n'+',\n'.join('{'+','.join(f'"{k}":{J(v)}' for k,v in e.items() if k!='matches')+',"matches":[\n'+',\n'.join(map(J,e['matches']))+'\n]}' for e in D['events'])+'\n]}\n')
Path(o.ids).write_text(json.dumps(I,separators=(',',':')))
if Path(o.data)==H/'data.json': subprocess.run([sys.executable,H/'build.py'],check=True)
