"""research.html, laid out as a library rather than a news list:

  From the Center      papers by Glenn Melnick and colleagues (RESEARCH entries naming him), as featured cards
  Reports we've read   other studies and reports the site cites, each opened and read (RESEARCH by others + data/external_briefs.json)
  The shelf            the research section of the daily feed (data/news.json, sorted by tools/news/sort_items.py): new work from
                       KFF, Health Affairs, CHCF, NASHP, Georgetown CHIR, Peterson-KFF, HCAI and others. Search, type, publisher,
                       theme and sort controls; 24 cards at a time (research.js)
Every card has a Cite button (copies a plain citation). The two curated lists download as BibTeX (data/downloads/research.bib),
and the shelf has an RSS feed (research.xml). The Center's issue briefs have their own page (briefs.html)."""
import datetime as dt, json, os, re, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), 'news'))
import badges, themes_page
from newsroom import mark

TYPE_CLASS = {'Peer-reviewed': 'peer', 'Analysis': 'analysis', 'Report': 'analysis', 'Commentary': 'comm', 'Government': 'gov'}


def first_sentence(t, n=240):
    t = re.sub(r'\s+', ' ', t or '').strip()
    m = re.match(r'(.{40,}?[.!?])(\s|$)', t)
    s = m.group(1) if m else t
    return s if len(s) <= n else s[:n].rsplit(' ', 1)[0] + '…'


def split_by(by):
    return (by.split('. ', 1) + [''])[:2] if '. ' in by else (by, '')


def cite(authors, title, venue, date, url):
    return '%s(%s). %s. %s%s' % (authors + ' ' if authors else '', date[:4], title.rstrip('.'), (venue + '. ') if venue else '', url)


def bib(items):
    out, seen = [], set()
    for r in items:
        a, v = r['_authors'], r['_venue']
        last = re.split(r'[ ,&]+', a.strip())[0] if a else re.sub(r'\W', '', v)[:12]
        key = re.sub(r'\W', '', (last + r['date'][:4] + (re.findall(r'[A-Za-z]{4,}', r['title']) or ['x'])[0]).lower())
        while key in seen: key += 'a'
        seen.add(key)
        kind = 'article' if badges.JOURNAL.search(r['url']) else 'misc'
        f = {'title': '{%s}' % r['title'], 'author': a.replace(', ', ' and ').replace(' & ', ' and '), ('journal' if kind == 'article' else 'howpublished'): v,
             'year': r['date'][:4], 'url': r['url']}
        doi = re.search(r'(10\.\d{4,}/[^\s?#]+)', r['url'])
        if doi: f['doi'] = doi.group(1)
        out.append('@%s{%s,\n%s\n}' % (kind, key, ',\n'.join('  %s = {%s}' % (k, v) for k, v in f.items() if v)))
    return '\n\n'.join(out) + '\n'


