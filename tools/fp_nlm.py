#!/usr/bin/env python3
"""FootyProfit National League match sheets, one per match, after line-ups are out.
Usage: python3 fp_nlm.py YYYY-MM-DD HH:MM outdir -> outdir/<slug>.jpg for every match with BOTH confirmed line-ups, prints JSON.
Line-ups: BBC Sport. Stats and the three free picks: the public (signed-out) FootyProfit match page. Never members' picks."""
import sys, re, html, json, asyncio, subprocess, math, os, unicodedata, datetime
from concurrent.futures import ThreadPoolExecutor
S='https://footyprofit.co.uk'; E=lambda x: html.escape(str(x))
def get(u): return subprocess.run(['curl','-s','-L','-m','40','-A','Mozilla/5.0',u],capture_output=True,text=True).stdout
def pipe(t):
    t=re.sub(r'<(script|style)\b.*?</\1>','',t,flags=re.S); return re.sub(r'[\s|]*\|[\s|]*','|',html.unescape(re.sub(r'<[^>]+>','|',t)))
def init(u):
    m=re.search(r'window\.__INITIAL_DATA__="(.*?)";</script>',get(u),re.S); return json.loads(json.loads('"'+m.group(1)+'"')) if m else {}
def walk(o,f):
    if isinstance(o,dict):
        f(o)
        for v in o.values(): walk(v,f)
    elif isinstance(o,list):
        for v in o: walk(v,f)
N=lambda s: re.sub(r'[^a-z ]','',unicodedata.normalize('NFKD',s.replace('-',' ')).encode('ascii','ignore').decode().lower()).strip()
def key(s): return ' '.join(w for w in N(s).split() if w not in ('fc','afc','town','united','city','harriers','rovers','athletic','the'))
def lineups(d):
    ev={}
    def f(o):
        if (o.get('tournament') or {}).get('name')=='National League' and o.get('onwardJourneyLink') and o.get('home'): ev[key(o['home']['fullName'])]=('https://www.bbc.co.uk'+o['onwardJourneyLink'],key(o['away']['fullName']))
    walk(init('https://www.bbc.co.uk/sport/football/scores-fixtures/'+d),f); return ev
def teams(u):
    T=[]
    def f(o):
        p=o.get('players')
        if isinstance(p,dict) and len(p.get('starters') or [])==11:
            fm=o.get('formation'); fm=fm if isinstance(fm,str) else (fm or {}).get('value') if isinstance(fm,dict) else ''
            T.append({'form':fm if isinstance(fm,str) else '','name':p['starters'][0].get('teamName',''),'xi':[{'no':x.get('shirtNumber'),'first':x['name'].get('first') or '','last':x['name'].get('last') or '','shirt':x['name'].get('shirt') or '','cap':x.get('isCaptain'),'pos':{'Goalkeeper':'GK','Defender':'DEF','Midfielder':'MID','Striker':'FWD','Forward':'FWD'}.get(x.get('position'),'')} for x in p['starters']]})
    walk(init(u),f); o={}
    for t in T: o.setdefault(key(t['name']),t)
    return o
def ptables(raw):
    o=[]
    for tb in re.findall(r'<table\b.*?</table>',raw,re.S):
        c=lambda s: html.unescape(re.sub(r'<[^>]+>',' ',s)).strip()
        hd=[c(x) for x in re.findall(r'<th\b[^>]*>(.*?)</th>',tb,re.S)]; hd=[re.sub(r'\W','',x) for x in hd]
        if 'Player' not in hd or 'SoT' not in hd: continue
        rows={}
        for r in re.findall(r'<tr\b.*?</tr>',tb,re.S):
            cells=re.findall(r'<t[dh]\b[^>]*>(.*?)</t[dh]>',r,re.S)
            if len(cells)!=len(hd): continue
            v=dict(zip(hd,[re.sub(r'\s+',' ',c(x)) for x in cells]))
            nm=re.sub(r'\s+(GK|DEF|MID|FWD)$','',v['Player'])
            if nm!='Player': rows[N(nm)]=v
        o.append(rows)
    return o
def find(p,rows):
    la=N(p['last']).split(); sh=N(p['shirt']); fi=N(p['first'])[:1]; hit=[]
    for n,v in rows.items():
        w=n.split()
        if (la and la[-1]==w[-1]) or (sh and sh.split()[-1]==w[-1]): hit.append((n,v))
    h=[x for x in hit if x[0][:1]==fi]; return h[0][1] if len(h)==1 else None
