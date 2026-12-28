// Player names: "first|last|full|size|address". Last name is small, and becomes an initial when space is tight (see .p in site.css).
const esc=s=>String(s).replace(/[&<>"]/g,c=>'&#'+c.charCodeAt()+';');
const nm=s=>{const[g,f,,k]=s.split('|');return`<span>${esc(g)}</span>${f?` <small><i>${esc(f)}</i><b>${esc(f.split(' ').pop()[0])}.</b></small>`:''}`};
const plink=(p,s,to='')=>`<a class="p ${s.split('|')[3]}" href="${to}${s.split('|')[4]}/">${nm(s)}</a>`,full=s=>{const[g,f,a]=s.split('|');return a||(g+' '+f).trim()};
