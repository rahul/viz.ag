#!/usr/bin/env python3
"""Builds the home page (../index.html), a page for each season (index.html here for 2026, ../2027/ and so on), the all-time player pages (../players/), the list of events (../events/) and every event page.  Run: python3 pickleball/2026/build.py
data.json   every season's matches, so the index carries on from one year to the next. Players as "first|last" or "first|last|full name", then results (add an event, one match per line: [category or tie number, side A, side B, [[a,b],...]])
config.json names, index settings, minimum matches and which theme goes where
start.json  starting index of players who do not start at the usual one ("start" in config.json)
stats.js  usage counts (PostHog)
slugs.json  every player address ever used, so old links keep working after a name change (written by this script)
themes.css  colours, one line per look      site.css  layout, uses only the theme colours"""
import json,math,html,hashlib,re,unicodedata,itertools,collections as C
from pathlib import Path
HERE=Path(__file__).parent;EV=HERE.parent/'events';PL=HERE.parent/'players'
D=json.loads((HERE/'data.json').read_text());F=json.loads((HERE/'config.json').read_text())
START=json.loads((HERE/'start.json').read_text());Q,E,X,MIN=D['players'],D['events'],F['index'],F['min_matches'];e=html.escape
MON='January February March April May June July August September October November December'.split()
day=lambda d:f'{int(d[8:])} {MON[int(d[5:7])-1]}'
def sized():
    # s always fits, m and l shrink the last name to an initial on narrow screens, x never does (its initial would match someone else)
    cut=lambda v:(v[0].lower().replace('hh','h').rstrip('h'),v[1].split()[-1][0] if v[1] else '')
    P={p:(v.split('|')+['',''])[:3] for p,v in Q.items()};c=C.Counter(map(cut,P.values()));out={}
    for p,v in P.items():
        n=len(v[0]+v[1]);out[p]='|'.join(v+['x' if c[cut(v)]>1 else 's' if n<14 or len(v[1])<2 else 'm' if n<19 else 'l'])
    return out
NM=sized();N={p:' '.join(v.split('|')[:2]).strip() for p,v in NM.items()}
def slugs():
    f=HERE/'slugs.json';S=json.loads(f.read_text()) if f.exists() else {};now={}
    for p in Q:
        b=re.sub('[^a-z0-9]+','-',unicodedata.normalize('NFKD',N[p]).encode('ascii','ignore').decode().lower()).strip('-') or p
        s=next(s for s in itertools.chain([b],(f'{b}-{i}' for i in itertools.count(2))) if S.get(s,p)==p or S[s] not in Q);S[s]=p;now[p]=s
    f.write_text(json.dumps(S,indent=0,sort_keys=True)+'\n');return S,now
SLUGS,SL=slugs();NM={p:f'{v}|{SL[p]}' for p,v in NM.items()}  # first|last|full|size|address
def tag(p):
    g,f=NM[p].split('|')[:2];return f'<span>{e(g)}</span>'+(f' <small><i>{e(f)}</i><b>{e(f.split()[-1][0])}.</b></small>' if f else '')
url=lambda v:v.get('url') or f'../events/{v["date"]}/index.html'  # an event with its own page sets "url"
won=lambda g:sum(a>b for a,b in g)>sum(a<b for a,b in g)

def index(events,only,begin=None,cap=X['cap']):
    """Third Shot Index for doubles (only=2) or singles (only=1), which are rated separately. Returns index, matches, wins, and each match's pre-match view."""
    R=dict(begin or BEGIN[only]);n=C.Counter();w=C.Counter();log=[]
    for ev in events:
        for m in ev['matches']:
            _,A,B,g=m
            if len(A)!=only: continue
            ra,rb=(sum(R[p] for p in S)/len(S) for S in(A,B));exp=1/(1+10**((rb-ra)/400))
            a,b=sum(x for x,_ in g),sum(y for _,y in g);win=won(g)
            res=X['win_weight']*win+(1-X['win_weight'])*min(max(.5+(a/(a+b)-.5)*2,0),1)
            after={};log.append((ev,m,exp,win,min(n[p] for p in A+B),after))
            for S,z in((A,1),(B,-1)):
                for p in S:
                    d=z*(X['k_regular']+(X['k_new']-X['k_regular'])*math.exp(-n[p]/X['settle']))*(res-exp);R[p]+=max(-cap,min(cap,d)) if cap else d
            for p in A+B:n[p]+=1;after[p]=round(R[p])
            for p in(A if win else B):w[p]+=1
    return R,n,w,log
def corrected(only=2):
    """Self-correcting starting points (doubles): play every match forwards, then backwards, to see where each player really began, and move their start part of the way there.
    Needs enough matches and enough different partners, because one partner's play cannot be told from the other's. Always worked out from all matches, so every page uses the same start."""
    c=X['correct'];S0=BEGIN[only];n=C.Counter();mate=C.defaultdict(set)
    for v in E:
        for _,A,B,_ in v['matches']:
            if len(A)==only:
                n.update(A+B)
                for T in(A,B):
                    for p in T:mate[p]|=set(T)-{p}
    back=[{**v,'matches':v['matches'][::-1]} for v in E[::-1]];R=index(back,only,index(E,only,cap=0)[0],0)[0]
    part=lambda p:c['share']*min(1,n[p]/c['full_matches'])*min(1,len(mate[p])/c['full_partners']) if n[p]>=c['matches'] and len(mate[p])>=c['partners'] else 0
    return {p:S0[p]+part(p)*(R[p]-S0[p]) for p in Q}
