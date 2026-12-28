#!/usr/bin/env python3
"""Seeds pairs for a partner event.  python3 pickleball/2026/seed.py pairs.txt [--groups 4]
pairs.txt: one pair per line, "Name + Name". For a new player add a level: "Name (beginner|int|adv)". Changes nothing on the site.
Seed = average of the partners' doubles index (ties: better weaker partner). Players with no doubles matches use their starting level."""
import json,argparse,re,difflib
from pathlib import Path
a=argparse.ArgumentParser();a.add_argument('file');a.add_argument('--groups',type=int,default=0);o=a.parse_args()
P=Path(__file__).resolve().parent;H=json.loads((P.parent/'players/history.json').read_text());S=json.loads((P/'start.json').read_text());N=H['n'];R={};n={}
for e,A,B,g,af in H['m']:
    if len(A)==2:
        for p,r in zip(A+B,af):R[p]=r;n[p]=n.get(p,0)+1
norm=lambda s:' '.join(re.sub('[^a-z ]',' ',s.lower()).split())
names={}
for p,v in N.items():
    f=v.split('|')
    for s in {norm(f[0]+' '+f[1]),norm(f[2]),norm(f[0])}-{''}:names.setdefault(s,set()).add(p)
LV={'b':800,'i':1000,'a':1200};ask=[];rows=[]
def who(t):
    m=re.match(r'(.*?)\s*\((\w+)\)\s*$',t);lv=LV.get(m[2][0].lower()) if m else None;t=m[1] if m else t.strip();k=norm(t)
    if lv:return t,lv,0,None
    c=names.get(k) or {p for s,q in names.items() if all(w in s.split() for w in k.split()) for p in q}
    if len(c)==1:
        p=min(c);return ' '.join(N[p].split('|')[:2]).strip(),R.get(p,S.get(p,1000)),n.get(p,0),p
    near=[' '.join(N[p].split('|')[:2]).strip() for p in c] or difflib.get_close_matches(k,names,3,.7)
    ask.append(f'{t}: '+('which one? ' if c else 'new player? Give a level. Close names: ')+', '.join(near));return t,None,0,None
for l in Path(o.file).read_text().splitlines():
    if l.strip():rows.append([who(x) for x in re.split(r'\s*(?:\+|&|/|,| and )\s*',l.strip())])
seen=[x[3] for r in rows for x in r if x[3]];ask+=[f'{" ".join(N[p].split("|")[:2])} is in two pairs' for p in set(seen) if seen.count(p)>1];ask+=[f'not a pair: {[x[0] for x in r]}' for r in rows if len(r)!=2]
if ask:print('ASK RAHUL',*ask,sep='\n  ');raise SystemExit(1)
rows.sort(key=lambda r:(-(r[0][1]+r[1][1]),-min(r[0][1],r[1][1])));L=[]
for i,r in enumerate(rows):
    g='';k=o.groups
    if k:q,m=divmod(i,k);g=chr(65+(m if q%2==0 else k-1-m))
    L.append((g,i+1));print(i+1,' + '.join(f'{x[0]} {x[1]}'+('*' if x[2]<10 else '') for x in r),(r[0][1]+r[1][1])/2,g,sep=' | ')
print('* fewer than 10 doubles matches')
for g in sorted({g for g,_ in L if g}):s=[i for q,i in L if q==g];print('Group',g,'seeds',*s,'average',round(sum(rows[i-1][0][1]+rows[i-1][1][1] for i in s)/2/len(s)))
