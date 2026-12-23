"""Checks news.json before it is pushed. Prints OK, or every problem found."""
import json, re, sys
from datetime import datetime
from zoneinfo import ZoneInfo
bad = []
try: d = json.load(open('news.json', encoding='utf-8'))
except Exception as e: sys.exit(f'PROBLEM: news.json is not valid JSON: {e}')
now = datetime.now(ZoneInfo('Europe/London')).replace(tzinfo=None)
def at(w, s):
    try:
        if datetime.strptime(s, '%Y-%m-%d %H:%M') > now: bad.append(f'{w}: time is in the future')
    except Exception: bad.append(f'{w}: "at" must look like 2026-12-23 17:15')
def txt(w, s, n, need=False):
    if not isinstance(s, str): bad.append(f'{w}: must be text'); return
    if need and not s.strip(): bad.append(f'{w}: is empty')
    if len(s) > n: bad.append(f'{w}: {len(s)} characters, limit {n}')
    if re.search(r'[<>]|&\w+;', s): bad.append(f'{w}: plain text only, no HTML')
    for q in re.findall(r'“([^”]*)”', s):
        if len(q.split()) >= 15: bad.append(f'{w}: quote is 15 words or more')
def src(w, l):
    if not l: bad.append(f'{w}: needs a source')
    for x in l or []:
        if len(x) != 2 or not re.match(r'^https://[a-z0-9.-]+\.[a-z]{2,}(/[^\s"\'<>]*)?$', x[1], re.I): bad.append(f'{w}: bad source {x}')
for k, m in d.get('matches', {}).items():
    if not re.match(r'^\d{4}-\d{2}-\d{2}-[a-z0-9-]+-v-[a-z0-9-]+$', k): bad.append(f'{k}: bad match key')
    at(k, m.get('at')); src(k, m.get('src')); txt(k + ' comp', m.get('comp', ''), 60, True); txt(k + ' note', m.get('note', ''), 500)
    for s in ('home', 'away'):
        c = m.get(s, {}); txt(f'{k} {s} team', c.get('team', ''), 60, True); txt(f'{k} {s} say', c.get('say', ''), 500); seen = set()
        for z in ('out', 'doubt'):
            for p in c.get(z, []):
                if len(p) != 2: bad.append(f'{k} {s}: each player needs a name and a reason'); continue
                txt(f'{k} {p[0]}', p[0], 60, True); txt(f'{k} {p[0]} reason', p[1], 80)
                if p[0] in seen: bad.append(f'{k}: {p[0]} is listed twice')
                seen.add(p[0])
slugs = set()
for a in d.get('articles', []):
    w = a.get('slug', '?')
    if not re.match(r'^[a-z0-9-]{5,90}$', w) or w in slugs: bad.append(f'{w}: bad or repeated slug')
    slugs.add(w); at(w, a.get('at')); src(w, a.get('src')); txt(w + ' title', a.get('title', ''), 70, True); txt(w + ' desc', a.get('desc', ''), 155, True)
    if len(a.get('body', [])) < 3: bad.append(f'{w}: too short')
    for b in a.get('body', []):
        if len(b) != 2 or b[0] not in ('p', 'h', 'm'): bad.append(f'{w}: bad block {b}')
        else: txt(w + ' body', b[1], 1500, True)
print('\n'.join('PROBLEM: ' + b for b in bad) if bad else f"OK: {len(d.get('matches', {}))} matches, {len(d.get('articles', []))} articles")
sys.exit(1 if bad else 0)
