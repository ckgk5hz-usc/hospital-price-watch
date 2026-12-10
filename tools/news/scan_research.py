#!/usr/bin/env python3
"""List possible new papers by Glenn Melnick that the site's research and brief lists do not have yet.

Mechanical pulls from two public indexes: PubMed (NCBI E-utilities, author "Melnick G" with a USC affiliation) and Crossref (works with an author
named G... Melnick). Output goes to data/research_candidates.json for the weekly review issue. Nothing is published: a
confirmed paper is added to RESEARCH in tools/content.py by hand. Links in data/review_dismissed.json are skipped. Stdlib only."""
import datetime as dt, json, os, re, sys, urllib.parse, urllib.request

ROOT = os.getcwd()
sys.path.insert(0, os.path.join(ROOT, 'tools'))
OUT = os.path.join(ROOT, 'data', 'research_candidates.json')
UA = {'User-Agent': 'hospital-price-watch research scan (stdlib urllib)'}
norm = lambda t: re.sub(r'\W+', ' ', (t or '').lower()).strip()
SINCE = (dt.date.today() - dt.timedelta(days=730)).isoformat()


def get(url):
    return json.load(urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=30))


def pubmed():
    q = urllib.parse.urlencode({'db': 'pubmed', 'term': 'Melnick G[au] AND ("Southern California"[ad] OR "USC"[ad])', 'retmode': 'json', 'retmax': 40, 'sort': 'pub_date',
                                'datetype': 'pdat', 'mindate': SINCE.replace('-', '/'), 'maxdate': '3000'})
    ids = get('https://eutils.ncbi.nlm.nih.gov/entrez/eutils/esearch.fcgi?' + q)['esearchresult']['idlist']
    if not ids:
        return []
    s = get('https://eutils.ncbi.nlm.nih.gov/entrez/eutils/esummary.fcgi?db=pubmed&retmode=json&id=' + ','.join(ids))['result']
    out = []
    for i in ids:
        r = s[i]
        doi = next((a['value'] for a in r.get('articleids', []) if a['idtype'] == 'doi'), None)
        out.append({'title': r['title'].rstrip('.'), 'by': ', '.join(a['name'] for a in r.get('authors', [])[:6]), 'venue': r.get('fulljournalname') or r.get('source'),
                    'date': r.get('sortpubdate', '')[:10].replace('/', '-'), 'url': 'https://doi.org/' + doi if doi else 'https://pubmed.ncbi.nlm.nih.gov/%s/' % i, 'index': 'PubMed'})
    return out


def crossref():
    q = urllib.parse.urlencode({'query.author': 'Glenn Melnick', 'filter': 'from-pub-date:' + SINCE, 'rows': 40})
    out = []
    for w in get('https://api.crossref.org/works?' + q)['message']['items']:
        au = w.get('author') or []
        if not any((a.get('family') or '').lower() == 'melnick' and (a.get('given') or '').upper().startswith('G') for a in au):
            continue
        d = (w.get('published') or w.get('issued') or {}).get('date-parts', [[None]])[0]
        out.append({'title': (w.get('title') or [''])[0], 'by': ', '.join('%s %s' % (a.get('given', ''), a.get('family', '')) for a in au[:6]),
                    'venue': (w.get('container-title') or [''])[0], 'date': '-'.join('%02d' % x if i else str(x) for i, x in enumerate(d) if x) if d and d[0] else '',
                    'url': 'https://doi.org/' + w['DOI'], 'index': 'Crossref'})
    return out


def main():
    from content import RESEARCH, BRIEFS
    have = {norm(x['title']) for x in RESEARCH + BRIEFS}
    urls = {x['url'] for x in RESEARCH + BRIEFS}
    try:
        dis = {i['url'] for i in json.load(open(os.path.join(ROOT, 'data', 'review_dismissed.json')))['items']}
    except Exception:
        dis = set()
    found, health, seen = [], [], set()
    for name, fn in (('PubMed', pubmed), ('Crossref', crossref)):
        try:
            rows = fn()
            health.append({'index': name, 'ok': True, 'items': len(rows)})
        except Exception as e:
            health.append({'index': name, 'ok': False, 'error': str(e)[:100]}); continue
        for r in rows:
            k = norm(r['title'])
            if not k or k in have or k in seen or r['url'] in urls or r['url'] in dis:
                continue
            seen.add(k); found.append(r)
    found.sort(key=lambda r: r['date'], reverse=True)
    json.dump({'generated': dt.datetime.now(dt.timezone.utc).isoformat(timespec='seconds'), 'indexes': health, 'candidates': found},
              open(OUT, 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
    print('research candidates:', len(found), file=sys.stderr)
    if not any(h['ok'] for h in health):
        sys.exit('both research indexes failed')


if __name__ == '__main__':
    main()