BEGIN={f:{p:float(START.get(p,X['start'])) for p in Q} for f in(1,2)}  # where each player starts, by format
BEGIN[2]=corrected()
def board(events,least,only,count=None,season=False):
    R,n,w,log=index(events,only);last={p:l[0]['date'] for l in log for p in l[1][1]+l[1][2]}
    rated={p for p in n if n[p]>=MIN['rating']}
    # rise: change since the starting level or, for a month or season (count), since it began for players who had an index by then
    if count:
        R0,n0,_,_=index([v for v in events if v not in count],only);_,n,w,_=index(count,only);rise=lambda p:round(R[p])-round(R0[p]) if n0[p]>=MIN['rating'] else round(R[p])-round(BEGIN[only][p]) if season else 0
    else:rise=lambda p:round(R[p])-round(BEGIN[only][p])
    return [[p,round(R[p]),n[p],w[p]]+([0,0] if count and not season else [last[p],level(p,events)])+[rise(p)] for p in sorted((p for p in n if n[p]>=least and p in rated),key=lambda p:-R[p])]
def both():
    """Every match in order, each with its own format's ratings."""
    s={id(l[1]):l for f in(1,2) for l in index(E,f)[3]};return [s[id(m)] for ev in E for m in ev['matches']]
ACT=F['activity'];CAME={v['date']:{p for m in v['matches'] for p in m[1]+m[2]} for v in E}
been=lambda p,ev=E:sum(p in CAME[v['date']] for v in ev[-ACT['days']:])  # how many of the latest match days (a finished season keeps its own)
level=lambda p,ev=E:next(i for i,(k,_) in enumerate(ACT['levels']) if been(p,ev)>=k)
YEARS=sorted({v['date'][:4] for v in E});NOW=YEARS[-1]  # the latest season with a match
def theme(d=None): return F['event_themes'].get(d) or (d and F['month_themes'].get(d[:7])) or F['theme']
tagv=lambda s:hashlib.md5(s.encode()).hexdigest()[:8]
VER={f:tagv((HERE/f).read_text()) for f in('themes.css','site.css','names.js','board.js','player.js','stats.js')}  # added to links, so phones never mix an old script with a new page
def page(path,up,title,sub,body,th,nav='',about=''):
    # about: one line for link previews (WhatsApp, Slack). The preview picture, card.jpg, is drawn by cards.py
    web=('https://viz.ag/pickleball/'+path.parent.relative_to(HERE.parent).as_posix()+'/').replace('/./','/');home=path.parent==HERE.parent
    if not home:nav=nav.replace('<nav class="bc" aria-label="Breadcrumb">',f'<nav class="bc" aria-label="Breadcrumb"><a href="{up}../index.html">Home</a>') if 'class="bc"' in nav else nav.replace('<nav>',f'<nav><a href="{up}../index.html">Home</a>',1)
    about=about or f'{sub}. {F["club"]}.';full=title if F['club'] in title else f'{title} | {F["club"]}'
    body=re.sub(r'src="([./0-9]*)(\w+\.js)"',lambda m:f'src="{m[1]}{m[2]}?v={VER[m[2]]}"',body)
    path.parent.mkdir(parents=True,exist_ok=True)
    path.write_text(f'''<!DOCTYPE html>
<html lang="en" data-theme="{th}"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>{e(title)}</title>
<meta name="description" content="{e(about)}"><link rel="canonical" href="{web}">
<meta property="og:type" content="website"><meta property="og:site_name" content="{e(F['club'])}"><meta property="og:url" content="{web}"><meta property="og:title" content="{e(full)}"><meta property="og:description" content="{e(about)}">
<meta property="og:image" content="{web}card.jpg{"" if th=="club" else "?v="+th}"><meta property="og:image:width" content="1200"><meta property="og:image:height" content="630"><meta name="twitter:card" content="summary_large_image">
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Montserrat:ital,wght@0,400;0,600;0,700;0,800;1,900&display=swap">
<link rel="stylesheet" href="{up}themes.css?v={VER["themes.css"]}"><link rel="stylesheet" href="{up}site.css?v={VER["site.css"]}"></head><body><main>{nav}<header{' class="hero"' if home else ''}>{f'<img src="events/tribes/logo.png" width="84" height="84" alt="">' if home else ''}<div><h1>{e(title)}</h1><p>{e(sub)}</p></div></header>
{body}
</main><footer class="stats">We count visits and taps, without names, to improve this site. <a href="?stats=off">Don't count me</a></footer><script defer src="{up}stats.js?v={VER["stats.js"]}"></script></body></html>
''')
link=lambda p,up:f'<a class="p {NM[p].split("|")[3]}" href="{up}{SL[p]}/">{tag(p)}</a>'
class Raw(str):pass
cell=lambda c:c if isinstance(c,Raw) else e(str(c))
table=lambda head,rows,top=0,nums=None:'<div class="sc"><table><tr>'+''.join(f'<th>{h}</th>' for h in head)+'</tr>'+''.join(f'<tr{" class=q" if i<top else ""}><td>{nums[i] if nums else i+1}</td>'+''.join(f'<td>{cell(c)}</td>' for c in r)+'</tr>' for i,r in enumerate(rows))+'</table></div>'
names=lambda S:' &amp; '.join(link(p,"../../players/") for p in S)
def game(m):
    _,A,B,g=m;w=won(g)
    return f'<div class="g"><span{" class=w" if w else ""}>{names(A)}</span><b>{", ".join(f"{a}-{b}" for a,b in g)}</b><span{"" if w else " class=w"}>{names(B)}</span></div>'
