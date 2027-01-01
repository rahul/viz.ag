// Tabs on event pages: #registrations, #pools, #fixtures, #standings, #knockouts, #format. Without this script every section simply shows, one after the other.
(()=>{const same={players:'registrations',matches:'fixtures',scores:'fixtures',table:'standings',semis:'knockouts',final:'knockouts'};let now;
const show=keep=>{const T=[...document.querySelectorAll('[data-tab]')].map(x=>x.dataset.tab);if(!T.length)return;let h=location.hash.slice(1).toLowerCase();h=same[h]||h;
 now=T.includes(h)?h:keep&&T.includes(now)?now:document.querySelector('.tabs').dataset.first;
 document.querySelectorAll('[data-tab]').forEach(x=>x.hidden=x.dataset.tab!==now);
 document.querySelectorAll('.tabs a').forEach(a=>{const on=a.hash==='#'+now;on?a.setAttribute('aria-current','true'):a.removeAttribute('aria-current');if(on){const b=a.parentNode;b.scrollLeft=a.offsetLeft-b.offsetLeft-(b.clientWidth-a.offsetWidth)/2}})};
addEventListener('hashchange',()=>{show();const n=document.querySelector('.tabs');if(n.getBoundingClientRect().top<1)n.scrollIntoView()});window.showTab=()=>show(1);show()})();
