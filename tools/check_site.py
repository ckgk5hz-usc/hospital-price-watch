#!/usr/bin/env python3
"""Sanity checks run on every push: data/*.json parses and has no Infinity/NaN tokens; internal links and assets in *.html resolve."""
import glob, json, os, re, sys
root = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
os.chdir(root)
bad = []
for p in glob.glob('data/*.json'):
    raw = open(p, encoding='utf-8').read()
    if re.search(r'(?<![A-Za-z"])-?(?:Infinity|NaN)(?![A-Za-z"])', raw):
        bad.append(f'{p}: contains Infinity/NaN token')
    try:
        json.loads(raw, parse_constant=lambda c: (_ for _ in ()).throw(ValueError(c)))
    except Exception as e:
        bad.append(f'{p}: invalid JSON ({e})')
for page in glob.glob('*.html'):
    h = open(page, encoding='utf-8').read()
    for m in re.finditer(r'(?:href|src)="([^"#?:]+)(?:[?#][^"]*)?"', h):
        t = m.group(1)
        if t.startswith(('http', 'mailto', '//', 'data')) or not t:
            continue
        if not os.path.exists(t):
            bad.append(f'{page}: broken internal reference {t}')
n = json.load(open('data/news.json'))
if not n.get('items'):
    bad.append('data/news.json has no items')
# news and research stay apart: every feed item sorted, nothing from a research group on the News page, no link on both pages,
# and the issue briefs page holds the Center's briefs only
sys.path.insert(0, 'tools'); sys.path.insert(0, 'tools/news')
import badges
from content import BRIEFS, RESEARCH
for i in n.get('items', []):
    if i.get('section') not in ('news', 'research'):
        bad.append(f'data/news.json: not sorted into news or research (run tools/news/sort_items.py): {i["url"]}')
    elif i['section'] != badges.section(i):
        bad.append(f'data/news.json: sorted as {i["section"]} but the rule says {badges.section(i)}: {i["url"]}')
def links(page, start, end=None):
    h = open(page, encoding='utf-8').read().split(start, 1)[-1]
    return set(re.findall(r'<h3><a href="([^"]+)"', h.split(end, 1)[0] if end else h))
on_news, on_research = links('news.html', 'id="news-feed"', '<!--/feed-->'), links('research.html', 'id="center"')
for u in sorted(on_news & on_research):
    bad.append(f'on both the News and Research pages: {u}')
for i in n.get('items', []):
    if i.get('source') in badges.RESEARCH_SOURCES and i['url'] in on_news:
        bad.append(f'news.html lists a research group\'s item: {i["url"]}')
for b in BRIEFS:
    if 'Melnick' not in b.get('by', '') and 'USC Center' not in b.get('by', ''):
        bad.append(f'issue briefs are the Center\'s only; move to RESEARCH: {b["title"]}')
dup = {r['url'] for r in RESEARCH} & {b['url'] for b in BRIEFS}
for u in dup:
    bad.append(f'listed as both research and an issue brief: {u}')
print('\n'.join(bad) if bad else 'site checks passed')
sys.exit(1 if bad else 0)
