// Tabs on event pages: #registrations, #pools, #fixtures, #standings, #knockouts, #format, and a division after a slash: #standings/beginner. Without this script every section simply shows, one after the other.
(()=>{const same={players:'registrations',pairs:'registrations',matches:'fixtures',scores:'fixtures',table:'standings',semis:'knockouts',final:'knockouts'};let now,div='';
const $=s=>[...document.querySelectorAll(s)],mark=(a,on)=>on?a.setAttribute('aria-current','true'):a.removeAttribute('aria-current');
const show=keep=>{const T=$('[data-tab]').map(x=>x.dataset.tab),D=$('.divs a').map(a=>a.dataset.d);if(!T.length)return;let [h,d]=decodeURIComponent(location.hash.slice(1)).toLowerCase().split('/');if(D.includes(h)&&h)[h,d]=['',h];h=same[h]||h;
 now=T.includes(h)?h:(keep||d)&&T.includes(now)?now:document.querySelector('.tabs[data-first]').dataset.first;if(location.hash&&D.includes(d||''))div=d||'';
 $('[data-tab]').forEach(x=>x.hidden=x.dataset.tab!==now);$('[data-div]').forEach(x=>x.hidden=!!div&&x.dataset.div!==div);
 $('.tabs:not(.divs) a').forEach(a=>{const t=a.hash.slice(1).split('/')[0];mark(a,t===now);a.href='#'+t+(div?'/'+div:'')});
 $('.divs a').forEach(a=>{mark(a,a.dataset.d===div);a.href='#'+now+(a.dataset.d?'/'+a.dataset.d:'')})};
addEventListener('hashchange',()=>{show();const n=document.querySelector('.tabs');if(n.getBoundingClientRect().top<1)n.scrollIntoView()});window.showTab=()=>show(1);show()})();