kpi=lambda *k:'<div class="k">'+''.join(f'<div><b>{e(str(a))}</b><span>{e(b)}</span></div>' for a,b in k)+'</div>'

def insta(d):
    """Links to an event's Instagram posts, from instagram_posts in config.json."""
    return ''.join(f'<a class="go" href="{e(u)}">{"Watch" if "/reel/" in u else "See the photos"} on Instagram</a>' for u in F['instagram_posts'].get(d,[]))
def event(i):
    ev=E[i];M=ev['matches'];d=ev['date'];S=C.defaultdict(lambda:[0,0,0]);pr=C.defaultdict(lambda:[0,0,0]);mates=C.defaultdict(set)
    for _,A,B,g in M:
        df=sum(a-b for a,b in g)
        for T,z,x in((A,won(g),df),(B,not won(g),-df)):
            for k,s in [(p,S) for p in T]+([(tuple(sorted(T)),pr)] if len(T)==2 else []):s[k][0]+=1;s[k][1]+=z;s[k][2]+=x
            if len(T)==2:mates[T[0]].add(T[1]);mates[T[1]].add(T[0])
    rank=lambda s,f:[[f(k),v[0],v[1],f'{v[2]:+d}'] for k,v in sorted(s.items(),key=lambda x:(-x[1][1],-x[1][2]))]
    H=['#','Player','Played','Won','Diff'];out='';ties=ev.get('ties')
    fixed=not ties and mates and len(S)>=8 and sum(len(v)==1 for v in mates.values())>=.8*len(mates)
    k=[(len(M),'matches'),(len(S),'players')]
    if ties:
        cards=[];T=C.defaultdict(lambda:[0,0,0,0])
        for t,(st,a,b) in enumerate(ties):
            G=[m for m in M if m[0]==t];x=sum(won(m[3]) for m in G);y=len(G)-x;pa,pb=(sum(q[j] for m in G for q in m[3]) for j in(0,1));last='Final' in st and 'Semi' not in st;tb=ev.get('tiebreak') if last and x==y else ''
            if not last and 'Semi' not in st and 'SF' not in st:
                for s,f,o,p in((a,x,y,pa-pb),(b,y,x,pb-pa)):v=T[st.split()[0] if st.split()[0] in('Advanced','Intermediate','Beginner','Open') else '',s];v[0]+=1;v[1]+=f>o;v[2]+=f;v[3]+=p
            wa,wb=x>y or(tb and ev['champion']==a),y>x or(tb and ev['champion']==b)
            cards.append((last,f'<div class="t{" f" if last else ""}"><div class="h"><span>{e(st)}</span><span>Points {pa}-{pb}</span></div><div class="r{" w" if wa else ""}"><span>{e(a)}</span><span>{x}</span></div><div class="r{" w" if wb else ""}"><span>{e(b)}</span><span>{y}</span></div>'+(f'<div class="n">{e(tb)}</div>' if tb else '')+f'<details><summary>Match scores</summary>{"".join(map(game,G))}</details></div>'))
            if last and(wa or wb) and sum('Final' in s[0] and 'Semi' not in s[0] for s in ties)==1:k.insert(0,(a if wa else b,'champions'))
        k.append((len(T),'teams'));ko=any('Final' in s[0] or 'SF' in s[0] for s in ties)
        for dv in dict.fromkeys(q for q,_ in T):
            std=[[n,*v[:3],f'{v[3]:+d}'] for (q,n),v in sorted(T.items(),key=lambda x:(-x[1][1],-x[1][2],-x[1][3])) if q==dv]
            out+=f'<section><h2>{dv+" teams" if dv else "Team standings"}<small>{"before the knockouts" if ko else ""}</small></h2>{table(["#","Team","Ties","Won","Matches","Diff"],std)}</section>'
        out+=f'<section><h2>Ties</h2>{"".join(c for _,c in sorted(cards,key=lambda c:not c[0]))}</section>'
    if fixed: out+=f'<section><h2>Pairs</h2>{table(["#","Pair","Played","Won","Diff"],[[Raw(" &amp; ".join(link(p,'../../players/') for p in q)),*r] for q,r in zip([x[0] for x in sorted(pr.items(),key=lambda x:(-x[1][1],-x[1][2]))],[z[1:] for z in rank(pr,str)])],3)}</section>'
    pl=rank(S,lambda p:Raw(link(p,'../../players/')));out+=f'<section><h2>Players</h2>{table(H,pl[:10],3)}'+(f'<details><summary>All {len(pl)} players</summary>{table(H,pl,3)}</details>' if len(pl)>10 else '')+'<p class="n">Ordered by matches won, then points difference.</p></section>'
    if not ties:
        for c,G in itertools.groupby(M,key=lambda m:m[0]):
            G=list(G);out+=f'<section><h2>{e(c or "Results")}<small>{len(G)} matches</small></h2>{"".join(map(game,G[:12]))}'+(f'<details><summary>Show the other {len(G)-12}</summary>{"".join(map(game,G[12:]))}</details>' if len(G)>12 else '')+'</section>'
    lk=lambda j,t:f'<a href="../../2026/{url(E[j])}">{t}</a>' if 0<=j<len(E) else ''
    page(EV/d/'index.html','../../2026/',ev['title'],f'{day(d)} {d[:4]}',kpi(*k)+insta(d)+'<div class="cols">'+out+'</div>',theme(d),f'<nav class="bc" aria-label="Breadcrumb"><a href="../index.html">Events</a><a href="../index.html#{d[:7]}">{MON[int(d[5:7])-1]} {d[:4]}</a><span aria-current="page">{e(ev["title"])}</span></nav><nav aria-label="More"><a href="../../{d[:4]}/index.html">Season {d[:4]}</a>{lk(i-1,"Previous")}{lk(i+1,"Next")}</nav>',f'{day(d)} {d[:4]}: {len(M)} matches, {len(S)} players. See the scores and standings.')

