"""Findability and flow: one breadcrumb trail for every page, a short "Where to next" block, trimmed descriptions,
structured data (JSON-LD) and the sitemap. Pages in sub-folders (h/ hospitals, c/ counties) use <base href="../">,
so every relative link on them resolves from the site root, the same as on root pages."""
import html, json, os, re
import themes_page

BASE = 'https://ckgk5hz-usc.github.io/hospital-price-watch/'
H = lambda s: html.escape(str(s), quote=True)
SECTIONS = {'Topics': 'index.html#topics', 'Look up': 'index.html#lookup', 'News': 'news.html', 'Research': 'briefs.html', 'About': 'about.html'}
NAMES = {}      # file -> short page name, filled by build.py from its site map
EXTRA = {}      # file -> (trail of (label, href) above the page, page name), for pages made outside build.py (h/, c/)
EXTRA_NEXT = {} # file -> where-to-next steps for those pages
EXTRA_LD = {}   # file -> extra JSON-LD objects, added by head() (datasets below; research_page adds its papers)


def _dataset(name, desc, page, files, temporal, based_on, keywords):
    return {'@context': 'https://schema.org', '@type': 'Dataset', 'name': name, 'description': desc, 'url': BASE + page,
            'creator': ORG, 'isAccessibleForFree': True, 'inLanguage': 'en-US', 'temporalCoverage': temporal,
            'spatialCoverage': {'@type': 'Place', 'name': 'California, United States'}, 'isBasedOn': based_on, 'keywords': keywords,
            'distribution': [{'@type': 'DataDownload', 'encodingFormat': fmt, 'contentUrl': BASE + path} for path, fmt in files]}


def title(t, n=60):
    """Search results cut titles near 60 characters, so the site name goes when it would push the page's own words past that."""
    t = ' '.join(str(t).split())
    suf = ' | Hospital Price Watch'
    return t[:-len(suf)] if len(t) > n and t.endswith(suf) else t


def desc(s, n=155):
    s = ' '.join(str(s).split())
    if len(s) <= n:
        return s
    cut = s[:n - 1].rsplit(' ', 1)[0].rstrip(',;:')
    return cut + '…'


def trail(f):
    """[(label, href)] from Home to the page itself (the last item has no link)."""
    if f in EXTRA:
        up, name = EXTRA[f]
        return [('Home', 'index.html')] + up + [(name, None)]
    th = {t['slug']: t for t in themes_page.THEMES}
    m = re.match(r'(theme|story|report)-(\w+)\.html$', f)
    T = [('Home', 'index.html')]
    if m and m.group(2) in th:
        t = th[m.group(2)]
        T += [('Topics', SECTIONS['Topics'])]
        if m.group(1) == 'theme':
            return T + [(t['name'], None)]
        return T + [(t['name'], 'theme-%s.html' % t['slug']), ('Visual story' if m.group(1) == 'story' else 'Simple report', None)]
    if f in ('affordability.html', 'affordability-data.html'):
        return T + [('Topics', SECTIONS['Topics']), ('Affordability', 'theme-affordability.html'), (NAMES.get(f, f), None)]
    if f == 'exhibits.html':
        return T + [('Topics', SECTIONS['Topics']), ('All charts', None)]
    if f == 'districts.html':
        return T + [('Look up', SECTIONS['Look up']), ('Counties and districts', 'county.html'), ('Congressional districts', None)]
    sec = {'hospital.html': 'Look up', 'hospital-prices.html': 'Look up', 'county.html': 'Look up', 'explorer.html': 'Look up',
           'briefs.html': 'Research', 'research.html': 'Research', 'about.html': 'About', 'sources.html': 'About', 'glossary.html': 'About'}.get(f)
    if f == 'news.html':
        return T + [('News', None)]
    if sec:
        return T + [(sec, SECTIONS[sec]), (NAMES.get(f, f), None)]
    return T + [(NAMES.get(f, f), None)]


