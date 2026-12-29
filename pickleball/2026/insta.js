// Instagram's post pages say how tall they are; fit each frame to that.
addEventListener('message',e=>{if(!/^https:\/\/(www\.)?instagram\.com$/.test(e.origin))return;let d;try{d=typeof e.data==='string'?JSON.parse(e.data):e.data}catch(x){return}
 if(d&&d.type==='MEASURE'&&d.details)for(const f of document.querySelectorAll('.ig'))if(f.contentWindow===e.source)f.style.height=d.details.height+'px'});
