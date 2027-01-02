"""Fixtures, standings and knockouts of an event, or of one division of it. An entry is a player ("p14") or a pair ("p14+p42"). Used by build.py and by the score bot, so both follow the same rules. Plain data in and out."""
def state(u):
    """Returns {"pools":{name:{fixtures,order,rows,done,full}},"ko":[{name,a,b,pa,pb,score,win}]}. Stops on a score that cannot be right."""
    G=u.get('pools') or {};seen=[p for T in G.values() for p in T if p!='TBD'];S={};first={};out={}  # first: who came where, "A" for the winner of Pool A and "A2" for the runner-up
    if len(seen)!=len(set(seen)):raise ValueError('A player is in two pools.')
    for a,b,x,y in u.get('scores',[]):
        if a==b or not any(a in T and b in T for T in G.values()):raise ValueError(f'{a} and {b} are not in the same pool.')
        if x==y or min(x,y)<0 or max(x,y)>45:raise ValueError(f'{x}-{y} is not a finished score.')
        if frozenset((a,b)) in S:raise ValueError(f'{a} v {b} has two scores.')
        S[frozenset((a,b))]={a:x,b:y}
    for k,T in G.items():
        P=[p for p in T if p!='TBD'];L=P+([None] if len(P)%2 else []);fx=[];R={p:[0,0,0] for p in P}
        for rd in range(len(L)-1):  # everyone once, with at most one match each in a round
            fx+=[(rd+1,L[i],L[-1-i],S.get(frozenset((L[i],L[-1-i])))) for i in range(len(L)//2) if None not in(L[i],L[-1-i])];L=[L[0],L[-1],*L[1:-1]]
        for _,a,b,s in fx:
            if s:
                for p,q in((a,b),(b,a)):R[p][0]+=1;R[p][1]+=s[p]>s[q];R[p][2]+=s[p]-s[q]
        def key(p):  # matches won, then results between those level on wins, then points difference
            lv=[q for q in P if q!=p and R[q][1]==R[p][1] and frozenset((p,q)) in S];return(-R[p][1],-sum(S[frozenset((p,q))][p]>S[frozenset((p,q))][q] for q in lv),-R[p][2])
        done=sum(1 for f in fx if f[3]);O=sorted(P,key=key) if done else P;full=bool(fx) and done==len(fx) and 'TBD' not in T
        if full:
            first[k]=O[0]
            for i,p in enumerate(O[1:4],2):first[f'{k}{i}']=p
        out[k]={'fixtures':fx,'order':O,'rows':R,'done':done,'full':full,'tbd':T.count('TBD')}
    K=[]
    for m in u.get('ko',[]):
        # "=p14" is a named player, when someone plays in another's place
        side=lambda z:(z[1:],'') if str(z)[0]=='=' else (K[int(z[1:])-1]['lose'],f'Loser of {K[int(z[1:])-1]["name"]}') if str(z)[0]=='L' else (first.get(z),({'2':'Second','3':'Third','4':'Fourth'}.get(z[1:],'First')+' in the table') if len(G)==1 else f'Runner-up of Pool {z[0]}' if z.endswith('2') else f'Winner of Pool {z}') if isinstance(z,str) else (K[z]['win'],f'Winner of {K[z]["name"]}')
        (pa,a),(pb,b)=side(m['a']),side(m['b']);s=m.get('score')
        if s and (not pa or not pb or s[0]==s[1]):raise ValueError(f'{m["name"]}: both players must be known before it has a score.')
        K.append({'name':m['name'],'a':a,'b':b,'pa':pa,'pb':pb,'score':s,'win':(pa if s[0]>s[1] else pb) if s else None,'lose':(pb if s[0]>s[1] else pa) if s else None})
    return {'pools':out,'ko':K}