def crumbs(f):
    if f in ('index.html', '404.html'):
        return ''
    t = trail(f)
    rel = ''.join('<a href="theme-%s.html" style="--tc:%s">%s</a>' % (x, themes_page.theme(x)['color'], H(themes_page.theme(x)['name'])) for x in themes_page.PAGE_THEMES.get(f, []))
    items = ''.join(('<li><a href="%s">%s</a></li>' % (H(u), H(l))) if u else '<li aria-current="page">%s</li>' % H(l) for l, u in t)
    return '<nav class="crumbs" aria-label="Breadcrumb"><div class="wrap"><ol>%s</ol>%s</div></nav>' % (items, '<p class="crumb-rel"><span>Related topics</span>%s</p>' % rel if rel else '')


def ld_breadcrumb(f):
    t = trail(f)
    return {'@context': 'https://schema.org', '@type': 'BreadcrumbList', 'itemListElement': [
        {'@type': 'ListItem', 'position': i + 1, 'name': l, **({'item': BASE + (u.split('#')[0] if u != 'index.html' else '')} if u else {})} for i, (l, u) in enumerate(t)]}


ORG = {'@type': 'Organization', 'name': 'Hospital Price Watch', 'url': BASE, 'logo': BASE + 'favicon.svg',
       'description': 'An independent research companion to the USC Center for Health Financing, Policy, and Management.'}


def datasets():
    """Dataset JSON-LD for each page that offers a download, so the tables can turn up in Google Dataset Search. Facts only from the
    files themselves and their documented sources."""
    CSV, XLSX, JSON = 'text/csv', 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet', 'application/json'
    HCAI = 'https://data.chhs.ca.gov/dataset/hospital-annual-financial-disclosure-report-complete-data-set'
    EXTRA_LD.update({
     'hospital-prices.html': [_dataset('Prices paid to California hospitals by commercial insurers and Medicare',
        'For each general acute care hospital in California: commercial and Medicare payment per case-mix-adjusted inpatient stay and per adjusted outpatient visit, '
        'the commercial-to-Medicare ratio, volumes, and the CMS overall star rating. Built from HCAI\'s Hospital Measurement Combined Dataset.',
        'hospital-prices.html', [('data/downloads/hospital_prices.csv', CSV)], '2022/2023', 'https://hcai.ca.gov/document/hospital-measurement-combined-dataset-2022-2023/',
        ['hospital prices', 'commercial insurance', 'Medicare', 'California hospitals', 'price transparency'])],
     'explorer.html': [_dataset('California hospital finances, FY2012 to FY2024',
        'Yearly figures for every California hospital that files with HCAI: operating and total margin, revenue, expenses, uncompensated care, outpatient share, '
        'discharges, payer mix and births, from the Hospital Annual Financial Disclosure reports. FY2024 is HCAI\'s audited October 2026 re-release.',
        'explorer.html', [('data/hospitals.json', JSON)], '2012/2024', HCAI, ['hospital finances', 'operating margin', 'uncompensated care', 'HCAI', 'California hospitals'])],
     'exhibits.html': [_dataset('Hospital Price Watch chart data',
        'The numbers behind every chart on Hospital Price Watch, one table per chart, each with its source and notes.',
        'exhibits.html', [('data/downloads/exhibits_all.csv', CSV), ('data/downloads/hospital-price-watch-charts.xlsx', XLSX)], '2012/2026', HCAI,
        ['health care costs', 'hospital prices', 'insurance premiums', 'California'])],
     'affordability-data.html': [_dataset('Employer health coverage costs and household income by state',
        'Employer health insurance premiums and worker contributions for California, the United States and each state (AHRQ MEPS-IC), with median household income (Census CPS ASEC), by year.',
        'affordability-data.html', [('data/downloads/affordability_states.csv', CSV)], '2016/2025', 'https://meps.ahrq.gov/mepsweb/data_stats/quick_tables_search.jsp?component=2&subcomponent=1',
        ['health insurance premiums', 'employer coverage', 'affordability', 'MEPS-IC'])],
     'districts.html': [_dataset('Health care affordability by California congressional district',
        'For each California congressional district: the benchmark Marketplace premium by year and household financial strain measures from the Urban Institute\'s American Affordability Tracker.',
        'districts.html', [('data/downloads/districts.csv', CSV)], '2017/2026', 'https://www.urban.org/', ['congressional districts', 'Marketplace premiums', 'medical debt', 'California'])],
    })


