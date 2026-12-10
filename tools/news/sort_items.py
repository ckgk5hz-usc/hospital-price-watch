#!/usr/bin/env python3
"""The sorting step, run after the feeds are fetched (and safe to run any time). Re-sorts every item in data/news.json with the
rule in badges.py, so a rule change applies to the whole feed, not just new items:

  - section: news or research; sponsored posts are dropped
  - type: News / Commentary, or Peer-reviewed / Analysis / Commentary / Government
  - duplicates: one item per link (tracking parameters ignored) and per headline
  - an item already on the site elsewhere is left out of the feed: a Melnick interview (data/events.json), a Center brief or a
    listed study (tools/content.py), or a hand-picked report (data/external_briefs.json)

Writes the counts into news.json ("sections") and, inside GitHub Actions, a summary table into the run page. Stdlib only."""
import json, os, re, sys
from urllib.parse import urlsplit, urlunsplit, parse_qsl, urlencode

ROOT = os.getcwd()
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'tools'))
import badges

TRACK = re.compile(r'^(utm_|af$|ref$|cmpid|mc_|fbclid|gclid|oc$)', re.I)
norm_t = lambda t: re.sub(r'\W+', ' ', re.sub(r'^STAT\+:\s*', '', t or '').lower()).strip()


def norm_u(u):
    p = urlsplit((u or '').strip())
    q = urlencode([(k, v) for k, v in parse_qsl(p.query) if not TRACK.match(k)])
    return urlunsplit((p.scheme.lower(), p.netloc.lower().replace('www.', ''), p.path.rstrip('/'), q, ''))


def elsewhere():
    from content import BRIEFS, RESEARCH
    urls = {norm_u(x['url']) for x in BRIEFS + RESEARCH}
    titles = {norm_t(x['title']) for x in BRIEFS + RESEARCH}
    for f in ('events.json', 'external_briefs.json'):
        try:
            for x in json.load(open(os.path.join(ROOT, 'data', f)))['items']:
                urls.add(norm_u(x['url'])); titles.add(norm_t(x['title']))
        except FileNotFoundError:
            pass
    return urls, titles


def main():
    p = os.path.join(ROOT, 'data', 'news.json')
    d = json.load(open(p))
    on_site_u, on_site_t = elsewhere()
    keep, seen_u, seen_t = [], set(), set()
    dropped = {'sponsored': 0, 'duplicate': 0, 'listed elsewhere on the site': 0}
    for i in sorted(d['items'], key=lambda x: x.get('date') or '', reverse=True):   # newest copy wins
        sec = badges.section(i)
        u, t = norm_u(i['url']), norm_t(i['title'])
        if sec == 'drop':
            dropped['sponsored'] += 1; continue
        if u in seen_u or t in seen_t:
            dropped['duplicate'] += 1; continue
        if u in on_site_u or t in on_site_t:
            dropped['listed elsewhere on the site'] += 1; continue
        seen_u.add(u); seen_t.add(t)
        i['section'] = sec
        i['type'] = badges.kind(i)
        keep.append(i)
    d['items'] = keep
    cnt = {}
    for i in keep:
        k = (i['section'], i['type'])
        cnt[k] = cnt.get(k, 0) + 1
    d['sections'] = {s: sum(n for (a, _), n in cnt.items() if a == s) for s in ('news', 'research')}
    json.dump(d, open(p, 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
    lines = ['### Sorted the feed', '', '| Section | Type | Items |', '|---|---|---|'] + [
        '| %s | %s | %d |' % (s.capitalize(), t, n) for (s, t), n in sorted(cnt.items())] + [
        '', 'Left out: ' + ', '.join('%d %s' % (n, k) for k, n in dropped.items()) + '.']
    print('\n'.join(lines))
    if os.environ.get('GITHUB_STEP_SUMMARY'):
        open(os.environ['GITHUB_STEP_SUMMARY'], 'a').write('\n'.join(lines) + '\n')


if __name__ == '__main__':
    main()