BETA='<i class="beta">beta</i>' if X.get('beta') else ''  # set "beta":false in config.json to take the tag and note away
NOTE=f'<li><b>{X["short"]} is in beta.</b> We are still experimenting with it, so the way it works and the numbers will change.</li>' if BETA else ''
HOW=f'''<section><h2><span>How the {X["name"]} works {BETA}</span></h2><ul>{NOTE}<li>Singles and doubles each have their own {X["short"]}.</li><li>Players start at {", ".join(map(str,sorted({X["start"],*START.values()})[:-1]))} or {max(START.values())}, depending on their level when they joined.</li><li>In doubles, the start corrects itself. After {X["correct"]["matches"]} matches with at least {X["correct"]["partners"]} different partners, we use the results to check where a player should have begun. This can shift anyone's {X["short"]} a little, even in a week they did not play.</li><li>A {X["short"]} shows after {MIN["rating"]} matches in that format.</li><li>Before each match, both sides get an expected result from their {X["short"]}. Do better than expected and you go up. Do worse and you go down.</li><li>Each result counts {100*X["win_weight"]:.0f}% for the win and {100-100*X["win_weight"]:.0f}% for the score margin, so 15-3 counts more than 15-13.</li><li>In doubles, a pair's strength is the average of the two partners.</li><li>New players move faster than regulars, but one match never moves anyone by more than {X["cap"]} points.</li></ul></section>'''
LV=ACT['levels'];LAST='The date under each '+X['short']+' is the last match it is based on. Activity counts how many of the club\'s last '+str(ACT['days'])+' match days a player came to: '+', '.join(f'{t.lower()} {k}'+('+' if i==0 else f'-{LV[i-1][0]-1}' if LV[i-1][0]-1>k else '') for i,(k,t) in enumerate(LV))+'. Inactive players are listed at the end without a rank until they are back.'
RANK=f'<option value="">Highest {X["short"]}</option><option value="1">Trending up</option>'
def boardjs(b,up): return f'<script src="{up}names.js"></script><script>const D={json.dumps({"n":NM,"s":X["short"],"t":BETA,"a":[t for _,t in LV],"b":b},separators=(",",":"),ensure_ascii=False)}</script><script src="{up}board.js"></script>'
def season(y):
    """One season: the index carries on from earlier years, but matches, wins and highlights are this year's only."""
    Y=[v for v in E if v['date'][:4]==y];TO=[v for v in E if v['date'][:4]<=y];first=y==YEARS[0];log=[l for l in both() if l[0]['date'][:4]==y];n=C.Counter(p for l in log for p in l[1][1]+l[1][2]);w=C.Counter(p for l in log for p in l[1][1 if l[3] else 2]);seq=C.defaultdict(list);days=C.defaultdict(set);pair=C.defaultdict(lambda:[0,0]);riv=C.defaultdict(lambda:[0,0])
    for ev,(_,A,B,g),x,win,*_ in log:
        for T,U,z in((A,B,win),(B,A,not win)):
            for p in T:
                seq[p].append(z);days[p].add(ev['date'])
                for u in U:
                    if p<u:riv[p,u][0]+=1;riv[p,u][1]+=z
            if len(T)==2:q=pair[tuple(sorted(T))];q[0]+=1;q[1]+=z
    streak=lambda p:max([len(list(g)) for z,g in itertools.groupby(seq[p]) if z] or [0])
    top=lambda it,f:max(it,key=f,default=None);M=len(log);big=top(Y,lambda v:len(v['matches']))
    a=top(n,n.get);b=top(n,lambda p:len(days[p]));s=top(n,streak);r=top([p for p in n if n[p]>=50],lambda p:w[p]/n[p]);q=top([k for k in pair if pair[k][0]>=10],lambda k:pair[k][1]/pair[k][0]);v=top(riv,lambda k:(riv[k][0],-abs(2*riv[k][1]-riv[k][0])))
    up=max((l for l in log if l[4]>=15),key=lambda l:abs(l[2]-l[3]),default=None)
    if up:A,B=(up[1][1],up[1][2]) if up[3] else (up[1][2],up[1][1]);sc=up[1][3][0] if up[3] else up[1][3][0][::-1]
    close=sum(abs(m[3][0][0]-m[3][0][1])<=2 for _,m,*_ in log)
    mo=sorted({v['date'][:7] for v in Y});cnt={m:sum(len(v['matches']) for v in Y if v['date'][:7]==m) for m in mo};bm=top(mo,cnt.get)
    L=[('Most matches',f'{N[a]}, {n[a]}'),('Best attendance',f'{N[b]}, {len(days[b])} of {len(Y)} match days'),('Longest win streak',f'{N[s]}, {streak(s)} in a row'),*([('Best win rate (50+ matches)',f'{N[r]}, {100*w[r]/n[r]:.0f}%')] if r else []),*([('Best partnership (10+ together)',f'{N[q[0]]} & {N[q[1]]}, won {pair[q][1]} of {pair[q][0]}')] if q else []),('Biggest rivalry',f'{N[v[0]]} and {N[v[1]]} met {riv[v][0]} times ({riv[v][1]}-{riv[v][0]-riv[v][1]})'),*([('Biggest upset',f'{" & ".join(N[p] for p in A)} beat {" & ".join(N[p] for p in B)} {sc[0]}-{sc[1]} on {day(up[0]["date"])}, with a {100*(up[2] if up[3] else 1-up[2]):.0f}% chance')] if up else []),('Close games',f'{close} matches ({100*close/M:.0f}%) were decided by 2 points or fewer'),('Busiest month',f'{MON[int(bm[5:])-1]}, {cnt[bm]} matches')]
    up_='' if first else f'../{HERE.name}/'
    boards={k:(board(TO,least,f,season=True) if first else board(TO,least,f,Y,True)) or f'Nobody has played {least} {k.lower()} matches in {y} yet.' for k,least,f in(('Doubles',MIN['doubles'],2),('Singles',MIN['singles'],1))}
    def month(m,f,least):
        G=[v for v in E if v['date'][:7]==m];name=MON[int(m[5:])-1]
        if not any(len(x[1])==f for v in G for x in v['matches']): return f'No {"singles" if f==1 else "doubles"} matches in {name}.'
        return board([v for v in E if v['date'][:7]<=m],least,f,G) or f'Nobody played enough {"singles" if f==1 else "doubles"} matches in {name}.'
    months={MON[int(m[5:])-1]:{'Doubles':month(m,2,MIN['month']),'Singles':month(m,1,MIN['month_singles'])} for m in reversed(mo)}
    opt=lambda o:''.join(f'<option>{k}</option>' for k in o)
    ex=[(v['date'],v['title'],url(v),f'{len(v["matches"])} matches') for v in Y]
    body=kpi((f'{M:,}','matches'),(len(n),'players'),(len(Y),'match days'),(len(big['matches']),f'matches on the busiest day, {day(big["date"])}'))+f'''<div class="cols"><section><h2>{y} leaderboard</h2><select id="y" aria-label="Match type">{opt(boards)}</select> <select id="yr" aria-label="Order">{RANK}</select><div id="yt"></div><p class="n">Minimum {MIN["doubles"]} doubles matches, or {MIN["singles"]} for singles. Trending up is the rise since each player's starting point. {LAST}</p></section>
<section><h2>Monthly leaderboard</h2><select id="m" aria-label="Month">{opt(months)}</select> <select id="mf" aria-label="Match type">{opt(boards)}</select> <select id="mr" aria-label="Order">{RANK}</select><div id="mt"></div><p class="n">{X["short"]} at the end of the month. Matches and wins are for that month only. Minimum {MIN["month"]} doubles matches, or {MIN["month_singles"]} for singles. Trending up is the rise during the month, for players who already had a {X["short"]} when it began.</p></section>
<section><h2>Highlights</h2><ul>{"".join(f"<li><b>{a}:</b> {e(b)}</li>" for a,b in L)}</ul></section>
<section><h2>Events</h2>{"".join(f'<a class="e" href="{u}"><span>{e(t)}</span><small>{day(d)}<br>{e(z)}</small></a>' for d,t,u,z in sorted(ex,reverse=True))}</section>
{HOW}</div>
{boardjs({"y":boards,"m":months},up_)}'''
    page(HERE.parent/y/'index.html',up_,f'{F["club"]} {y}','Season leaderboard, events and highlights',body,theme(),'<nav><a href="../players/index.html">All-time leaderboard</a><a href="../events/index.html">All events</a>'+''.join(f'<a href="../{o}/index.html">Season {o}</a>' for o in YEARS[::-1] if o!=y)+'</nav>',f'{M:,} matches, {len(n)} players, {len(Y)} match days. Leaderboards, events and highlights.')
    if y!=NOW:return
    for a,b in L:print(f'{a}: {b}')
    print({k:[[N[x[0]],*x[1:]] for x in v[:5]] if isinstance(v,list) else v for k,v in boards.items()});print({m:cnt[m] for m in mo})