def build(root, H, head, header, tail, write, RESEARCH, BRIEFS):
    feed = json.load(open(os.path.join(root, 'data', 'news.json')))
    shelf = sorted([i for i in feed['items'] if i.get('section') == 'research'], key=lambda i: i['date'], reverse=True)
    ext = json.load(open(os.path.join(root, 'data', 'external_briefs.json')))['items']
    center, others = [], []
    for r in RESEARCH:
        a, v = split_by(r['by'])
        (center if 'Melnick' in r['by'] else others).append(dict(r, _authors=a, _venue=v))
    for e in ext:
        others.append(dict(e, by=e['authors'], place='ca', _authors=e['authors'], _venue=e['org']))
    center.sort(key=lambda r: r['date'], reverse=True); others.sort(key=lambda r: r['date'], reverse=True)
    rtype = lambda u: 'Peer-reviewed' if badges.JOURNAL.search(u) else 'Government' if badges.GOV.search(u) else 'Commentary' if badges.BLOG.search(u) else 'Report'

    def tagline(tg):
        return ''.join('<a class="st-t" style="--tc:%s" href="theme-%s.html">%s</a>' % (g[4], g[0], H(g[3] or g[1])) for g in tg[:2])

    def actions(url, citation):
        return ('<div class="rc-act"><a class="rc-read" href="%s" target="_blank" rel="noopener">Read</a>'
                '<button type="button" class="rc-cite" data-cite="%s">Cite</button></div>') % (H(url), H(citation))

    def curated(r, big=False):
        t = rtype(r['url'])
        place = {'ca': 'California', 'us': 'National'}.get(r.get('place'), '')
        finding = '<p class="rc-find">%s</p>' % H(first_sentence(r['summary'])) if r.get('summary') else ''
        return ('<article class="rc%s"><div class="rc-top"><span class="rc-type t-%s">%s</span>%s<span class="rc-date">%s</span></div>'
                '<h3><a href="%s" target="_blank" rel="noopener">%s</a></h3><p class="rc-venue">%s</p><p class="rc-by">%s</p>%s'
                '<div class="rc-foot"><div class="rc-tags">%s</div>%s</div></article>') % (
            ' big' if big else '', TYPE_CLASS[t], t, ('<span class="rc-place">%s</span>' % place) if place else '', H(r['datelabel']), H(r['url']), H(r['title']),
            H(r['_venue']), H(r['_authors']), finding, tagline(themes_page.read_tags(r)), actions(r['url'], cite(r['_authors'], r['title'], r['_venue'], r['date'], r['url'])))

    def shelf_card(i):
        t = badges.kind(i)
        tg = themes_page.news_tags(i)
        th = ' '.join(sorted({g[0] for g in tg})) or 'policy'
        d = dt.date.fromisoformat(i['date'])
        finding = '<p class="rc-find">%s</p>' % H(first_sentence(i['summary'])) if i.get('summary') else ''
        sk, sl = badges.scope(i)
        return ('<article class="rc" data-type="%s" data-pub="%s" data-themes="%s" data-date="%s" data-q="%s"><div class="rc-top"><span class="rc-type t-%s">%s</span>'
                '<span class="rc-place">%s</span><span class="rc-date">%s</span></div><p class="rc-pub">%s<span>%s</span></p>'
                '<h3><a href="%s" target="_blank" rel="noopener">%s</a></h3>%s<div class="rc-foot"><div class="rc-tags">%s</div>%s</div></article>') % (
            t.lower(), H(i['source']), th, i['date'], H((i['title'] + ' ' + i['source'] + ' ' + (i.get('summary') or '')).lower()), TYPE_CLASS[t], t, H(sl), d.strftime('%b %-d, %Y'),
            mark(H, i['source']), H(i['source']), H(i['url']), H(i['title']), finding, tagline(tg), actions(i['url'], cite('', i['title'], i['source'], i['date'], i['url'])))

    pubs, tc, thc = {}, {}, {}
    for i in shelf:
        pubs[i['source']] = pubs.get(i['source'], 0) + 1
        tc[badges.kind(i)] = tc.get(badges.kind(i), 0) + 1
        for s in ({g[0] for g in themes_page.news_tags(i)} or {'policy'}):
            thc[s] = thc.get(s, 0) + 1
    type_tabs = '<button type="button" class="tt on" data-type="" aria-pressed="true">All <span>%d</span></button>' % len(shelf) + ''.join(
        '<button type="button" class="tt" data-type="%s" aria-pressed="false">%s <span>%d</span></button>' % (k.lower(), k, tc[k]) for k in badges.RESEARCH_TYPES if tc.get(k))
    pub_opts = '<option value="">All publishers</option>' + ''.join('<option value="%s">%s (%d)</option>' % (H(p), H(p), n) for p, n in sorted(pubs.items(), key=lambda x: -x[1]))
    theme_opts = '<option value="">All themes</option>' + ''.join('<option value="%s">%s (%d)</option>' % (t['slug'], H(t['name']), thc[t['slug']]) for t in themes_page.THEMES if thc.get(t['slug']))
    month_ago = (dt.date.today() - dt.timedelta(days=31)).isoformat()
    n_month = sum(1 for i in shelf if i['date'] >= month_ago)

    os.makedirs(os.path.join(root, 'data', 'downloads'), exist_ok=True)
    open(os.path.join(root, 'data', 'downloads', 'research.bib'), 'w', encoding='utf-8').write(
        '% Hospital Price Watch reading list: papers from the USC Center for Health Financing, Policy, and Management, and reports this site cites.\n\n' + bib(center + others))

    import seo
    def article(r):
        a = [x.strip() for x in re.split(r',|&| and ', r['_authors']) if x.strip() and x.strip() != 'et al.']
        o = {'@type': 'ScholarlyArticle' if badges.JOURNAL.search(r['url']) else 'Report', 'headline': r['title'][:110], 'name': r['title'], 'url': r['url'],
             'datePublished': r['date'], 'author': [{'@type': 'Person', 'name': n} for n in a]}
        if r['_venue']: o['isPartOf' if o['@type'] == 'ScholarlyArticle' else 'publisher'] = {'@type': 'Periodical' if o['@type'] == 'ScholarlyArticle' else 'Organization', 'name': r['_venue']}
        doi = re.search(r'(10\.\d{4,}/[^\s?#]+)', r['url'])
        if doi: o['identifier'] = {'@type': 'PropertyValue', 'propertyID': 'DOI', 'value': doi.group(1)}
        return o
    seo.EXTRA_LD['research.html'] = [{'@context': 'https://schema.org', '@type': 'ItemList', 'name': 'Research from the USC Center for Health Financing, Policy, and Management and reports cited on Hospital Price Watch',
        'itemListElement': [{'@type': 'ListItem', 'position': k + 1, 'item': article(r)} for k, r in enumerate(center + others)]}]
    jump = ''.join('<a href="#%s">%s <span class="count">%d</span></a>' % x for x in (
        ('center', 'From the Center', len(center)), ('read', "Reports we've read", len(others)), ('latest', 'The shelf', len(shelf))))
    out = head('Research on hospital prices, finances and health costs | Hospital Price Watch',
               'A library of studies and reports on hospital prices, finances and health care affordability: the USC Center\'s papers, reports this site cites, and new work from research groups, updated twice a day.',
               'research.html', '<link rel="stylesheet" href="news.css">\n<link rel="stylesheet" href="research.css">\n'
               '<link rel="alternate" type="application/rss+xml" title="Hospital Price Watch: research" href="research.xml">\n')
    out += header('research.html')
    out += ('<main id="main"><div class="page-head"><div class="wrap"><h1>Research</h1><p class="lede">A library, not a news feed: peer-reviewed papers, reports and analyses on hospital prices, '
            'finances and health costs. Each entry says what kind of work it is and who published it, and you can cite it in one click. For news coverage, see <a href="news.html">News</a>.</p>'
            '<nav class="jump" aria-label="On this page">%s</nav></div></div><div class="wrap news-wrap">'
            '<section class="rsec" id="center"><div class="rsec-h"><h2 class="ph">From the Center</h2><p class="lede2">Papers and journal commentary by Glenn Melnick and colleagues at the USC Center for Health Financing, Policy, and Management. '
            'Short data reads are on the <a href="briefs.html">issue briefs</a> page.</p></div><div class="rgrid two">%s</div>'
            '<p class="rsec-more"><a href="https://sites.usc.edu/improvinghealth/publications/" target="_blank" rel="noopener">All Center publications</a><a href="data/downloads/research.bib" download>Download this reading list (BibTeX)</a></p></section>'
            '<section class="rsec" id="read"><div class="rsec-h"><h2 class="ph">Reports we\'ve read</h2><p class="lede2">Studies and reports from other researchers, agencies and foundations that charts on this site cite or that bear directly on California hospital prices and costs. '
            'Each was opened and read before it was listed.</p></div><div class="rgrid">%s</div></section>'
            '<section class="rsec" id="latest"><div class="rsec-h"><h2 class="ph">The shelf: new from research groups</h2><p class="lede2">%d added in the last month. Listed automatically from the feeds of research groups, journals and agencies, '
            'and kept only if on topic. Not read by us before listing: titles and summaries are the publisher\'s own, and the line under each title is the first sentence of the publisher\'s summary. <a href="research.xml">Follow by RSS</a>.</p></div>'
            '<div class="lib" id="shelf"><div class="lib-bar"><label class="lib-q"><span class="sr">Search the shelf</span><input type="search" placeholder="Search titles and summaries" autocomplete="off"></label>'
            '<label><span class="sr">Publisher</span><select class="lib-pub">%s</select></label><label><span class="sr">Theme</span><select class="lib-th">%s</select></label>'
            '<label><span class="sr">Sort</span><select class="lib-sort"><option value="new">Newest first</option><option value="pub">By publisher</option></select></label></div>'
            '<div class="lib-types" role="group" aria-label="Type of work">%s</div><p class="lib-count" aria-live="polite"></p><div class="rgrid lib-grid">%s</div>'
            '<p class="empty lib-empty" hidden>Nothing on the shelf matches. Try fewer filters.</p><button type="button" class="btn ghost lib-more" hidden>Show more</button></div>'
            '<p class="src" style="margin-top:24px;max-width:75ch">Updated %s. Types: Peer-reviewed (a journal article), Analysis (a research group\'s report or brief), Commentary (blog-style analysis such as Health Affairs Forefront), '
            'Government (an agency\'s own site). The publisher list and the sorting rule are in <a href="https://github.com/ckgk5hz-usc/hospital-price-watch/blob/main/tools/news/badges.py" target="_blank" rel="noopener">badges.py</a>.</p></section>'
            '</div></main><div class="toast" role="status" aria-live="polite" hidden></div>') % (
        jump, ''.join(curated(r, True) for r in center), ''.join(curated(r) for r in others), n_month, pub_opts, theme_opts, type_tabs,
        ''.join(shelf_card(i) for i in shelf), H(feed.get('generated', '')[:10]))
    write('research.html', out + tail('<script src="research.js"></script>\n'))
    return {'center': len(center), 'read': len(others), 'shelf': len(shelf)}