def one(u,ko,ev):
    raw=get(S+u); t=pipe(raw); m=re.search(r'National League\|, \w+ \d+ \w+, (\d\d:\d\d) UK\|(.+?) v (.+?) prediction\|',t)
    if not m: return {'url':u,'skip':'page not read'}
    if m.group(1)!=ko: return None
    h,a=m.group(2),m.group(3); r={'url':u,'home':h,'away':a}
    q=t.replace('|',' '); b=re.search(r'Bet builder for this match (.*?)(?:🔒|All \d+ picks together|How many goals\?)',q)
    r['legs']=[(int(p),n.strip()) for p,n in re.findall(r'(\d{1,2})% ((?:Over|Under|Both|No |'+re.escape(h)+'|'+re.escape(a)+r')[^%]*?) Wins if',b.group(1))][:3] if b else []
    if len(r['legs'])<2: r['skip']='no free picks'; return r
    e=ev.get(key(h)); 
    if not e or e[1]!=key(a): r['skip']='match not found on BBC'; return r
    T=teams(e[0])
    if key(h) not in T or key(a) not in T: r['skip']='line-ups not out yet'; return r
    r['T']=[T[key(h)],T[key(a)]]; P=ptables(raw); P+=[{}]*(2-len(P))
    for i in (0,1):
        for x in r['T'][i]['xi']: x['s']=find(x,P[i])
    r['upto']=re.findall(r'player stats\|[^|]*so far · (\d+) games?, all competitions · up to ([^|]+?)\|',t)[:2]
    w=re.search(r'splits the ninety minutes (\d+)% home win, (\d+)% draw and (\d+)% away win',q); r['win']=[int(x) for x in w.groups()] if w else None
    g=lambda p: (re.search(p,q) or [None,None])[1]
    r['mk']=[(l,v) for l,v in [('Over 1.5 goals',g(r'Over 1\.5 goals comes in (\d+)%')),('Over 2.5 goals',g(r'Over 2\.5 goals is (\d+)%')),('Both teams to score',g(r'Both teams to score is (\d+)%')),('Goal before half time',g(r'A goal before half time is (\d+)%')),('Over 8.5 corners',g(r'corners here: over 8\.5 is (\d+)%')),('Over 9.5 corners',g(r'over 9\.5 is (\d+)% and over 10\.5')),('Over 2.5 cards',g(r'over 2\.5 cards is (\d+)%')),('Over 3.5 cards',g(r'over 3\.5 is (\d+)% and over 4\.5'))] if v]
    r['ex']=[(l,v) for l,v in [('goals',g(r'model expects ([\d.]+) goals in total')),('corners',g(r'model expects ([\d.]+) corners')),('cards',g(r'model expects ([\d.]+) cards')),('shots',g(r'model expects ([\d.]+) shots'))] if v]
    pos=re.search(r'League positions\|(.*?)National League \d\d/\d\d',t,re.S); r['pos']=[]
    if pos: r['pos']=re.findall(r'\|(\d+(?:st|nd|rd|th))\|(\d+ pts)','|'+pos.group(1))[:2]
    c=re.search(r'Season stats compared\|(.*?)\|Player stats\|',t,re.S); r['cmp']=re.findall(r'(?<=\|)([\d.]+%?)\|([A-Z][^|]*)\|([\d.]+%?)(?=\|)','|'+c.group(1)+'|')[:10] if c else []
    f=re.search(r'Recent form, rest and cards\|(.*?)\|🔒',t,re.S); F=re.findall(r'\|(Over 1\.5 goals|Over 2\.5 goals|Both teams scored|They scored|They won)\|(\d+ of \d+)\|(\d+ of \d+)','|'+f.group(1)) if f else []
    r['rec']=[(F[i][0],F[i][1],F[i][2],F[i+5][1],F[i+5][2]) for i in range(5)] if len(F)==10 else []
    rf=re.search(r'\|Referee\|([^|]+)\|',t); r['ref']=rf.group(1).strip() if rf and 'confirm' not in rf.group(1).lower() else ''
    p=math.prod(l[0]/100 for l in r['legs']); r['all']=round(p*100); r['fair']=f'{1/p:.2f}'; r['slug']=u.strip('/'); return r
