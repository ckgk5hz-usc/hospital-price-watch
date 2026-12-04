"""Preview images for the home page's Latest rail. Mechanical: for each linked story, brief or interview, reads the
publisher's own preview image (the page's og:image or twitter:image tag) and records its address. Images are not copied
here: the page shows them from the publisher, as a link preview does. Pages without one get a publisher tile instead.

Writes data/media_images.json  {url: {"img": address or null, "checked": date}}. Only new links are fetched; a link
that had no image is retried after 14 days. Stdlib only. Run from the repo root."""
import datetime, html, json, os, re, sys, urllib.request

ROOT = os.getcwd()
sys.path.insert(0, os.path.join(ROOT, 'tools'))
OUT = os.path.join(ROOT, 'data', 'media_images.json')
TODAY = datetime.date.today().isoformat()
UA = {'User-Agent': 'Mozilla/5.0 (compatible; hospital-price-watch link preview)', 'Accept': 'text/html'}
PAT = [r'<meta[^>]+property=["\']og:image(?::secure_url)?["\'][^>]+content=["\']([^"\']+)',
       r'<meta[^>]+content=["\']([^"\']+)["\'][^>]+property=["\']og:image["\']',
       r'<meta[^>]+name=["\']twitter:image(?::src)?["\'][^>]+content=["\']([^"\']+)',
       r'<meta[^>]+content=["\']([^"\']+)["\'][^>]+name=["\']twitter:image["\']']


def links():
    from content import BRIEFS, RESEARCH
    urls = [x['url'] for x in BRIEFS + RESEARCH]
    urls += [e['url'] for e in json.load(open(os.path.join(ROOT, 'data', 'events.json')))['items']]
    allnews = json.load(open(os.path.join(ROOT, 'data', 'news.json')))['items']
    news = []
    for sc in ('california', 'national', 'state'):   # every scope the Latest rail shows
        news += sorted([n for n in allnews if n.get('place') == sc], key=lambda n: n.get('date') or '', reverse=True)[:8]
    return list(dict.fromkeys(urls + [n['url'] for n in news]))


def image(url):
    req = urllib.request.Request(url.split('#')[0], headers=UA)
    page = urllib.request.urlopen(req, timeout=20).read(400000).decode('utf-8', 'ignore')
    for p in PAT:
        m = re.search(p, page, re.I)
        if m:
            src = html.unescape(m.group(1)).strip()
            if src.startswith('//'):
                src = 'https:' + src
            if src.startswith('https://') and not re.search(r'logo|favicon|default|placeholder', src, re.I):
                return src
    return None


def main():
    have = json.load(open(OUT)) if os.path.exists(OUT) else {}
    keep = links()
    n = 0
    for u in keep:
        old = have.get(u)
        if old and (old['img'] or (datetime.date.fromisoformat(old['checked']) > datetime.date.today() - datetime.timedelta(days=14))):
            continue
        try:
            img = image(u)
        except Exception as e:   # blocked or down: try again next run
            print('skip %s: %s' % (u[:70], str(e)[:60]))
            continue
        have[u] = {'img': img, 'checked': TODAY}
        n += 1
    have = {u: have[u] for u in keep if u in have}   # drop links no longer shown
    json.dump(have, open(OUT, 'w'), indent=0, sort_keys=True)
    print('media images: %d checked, %d of %d links have an image' % (n, sum(1 for v in have.values() if v['img']), len(keep)))


if __name__ == '__main__':
    main()
