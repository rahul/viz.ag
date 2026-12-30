#!/usr/bin/env python3
"""Adds one event from a DUPR bulk-upload CSV, then rebuilds the site.
python3 pickleball/2026/add.py scores.csv --ids ids.json --title "Team League" [--replace] [--dry]
Optional CSV columns for team events: stage, teamA, teamB.  ids.json (DUPR ID to player key) is private: never commit it."""
import argparse,csv,json,re,subprocess,sys
from pathlib import Path
H=Path(__file__).parent;a=argparse.ArgumentParser();a.add_argument('csv');a.add_argument('--ids',required=True);a.add_argument('--title',required=True);a.add_argument('--data',default=H/'data.json');a.add_argument('--replace',action='store_true');a.add_argument('--dry',action='store_true');o=a.parse_args()
D=json.loads(Path(o.data).read_text());I=json.loads(Path(o.ids).read_text());N=D['players'];new=[];bad=[]
def split(s):
    t=[w.capitalize() for w in re.sub(r'\(.*?\)|\.',' ',s).split() if w.lower()!='gaaru'];return ' '.join(t[:-1] or t)+'|'+(t[-1] if len(t)>1 else '')
def key(name,i):
    i=i.strip();i=i.lower() if i.lower().startswith('n:') else i.upper() or 'n:'+name.strip().lower()
    if i not in I:
        I[i]='p%d'%(max(int(k[1:]) for k in N)+1);N[I[i]]=split(name);new.append(f'{name} ({i}) saved as {N[I[i]]} (first|last, edit in data.json if wrong)')
    return I[i]
rows=list(csv.DictReader(open(o.csv,encoding='utf-8-sig')));dates={x['date'] for x in rows}
if len(dates)!=1: sys.exit(f'One event date per file, found {sorted(dates)}')
date=dates.pop();old=[e for e in D['events'] if e['date']==date]
if old and not o.replace: sys.exit(f'{date} is already there ({old[0]["title"]}). Use --replace.')
ev={'date':date,'title':o.title,'matches':[]};ties=[];cats=len({x.get('event') for x in rows})>1
for line,x in enumerate(rows,2):
    P=lambda s:[key(x[f'player{s}{i}'],x[f'player{s}{i}DuprId']) for i in(1,2) if x[f'player{s}{i}'].strip()]
    g=[[int(x[f'teamAGame{i}']),int(x[f'teamBGame{i}'])] for i in range(1,6) if (x.get(f'teamAGame{i}') or '').strip()]
    A,B=P('A'),P('B')
    if not g or sum(p>q for p,q in g)==sum(p<q for p,q in g): bad.append(f'line {line}: no clear winner {g}');continue
    if len(A)!=len(B) or len({*A,*B})!=len(A+B): bad.append(f'line {line}: check the players');continue
    c=re.sub(r'.*: ','',x['event']) if cats else ''
    if x.get('teamA'):
        t=[x.get('stage') or 'Tie',x['teamA'],x['teamB']]
        if t not in ties:ties.append(t)
        c=ties.index(t)
    ev['matches'].append([c,A,B,g])
if ties:ev['ties']=ties
print(f'{date} {o.title}: {len(ev["matches"])} matches, {len(new)} new players');print(*(f'  new: {n}' for n in new),*(f'  SKIPPED {b}' for b in bad),sep='\n')
if o.dry: sys.exit()
D['events']=sorted([e for e in D['events'] if e['date']!=date]+[ev],key=lambda e:e['date'])
J=lambda v:json.dumps(v,ensure_ascii=False,separators=(',',':'))
Path(o.data).write_text('{"players":'+J(N)+',\n"events":[\n'+',\n'.join('{'+','.join(f'"{k}":{J(v)}' for k,v in e.items() if k!='matches')+',"matches":[\n'+',\n'.join(map(J,e['matches']))+'\n]}' for e in D['events'])+'\n]}\n')
Path(o.ids).write_text(json.dumps(I,separators=(',',':')))
if Path(o.data)==H/'data.json': subprocess.run([sys.executable,H/'build.py'],check=True)
