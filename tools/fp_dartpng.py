#!/usr/bin/env python3
"""FootyProfit darts match picture for X, posted 30 minutes before each match.
Usage: python3 tools/fp_dartpng.py list            -> today's matches still to start (London times)
       python3 tools/fp_dartpng.py MATCH_ID OUT.png -> draws the picture, prints the suggested tweets as JSON
Public facts from darts.json, plus the day's one FREE tip when it is for that match (read from the signed-out page). Never members' tips."""
import sys,json,html,re,os,base64,subprocess,datetime,unicodedata,asyncio
from zoneinfo import ZoneInfo
S='https://footyprofit.co.uk'; E=lambda x: html.escape(str(x)); L=ZoneInfo('Europe/London'); here=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
def get(u,b=False):
    r=subprocess.run(['curl','-s','-L','-m','40','-A','Mozilla/5.0',u],capture_output=True).stdout; return r if b else r.decode('utf-8','ignore')
def K(s): return re.sub(r'[^a-z]','',unicodedata.normalize('NFKD',s.replace('ø','o').replace('Ø','O')).encode('ascii','ignore').decode().lower())
J=json.load(open(os.path.join(here,'darts.json'))); now=datetime.datetime.now(L)
t0=lambda m: datetime.datetime.fromisoformat(m['start'].replace('Z','+00:00')).astimezone(L)
if len(sys.argv)<3:
    for m in J['matches']:
        if m['status']=='up' and '/' not in m['a']+m['b'] and t0(m)>now and t0(m).date()==now.date(): print(m['id'],t0(m).strftime('%H:%M'),m['a'],'v',m['b'])
    sys.exit()
m=next(x for x in J['matches'] if x['id']==sys.argv[1]); T=t0(m); e=J['events'].get(m['event'],{}); tv=m.get('tv') or e.get('tv') or ''; n=[m['a'],m['b']]; P=[J['players'].get(K(x)) for x in n]
if not P[0] or not P[1] or any('avg' not in p for p in P): sys.exit('NO STATS for this match, so no picture')
pg=get(S+'/darts-tips.php'); f=re.search(r'fpdt-f"><span>Today’s free tip</span><strong>(.*?)</strong><p>(.*?) v (.*?)\. ',pg,re.S); tip=''
if f and [html.unescape(f.group(2)),html.unescape(f.group(3))]==n: tip=html.unescape(re.sub('<[^>]+>','',f.group(1))).strip(); ch=re.search(r'Our chance</dt><dd>(\d+)%',pg).group(1)
form=lambda p: sum(p['form'])/len(p['form']) if p.get('form') else None
rows=[('Average this year',[p['avg'] for p in P],2,1),('Average at this event',[form(p) for p in P],2,1),('180s a leg this year',[p['m180'] for p in P],2,1),('Checkout % this year',[p['co'] for p in P],1,1),('World ranking',[(p.get('pr') or {}).get('rank') for p in P],0,0),('Career titles',[(p.get('pr') or {}).get('titles') for p in P],0,1)]
def last(p): return [('W' if x[4]=='W' else 'L') for x in (p.get('last') or [])[:5]]
rh=''
for lab,v,d,hi in rows:
    if v[0] is None or v[1] is None: continue
    s=[f'{x+1e-9:.{d}f}' for x in v]; w=-1 if s[0]==s[1] else (0 if (v[0]>v[1])==bool(hi) else 1)
    rh+=f'<tr><td class="{"g" if w==0 else ""}">{s[0]}</td><th>{lab}</th><td class="{"g" if w==1 else ""}">{s[1]}</td></tr>'
if last(P[0]) and last(P[1]): rh+='<tr>'+'<th>Last five matches</th>'.join('<td class="f">'+''.join(f'<i class="{x}">{x}</i>' for x in last(p))+'</td>' for p in P)+'</tr>'
ph=sorted(e.get('photos') or [],key=lambda x:'SA' in x['lic']); im='';cr=''
if ph:
    q=ph[0]; u=q['src'].replace('thumb.wikimedia.org','upload.wikimedia.org'); fn=os.path.join(here,'assets/darts',re.sub(r'[^A-Za-z0-9]+','-',q['page'].split('File:')[-1])[:60]+'.jpg'); raw=open(fn,'rb').read() if os.path.exists(fn) else b''
    if raw[:2]!=b'\xff\xd8':
        raw=get(q['src'],True)
        if raw[:2]==b'\xff\xd8': os.makedirs(os.path.dirname(fn),exist_ok=True); open(fn,'wb').write(raw)
    if raw[:2]==b'\xff\xd8': im='data:image/jpeg;base64,'+base64.b64encode(raw).decode(); cr=f'Photo: {q["by"]}, {q["lic"]}'