def ld_site():
    return [{'@context': 'https://schema.org', '@type': 'WebSite', 'name': 'Hospital Price Watch', 'url': BASE, 'inLanguage': 'en-US', 'publisher': ORG},
            dict({'@context': 'https://schema.org'}, **ORG)]


def ld_tag(objs):
    if isinstance(objs, dict):
        objs = [objs]
    return ''.join('<script type="application/ld+json">%s</script>\n' % json.dumps(o, separators=(',', ':'), ensure_ascii=False).replace('</', '<\\/') for o in objs)


# ---- "Where to next": three steps that follow from the page, so every page leads somewhere
def next_steps(f):
    th = themes_page.THEMES
    order = [t['slug'] for t in th]
    by = {t['slug']: t for t in th}
    st = themes_page.STORIES
    def theme_link(s): return ('theme-%s.html' % s, by[s]['name'], by[s]['q'])
    m = re.match(r'(theme|story|report)-(\w+)\.html$', f)
    if m and m.group(2) in by:
        s = m.group(2); nxt = order[(order.index(s) + 1) % len(order)]
        story = st.get(s)
        if m.group(1) == 'theme':
            out = ([(story[0], 'Read the visual story', story[1])] if story else []) + [('report-%s.html' % s, 'Simple report', 'The findings as a plain brief with numbers, charts and sources')]
            tool = by[s]['tools'][0]
            out.append((tool[0], tool[1], tool[2]))
            out.append(theme_link(nxt))
            return out[:3]
        if m.group(1) == 'story':
            return [('theme-%s.html#t-ex' % s, 'See every chart on %s' % by[s]['name'].lower(), 'The findings one at a time, each with its source'), ('report-%s.html' % s, 'Simple report', 'The same numbers as a plain brief'),
                    (st[nxt][0] if nxt in st else 'theme-%s.html' % nxt, 'Next story: ' + (st[nxt][1] if nxt in st else by[nxt]['name']), by[nxt]['q'])]
        return [('theme-%s.html' % s, 'Back to the interactive page', by[s]['q'])] + ([(story[0], 'Read the visual story', story[1])] if story else []) + [('report-%s.html' % nxt, 'Next brief: ' + by[nxt]['name'], by[nxt]['q'])]
    N = {
     'affordability.html': [('districts.html', 'Premiums in your district', 'Look up the benchmark Marketplace premium by ZIP code'), ('report-affordability.html', 'Simple report', 'The affordability findings as a plain brief'), theme_link('spending')],
     'affordability-data.html': [('affordability.html', 'Affordability story', 'The same numbers told chapter by chapter'), theme_link('affordability'), ('sources.html', 'Sources and how we check', 'Where each number comes from')],
     'exhibits.html': [('report-prices.html', 'Read a simple report', 'The findings for one topic as a plain brief'), ('explorer.html', 'Data explorer', 'Chart and filter all 441 hospitals yourself'), ('sources.html', 'Sources and how we check', 'Where each number comes from')],
     'hospital-prices.html': [('hospital.html', 'Hospital profiles', 'Prices next to finances and quality for one hospital'), ('county.html', 'Counties', 'Prices and finances county by county'), theme_link('prices')],
     'hospital.html': [('hospital-prices.html', 'Compare every hospital’s prices', 'One sortable table of what insurers paid'), ('county.html', 'County profiles', 'All hospitals in a county, next to the state'), theme_link('finances')],
     'county.html': [('districts.html', 'Congressional districts', 'Premiums and money strain by district, or by ZIP code'), ('hospital-prices.html', 'Hospital prices', 'What insurers paid every hospital'), theme_link('access')],
     'districts.html': [('county.html', 'County profiles', 'Hospitals, closures and birth units in each county'), ('affordability.html', 'Affordability story', 'What employer coverage costs, year by year'), theme_link('affordability')],
     'explorer.html': [('hospital.html', 'Hospital profiles', 'One hospital in full'), ('county.html', 'County profiles', 'All hospitals in one county'), ('exhibits.html', 'All charts', 'Every finding on the site with its source')],
     'news.html': [('briefs.html', 'Issue briefs', 'The Center’s own short reads'), ('research.html', 'Reports and research', 'Peer-reviewed papers and major reports'), ('index.html#topics', 'Browse the five topics', 'Key numbers, stories and charts')],
     'briefs.html': [('research.html', 'Reports and research', 'Peer-reviewed papers and major reports'), ('report-finances.html', 'Simple reports by topic', 'Plain briefs built from this site’s charts'), ('news.html', 'News and interviews', 'Current coverage and Melnick in the news')],
     'research.html': [('briefs.html', 'Issue briefs', 'The Center’s own short reads'), ('glossary.html', 'Glossary', 'Plain definitions of the terms in these papers'), ('news.html', 'News and interviews', 'Current coverage and Melnick in the news')],
     'about.html': [('sources.html', 'Sources and how we check', 'Every data source and its limits'), ('glossary.html', 'Glossary', 'Plain definitions'), ('news.html#events', 'Melnick in the news', 'Interviews, quotes and testimony')],
     'sources.html': [('about.html', 'About the site', 'Who is behind it and the rules for every number'), ('glossary.html', 'Glossary', 'Plain definitions'), ('exhibits.html', 'All charts', 'Every finding with its source')],
     'glossary.html': [('index.html#topics', 'Browse the five topics', 'See the terms at work'), ('sources.html', 'Sources and how we check', 'Where each number comes from'), ('about.html', 'About the site', 'Who is behind it')],
    }
    return N.get(f, [])


