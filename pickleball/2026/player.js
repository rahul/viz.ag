// Player page: player.html#p12 shows one player's season, read from history.json.
const o=document.getElementById('o'),h=document.querySelector('h1');
const mon='Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec'.split(' '),day=d=>+d.slice(8)+' '+mon[d.slice(5,7)-1];
let D;
const a=p=>plink(p,D.n[p]),row=r=>'<tr>'+r.map(c=>`<td>${c}</td>`).join('')+'</tr>';
function tally(list){const t={};for(const[k,w]of list){(t[k]??=[0,0])[0]++;t[k][1]+=w}return Object.entries(t).sort((x,y)=>y[1][0]-x[1][0]||y[1][1]-x[1][1]).slice(0,8)}
const small=(t,head,list)=>list.length?`<section><h2>${t}</h2><div class="sc"><table><tr><th>#</th><th>${head}</th><th>Played</th><th>Won</th><th>Win%</th></tr>${tally(list).map(([k,[n,w]],i)=>row([i+1,a(k),n,w,Math.round(100*w/n)])).join('')}</table></div></section>`:'';
function chart(v){if(v.length<2)return'';const lo=Math.min(X.b,...v)-20,hi=Math.max(X.b,...v)+20,x=i=>i/(v.length-1)*340,y=q=>110-(q-lo)/(hi-lo)*110;
 return`<div class="t"><div class="h"><span>${X.s} after each match</span><span>Best ${Math.max(...v)}</span></div><svg viewBox="0 0 340 112" role="img" aria-label="${X.s} from ${v[0]} to ${v.at(-1)}" preserveAspectRatio="none" style="width:100%;height:130px;display:block;margin-top:8px"><path d="M0 ${y(X.b)}H340" stroke="var(--line)" stroke-dasharray="4 4"/><path d="M${v.map((q,i)=>x(i).toFixed(1)+' '+y(q).toFixed(1)).join('L')}" fill="none" stroke="var(--accent)" stroke-width="2" vector-effect="non-scaling-stroke"/></svg><div class="n">Dashed line: starting point, ${X.b}</div></div>`}
function show(){const p=location.hash.slice(1);if(!D.n[p]){h.textContent='Player history';o.innerHTML='<p>Pick a player from the <a href="index.html">leaderboard</a>.</p>';return}
 let last=X.b,wins=0,best=0,run=0;const mates=[],foes=[],vals=[],days={};
 for(const[e,A,B,g,af]of D.m){const i=[...A,...B].indexOf(p);if(i<0)continue;const home=i<A.length,me=home?A:B,op=home?B:A,s=g.map(q=>home?q:[q[1],q[0]]),w=+(s.filter(q=>q[0]>q[1]).length>s.length/2);
  me.filter(q=>q!==p).forEach(q=>mates.push([q,w]));op.forEach(q=>foes.push([q,w]));wins+=w;run=w?run+1:0;best=Math.max(best,run);vals.push(af[i]);
  (days[e]??=[]).push(`<div class="g m"><b class="${w?'w':''}">${w?'Won':'Lost'} ${s.map(q=>q.join('-')).join(', ')}</b><span>${me.length>1?'with '+me.filter(q=>q!==p).map(a).join(''):''} v ${op.map(a).join(' &amp; ')}</span><span>${af[i]-last>=0?'+':''}${af[i]-last}</span></div>`);last=af[i]}
 const n=vals.length;document.title=h.textContent=full(D.n[p]);
 o.innerHTML=`<div class="k"><div><b>${last}</b><span>${X.s}</span></div><div><b>${n}</b><span>matches</span></div><div><b>${Math.round(100*wins/n)}%</b><span>won, ${wins} of ${n}</span></div><div><b>${best}</b><span>best win streak</span></div></div>${chart(vals)}<div class="cols">${small('Partners','Partner',mates)}${small('Opponents','Opponent',foes)}</div><section><h2>Matches<small>change in ${X.s}</small></h2>${Object.keys(days).sort((x,y)=>y-x).map((e,i)=>`<details${i<3?' open':''}><summary>${day(D.e[e][0])}, ${esc(D.e[e][1])} (${days[e].length})</summary>${days[e].join('')}<p class="n"><a href="${D.e[e][2]}">See the full event</a></p></details>`).join('')}</section>`;scrollTo(0,0)}
fetch('history.json').then(r=>r.json()).then(d=>{D=d;show();addEventListener('hashchange',show)}).catch(()=>o.innerHTML='<p>The match history did not load. Please refresh the page.</p>');
