#!/usr/bin/env python3
"""Builds darts.json for footyprofit.co.uk/darts-tips.php. Facts only (this file is public): never tips or chances.
Usage: python3 tools/fp_darts.py            (run in the repo folder; keeps everything already in darts.json and adds to it)
Reads: Sporting Life match previews (2026 average, 180s per leg, checkout %), PDC Europe (matches, times, sets, averages), The Stats Zone (averages in this event).
Match details that need reading by hand (180s, highest checkout, legs, first leg) go in each match's "x" (see README)."""
import re,html,json,subprocess,unicodedata,datetime,os,sys
from zoneinfo import ZoneInfo
def get(u): return subprocess.run(['curl','-s','-L','-m','40','-A','Mozilla/5.0',u],capture_output=True,text=True).stdout
def pipe(t):
    t=re.sub(r'<(script|style)\b.*?</\1>','',t,flags=re.S);t=re.sub(r'<[^>]+>','|',t);return re.sub(r'[\s|]*\|[\s|]*','|',html.unescape(t).replace('\xa0',' '))
def K(s): return re.sub(r'[^a-z]','',unicodedata.normalize('NFKD',s.replace('ø','o').replace('Ø','O')).encode('ascii','ignore').decode().lower())
F='darts.json'; J=json.load(open(F)) if os.path.exists(F) else {'players':{},'matches':[]}
J.setdefault('event',{}); P=J['players']; M={m['id']:m for m in J['matches']}
def previews():
    us=sorted(set(re.findall(r'https://www\.sportinglife\.com/darts/news/[^<"\s]*(?:prediction|tips)[^<"\s]*/\d+',get('https://www.sportinglife.com/sitemap-news.xml'))))+[u for u in sys.argv[1:] if u.startswith('http')]
    n=0
    for u in us:
        t=pipe(get(u))
        for m in re.finditer(r'\|(?:\(\d+\) )?([^|]{3,40}?) v (?:\(\d+\) )?([^|]{3,40}?)\|((?:[^|]*\|){1,14}?)[^|]*?Checkout %[^\d]*\(20\d\d\)[^\d]*([\d.]+)%? - ([\d.]+)%',t):
            av=re.search(r'average[^\d]*\(20\d\d\)[^\d]*([\d.]+) - ([\d.]+)',m.group(3)); o=re.search(r'180s per leg[^\d]*\(20\d\d\)[^\d]*([\d.]+) - ([\d.]+)',m.group(3))
            if not av or not o: continue
            for i in (1,2):
                a,b,c=float(av.group(i)),float(o.group(i)),float(m.group(3+i))
                if 60<a<115 and 0<=b<1 and 10<c<70: P.setdefault(K(m.group(i)),{}).update(n=m.group(i).strip(),avg=a,m180=b,co=c); n+=1
    return n
def pdceurope():
    t=get('https://www.pdc-europe.tv/darts-wm'); m=re.search(r'<script[^>]*id="__NUXT_DATA__"[^>]*>(.*?)</script>',t,re.S)
    if not m: return 0
    A=json.loads(m.group(1))
    def r(i,d=0):
        if not isinstance(i,int) or isinstance(i,bool) or i<0 or d>14: return None
        v=A[i]
        if isinstance(v,dict): return {k:r(x,d+1) for k,x in v.items()}
        if isinstance(v,list): return r(v[1],d+1) if len(v)==2 and v[0] in ('Reactive','ShallowReactive','Ref','ShallowRef') else ([r(x,d+1) for x in v] if not (v and isinstance(v[0],str)) else v)
        return v
    w=(r(0).get('data') or {}).get('content-wm-de') or {}; n=0
    best={'last16':7,'last8':9,'last4':11,'r1':5,'r2':5,'r3':7,'r4':7,'qf':9,'sf':11,'f':13,'final':13}; name={'last16':'Last 16','last8':'Quarter-final','last4':'Semi-final','r1':'First round','r2':'Second round','r3':'Third round','r4':'Last 16','qf':'Quarter-final','sf':'Semi-final','f':'Final','final':'Final'}
    for day in w.get('days') or []:
        for x in day.get('matches') or []:
            a,b=x.get('a') or {},x.get('b') or {}
            if not a.get('name') or not b.get('name') or not x.get('time'): continue
            s=datetime.datetime.fromisoformat(x['day']+'T'+x['time']).replace(tzinfo=ZoneInfo('Europe/Berlin')).astimezone(datetime.timezone.utc)
            q=M.setdefault('wm'+str(x['id']),{'id':'wm'+str(x['id'])}); rd=str(x['round']).lower()
            q.update(event='PDC World Darts Championship',start=s.strftime('%Y-%m-%dT%H:%M:00Z'),round=name.get(rd,x['round']),a=a['name'],b=b['name'],fmt='sets',best=best.get(rd,7),seeds=[a.get('seed'),b.get('seed')],nat=[a.get('country'),b.get('country')])
            if x.get('status')=='done' and x.get('setsA') is not None: q.update(status='done',score=[x['setsA'],x['setsB']],avg=[x.get('avgA'),x.get('avgB')])
            else: q.setdefault('status','up')
            n+=1
    return n
def event_form():
    t=pipe(get('https://www.thestatszone.com/2026-27-pdc-world-darts-championship-tournament-page-draw-fixtures-results-statistics-245912')); f={}
    for m in re.finditer(r'\|\(([\d.]+)\)\|([^|]+?) \d-\d ([^|]+)\|\(([\d.]+)\)',t[t.find('|Results|'):]):
        f.setdefault(K(m.group(2)),[]).append(float(m.group(1))); f.setdefault(K(m.group(3)),[]).append(float(m.group(4)))
    for k,v in f.items():
        if k in P: P[k]['form']=v
    return len(f)
print('player stats read:',previews(),'| matches:',pdceurope(),'| players with event averages:',event_form())
J['matches']=sorted(M.values(),key=lambda m:m['start']); J['updated']=datetime.datetime.now(datetime.timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')
json.dump(J,open(F,'w'),ensure_ascii=False,indent=1)
for m in J['matches']:
    miss=[n for n in (m['a'],m['b']) if K(n) not in P]
    print(m['id'],m['start'],m['round'],m['a'],'v',m['b'],m['status'],m.get('score',''),'| NEEDS x' if m['status']=='done' and 'x' not in m else '','| NO STATS: '+', '.join(miss) if miss else '')
