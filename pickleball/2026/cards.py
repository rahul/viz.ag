#!/usr/bin/env python3
"""Draws card.jpg, the picture in link previews, beside every page. Run after build.py: python3 pickleball/2026/cards.py
Only cards whose words changed are drawn again (the words are kept in the picture's comment). Needs Pillow and the Montserrat font."""
import re,html,glob,math
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
P=Path(__file__).resolve().parent.parent;W,H=1200,630
# each card uses the colours of its page's look, from themes.css
LOOK={k:dict(re.findall(r'--(\w+):(#\w+)',v)) for k,v in re.findall(r'^\[data-theme=([\w-]+)\]\{(--bg.*?)\}',(P/'2026/themes.css').read_text(),re.M)}
F=next((d for d in map(str,['/usr/share/fonts/truetype/google-fonts/ofl/montserrat/Montserrat',P/'Montserrat',Path.home()/'Library/Fonts/Montserrat','/Library/Fonts/Montserrat']) if Path(d+'[wght].ttf').exists()),None) or exit('cards.py needs the Montserrat font');logo=Image.open(P/'events/tribes/logo.png').convert('RGBA')
def font(size,w=700,it=False):
    f=ImageFont.truetype(F+('-Italic' if it else '')+'[wght].ttf',size);f.set_variation_by_axes([w]);return f
def fireworks(im):
    """The January look: the same soft bursts as on the page, drawn large and shrunk so the lines are smooth."""
    k=2;o=Image.new('RGBA',(W*k,H*k));d=ImageDraw.Draw(o)
    for cx,cy,r,col,step in((1010,40,330,(220,255,46),15),(800,560,190,(255,122,217),18),(330,20,210,(111,211,255),16)):
        for a in range(0,360,step):
            c,s=math.cos(math.radians(a)),math.sin(math.radians(a))
            for i in range(40):
                u,v=(.2+.8*j/40 for j in(i,i+1));al=int(105*min(1,(u-.2)/.25)*(1-u)**.6);d.line([(k*(cx+c*r*u),k*(cy+s*r*u)),(k*(cx+c*r*v),k*(cy+s*r*v))],fill=(*col,al),width=5)
    o=o.resize((W,H),Image.LANCZOS);im.paste(o,(0,0),o)
def fit(d,t):
    for s in range(120,40,-4):
        f=font(s,900,True);L=['']
        for w in t.split():
            if L[-1] and d.textlength(L[-1]+' '+w,f)>1040:L.append(w)
            else:L[-1]=(L[-1]+' '+w).strip()
        if len(L)<3 and all(d.textlength(x,f)<=1040 for x in L):return f,s,L
    return f,s,L
n=0
for x in sorted([P/'index.html',*P.glob('20[0-9][0-9]/index.html'),P/'players/index.html',P/'events/index.html',*P.glob('players/*/index.html'),*P.glob('events/*/index.html')]):
    t=x.read_text()
    if 'card.jpg' not in t or '<h1>' not in t:continue  # an old address that only forwards has no heading
    title,sub=(html.unescape(m) for m in re.search(r'<h1>(.*?)</h1><p>(.*?)</p>',t).groups())
    if x.parent.parent.name=='players':sub='Player profile'
    th=re.search(r'data-theme="([\w-]+)"',t);th=th[1] if th and th[1] in LOOK else 'club';BG,YE,INK,DIM=(LOOK[th][c] for c in('bg','accent','ink','dim'))
    key=(f'{title}|{sub}|2'+('' if th=='club' else f'|{th} '+''.join((BG,YE,INK,DIM)))).encode();o=x.with_name('card.jpg')
    if o.exists() and Image.open(o).info.get('comment')==key:continue
    im=Image.new('RGB',(W,H),BG);th=='new-year' and fireworks(im);d=ImageDraw.Draw(im);d.rectangle((0,0,20,H),fill=YE);im.paste(logo.resize((130,130)),(76,60),logo.resize((130,130)))
    d.text((232,125),'Vizag Pickleball Club',font=font(38),fill=INK,anchor='lm')
    f,s,L=fit(d,title);y=375-(len(L)-1)*s*.52
    for l in L:d.text((76,y),l,font=f,fill=YE,anchor='lm');y+=s*1.04
    if sub!='Vizag Pickleball Club':d.text((76,y-s*.3+10),sub,font=font(40,500),fill=INK,anchor='lt')
    d.text((1124,125),'viz.ag/pickleball',font=font(30,500),fill=DIM,anchor='rm');im.save(o,quality=72,optimize=True,comment=key);n+=1
print(n,'cards drawn')
