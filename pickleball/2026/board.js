// Leaderboards: D.b maps a <select> id to its lists (or, with a second <select id+"f">, lists by format; text means no list), each row [player, index, played, won, last match date, activity level (both optional)].
const mon='Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec'.split(' ');
// ranked: number the rows and highlight the top 3. Inactive players are listed after the others, dimmed and without a number.
const table=(r,ranked)=>`<div class="sc"><table><tr><th>#</th><th>Player</th><th>${D.s}</th><th>Played</th><th>Won</th><th>Win%</th></tr>`+r.map(([p,q,n,w,d,a],i)=>`<tr class="${ranked?i<3?'q':'':'o'}"><td>${ranked?i+1:'-'}</td><td>${plink(p,D.n[p],'../players/')}${d?`<span class="d">${D.a[a]}</span>`:''}</td><td>${q}${d?`<span class="d">${+d.slice(8)} ${mon[d.slice(5,7)-1]}</span>`:''}</td><td>${n}</td><td>${w}</td><td>${Math.round(100*w/n)}</td></tr>`).join('')+'</table></div>';
for(const k in D.b){const s=document.getElementById(k),o=document.getElementById(k+'t'),f=document.getElementById(k+'f');let all=0;
 const draw=()=>{let r=D.b[k][s.value];if(f)r=r[f.value];if(typeof r==='string'){o.innerHTML=`<p>${r}</p>`;return}const off=r.filter(x=>x[4]&&x[5]===D.a.length-1),on=r.filter(x=>!off.includes(x));
  o.innerHTML=table(on.slice(0,all?999:20),1)+(on.length>20&&!all?`<details class="all"><summary>Show all ${on.length} players</summary></details>`:'')+(off.length?`<details><summary>Inactive players (${off.length})</summary>${table(off,0)}</details>`:'');
  const x=o.querySelector('.all');if(x)x.ontoggle=()=>{all=1;draw()}};
 s.onchange=()=>{all=0;draw()};if(f)f.onchange=s.onchange;draw()}
