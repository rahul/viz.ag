// Leaderboards: D.b maps a <select> id to its lists, each row [player, index, played, won, last match date, activity level (both optional)].
const mon='Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec'.split(' ');
for(const k in D.b){const s=document.getElementById(k),o=document.getElementById(k+'t');let all=0;
 const draw=()=>{const r=D.b[k][s.value];o.innerHTML=`<div class="sc"><table><tr><th>#</th><th>Player</th><th>${D.s}</th><th>Played</th><th>Won</th><th>Win%</th></tr>`+r.slice(0,all?999:20).map(([p,q,n,w,d,a],i)=>`<tr${i<3?' class="q"':''}><td>${i+1}</td><td>${plink(p,D.n[p],'../players/player.html')}${d?`<span class="d">${D.a[a]}</span>`:''}</td><td${d&&a===D.a.length-1?' class="o"':''}>${q}${d?`<span class="d">${+d.slice(8)} ${mon[d.slice(5,7)-1]}</span>`:''}</td><td>${n}</td><td>${w}</td><td>${Math.round(100*w/n)}</td></tr>`).join('')+'</table></div>'+(r.length>20&&!all?`<details><summary>Show all ${r.length} players</summary></details>`:'');
  const x=o.querySelector('details');if(x)x.ontoggle=()=>{all=1;draw()}};
 s.onchange=()=>{all=0;draw()};draw()}