ff=''.join(f'@font-face{{font-family:"{a}";src:url(data:font/woff2;base64,{base64.b64encode(get(S+"/assets/fonts/"+b,True)).decode()}) format("woff2");font-weight:400 900}}' for a,b in (('SS','sofia-sans.woff2'),('SC','sofia-sans-extra-condensed.woff2')))
box=f'<div class="t"><span>Today’s free tip</span><b>{E(tip)}</b><em>Our chance: {ch}%. It loses {100-int(ch)} times in 100.</em></div>' if tip else '<div class="t"><b>Tips, 180s and a bet builder for this match</b><em>One free darts tip a day at footyprofit.co.uk/darts-tips.php</em></div>'
H=f'''<style>{ff}*{{box-sizing:border-box;margin:0}}body{{width:1200px;height:1350px;font-family:SS;color:#0f2038;background:#fff;display:flex;flex-direction:column}}
.h{{height:430px;flex:none;position:relative;background:#0f2038;color:#fff;overflow:hidden}}.h img{{position:absolute;inset:0;width:100%;height:100%;object-fit:cover}}.h:after{{content:"";position:absolute;inset:0;background:linear-gradient(rgba(15,32,56,.25),rgba(15,32,56,.92) 72%)}}.h div{{position:absolute;z-index:2;left:56px;right:56px;bottom:30px}}.h h1{{font:900 {92 if len(n[0]+n[1])<30 else 74}px/1 SC}}.h p{{font-size:33px;margin-top:14px}}.h span{{position:absolute;z-index:2;top:38px;left:56px;font-size:38px;font-weight:800}}.h span i{{color:#3dbb68;font-style:normal}}.h small{{position:absolute;z-index:2;top:46px;right:56px;font-size:20px}}
table{{width:1088px;margin:18px 56px 0;border-collapse:collapse;table-layout:fixed;flex:1}}td,th{{border-bottom:2px solid #d5dce5;text-align:center;font-weight:400;font-size:29px}}td{{font-weight:800;font-size:40px;width:32%}}thead td{{font-size:33px;line-height:1.1}}.g{{color:#0b7a43}}.f i{{display:inline-block;width:46px;height:46px;line-height:46px;margin:0 3px;font-size:26px;font-style:normal;color:#fff;background:#b3261e}}.f i.W{{background:#0b7a43}}
.t{{margin:24px 56px 0;background:#e8f5ec;border-left:10px solid #0b7a43;padding:20px 28px}}.t span{{font-size:27px;color:#0b7a43;font-weight:800;display:block}}.t b{{font:900 54px/1.1 SC}}.t em{{display:block;font-style:normal;font-size:28px;margin-top:4px}}.z{{display:flex;justify-content:space-between;padding:20px 56px 26px;font-size:24px}}</style>
<div class="h">{f'<img src="{im}">' if im else ''}<span>Footy <i>Profit</i></span><small>{E(cr)}</small><div><h1>{E(n[0])} v {E(n[1])}</h1><p>{E(m["event"])}, {E(m["round"][0].lower()+m["round"][1:])}<br>About {T:%H:%M}{" on "+E(tv) if tv else ""}</p></div></div>
<table><thead><tr><td>{E(n[0])}</td><th></th><td>{E(n[1])}</td></tr></thead>{rh}</table>{box}<div class="z"><b>footyprofit.co.uk</b><span>18+ BeGambleAware.org</span></div>'''
async def draw():
    from playwright.async_api import async_playwright
    async with async_playwright() as p:
        try: b=await p.chromium.launch()
        except Exception: b=await p.chromium.launch(executable_path='/usr/bin/google-chrome',args=['--no-sandbox'])
        g=await b.new_page(viewport={'width':1200,'height':1350}); await g.set_content(H); await g.evaluate('document.fonts.ready'); await g.wait_for_timeout(300)
        assert await g.evaluate('document.documentElement.scrollHeight')<=1350,'too tall'
        await g.screenshot(path=sys.argv[2]); await b.close()
asyncio.run(draw())
hi=0 if P[0]['avg']>=P[1]['avg'] else 1; slug='-v-'.join('-'.join(filter(None,(K(w) for w in re.split(r'[^\w]+',x)))) for x in n)+'-prediction'
a=f"🎯 {n[0]} v {n[1]}\n\nAbout {T:%H:%M}{' on '+tv if tv else ''}. {n[hi]} averages {P[hi]['avg']:.2f} this year to {P[1-hi]['avg']:.2f}."+(f"\n\nToday’s free tip: {tip} ({ch}%)" if tip else '')+"\n\n18+ BeGambleAware.org\n#WorldDartsChampionship #Darts" if 'World Darts' in m['event'] else ''
if not a: a=f"🎯 {n[0]} v {n[1]}\n\nAbout {T:%H:%M}{' on '+tv if tv else ''}. {n[hi]} averages {P[hi]['avg']:.2f} this year to {P[1-hi]['avg']:.2f}."+(f"\n\nToday’s free tip: {tip} ({ch}%)" if tip else '')+"\n\n18+ BeGambleAware.org\n#Darts"
print(json.dumps({'tweet':a,'len':len(a)+a.count('🎯'),'reply':f'Stats, past results and tips for {n[0]} v {n[1]}: {S}/darts/{slug}','url':f'{S}/darts/{slug}','start':T.isoformat(),'alt':f'{n[0]} v {n[1]}: darts stats side by side'},ensure_ascii=False))
