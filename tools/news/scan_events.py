#!/usr/bin/env python3
"""List possible public appearances (interviews, quotes, talks, op-eds) by Glenn Melnick or the Center.

Scans USC Schaeffer and USC Price feeds, and Google News searches for his name. Output goes to data/events_candidates.json
for a human to review; tools/review_queue.py puts it in the weekly review issue. Nothing here is published: a confirmed entry
is opened, checked and copied into data/events.json by hand. A link listed in data/review_dismissed.json is never listed
again. Stdlib only."""
import json, os, re, sys, urllib.parse, datetime as dt
sys.path.insert(0, os.path.dirname(__file__))
from fetch_news import fetch, parse_feed, ROOT

GN = lambda q: 'https://news.google.com/rss/search?q=' + urllib.parse.quote(q) + '&hl=en-US&gl=US&ceid=US:en'
FEEDS = [('USC Schaeffer Center', 'https://schaeffer.usc.edu/feed/', r'melnick|improving health|Center for Health Financing'),
         ('USC Price School', 'https://priceschool.usc.edu/feed/', r'melnick|improving health|Center for Health Financing'),
         ('Google News', GN('"Glenn Melnick"'), r'.'),
         ('Google News', GN('Melnick USC hospital'), r'melnick'),
         ('Google News', GN('Melnick "health economist"'), r'melnick')]
OUT = os.path.join(ROOT, 'data', 'events_candidates.json')
norm = lambda t: re.sub(r'\W+', ' ', (t or '').lower()).strip()


def known():
    urls, titles = set(), set()
    for f, key in (('events.json', 'items'), ('review_dismissed.json', 'items')):
        try:
            for i in json.load(open(os.path.join(ROOT, 'data', f)))[key]:
                urls.add(i['url']); titles.add(norm(i.get('title')))
        except Exception:
            pass
    return urls, titles


def main():
    urls, titles = known()
    since = dt.datetime.now(dt.timezone.utc) - dt.timedelta(days=120)
    found, health, seen = [], [], set()
    for name, url, pat in FEEDS:
        try:
            items = parse_feed(fetch(url))
            health.append({'feed': url, 'ok': True, 'items': len(items)})
        except Exception as e:
            health.append({'feed': url, 'ok': False, 'error': str(e)[:100]}); continue
        for it in items:
            t = it['title']
            # Google News titles end in " - Publisher"; keep the publisher apart
            pub = name
            if name == 'Google News' and ' - ' in t:
                t, pub = t.rsplit(' - ', 1)
            k = norm(t)
            if it['url'] in urls or k in titles or k in seen or not re.search(pat, it['title'] + ' ' + it['summary'], re.I):
                continue
            if it['date'] and it['date'] < since:
                continue
            seen.add(k)
            found.append({'source': pub, 'via': name, 'title': t, 'url': it['url'],
                          'date': it['date'].date().isoformat() if it['date'] else None, 'snippet': it['summary']})
    found.sort(key=lambda x: x['date'] or '', reverse=True)
    with open(OUT, 'w', encoding='utf-8') as f:
        json.dump({'generated': dt.datetime.now(dt.timezone.utc).isoformat(timespec='seconds'), 'feeds': health, 'candidates': found}, f, indent=1, ensure_ascii=False)
    print('appearance candidates:', len(found), file=sys.stderr)
    if not any(h['ok'] for h in health):
        sys.exit('every appearance feed failed')


if __name__ == '__main__':
    main()