def players():
    """../players/: all-time ratings, and a page for each player, which reads history.json (every match with each player's index afterwards)."""
    log=both();n={p for l in log for p in l[1][1]+l[1][2]};at={v['date']:i for i,v in enumerate(E)}
    J=lambda o:json.dumps(o,ensure_ascii=False,separators=(',',':'))
    boards={'Doubles':board(E,MIN['doubles'],2),'Singles':board(E,MIN['singles'],1)}
    opt=''.join(f'<option>{k}</option>' for k in boards);az=sorted(n,key=lambda p:N[p].lower());since=E[0]['date']
    body=kpi((len(n),'players'),(f'{len(log):,}',f'matches since {MON[int(since[5:7])-1]} {since[:4]}'))+f'''<div class="cols"><section><h2>Rankings</h2><select id="y" aria-label="Match type">{opt}</select><div id="yt"></div><p class="n">Minimum {MIN["doubles"]} doubles matches, or {MIN["singles"]} for singles. {LAST}</p></section>
<section><h2>Find a player</h2><p class="n">Everyone who has played, by first name.</p><div class="al">{"".join(f'<details><summary>{a}</summary><div class="az">{"".join(link(p,"") for p in g)}</div></details>' for a,g in ((a,list(g)) for a,g in itertools.groupby(az,key=lambda p:N[p][0].upper())))}</div></section>
{HOW}</div>'''+boardjs({'y':boards},'../2026/')
    nav=f'<nav><a href="../{NOW}/index.html">Season {NOW}</a><a href="../events/index.html">All events</a></nav>'
    page(PL/'index.html','../2026/','All-time leaderboard',F['club'],body,theme(),nav,f'Find your name among {len(n)} players and see every match you have played.')
    (PL/'history.json').write_text('{"n":'+J(NM)+',"a":'+J({p:[LV[level(p)][1],been(p)] for p in sorted(n)})+',"e":'+J([[v['date'],v['title'],url(v)] for v in E])+',"m":[\n'+',\n'.join(J([at[ev['date']],m[1],m[2],m[3],[af[p] for p in m[1]+m[2]]]) for ev,m,_,_,_,af in log)+'\n]}')
    X2=J({'t':BETA,'h':tagv((PL/'history.json').read_text()),'s':X['short'],'r':MIN['rating'],'g':X['strong'],'d':ACT['days'],'l':ACT['lines'],'c':F['confidence']});back=nav.replace('href="../','href="../../').replace('<nav>','<nav><a href="../index.html">All-time leaderboard</a>')
    R={f:index(E,f) for f in(2,1)}
    def about(p):
        t=[f'{w} {X["short"]} {R[f][0][p]:.0f}' for f,w in((2,'Doubles'),(1,'Singles')) if R[f][1][p]>=MIN['rating']];k=sum(R[f][1][p] for f in R);v=sum(R[f][2][p] for f in R)
        return '. '.join([', '.join(t)] if t else [])+('. ' if t else '')+f'Won {v} of {k} match{"es" if k>1 else ""}. See the partners, opponents and scores.'
    for p in Q:
        if p in n:page(PL/SL[p]/'index.html','../../2026/',(Q[p].split('|')+['',''])[2] or N[p],F['club'],f'<div id="o"><p class="n">Loading matches...</p></div><script>const P="{p}",X={X2};X.b={J({f:round(BEGIN[f][p]) for f in(1,2)})}</script><script src="../../2026/names.js"></script><script src="../../2026/player.js"></script>',theme(),back,about(p))
    # old links keep working: earlier addresses after a name change, and player.html#p12
    go=lambda to:f'<!DOCTYPE html><meta charset="utf-8"><meta name="robots" content="noindex"><meta http-equiv="refresh" content="0;url={to}"><title>Moved</title><p><a href="{to}">This page has moved</a></p>\n'
    for s,p in SLUGS.items():
        if SL.get(p)!=s:(PL/s).mkdir(exist_ok=True);(PL/s/'index.html').write_text(go(f'../{SL[p]}/' if p in SL else '../'))
    (PL/'player.html').write_text('<!DOCTYPE html><meta charset="utf-8"><meta name="robots" content="noindex"><title>Moved</title><script>const S='+J(SL)+';location.replace((S[location.hash.slice(1)]||".")+"/")</script><p><a href="index.html">All-time leaderboard</a></p>\n')
    (HERE/'player.html').write_text('<!DOCTYPE html><meta charset="utf-8"><meta name="robots" content="noindex"><title>Moved</title><script>location.replace("../players/player.html"+location.hash)</script><p><a href="../players/index.html">All-time leaderboard</a></p>\n')