CO=[('Apps','Games'),('G','Goals'),('A','Assists'),('Sh','Shots'),('SoT','On target'),('Fls','Fouls'),('Fld','Fouled'),('YC','Yellows')]
def ptab(r,i):
    T=r['T'][i]; none=not any(x['s'] for x in T['xi']); n=[r['home'],r['away']][i]; rows=''
    for x in T['xi']:
        s=x['s']; sh=x['shirt'] or x['last']; nm=sh if ' ' in sh and x['first'] and N(sh).split()[0] in N(x['first']).split() else (x['first'][:1]+'. ' if x['first'] else '')+sh
        rows+=f'<tr><td class="no">{E(x["no"] or "")}</td><td class="nm">{E(nm)}{" (c)" if x["cap"] else ""}</td>'+(''.join(f'<td>{E(re.sub(chr(32)+".*","",s.get(k,"·")).replace("·","0"))}</td>' for k,_ in CO) if s else '<td colspan="8" class="nd">'+('' if none else 'No recent player stats')+'</td>')+'</tr>'
    u=f'Player totals from {r["upto"][i][0]} matches, up to {r["upto"][i][1]}' if len(r['upto'])==2 else 'Player totals this season'
    if none: u='We don’t have player stats for this team yet'
    return f'<section><h2>{E(n)} <small>{E(T["form"])}</small></h2><table class="p"><tr><th></th><th class="nm">Confirmed team</th>'+''.join(f'<th>{"" if none else l}</th>' for _,l in CO)+f'</tr>{rows}</table><p class="u">{E(u)}</p></section>'