def next_block(steps):
    if not steps:
        return ''
    return '<section class="next-steps" aria-labelledby="ns-h"><div class="wrap"><h2 id="ns-h">Where to next</h2><div class="ns-grid">%s</div></div></section>' % ''.join(
        '<a class="ns" href="%s"><b>%s</b><span>%s</span></a>' % (H(u), H(t), H(d)) for u, t, d in steps)


def sitemap(root):
    """sitemap.xml with <lastmod>: the date a page's main content last changed (data/page_dates.json keeps a hash of each page's
    <main> and the date it was first seen), so search engines re-crawl only what changed."""
    import hashlib, datetime as dt
    store_p = os.path.join(root, 'data', 'page_dates.json')
    try:
        store = json.load(open(store_p))
    except Exception:
        store = {}
    today = dt.date.today().isoformat()
    pages = []
    for d in ('', 'h/', 'c/'):
        p = os.path.join(root, d)
        if not os.path.isdir(p):
            continue
        for f in sorted(os.listdir(p)):
            if not f.endswith('.html') or f == '404.html':
                continue
            s = open(os.path.join(p, f), encoding='utf-8').read()
            if 'noindex' in s[:3000] or '<html' not in s[:500]:   # noindex pages, and search-engine verification files
                continue
            m = s.find('<main'); e = s.rfind('</main>')
            core = re.sub(r'\?v=[0-9a-f]+', '', s[m:e] if m > -1 and e > m else s)
            h = hashlib.sha1(core.encode()).hexdigest()[:16]
            if store.get(d + f, [None])[0] != h:
                store[d + f] = [h, today]
            pages.append(d + f)
    store = {k: v for k, v in store.items() if k in set(pages)}
    json.dump(store, open(store_p, 'w'), separators=(',', ':'), sort_keys=True)
    pages.sort(key=lambda x: (x != 'index.html', x.count('/'), x))
    body = ''.join('<url><loc>%s%s</loc><lastmod>%s</lastmod></url>\n' % (BASE, '' if x == 'index.html' else x, store[x][1]) for x in pages)
    open(os.path.join(root, 'sitemap.xml'), 'w').write('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n%s</urlset>\n' % body)
    return len(pages)