UP=[u for u in json.loads((HERE/'upcoming.json').read_text()) if u['date'] not in CAME]  # announced events. Once the results are in data.json, the results page takes over the same address
def stage(u):
    """Where registration stands. Open turns into full by itself when every place is taken. Returns stage, places left, label."""
    left=max(0,u.get('places',0)-len(u['players']));s=u['registration'];assert s in('open','closed'),s
    if s=='closed':return 'closed',left,'Registrations closed'
    return ('open',left,f'{left} place{"" if left==1 else "s"} left') if left or not u.get('places') else ('full',0,'Full')
def soon(up):
    what=lambda u:stage(u)[2] if stage(u)[0]!='open' or u.get('places') else 'Registrations open'
    return ''.join(f'<a class="e" href="{up}{u["date"]}/"><span>{e(u["title"])}</span><small>{day(u["date"])}, {e(u["time"])}<br>{what(u)}</small></a>' for u in UP)
def pools(u,who):
    """Pools, fixtures, standings and knockouts of an event in progress, from "pools", "scores" ([player, player, points, points]) and "ko" in upcoming.json."""
    G=u.get('pools')
    if not G:return ''
    if not any(G.values()):
        return f'''<section><h2>Pools<small>To be drawn</small></h2><p class="n">Pools will be announced soon. Fixtures, scores and standings will then appear here and be updated through the evening.</p><div class="slots">{"".join(f'<div class="t"><b>Pool {e(k)}</b><ol>{"<li></li>"*u["pool_size"]}</ol></div>' for k in G)}</div></section>'''
    S={};seen=[p for T in G.values() for p in T if p!='TBD'];assert len(seen)==len(set(seen)),'a player is in two pools'
    for a,b,x,y in u.get('scores',[]):
        assert any(a in T and b in T for T in G.values()) and a!=b and x!=y and frozenset((a,b)) not in S,('check this score',a,b,x,y);S[frozenset((a,b))]={a:x,b:y}
    first={};out=''
    for k,T in G.items():
        P=[p for p in T if p!='TBD'];L=P+([None] if len(P)%2 else []);fx=[]
        for rd in range(len(L)-1):  # everyone once, with at most one match each in a round
            fx+=[(rd+1,L[i],L[-1-i]) for i in range(len(L)//2) if None not in(L[i],L[-1-i])];L=[L[0],L[-1],*L[1:-1]]
        R={p:[0,0,0] for p in P};won_=C.Counter()
        for _,a,b in fx:
            s=S.get(frozenset((a,b)))
            if s:
                for p,q in((a,b),(b,a)):R[p][0]+=1;R[p][1]+=s[p]>s[q];R[p][2]+=s[p]-s[q]
        def key(p):  # matches won, then results between those level on wins, then points difference
            lv=[q for q in P if q!=p and R[q][1]==R[p][1] and frozenset((p,q)) in S];return(-R[p][1],-sum(S[frozenset((p,q))][p]>S[frozenset((p,q))][q] for q in lv),-R[p][2])
        done=sum(v[0] for v in R.values())//2;O=sorted(P,key=key) if done else P;full=bool(fx) and done==len(fx) and 'TBD' not in T
        if full:first[k]=O[0]
        rows=[[Raw(who(p)),R[p][0],R[p][1],f'{R[p][2]:+d}' if R[p][0] else '-'] for p in O]+[['TBD','-','-','-'] for p in T if p=='TBD']
        sc=lambda a,b:(lambda s:Raw(f'<span style="white-space:nowrap">{s[a]}-{s[b]}</span>') if s else '-')(S.get(frozenset((a,b))))
        out+=f'''<section><h2>Pool {e(k)}<small>{"Finished" if full else f"{done} of {len(fx)} played"}</small></h2>{table(['#','Player','Played','Won','Diff'],rows,1 if full else 0)}<details{" open" if not full else ""}><summary>Matches</summary>{table(['Round','Match','Score'],[[Raw(who(a)+"<br>v "+who(b)),sc(a,b)] for _,a,b in fx],0,[x[0] for x in fx])}</details></section>'''
    W=[];ko=''
    for m in u.get('ko',[]):
        side=lambda z:(first.get(z),f'Winner of Pool {z}') if isinstance(z,str) else (W[z][0],f'Winner of {W[z][1]}')
        A,B=side(m['a']),side(m['b']);s=m.get('score');assert not s or (A[0] and B[0] and s[0]!=s[1]),'a knockout score needs both players'
        W.append((A[0] if s and s[0]>s[1] else B[0] if s else None,m['name']));nm_=lambda z:who(z[0]) if z[0] else e(z[1])
        ko+=f'''<div class="t{" f" if m["name"]=="Final" else ""}"><div class="h"><span>{e(m["name"])}</span></div><div class="r{" w" if s and s[0]>s[1] else ""}"><span>{nm_(A)}</span><span>{s[0] if s else ""}</span></div><div class="r{" w" if s and s[1]>s[0] else ""}"><span>{nm_(B)}</span><span>{s[1] if s else ""}</span></div></div>'''
    return (f'<section><h2>Knockouts</h2>{ko}</section>' if ko else '')+f'<div class="cols">{out}</div><p class="n">Pools are ordered by matches won, then results between players level on wins, then points difference.</p>'
LIVE='''<script>setInterval(async()=>{if(document.hidden)return;try{const t=new DOMParser().parseFromString(await(await fetch(location.pathname+'?t='+Date.now())).text(),'text/html').querySelector('main'),m=document.querySelector('main');if(t&&t.innerHTML!==window.was){const o=[...m.querySelectorAll('details')].map(d=>d.open);if(window.was){m.innerHTML=t.innerHTML;m.querySelectorAll('details').forEach((d,i)=>{if(i in o)d.open=o[i]})}window.was=t.innerHTML}}catch(e){}},60000)</script>'''  # an open page picks up new scores by itself
def upcoming(u):
    """The page for an announced event. An entry is a player key, a plain name for someone with no page yet, or a list of two for a doubles pair (one name alone in the list is looking for a partner)."""
    d=u['date'];f=1 if u['format']=='singles' else 2;n=C.Counter(p for v in E for m in v['matches'] if len(m[1])==f for p in m[1]+m[2]);R=index(E,f)[0];P=u['players'];at,left,label=stage(u);pairs=any(isinstance(p,list) for p in P) or u.get('pairs')
    who=lambda p:link(p,'../../players/') if p in Q else e(p);unit='pair' if pairs else 'player';val=lambda p:R[p] if p in Q and n[p]>=MIN['rating'] else None
    def row(x):
        T=x if isinstance(x,list) else [x];v=[val(p) for p in T]
        return [Raw(' &amp; '.join(map(who,T))+(' <span class="n">needs a partner</span>' if isinstance(x,list) and len(x)==1 else '')),round(sum(v)/len(v)) if None not in v else '-']
    rows=[row(x) for x in P]+([['TBD','-']]*left if at=='closed' else [])
    go=f'<div class="btns"><a href="{e(u["register"])}">{"Join the waiting list" if at=="full" else "Register"}</a></div>' if at!='closed' and u.get('register','').startswith('https://') else ''
    tell={'open':f'{left} of {u["places"]} places left.' if u.get('places') else 'Registrations are open.','full':'All places are taken.','closed':''}[at]+(f' Registration closes {e(u["closes"])}.' if at=='open' and u.get('closes') else '')+(f' {e(u["how"])}' if at!='closed' and u.get('how') else '')
    K=[(u['time'],'time'),F['venues'][u['venue']],(f'{len(P)} of {u["places"]}' if at=='open' and u.get('places') else len(P),f'{unit}s registered' if at=='open' else f'{unit}s')]+([(u['fee'],'entry fee')] if u.get('fee') else [])
    body=f'''{kpi(*K)}{go}{pools(u,who)}<div class="cols">
<section><h2>{unit.capitalize()}s<small>{label if at!='open' or u.get('places') else 'Registrations open'}</small></h2>{f'<p class="n">{tell}</p>' if tell else ''}{table(['#',unit.capitalize(),Raw(f"{X['short']} {BETA}")],rows) if rows else '<p class="n">Nobody yet. Be the first.</p>'}<p class="n">In order of registration. {X['short']} is for {u['format']}{", averaged for each pair," if pairs else ""} and shows after {MIN['rating']} {u['format']} matches.</p></section>
<section><h2>Format</h2>{"".join(f'<div class="t"><div class="h"><span>{e(a)}</span></div><p style="margin:4px 0 0">{e(b)}</p></div>' for a,b in u['steps'])}<p class="n">{e(u.get('note',"The format may change on the night, depending on the time left and court bookings."))}</p><p class="n">Scores and standings will be added to this page after the event.</p></section></div>{LIVE if u.get("pools") else ""}'''
    page(EV/d/'index.html','../../2026/',u['title'],f'{day(d)} {d[:4]}. {u["line"]}',body,theme(d),f'<nav class="bc" aria-label="Breadcrumb"><a href="../index.html">Events</a><span aria-current="page">{e(u["title"])}</span></nav>',f'{day(d)} {d[:4]}, {u["time"]}, {", ".join(F["venues"][u["venue"]])}. '+(f'Registrations open. {label}.' if at=='open' and u.get('places') else 'Registrations open.' if at=='open' else f'{len(P)} {unit}s.'))
def events():
    """../events/index.html: every event, newest first, by month."""
    out=f'<section id="next"><h2>Next event{"s" if len(UP)>1 else ""}</h2>{soon("")}</section>' if UP else ''
    for m,G in itertools.groupby(sorted(E,key=lambda v:v['date'],reverse=True),key=lambda v:v['date'][:7]):
        G=list(G);out+=f'<section id="{m}"><h2>{MON[int(m[5:])-1]} {m[:4]}<small>{len(G)} event{"s" if len(G)>1 else ""}</small></h2>'+''.join(f'<a class="e" href="{url(v)}"><span>{e(v["title"])}</span><small>{day(v["date"])}<br>{len(v["matches"])} matches, {len({p for x in v["matches"] for p in x[1]+x[2]})} players</small></a>' for v in G)+'</section>'
    page(EV/'index.html','../2026/','All events',F['club'],kpi((len(E),'match days'),(f'{sum(len(v["matches"]) for v in E):,}','matches'))+f'<div class="cols">{out}</div>',theme(),f'<nav><a href="../players/index.html">All-time leaderboard</a><a href="../{NOW}/index.html">Season {NOW}</a><a href="{F["instagram"]}">Instagram</a></nav>',f'Scores and standings from {len(E)} match days.')
def home():
    """../index.html: the club's front page. The big event card and Instagram posts come from config.json."""
    S={f:season_rows(f) for f in(2,)};T=F['feature'];n={p for v in E for m in v['matches'] for p in m[1]+m[2]};up='players/'
    row=lambda i,p,v,s:f'<tr{" class=q" if i<3 else ""}><td>{i+1}</td><td>{link(p,up)}</td><td>{v}{f'<span class="d">{s}</span>' if s else ''}</td></tr>'
    tab=lambda R:'<div class="sc"><table>'+''.join(R)+'</table></div>'
    top=[x for x in S[2] if x[5]!=len(LV)-1][:5];rise=[]
    for m in sorted({v['date'][:7] for v in E},reverse=True):
        G=[v for v in E if v['date'][:7]==m];rise=sorted((x for x in board([v for v in E if v['date'][:7]<=m],MIN['month'],2,G) if x[6]>0),key=lambda x:-x[6])[:3]
        if len(rise)==3:break
    big=f'<section class="big"><a href="{T["url"]}"><b class="bt">{e(T["title"])}</b><p>{e(T["line"])}</p>'+''.join(f'<div><small>{e(c)} champions</small><b>{e(w)}</b><span>{e(s)}</span></div>' for c,w,s in T['results'])+'<span class="go">See every score</span></a></section>'
    more=lambda u,t:f'<a class="go" href="{u}">{t}</a>'
    ev=''.join(f'<a class="e" href="{url(v)[3:]}"><span>{e(v["title"])}</span><small>{day(v["date"])}<br>{len(v["matches"])} matches</small></a>' for v in sorted(E,key=lambda v:v['date'],reverse=True)[:4])
    body=f'''<div class="btns"><a href="players/index.html">Find your name</a><a href="events/index.html">All events</a><a href="{F["instagram"]}">Instagram</a></div>
{f'<section><h2>Next event{"s" if len(UP)>1 else ""}</h2>{soon("events/")}</section>' if UP else ''}{big}{kpi((len(n),'players'),(f'{sum(len(v["matches"]) for v in E):,}','matches'),(len(E),'match days'))}<div class="cols">
<section><h2>Top players<small>Doubles {X['short']} {BETA}</small></h2>{tab([row(i,x[0],x[1],'') for i,x in enumerate(top)])}{more('players/index.html','See the full leaderboard')}</section>
<section><h2>Trending up<small>{MON[int(m[5:])-1]}</small></h2>{tab([row(i,x[0],f'+{x[6]}',f'to {x[1]}') for i,x in enumerate(rise)])}{more(f'{NOW}/index.html','See the season')}</section>
<section><h2>Latest events</h2>{ev}{more('events/index.html',f'See all {len(E)} events')}</section></div>'''
    page(HERE.parent/'index.html','2026/',F['club'],'The Third Shot',body,theme(),'',f'{len(n)} players, {sum(len(v["matches"]) for v in E):,} matches. Leaderboards, events and every score.')
season_rows=lambda f:board(E,MIN['doubles'] if f==2 else MIN['singles'],f)
players()
for i in range(len(E)):
    if not E[i].get('url'):event(i)
for u in UP:upcoming(u)
events();[season(y) for y in YEARS];home();print(len(E),'event pages')
