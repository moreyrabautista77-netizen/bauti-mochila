# Genera posters.html (6 posters A4). Luego: node render.js
import json
P = [
 dict(id="jordan", first="MICHAEL", last="JORDAN", num="23", nick="HIS AIRNESS", era="1984 — 2003",
      bg="#B5102F", fg="#FFFFFF", acc="#111111",
      stats=[("6","TÍTULOS"),("6","FINALS MVP"),("5","MVP"),("30.1","PPG CARRERA")]),
 dict(id="kobe", first="KOBE", last="BRYANT", num="24", nick="MAMBA MENTALITY", era="1996 — 2016",
      bg="#4B1F7A", fg="#FDB927", acc="#FFFFFF",
      stats=[("5","TÍTULOS"),("81","PUNTOS EN UN PARTIDO"),("18","ALL-STAR"),("20","TEMPORADAS")]),
 dict(id="lebron", first="LEBRON", last="JAMES", num="23", nick="THE KING", era="2003 —",
      bg="#121212", fg="#F2C14E", acc="#FFFFFF",
      stats=[("4","TÍTULOS"),("4","MVP"),("4","FINALS MVP"),("#1","MÁXIMO ANOTADOR HISTÓRICO")]),
 dict(id="curry", first="STEPHEN", last="CURRY", num="30", nick="NIGHT NIGHT", era="2009 —",
      bg="#1D428A", fg="#FFC72C", acc="#FFFFFF",
      stats=[("4","TÍTULOS"),("2","MVP"),("2016","MVP UNÁNIME"),("#1","TRIPLES EN LA HISTORIA")]),
 dict(id="jokic", first="NIKOLA", last="JOKIĆ", num="15", nick="THE JOKER", era="2015 —",
      bg="#0E2240", fg="#FEC524", acc="#FFFFFF",
      stats=[("3","MVP"),("2023","CAMPEÓN"),("1","FINALS MVP"),("41","PICK DEL DRAFT 2014")]),
 dict(id="manu", first="MANU", last="GINÓBILI", num="20", nick="EL GENIO DE BAHÍA BLANCA", era="2002 — 2018",
      bg="#C4CED4", fg="#000000", acc="#75AADB",
      stats=[("4","TÍTULOS NBA"),("2004","ORO OLÍMPICO"),("2008","6TO HOMBRE DEL AÑO"),("HOF","SALÓN DE LA FAMA")]),
]
court = lambda c: f'''<svg class="court" viewBox="0 0 500 470" fill="none" stroke="{c}" stroke-width="3">
<rect x="2" y="2" width="496" height="466"/><rect x="170" y="2" width="160" height="190"/>
<circle cx="250" cy="192" r="60"/><path d="M30 2 V140 A237.5 237.5 0 0 0 470 140 V2"/>
<circle cx="250" cy="40" r="7.5"/><line x1="220" y1="30" x2="280" y2="30"/>
<path d="M190 468 A60 60 0 0 1 310 468"/></svg>'''
html = ['''<!DOCTYPE html><html><head><meta charset="utf-8"><style>
@font-face{font-family:Anton;src:url(fonts/Anton-Regular.ttf)}
@page{size:A4;margin:0}*{box-sizing:border-box;margin:0;padding:0}
body{font-family:Inter,sans-serif}
.p{width:210mm;height:297mm;position:relative;overflow:hidden;page-break-after:always;padding:16mm 14mm}
.num{position:absolute;right:-8mm;top:10mm;font-family:Anton;font-size:190mm;line-height:.8;color:transparent;-webkit-text-stroke:1.2mm var(--fg);opacity:.25}
.court{position:absolute;right:-18mm;bottom:50mm;width:115mm;opacity:.16}
.top{display:flex;justify-content:space-between;font-weight:700;letter-spacing:.3em;font-size:9pt;color:var(--fg)}
.bar{width:28mm;height:3mm;background:var(--acc);margin-top:8mm}
.name{position:absolute;left:14mm;right:14mm;top:96mm;font-family:Anton;color:var(--fg);line-height:.86;text-transform:uppercase}
.f{font-size:30mm}.l{font-size:52mm;white-space:nowrap}
.nick{margin-top:6mm;font-family:Inter;font-weight:800;letter-spacing:.35em;font-size:11pt;color:var(--acc)}
.stats{position:absolute;left:14mm;right:14mm;bottom:16mm;display:grid;grid-template-columns:repeat(4,1fr);column-gap:4mm;border-top:.6mm solid var(--fg);padding-top:5mm;color:var(--fg)}
.s b{display:block;font-family:Anton;font-size:17mm;line-height:1;font-weight:400}
.s span{display:block;font-size:6.5pt;font-weight:700;letter-spacing:.15em;margin-top:2mm;padding-right:3mm;line-height:1.4}
</style></head><body>''']
for p in P:
    html.append(f'''<section class="p" id="{p['id']}" style="background:{p['bg']};--fg:{p['fg']};--acc:{p['acc']}">
<div class="num">{p['num']}</div>{court(p['fg'])}
<div class="top"><span>#{p['num']}</span><span>{p['era']}</span></div><div class="bar"></div>
<div class="name"><div class="f">{p['first']}</div><div class="l">{p['last']}</div><div class="nick">{p['nick']}</div></div>
<div class="stats">{''.join(f'<div class="s"><b>{a}</b><span>{b}</span></div>' for a,b in p['stats'])}</div></section>''')
html.append('</body></html>')
open('posters.html','w').write('\n'.join(html))
print(json.dumps([p['id'] for p in P]))