def render(r,d,ko):
    dd=datetime.date.fromisoformat(d); h,a=E(r['home']),E(r['away']); pos=r['pos'] if len(r['pos'])==2 else [('',''),('','')]
    low=('conceded','Failed','Cards'); cmp=''
    for x,l,y in r['cmp']:
        fx,fy=float(x.strip('%')),float(y.strip('%')); b=0 if fx==fy else (1 if (fx>fy)!=any(z in l for z in low) else 2)
        cmp+=f'<tr><td class="{"g" if b==1 else ""}">{E(x)}</td><th>{E(l)}</th><td class="{"g" if b==2 else ""}">{E(y)}</td></tr>'
    rec=''.join(f'<tr><td>{E(x[1])}</td><td>{E(x[2])}</td><th>{E(x[0])}</th><td>{E(x[3])}</td><td>{E(x[4])}</td></tr>' for x in r['rec'])
    w=r['win']; bar=f'<div class="w"><div style="flex:{w[0]};background:#0b7a43">{w[0]}%</div><div style="flex:{w[1]};background:#4a5c73">{w[1]}%</div><div style="flex:{w[2]};background:#2f6fb5">{w[2]}%</div></div><div class="wl"><span>{h} win</span><span>Draw</span><span>{a} win</span></div>' if w else ''
    return f'''<!doctype html><meta charset="utf-8"><style>*{{box-sizing:border-box;margin:0}}body{{width:1200px;background:#0f2038;color:#fff;font-family:"Fira Sans","DejaVu Sans",sans-serif;padding:26px 32px 0}}
.h{{display:flex;align-items:flex-start}}h1{{font-size:37px;line-height:1.12;max-width:850px}}.h p{{font-size:19px;color:#c9d6e6;margin-top:5px}}.br{{margin-left:auto;text-align:right;font-size:28px;font-weight:800;white-space:nowrap}}.br i{{font-style:normal;color:#3dbb68}}.br small{{display:block;font-size:15px;font-weight:400;color:#c9d6e6}}
.w{{display:flex;height:44px;border-radius:6px;overflow:hidden;margin-top:18px;font-weight:800;font-size:21px}}.w div{{display:flex;align-items:center;justify-content:center;min-width:60px}}.wl{{display:flex;justify-content:space-between;font-size:16px;color:#c9d6e6;margin:5px 2px 0}}
.g2{{display:grid;grid-template-columns:1fr 1fr;gap:30px;margin-top:20px}}h2{{font-size:23px;margin-bottom:7px}}h2 small{{font-weight:400;font-size:16px;color:#c9d6e6}}
.k{{background:#0b7a43;border-radius:8px;padding:15px 20px;margin-top:20px;display:grid;grid-template-columns:1fr 1fr 1fr 150px;gap:22px;align-items:center}}.k div b{{font-size:29px;display:block;line-height:1.1}}.k div{{font-size:19px;line-height:1.25}}.k .t{{border-left:1px solid #ffffff66;padding-left:18px}}
table{{width:100%;border-collapse:collapse;font-size:17px}}td,th{{padding:5px 3px;border-top:1px solid #2c4260;text-align:center;font-weight:400}}th{{color:#c9d6e6}}td{{font-weight:700}}.g{{color:#5fd98a}}.c th{{width:52%}}.c5 th{{width:32%}}.c5 tr:first-child th{{width:auto;font-size:14px}}
.p{{font-size:16px}}.p td{{padding:5px 1px}}.p tr:first-child th{{font-size:12px;border:0;padding:0 1px 4px;vertical-align:bottom}}.p .nm{{text-align:left;font-weight:700;white-space:nowrap;padding-left:7px;font-size:16px}}.p tr:first-child .nm{{font-size:12px;font-weight:400}}.p .no{{color:#8fa5bf;font-weight:400;width:26px}}.p .nd{{font-weight:400;color:#8fa5bf;font-size:14px}}.u{{font-size:14px;color:#c9d6e6;margin-top:6px}}
.m{{display:grid;grid-template-columns:repeat(4,1fr);gap:0 26px;font-size:17px}}.m div{{display:flex;justify-content:space-between;border-top:1px solid #2c4260;padding:7px 0}}.x{{font-size:17px;color:#c9d6e6;margin-bottom:8px}}
.f{{background:#0b7a43;margin:20px -32px 0;padding:14px 32px;display:flex;align-items:center;font-size:24px;font-weight:800}}.f small{{margin-left:auto;font-size:14px;font-weight:400;text-align:right;line-height:1.4}}</style>
<div class="h"><div><h1>{h} v {a}</h1><p>National League, {dd:%A} {dd.day} {dd:%B}, {ko} kick-off{". Referee: "+E(r["ref"]) if r["ref"] else ""}</p></div><div class="br">Footy <i>Profit</i><small>@footyprofitstat</small></div></div>{bar}
<div class="k">{"".join(f"<div><b>{p}%</b>{E(n)}</div>" for p,n in r["legs"])}<div class="t">All land<b>{r["all"]}%</b>fair odds {r["fair"]}</div></div>
<div class="g2">{ptab(r,0)}{ptab(r,1)}</div>
<div class="g2"><section><h2>League season</h2><table class="c"><tr><td>{E(pos[0][0])}<br>{E(pos[0][1])}</td><th>{h} | {a}</th><td>{E(pos[1][0])}<br>{E(pos[1][1])}</td></tr>{cmp}</table></section><section><h2>Recent form</h2><table class="c5"><tr><th>{h}<br>last 5</th><th>Last 10</th><th></th><th>{a}<br>last 5</th><th>Last 10</th></tr>{rec}</table></section></div>
<div style="margin-top:20px"><h2>Match chances</h2><p class="x">{E("We expect about "+", ".join(v+" "+l for l,v in r["ex"])+".") if r["ex"] else ""}</p><div class="m">{"".join(f"<div><span>{l}</span><b>{v}%</b></div>" for l,v in r["mk"])}</div></div>
<div class="f">footyprofit.co.uk<small>Our own estimates and fair odds, not bookmaker prices. Picks treated as independent.<br>Most bet builders lose. 18+ BeGambleAware.org</small></div>'''
async def shoot(R,d,ko,out):
    from playwright.async_api import async_playwright
    async with async_playwright() as p:
        b=await p.chromium.launch(); g=await b.new_page(viewport={'width':1200,'height':800},device_scale_factor=2.5)
        for r in R:
            await g.set_content(render(r,d,ko)); await g.wait_for_timeout(200); await g.screenshot(path=f'{out}/{r["slug"]}.jpg',type='jpeg',quality=88,full_page=True)
        await b.close()
def main():
    d,ko,out=sys.argv[1:4]; os.makedirs(out,exist_ok=True); us=sorted(set(re.findall(r'/[a-z0-9-]+-prediction-'+d,get(S+'/national-league-predictions')))); ev=lineups(d)
    with ThreadPoolExecutor(3) as x: R=[r for r in x.map(lambda u:one(u,ko,ev),us) if r]
    ok=[r for r in R if not r.get('skip')]
    if ok: asyncio.run(shoot(ok,d,ko,out))
    print(json.dumps([{'match':f'{r.get("home")} v {r.get("away")}','skip':r['skip'],'url':r['url']} if r.get('skip') else {'match':f'{r["home"]} v {r["away"]}','url':S+r['url'],'file':f'{out}/{r["slug"]}.jpg','bytes':os.path.getsize(f'{out}/{r["slug"]}.jpg'),'picks':r['legs'],'all':r['all'],'fair':r['fair'],'players_with_stats':[sum(1 for z in t['xi'] if z['s']) for t in r['T']],'rows':[len(r['cmp']),len(r['rec']),len(r['mk'])]} for r in R],ensure_ascii=False,indent=1))
main()
