"""Static site builder. Run from the repo root: python3 tools/build.py
Writes index/exhibits/briefs/news/research/about + redirect stubs. explorer.html is hand-written."""
import html, re, sys, os
sys.path.insert(0, os.path.dirname(__file__))
from content import *
import exhibits as _exh
EXHIBITS = _exh.computed(os.getcwd()) + [dict(e, kind='published') for e in EXHIBITS if e['id'] not in {'losing', 'margin', 'uncomp', 'premium'}]
_EXN = {e['id']: e for e in EXHIBITS}
H = html.escape
import hashlib
_ver = lambda f: hashlib.sha1(open(f, 'rb').read()).hexdigest()[:8]   # a changed file gets a new URL, so browsers never mix old CSS with new HTML
SV, JV = _ver('site.css'), _ver('site.js')
BASE = 'https://ckgk5hz-usc.github.io/hospital-price-watch/'

def vbars(items, vmin, vmax, fmt, aria, W=420, Hh=170):
    top, bot = 26, 28; ph = Hh - top - bot
    y = lambda v: top + (vmax - v) / (vmax - vmin) * ph
    y0 = y(0); n = len(items); slot = (W - 40) / n; bw = min(48, slot * .5)
    o = ['<svg class="chart" viewBox="0 0 %d %d" role="img" aria-label="%s">' % (W, Hh, H(aria)), '<line class="axis" x1="20" y1="%.1f" x2="%d" y2="%.1f"/>' % (y0, W-20, y0)]
    for i, (lab, v, kind, tip) in enumerate(items):
        cx = 20 + slot * (i + .5); yy = y(v); ytop = min(yy, y0); hh = max(1.5, abs(yy - y0))
        o.append('<rect class="%s tip" tabindex="0" data-tip="%s" x="%.1f" y="%.1f" width="%.1f" height="%.1f" rx="3"/>' % ('bar' if kind == 'bar' else 'bar-base', H(tip), cx-bw/2, ytop, bw, hh))
        o.append('<text class="valtext" x="%.1f" y="%.1f" font-size="12" text-anchor="middle">%s</text>' % (cx, ytop-6 if v >= 0 else ytop+hh+14, H(fmt(v))))
        o.append('<text x="%.1f" y="%d" font-size="11.5" text-anchor="middle">%s</text>' % (cx, Hh-8, H(lab)))
    return ''.join(o) + '</svg>'

def line(items, vmin, vmax, fmt, aria, W=420, Hh=170):
    top, bot = 26, 28; ph = Hh - top - bot
    y = lambda v: top + (vmax - v) / (vmax - vmin) * ph
    slot = (W - 60) / (len(items) - 1); pts = [(30 + slot * i, y(v)) for i, (l, v, t) in enumerate(items)]
    o = ['<svg class="chart" viewBox="0 0 %d %d" role="img" aria-label="%s">' % (W, Hh, H(aria)),
         '<line class="axis" x1="20" y1="%.1f" x2="%d" y2="%.1f"/><text x="22" y="%.1f" font-size="10">%s</text>' % (y(0), W-20, y(0), y(0)-4, '$0' if fmt(1).startswith('$') else '0%'),
         '<polyline class="line-mark" points="%s"/>' % ' '.join('%.1f,%.1f' % p for p in pts)]
    vs = [v for _, v, _ in items]; many = len(items) > 6
    keep = {0, len(items) - 1, vs.index(max(vs)), vs.index(min(vs))} if many else set(range(len(items)))
    for i, ((px, py), (l, v, t)) in enumerate(zip(pts, items)):
        o.append('<circle class="dot-mark" cx="%.1f" cy="%.1f" r="%d"/><circle class="tip" tabindex="0" data-tip="%s" fill="transparent" cx="%.1f" cy="%.1f" r="16"/>' % (px, py, 4 if many else 5, H(t), px, py))
        if i in keep:
            o.append('<text class="valtext" x="%.1f" y="%.1f" font-size="11.5" text-anchor="middle">%s</text>' % (px, py-10 if v >= 0 else py+20, H(fmt(v))))
        o.append('<text x="%.1f" y="%d" font-size="11.5" text-anchor="middle">%s</text>' % (px, Hh-8, H(l)))
    return ''.join(o) + '</svg>'

def hbars(items, fmt, aria, W=420):
    """Horizontal bars for rankings and categories. Bars start at zero; negative values run left of the zero line."""
    rh, top = 22, 6; Hh = top * 2 + rh * len(items); lw = min(215, max(90, int(max(len(l) for l, _, _ in items) * 6.3) + 6))
    vals = [v for _, v, _ in items]; lo, hi = min(0, min(vals)), max(0, max(vals))
    x = lambda v: lw + 6 + (v - lo) / ((hi - lo) or 1) * (W - lw - 62)
    o = ['<svg class="chart" viewBox="0 0 %d %d" role="img" aria-label="%s">' % (W, Hh, H(aria)), '<line class="axis" x1="%.1f" y1="%d" x2="%.1f" y2="%d"/>' % (x(0), top - 2, x(0), Hh - top + 2)]
    for i, (lab, v, tip) in enumerate(items):
        yy = top + rh * i; x0, x1 = sorted((x(0), x(v)))
        o.append('<text x="%d" y="%.1f" font-size="11.5" text-anchor="end">%s</text>' % (lw, yy + rh / 2 + 4, H(lab)))
        o.append('<rect class="bar tip" tabindex="0" data-tip="%s" x="%.1f" y="%.1f" width="%.1f" height="%.1f" rx="3"/>' % (H(tip), x0, yy + 4, max(1.5, x1 - x0), rh - 8))
        o.append('<text class="valtext" x="%.1f" y="%.1f" font-size="11.5">%s</text>' % (x1 + 5 if v >= 0 else x(0) + 5, yy + rh / 2 + 4, H(fmt(v))))
    return ''.join(o) + '</svg>'

def lines2(items, names, fmt, aria, W=420, Hh=190):
    """Two series on one axis (same unit), the second dashed so the pair reads without color. Direct labels at the right end."""
    top, bot = 30, 28; ph = Hh - top - bot
    vals = [v for _, a, b, _ in items for v in (a, b)]; lo, hi = min(vals) * .95, max(vals) * 1.04
    y = lambda v: top + (hi - v) / (hi - lo) * ph
    slot = (W - 150) / (len(items) - 1); X = lambda i: 24 + slot * i
    o = ['<svg class="chart" viewBox="0 0 %d %d" role="img" aria-label="%s">' % (W, Hh, H(aria)), '<line class="axis" x1="20" y1="%.1f" x2="%d" y2="%.1f"/>' % (Hh - bot, W - 126, Hh - bot)]
    for k, cls in ((1, 'line-mark'), (2, 'line-mark2')):
        o.append('<polyline class="%s" points="%s"/>' % (cls, ' '.join('%.1f,%.1f' % (X(i), y(it[k])) for i, it in enumerate(items))))
    ya, yb = y(items[-1][1]), y(items[-1][2])
    if abs(ya - yb) < 14: ya, yb = (ya - 7, yb + 7) if ya < yb else (ya + 7, yb - 7)
    o.append('<text class="valtext" x="%.1f" y="%.1f" font-size="11.5">%s %s</text>' % (X(len(items) - 1) + 6, ya + 4, H(fmt(items[-1][1])), H(names[0])))
    o.append('<text x="%.1f" y="%.1f" font-size="11.5">%s %s</text>' % (X(len(items) - 1) + 6, yb + 4, H(fmt(items[-1][2])), H(names[1])))
    for i, (lab, a, b, tip) in enumerate(items):
        o.append('<circle class="tip" tabindex="0" data-tip="%s" fill="transparent" cx="%.1f" cy="%.1f" r="12"/>' % (H(tip), X(i), (y(a) + y(b)) / 2))
        if i % 2 == 0 or i == len(items) - 1:
            o.append('<text x="%.1f" y="%d" font-size="11" text-anchor="middle">%s</text>' % (X(i), Hh - 8, H(lab)))
    o.append('<text x="20" y="14" font-size="11">%s</text>' % H('Index, first year = 100. Solid: %s. Dashed: %s.' % (names[0].lower(), names[1].lower())))
    return ''.join(o) + '</svg>'

def chart(e):
    kind, *a = e['chart']
    return {'bars': vbars, 'line': line, 'hbars': hbars, 'lines2': lines2}[kind](*a)

def ex_rows(e):
    """The numbers behind a card, for its table and CSV: label, value(s), and the full description."""
    kind, items = e['chart'][0], e['chart'][1]
    if kind == 'lines2':
        n1, n2 = e['chart'][2]
        return ['Label', n1, n2, 'Note'], [[l, round(a, 2), round(b, 2), t] for l, a, b, t in items]
    if kind == 'hbars':
        return ['Label', 'Value', 'Note'], [[l, round(v, 2), t] for l, v, t in items]
    return ['Label', 'Value', 'Note'], [[it[0], round(it[1], 2), it[-1]] for it in items]

def bold(s): return re.sub(r'\*\*(.+?)\*\*', r'<b>\1</b>', H(s))
def ext(u): return ' target="_blank" rel="noopener"' if u.startswith('http') else ''

# Site map: one list drives the top nav, the footer and the home-page directory. (label, page) or (group, [(page, label, what it shows)]).
import themes_page
SITE = [('Topics', [('theme-%s.html' % t['slug'], t['name'], t['q']) for t in themes_page.THEMES] + [('dashboard.html', 'At a glance', 'Key numbers on costs, prices, finances and access, each with its trend'), ('exhibits.html', 'All charts', 'Every chart on the site in one library, filtered by topic, with downloads')]),
        ('Look up', [('hospital.html', 'Hospitals', "Search by name or ZIP code: finances, prices and quality, or two side by side"),
                     ('hospital-prices.html', 'Hospital prices', 'What insurers and Medicare paid every hospital, in one sortable table'),
                     ('county.html', 'Counties and districts', 'Each of 58 counties, or each congressional district: hospitals, prices, premiums, closures'),
                     ('explorer.html', 'Data explorer', 'Chart, map and filter all 441 hospitals')]),
        ('News', 'news.html'),
        ('Research', [('briefs.html', 'Issue briefs', "The Center's short data briefs on California hospitals"),
                      ('research.html', 'Research', "The Center's papers, reports we've read, and new studies from research groups, updated daily")]),
        ('About', [('about.html', 'About the site', 'Who is behind it and the rules for every number'),
                   ('whats-new.html', "What's new", 'Site updates, new briefs and research, and interviews, newest first'),
                   ('sources.html', 'Sources and how we check', 'Every data source, its limits, and how fresh it is'),
                   ('glossary.html', 'Glossary', 'Plain definitions of the terms on this site')])]
# pages that live inside a topic rather than in the menu: they still need a name for breadcrumbs and search
INNER = [('districts.html', 'Congressional districts', 'Premiums and money strain in each congressional district'),
         ('affordability.html', 'Affordability story', 'What employer coverage costs, year by year, with a household calculator'),
         ('affordability-data.html', 'Affordability numbers in detail', 'Every affordability figure in plain tables')]
NAV = [(x[1], x[0]) for x in SITE if isinstance(x[1], str)]
themes_page.apply_tags(EXHIBITS)
for _r in BRIEFS + RESEARCH: _r['tags'] = themes_page.read_tags(_r)
_pos = {x: n for n, x in enumerate(x for th in themes_page.THEMES for _, _, _, xs in themes_page.SUBS[th['slug']] for x in xs)}
_ex_order = lambda e: _pos.get(e['id'], 999)   # exhibits page: theme, then sub-topic, in reading order
ONE = {'exhibits.html': 'Charts with a one-line takeaway and a named source; download any of them', 'news.html': 'Daily coverage, Premium Watch, and Melnick in the press'}
import seo
seo.datasets()
def head(title, desc, file, extra=''):
    desc = seo.desc(desc)
    title = seo.title(title)
    extra = seo.ld_tag(seo.EXTRA_LD[file]) + extra if file in seo.EXTRA_LD else extra
    url = BASE + ('' if file == 'index.html' else file)
    ld = seo.ld_tag(seo.ld_site() if file == 'index.html' else seo.ld_breadcrumb(file))
    return """<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">%s
<title>%s</title>
<meta name="color-scheme" content="light">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<meta name="description" content="%s">
<link rel="canonical" href="%s">
<link rel="alternate" type="application/rss+xml" title="Hospital Price Watch updates" href="feed.xml">
<meta property="og:type" content="website"><meta property="og:site_name" content="Hospital Price Watch"><meta property="og:title" content="%s"><meta property="og:description" content="%s"><meta property="og:url" content="%s">
<meta property="og:image" content="%sog.png"><meta property="og:image:width" content="1200"><meta property="og:image:height" content="630"><meta property="og:image:alt" content="Hospital Price Watch: California hospital prices, finances and access">
<meta name="twitter:card" content="summary_large_image"><meta name="twitter:image" content="%sog.png">
<link rel="icon" type="image/svg+xml" href="favicon.svg">
<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Newsreader:ital,opsz,wght@0,6..72,400;0,6..72,500;0,6..72,600;1,6..72,400&family=Public+Sans:wght@400;500;600;700&display=swap" rel="stylesheet">
<link rel="stylesheet" href="site.css">
%s%s</head>
<body>
<a class="skip" href="#main">Skip to content</a>
""" % ('\n<base href="../">' if '/' in file else '', H(title), H(desc), url, H(title), H(desc), url, BASE, BASE, ld, extra)

import nav
def header(cur): return nav.header(SITE, cur)

def directory():
    """Every page on the site, grouped as in the nav, for the home page."""
    cards = []
    for label, x in SITE:
        rows = [(x, label, ONE.get(x, ''))] if isinstance(x, str) else x
        cards.append('<div class="dir-g"><h3>%s</h3><ul>%s</ul></div>' % (label, ''.join('<li><a href="%s">%s</a>%s</li>' % (f, t, '<span>%s</span>' % d if d else '') for f, t, d in rows)))
    return ''.join(cards)

FOOTER = ('''<footer class="site-footer"><div class="wrap">
  <div class="fgrid">
    <div><h2>Hospital Price Watch</h2><p>Hospital pricing and affordability, tracked. Built on California's public hospital disclosure data and on published research, with every number tied to its source.</p></div>
    %s
    <div><h2>Parent center</h2><a href="https://sites.usc.edu/improvinghealth/" target="_blank" rel="noopener">Center for Health Financing, Policy, and Management</a><a href="https://sites.usc.edu/improvinghealth/publications/" target="_blank" rel="noopener">All Center publications</a></div>
  </div>
  <div class="fbottom"><span>Prototype built 2026. Not yet on its own domain. <a href="feed.xml">Follow updates (RSS)</a></span><span>Research by Glenn Melnick and the Center for Health Financing, Policy, and Management</span></div>
</div></footer>
<script src="site.js"></script>
''' % ''.join('<div><h2>%s</h2>%s</div>' % (lab, ''.join('<a href="%s">%s</a>' % ((x, lab) if isinstance(x, str) else (f, t)) for f, t, _ in ([(x, lab, '')] if isinstance(x, str) else x))) for lab, x in SITE if not isinstance(x, str)) + '<div><h2>Also</h2><a href="exhibits.html">Exhibits</a><a href="news.html">News</a><a href="https://github.com/ckgk5hz-usc/hospital-price-watch/blob/main/data/README.md" target="_blank" rel="noopener">Data notes</a><a href="https://sites.usc.edu/improvinghealth/" target="_blank" rel="noopener">USC Center</a></div>')
def tail(extra=''): return FOOTER + extra + '</body>\n</html>\n'
_vcache = {}
def _v(m):
    """Version every local stylesheet and script by its content, so browsers never mix an old file with a new page."""
    attr, name = m.group(1), m.group(2)
    if name not in _vcache:
        _vcache[name] = _ver(name) if os.path.exists(name) else None
    return '%s="%s%s"' % (attr, name, '?v=' + _vcache[name] if _vcache[name] else '')
CRUMB_NAMES = {'hospital-prices.html': 'Hospital prices', 'county.html': 'Counties', 'hospital.html': 'Hospitals'}
seo.NAMES.update((x, t) for _, grp in SITE if not isinstance(grp, str) for x, t, _ in grp)
seo.NAMES.update((f, t) for f, t, _ in INNER)
seo.NAMES.update(CRUMB_NAMES)
FLOW_SKIP = ('explorer.html', 'california.html', 'nation.html', '404.html')
def crumbs(f, s):
    """Breadcrumb trail after <main>, and a 'Where to next' block before </main>."""
    if f in FLOW_SKIP or '<main' not in s:
        return s
    if 'class="crumbs"' not in s:
        s = re.sub(r'(<main id="main"[^>]*>)', lambda m: m.group(1) + seo.crumbs(f), s, count=1)
    if 'class="next-steps"' not in s:
        nb = seo.next_block(seo.EXTRA_NEXT.get(f) or seo.next_steps(f))
        s = s.replace('</main>', nb + '</main>', 1)
    return s
def write(f, s):
    s = crumbs(f, s)
    if '/' in f: os.makedirs(os.path.dirname(f), exist_ok=True)
    open(f, 'w').write(re.sub(r'(href|src)="([\w.-]+\.(?:css|js))(?:\?v=\w+)?"', _v, s))

def counts(items):
    pc = {k: 0 for k in PLACES}; tc = {k: 0 for k in TOPICS}
    for it in items:
        pc[it['place']] += 1
        for t in it['topics']: tc[t] += 1
    return pc, tc

def facets(items, noun):
    pc, tc = counts(items)
    p = '<li><button class="opt" type="button" data-place="all" aria-pressed="true">All places<span class="count">%d</span></button></li>' % len(items)
    p += ''.join('<li><button class="opt" type="button" data-place="%s" aria-pressed="false">%s<span class="count">%d</span></button></li>' % (k, v, pc[k]) for k, v in PLACES.items())
    t = ''.join('<li><label><span class="lab"><input type="checkbox" data-topic="%s">%s</span><span class="count">%d</span></label></li>' % (k, v, tc[k]) for k, v in TOPICS.items() if tc[k])
    k = ''
    if any(it.get('kind') for it in items):
        kc = {x: sum(it.get('kind') == x for it in items) for x in ('computed', 'published')}
        k = '<div class="facet"><h2>Source</h2><ul>%s</ul></div>' % ''.join('<li><button class="opt" type="button" data-kind="%s" aria-pressed="%s">%s<span class="count">%d</span></button></li>' % (x, 'true' if x == 'all' else 'false', lab, len(items) if x == 'all' else kc[x])
            for x, lab in (('all', 'All sources'), ('computed', 'Computed from data'), ('published', 'Published findings')))
        k = '<div class="facet"><label class="exsearch"><span>Search</span><input type="search" id="q" placeholder="premium, Medi-Cal, closures" autocomplete="off"></label></div>' + k
    if any(it.get('tags') is not None for it in items):
        tc2 = {th['slug']: sum(any(g[0] == th['slug'] for g in it['tags']) for it in items) for th in themes_page.THEMES}
        themes_here = [th for th in themes_page.THEMES if tc2[th['slug']]]
        sc2 = {(th['slug'], sl): sum(any(g[0] == th['slug'] and g[2] == sl for g in it['tags']) for it in items) for th in themes_page.THEMES for sl, _, _, _ in themes_page.SUBS[th['slug']]}
        th_ = '<li><button class="opt" type="button" data-theme="all" aria-pressed="true">All themes<span class="count">%d</span></button></li>' % len(items) + ''.join(
            '<li><button class="opt th-opt" type="button" data-theme="%s" aria-pressed="false" style="--tc:%s">%s<span class="count">%d</span></button></li>' % (th['slug'], th['color'], th['name'], tc2[th['slug']]) for th in themes_here)
        has_sub = any(g[2] for it in items for g in it['tags'])
        su_ = '' if not has_sub else ''.join('<li data-parent="%s" hidden><label><span class="lab"><input type="checkbox" data-sub="%s/%s">%s</span><span class="count">%d</span></label></li>' % (th['slug'], th['slug'], sl, nm, sc2[(th['slug'], sl)])
            for th in themes_page.THEMES for sl, nm, _, _ in themes_page.SUBS[th['slug']])
        return '<aside class="facets" aria-label="Filter %s">%s<div class="facet"><h2>Theme</h2><ul>%s</ul></div>%s<div class="facet"><h2>Place</h2><ul>%s</ul></div><button class="link-btn" id="clear" type="button" hidden>Clear filters</button></aside>' % (noun, k, th_, '<div class="facet" id="sub-facet" hidden><h2>Sub-topic</h2><ul>%s</ul></div>' % su_ if su_ else '', p)
    return '<aside class="facets" aria-label="Filter %s">%s<div class="facet"><h2>Place</h2><ul>%s</ul></div><div class="facet"><h2>Topic</h2><ul>%s</ul></div><button class="link-btn" id="clear" type="button" hidden>Clear filters</button></aside>' % (noun, k, p, t)

def listpage(file, title, h1, lede, desc, items, render, nounplural, kind, intro_extra='', order=None):
    items = sorted(items, key=order or (lambda i: i['date']), reverse=order is None)
    body = head(title, desc, file) + header(file)
    body += '<main id="main"><div class="page-head"><div class="wrap"><h1>%s</h1><p class="lede">%s</p></div></div>' % (H(h1), H(lede))
    body += '<div class="wrap split">' + facets(items, nounplural)
    body += '<section aria-label="%s"><div class="results-head"><span><span class="n" id="count">%d</span> <span id="noun">%s</span></span></div>' % (nounplural, len(items), nounplural)
    body += '<%s id="results" class="%s">%s</%s><p class="empty" id="empty" hidden>Nothing matches those filters. <button class="link-btn" type="button" id="reset">Show everything</button></p>%s</section></div></main>' % (
        'div' if kind == 'grid' else 'ul', 'exgrid' if kind == 'grid' else 'rows', ''.join(render(i) for i in items), 'div' if kind == 'grid' else 'ul', intro_extra)
    body += tail('<script src="filter.js"></script>\n')
    write(file, body)

def attrs(i): return 'data-place="%s" data-topics="%s"%s%s' % (i['place'], ' '.join(i['topics']), ' data-kind="%s"' % i['kind'] if i.get('kind') else '',
    ' data-themes="%s"' % ' '.join(sorted({t[0] for t in i['tags']} | {t[0] + '/' + t[2] for t in i['tags'] if t[2]})) if i.get('tags') is not None else '')
def tags(i):
    if i.get('tags'):   # exhibits: clickable theme > sub-topic tags in the theme's color
        return '<div class="tags"><span class="chip accent">%s</span>%s</div>' % (PLACES[i['place']], ''.join(
            ('<a class="chip ttag" style="--tc:%s" href="exhibits.html?theme=%s&amp;sub=%s"><b>%s</b><span class="ts">%s</span></a>' % (c, ts, ss, H(tn), H(sn)) if ss else
             '<a class="chip ttag" style="--tc:%s" href="theme-%s.html"><b>%s</b></a>' % (c, ts, H(tn))) for ts, tn, ss, sn, c in i['tags']))
    return '<div class="tags"><span class="chip accent">%s</span>%s</div>' % (PLACES[i['place']], ''.join('<span class="chip">%s</span>' % TOPICS[t] for t in i['topics']))

import cards
import latest
cards.load(os.getcwd())
KIND = {'computed': 'Computed from data', 'published': 'Published finding'}
def r_ex(e):
    t, u = e['link']
    hd, rows = ex_rows(e)
    table = '<details class="extable"><summary>Show the numbers</summary><div class="tbl"><table><thead><tr>%s</tr></thead><tbody>%s</tbody></table></div></details>' % (
        ''.join('<th scope="col">%s</th>' % H(h) for h in hd[:-1]), ''.join('<tr><th scope="row">%s</th>%s</tr>' % (H(str(r[0])), ''.join('<td>%s</td>' % H('{:,}'.format(v) if isinstance(v, (int, float)) else str(v)) for v in r[1:-1])) for r in rows))
    plain = re.sub(r'\*\*', '', e['claim'])
    cite = 'Hospital Price Watch, "%s" Exhibit, %s. Source: %s %sexhibits.html#%s' % (plain, e['date'][:7], e['source'], BASE, e['id'])
    from urllib.parse import quote as _q
    _u, _t = '%sexhibits.html#%s' % (BASE, e['id']), plain + ' (Hospital Price Watch)'
    share = '<span class="exshare">Share: <a href="mailto:?subject=%s&amp;body=%s" rel="noopener">Email</a><a href="https://www.linkedin.com/sharing/share-offsite/?url=%s" target="_blank" rel="noopener">LinkedIn</a><a href="https://bsky.app/intent/compose?text=%s" target="_blank" rel="noopener">Bluesky</a></span>' % (
        _q(_t), _q(_u), _q(_u, safe=''), _q((plain if len(plain) < 200 else plain[:197].rsplit(' ', 1)[0] + '…') + ' ' + _u))
    acts = '<div class="exacts"><a href="data/downloads/exhibits/%s.csv" download>Data (CSV)</a><button type="button" class="link-btn" data-copy="%sexhibits.html#%s">Copy link</button><button type="button" class="link-btn" data-copy="%s">Copy citation</button><button type="button" class="link-btn" data-copy="%s">Embed</button>%s</div>' % (e['id'], BASE, e['id'], H(cite), H('<iframe src="%sembed/%s.html" title="%s" width="100%%" height="%d" style="border:0;max-width:640px" loading="lazy"></iframe>' % (BASE, e['id'], plain, embed_height(e))), share)
    return cards.card(e, attrs(e), chart, ex_rows, table.replace('<details class="extable"><summary>Show the numbers</summary>', '').replace('</div></details>', '</div>'), acts, KIND[e['kind']], tags(e))

def embed_height(e):
    kind, items = e['chart'][0], e['chart'][1]
    return 420 + (22 * len(items) if kind == 'hbars' else 40)

def write_embeds():
    """embed/<id>.html: one chart, its claim and source, and a link back. Lightweight and self-contained, for iframes on other sites."""
    os.makedirs('embed', exist_ok=True)
    css = open('site.css').read()
    tokens = css[css.index(':root'):css.index('}', css.index(':root')) + 1]
    keep = '\n'.join(l for l in css.splitlines() if l.startswith('svg.chart'))
    for f in os.listdir('embed'):
        if f.endswith('.html') and f[:-5] not in _EXN: os.remove(os.path.join('embed', f))
    for e in EXHIBITS:
        u = '%sexhibits.html#%s' % (BASE, e['id'])
        page = '''<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><meta name="robots" content="noindex"><title>%s | Hospital Price Watch</title><link rel="canonical" href="%s">
<link href="https://fonts.googleapis.com/css2?family=Newsreader:opsz,wght@6..72,500&family=Public+Sans:wght@400;600&display=swap" rel="stylesheet">
<style>%s
*{box-sizing:border-box}body{margin:0 auto;max-width:680px;padding:16px 18px;background:#fff;color:var(--ink);font:400 15px/1.5 var(--sans)}
h1{font:500 1.25rem/1.3 var(--serif);margin:0 0 10px}h1 b{color:var(--accent-ink);font-weight:600}.src{font-size:.8rem;color:var(--ink-3);margin:8px 0 0}
.by{display:flex;justify-content:space-between;gap:12px;margin-top:10px;padding-top:8px;border-top:1px solid var(--rule);font-size:.8rem}.by a{color:var(--accent);font-weight:600}
%s
.chart-tip{position:fixed;pointer-events:none;background:#11151c;color:#fff;font-size:.8rem;padding:6px 9px;border-radius:6px;opacity:0;max-width:240px}.chart-tip.on{opacity:1}</style></head>
<body><h1>%s</h1>%s<p class="src">%s</p><p class="by"><span>Hospital Price Watch, %s</span><a href="%s" target="_blank" rel="noopener">See the source and data</a></p>
<script>(function(){var t=document.createElement('div');t.className='chart-tip';document.body.appendChild(t);document.addEventListener('mouseover',function(e){var el=e.target.closest&&e.target.closest('svg.chart .tip');if(!el)return;t.textContent=el.dataset.tip;t.classList.add('on');t.style.left=Math.min(e.clientX+12,innerWidth-250)+'px';t.style.top=(e.clientY+12)+'px';});document.addEventListener('mouseout',function(){t.classList.remove('on');});})();</script></body></html>
''' % (H(re.sub(r'\*\*', '', e['claim'])), H(u), tokens, keep, bold(e['claim']), chart(e), H(e['source']), H(e['date'][:7]), H(u))
        open('embed/%s.html' % e['id'], 'w').write(page)

def write_exhibit_csvs():
    import csv as _csv
    d = 'data/downloads/exhibits'; os.makedirs(d, exist_ok=True)
    for f in os.listdir(d):
        if f.endswith('.csv') and f[:-4] not in _EXN: os.remove(os.path.join(d, f))
    with open('data/downloads/exhibits_all.csv', 'w', newline='') as fa:
        wa = _csv.writer(fa); wa.writerow(['exhibit', 'claim', 'label', 'series', 'value', 'note', 'source', 'link'])
        for e in EXHIBITS:
            hd, rows = ex_rows(e)
            with open('%s/%s.csv' % (d, e['id']), 'w', newline='') as f:
                w = _csv.writer(f); w.writerow(['# ' + re.sub(r'\*\*', '', e['claim'])]); w.writerow(['# Source: ' + e['source']]); w.writerow(hd); w.writerows(rows)
            for r in rows:
                for j, name in enumerate(hd[1:-1], 1):
                    wa.writerow([e['id'], re.sub(r'\*\*', '', e['claim']), r[0], name, r[j], r[-1], e['source'], e['link'][1]])
write_exhibit_csvs()
import chartpack
print('chart pack sheets', chartpack.build('data/downloads/hospital-price-watch-charts.xlsx', sorted(EXHIBITS, key=_ex_order), ex_rows, BASE,
      lambda t: re.sub(r'\*\*', '', t), lambda e: '%s > %s' % (e['tags'][0][1], e['tags'][0][3]) if e.get('tags') else ''))
write_embeds()
themes_page.build(os.getcwd(), H, head, header, tail, write, _EXN, r_ex, RESEARCH, BRIEFS)
import reports_page
reports_page.build(H, head, header, tail, write, _EXN, bold, chart)
import stories_page
stories_page.build(os.getcwd(), H, head, header, tail, write)
def r_brief(b):
    return '<li class="row" %s><div><h3><a href="%s" target="_blank" rel="noopener">%s</a></h3><p>%s</p><div class="by">%s</div>%s</div><div class="side">%s</div></li>' % (attrs(b), H(b['url']), H(b['title']), H(b['summary']), H(b['by']), tags(b), H(b['datelabel']))
def r_news(n):
    note = '<div class="by">%s</div>' % H(n['note']) if n.get('note') else ''
    return '<li class="row" %s><div><div class="meta" style="font-weight:600;color:var(--accent-ink);margin-bottom:4px">%s</div><h3><a href="%s" target="_blank" rel="noopener">%s</a></h3>%s%s</div><div class="side">%s</div></li>' % (attrs(n), H(n['outlet']), H(n['url']), H(n['title']), note, tags(n), H(n['datelabel']))
def r_res(r):
    return '<li class="row" %s><div><h3><a href="%s" target="_blank" rel="noopener">%s</a></h3><div class="by">%s</div>%s</div><div class="side">%s</div></li>' % (attrs(r), H(r['url']), H(r['title']), H(r['by']), tags(r), H(r['datelabel']))

listpage('exhibits.html', 'Exhibits: hospital finance and price charts | Hospital Price Watch', 'Exhibits', 'One chart, one sentence, one source. Search, filter, download the numbers, or copy a citation.',
  'Charts on California and U.S. hospital finances, prices, and premiums, each with a one-line takeaway and its source.', EXHIBITS, r_ex, 'exhibits', 'grid',
  '<p class="src" style="margin-top:28px;max-width:70ch">"Computed from data" charts are calculated when the site is built from the public data files it uses (HCAI, AHRQ, Census, BLS, CMS, SHADAC), so they update when the data do. "Published findings" restate a named study or survey and link to it. Hospitals whose reporting period was shorter than a year are left out of the yearly figures. Download every chart\'s numbers: <a href="data/downloads/hospital-price-watch-charts.xlsx" download>Excel workbook, one sheet per chart</a> or <a href="data/downloads/exhibits_all.csv" download>one CSV</a>.</p>', order=_ex_order)
also = '<div style="margin-top:32px;padding:22px 24px;border:1px solid var(--rule);border-radius:var(--r-lg);background:var(--wash)"><h2 style="font-size:1.15rem;margin-bottom:10px">More questions the Center\'s California brief series takes up</h2><ul style="margin:0;padding-left:20px;color:var(--ink-2)">%s</ul><p class="src" style="margin:12px 0 0">See the Center\'s <a href="https://sites.usc.edu/improvinghealth/issue-briefs/" target="_blank" rel="noopener">issue briefs page</a> for what is published so far.</p></div>' % ''.join('<li>%s</li>' % H(q) for q in BRIEFS_ALSO)
listpage('briefs.html', 'Issue briefs on California hospital finances and prices | Hospital Price Watch', 'Issue briefs', 'Short data briefs from the USC Center for Health Financing, Policy, and Management, built on California hospital disclosure data. Longer studies and other researchers\' reports are on the Research page.',
  'Issue briefs from the USC Center for Health Financing, Policy, and Management on California hospital finances and prices.', BRIEFS, r_brief, 'issue briefs', 'rows', also)
# news.html is rendered by tools/news/build_news.py from data/news.json (RSS pipeline), external_briefs.json and events.json
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'news'))
import build_news
_news_stats = build_news.build(os.getcwd(), H, head, header, tail, write, TOPICS, BRIEFS, BRIEFS_ALSO)
import rss; rss.write(os.getcwd(), BASE)
import research_page
print('research', research_page.build(os.getcwd(), H, head, header, tail, write, RESEARCH, BRIEFS))

import afford_page, afford_story, hospital_prices_page, sources_page, districts_page, profiles_page, counties_page
afford_page.build(os.getcwd(), H, head, header, tail, write)
afford_story.build(os.getcwd(), H, head, header, tail, write)
hospital_prices_page.build(os.getcwd(), H, head, header, tail, write)
sources_page.build(os.getcwd(), H, head, header, tail, write)
districts_page.build(os.getcwd(), H, head, header, tail, write)
_, HSLUG = profiles_page.build(os.getcwd(), H, head, header, tail, write)
counties_page.build(os.getcwd(), H, head, header, tail, write, HSLUG)

# ---------------- home ----------------
_look = dict(SITE)['Look up']
import json as _j, datetime as _dt
# "In the news this month": the chart sub-topics with the most news items in the last 30 days (a count, not a pick)
_back = {}
for _c, _fs in cards.NEWS_MAP.items():
    for _f in _fs: _back.setdefault(_f, _c)   # a feed tag shared by two sub-topics counts for the first
_cut = (_dt.date.today() - _dt.timedelta(days=30)).isoformat()
_cnt = {}
for _it in cards.NEWS:
    if (_it.get('date') or '') >= _cut and _it.get('place') != 'state':
        for _c in {_back[f] for f in (_it.get('subtopics') or []) if f in _back}:
            _cnt[_c] = _cnt.get(_c, 0) + 1
_subname = {'%s/%s' % (t, sl): nm for t, xs in themes_page.SUBS.items() for sl, nm, _, _ in xs}
_top = sorted(_cnt, key=lambda c: -_cnt[c])[:3]
home_trend = ('<p class="trend"><span>In the news this month</span>%s</p>' % ''.join(
    '<a href="theme-%s.html#s-%s">%s</a>' % (c.split('/')[0], c.split('/')[1], H(_subname[c])) for c in _top)) if len(_top) == 3 else ''
home_look = ''.join('<a class="lk" href="%s">%s<b>%s</b><span>%s</span></a>' % (f, nav.icon(f), t, d) for f, t, d in _look)
home_about = ''.join('<a href="%s">%s</a>' % (f, t) for f, t, _ in dict(SITE)['About'])
home = head('Hospital Price Watch: California hospital finances and prices', "Real financial data from every California hospital, plus the research that explains it. Charts, issue briefs, news, and a data explorer built on the state's public disclosures.", 'index.html') + header('index.html')
home += """<main id="main">
<section class="hero"><div class="wrap hero-grid">
  <div>
    <h1>California's hospitals, with the books open.</h1>
    <p class="lede" style="margin-top:20px">Financial data from every California hospital, and the research that explains it. Each number on this site names its source.</p>
    <form class="hsearch" role="search" action="#" onsubmit="return false"><label for="hq" class="sr-only">Search the site</label>
      <svg width="20" height="20" viewBox="0 0 17 17" aria-hidden="true"><circle cx="7" cy="7" r="5.5" fill="none" stroke="currentColor" stroke-width="1.8"/><path d="M11.2 11.2 L15.5 15.5" stroke="currentColor" stroke-width="1.8" stroke-linecap="round"/></svg>
      <input id="hq" type="search" autocomplete="off" placeholder="Search a hospital, county, ZIP code or topic"></form>
    <p class="hero-go"><a href="#topics">Browse the five topics</a><a href="#lookup">Look up a hospital or place</a></p>
    %s
  </div>
  <figure class="hero-map" aria-label="Map of California hospitals that cycles through four measures">
    <div class="map-tabs" id="map-tabs" role="group" aria-label="Map measure"></div>
    <div id="map" role="img" aria-label="Map of California hospitals, colored by the selected measure and changing smoothly from 2012 to 2024."><div class="map-loading">Loading the map&hellip;</div></div>
    <p class="map-stat" id="map-stat" aria-live="off"></p>
    <div class="map-ctl"><button type="button" class="btn ghost sm" id="map-play" aria-label="Pause the map animation">Pause</button><input type="range" id="map-year" min="2012" max="2024" step="0.01" value="2023" aria-label="Fiscal year"><output id="map-fy" for="map-year">FY2023</output></div>
    <figcaption><span class="key" id="map-key"></span><span class="small" id="map-note">Dots sit at city centers, not street addresses.</span></figcaption>
  </figure>
</div></section>
%s
<section class="band themes-band" id="topics"><div class="wrap">
  <div class="band-head"><h2>Topics</h2><span class="band-links"><a href="dashboard.html">Key numbers at a glance</a><a href="exhibits.html">All charts</a></span></div>
  <p class="band-lede">Five questions, from what a family pays for coverage to whether the local hospital stays open. Each topic has key numbers, a short story, charts by sub-topic, news and research.</p>
  %s
</div></section>
<section class="band tinted" id="lookup"><div class="wrap">
  <div class="band-head"><h2>Look up</h2></div>
  <p class="band-lede">Find one hospital, county or district, or chart them all yourself.</p>
  <div class="lk-grid">%s</div>
</div></section>
<section class="band tinted"><div class="wrap method">
  <div><h2>About the numbers</h2></div>
  <div><p>Hospital-level figures come from California's Hospital Annual Financial Disclosure data. Everything else is a published finding, cited by author, outlet and date. If a method is borrowed, we say whose it is.</p><p class="about-links">%s</p></div>
</div></section>
</main>
""" % (home_trend, latest.rail(os.getcwd(), BRIEFS, RESEARCH, cards.NEWS), themes_page.tiles(H, _EXN), home_look, home_about)
home = home.replace('<link rel="stylesheet" href="site.css">\n', '<link rel="stylesheet" href="site.css">\n<link rel="stylesheet" href="home.css">\n<link rel="stylesheet" href="themes.css">\n')
home = home.replace('</head>', '</head>', 1)
write('index.html', home + tail('<script src="home.js"></script>\n'))

# ---------------- about ----------------
about = head('About Hospital Price Watch and how we source numbers', 'What Hospital Price Watch is, who is behind the research, and the rules for how every number is sourced.', 'about.html') + header('about.html')
about += '''<main id="main"><div class="page-head"><div class="wrap"><h1>About</h1><p class="lede">An independent companion to the USC Center for Health Financing, Policy, and Management.</p></div></div>
<div class="wrap aside-grid"><nav class="toc" aria-label="On this page"><a href="#site">The site</a><a href="#center">The Center</a><a href="#method">How we source numbers</a><a href="#data">Data and limits</a><a href="#cite">Cite this</a></nav>
<div class="prose">
<h2 id="site" style="margin-top:0">The site</h2>
<p>Hospital Price Watch collects California hospital financial data and the research around hospital prices and health care affordability in one place. It is built on the Center's published work and on the state's public hospital disclosures. It is a prototype and is not yet on its own domain.</p>
<h2 id="center">The Center</h2>
<p>The Center for Health Financing, Policy, and Management was established in 1996 within the USC Sol Price School of Public Policy. It is led by Glenn Melnick, PhD, Blue Cross of California Chair in Health Care Finance and Senior Scholar at the USC Leonard D. Schaeffer Center for Health Policy &amp; Economics. Its mission is to expand knowledge that improves health care, health system performance and the management of health services.</p>
<p><a href="https://sites.usc.edu/improvinghealth/" target="_blank" rel="noopener">Visit the Center's official site</a></p>
<h2 id="method">How we source numbers</h2>
<h3>Primary data</h3>
<p>Every hospital-level statistic comes directly from California's Hospital Annual Financial Disclosure Data, collected by the Department of Health Care Access and Information (HCAI). Hospitals report income statements, payer mix and utilization every year.</p>
<h3>Published research</h3>
<p>Every other finding is cited by name: journal or outlet, author, year. We do not restate a finding without saying where it came from, and exhibits that restate a finding link to it.</p>
<h3>When we build on someone else's method</h3>
<p>If this site applies an analytical framework developed elsewhere, such as a financial-distress index or an affordability model, we say so directly: <em>method adapted from [source], applied to California data by Hospital Price Watch.</em> A borrowed method, openly credited, is still real research. The same method with the source removed is not.</p>
<h3>News</h3>
<p>News and commentary are picked by hand and checked before they are listed. The site has no backend, so the list does not update itself.</p>
<h2 id="data">Data and limits</h2>
<ul>
<li>441 California hospitals, fiscal years 2012 to 2024. A fiscal year is the year the reporting period ends. The state's FY2023 file has 449 records because eight hospitals filed a second, short report after a change of operator or fiscal year; the short reports (under a year) are not counted as separate hospitals.</li>
<li>FY2024 figures are from HCAI's audited October 2026 re-release; FY2025 is not shown until most hospitals' reports are final. Reports covering less than a full year are left out of yearly figures.</li>
<li>Map positions are city centers from the Census Gazetteer, not street addresses. 27 hospitals could not be placed and are not on the map.</li>
<li>Medians are used throughout so a few very large or very small hospitals do not drive results.</li>
</ul>
<p><a href="https://github.com/ckgk5hz-usc/hospital-price-watch/blob/main/data/README.md" target="_blank" rel="noopener">Full data notes and known gaps</a></p>
<h2 id="cite">Cite this</h2>
<p>Hospital Price Watch, built on HCAI Hospital Annual Financial Disclosure Data. When you use a chart, cite the source named under it as well.</p>
</div></div></main>
'''
write('about.html', about + tail('<script>(function(){var l=[].slice.call(document.querySelectorAll(".toc a"));var s=l.map(function(a){return document.getElementById(a.getAttribute("href").slice(1));});if(!("IntersectionObserver" in window))return;var io=new IntersectionObserver(function(e){e.forEach(function(x){if(x.isIntersecting){l.forEach(function(a){a.classList.remove("on")});l[s.indexOf(x.target)].classList.add("on")}})},{rootMargin:"-20% 0px -70% 0px"});s.forEach(function(x){io.observe(x)})})();</script>\n'))

# ---------------- redirect stubs for the earlier prototype URLs ----------------
for f, to in (('california.html', 'exhibits.html?place=ca'), ('nation.html', 'exhibits.html?place=us')):
    write(f, '<!doctype html><html lang="en"><head><meta charset="utf-8"><title>Moved | Hospital Price Watch</title><meta name="robots" content="noindex"><link rel="canonical" href="%sexhibits.html"><meta http-equiv="refresh" content="0; url=%s"></head><body><p>This page moved to <a href="%s">%s</a>.</p></body></html>\n' % (BASE, to, to, to))
# explorer.html is hand-written; keep its header and footer in sync with the other pages
import re as _re
ex = open('explorer.html').read()
ex = _re.sub(r'<!--HEADER-->.*?<!--/HEADER-->', lambda m: '<!--HEADER-->\n' + header('explorer.html') + '<!--/HEADER-->', ex, flags=_re.S)
mini = ''.join('<a href="%s">%s</a>' % (f, t) for lab, x in SITE for f, t in ([(x, lab)] if isinstance(x, str) else [(a, b) for a, b, _ in x]) if f != 'explorer.html')
ex = _re.sub(r'<!--MININAV-->.*?<!--/MININAV-->', lambda m: '<!--MININAV--><nav class="mini" aria-label="Site">' + mini + '</nav><!--/MININAV-->', ex, flags=_re.S)
_meta = ('<meta property="og:type" content="website"><meta property="og:site_name" content="Hospital Price Watch"><meta property="og:title" content="Data explorer: California hospital finances">'
         '<meta property="og:url" content="%sexplorer.html"><meta property="og:image" content="%sog.png"><meta name="twitter:card" content="summary_large_image">\n' % (BASE, BASE)
         + seo.ld_tag([seo.ld_breadcrumb('explorer.html')] + seo.EXTRA_LD['explorer.html']))
ex = _re.sub(r'<!--SEO-->.*?<!--/SEO-->\n?', '', ex, flags=_re.S).replace('<link rel="icon" type="image/svg+xml" href="favicon.svg">', '<!--SEO-->' + _meta + '<!--/SEO-->\n<link rel="icon" type="image/svg+xml" href="favicon.svg">', 1)
ex = _re.sub(r'<!--FOOTER-->.*?<!--/FOOTER-->', lambda m: '<!--FOOTER-->\n' + FOOTER + '<!--/FOOTER-->', ex, flags=_re.S)
write('explorer.html', ex)
import whatsnew_page
print('whats new entries', whatsnew_page.build(os.getcwd(), H, head, header, tail, write, BRIEFS, RESEARCH))
import dashboard_page
print('dashboard indicators', dashboard_page.build(H, head, header, tail, write, _EXN))
import glossary_page
glossary_page.build(os.getcwd(), H, head, header, tail, write)

def search_index():
    """data/search.json: every page, theme, chart, hospital, district, glossary term and reading, for the header search."""
    import json as _json
    rows = []
    for lab, x in SITE:
        for f, t, d in ([(x, lab, ONE.get(x, ''))] if isinstance(x, str) else x):
            rows.append(['Page', t, d, f])
    for f, t, d in INNER:
        rows.append(['Page', t, d, f])
    for th in themes_page.THEMES:
        for sl, nm, intro, _ in themes_page.SUBS[th['slug']]:
            rows.append(['Page', '%s > %s' % (th['name'], nm), intro, 'theme-%s.html#s-%s' % (th['slug'], sl)])
        if th['slug'] in themes_page.STORIES:
            u, t = themes_page.STORIES[th['slug']]
            rows.append(['Story', t, 'A visual story from the %s theme' % th['name'], u])
    for e in EXHIBITS:
        rows.append(['Chart', re.sub(r'\*\*', '', e['claim']), '; '.join('%s > %s' % (g[1], g[3]) for g in e['tags']) + '. ' + e['source'][:110], 'exhibits.html#' + e['id']])
    for r in _json.load(open('data/profiles/list.json')):
        rows.append(['Hospital', r[1], '%s, %s County' % (r[2], r[3]), 'h/%s.html' % r[6]])
    dz = _json.load(open('data/districts.json'))
    for k, v in sorted(dz['districts'].items()):
        rows.append(['District', '%s (CA-%d)' % (v['name'], int(k)), ', '.join(v['places'][:6]) + '; ' + ', '.join(x[0] for x in v['counties'][:3]), 'districts.html?d=%d' % int(k)])
    cz = _json.load(open('data/counties.json'))
    for c, v in cz['counties'].items():
        rows.append(['County', '%s County' % c, '%d general-acute hospital%s; %s residents' % (v['hosp'], '' if v['hosp'] == 1 else 's', format(v['pop'], ',')), 'c/%s.html' % re.sub(r'[^a-z0-9]+', '-', c.lower()).strip('-')])
    for sl, t, d, g in glossary_page.terms():
        rows.append(['Glossary', t, d, 'glossary.html#' + sl])
    for r in BRIEFS + RESEARCH:
        rows.append(['Reading', r['title'], r.get('by', ''), r['url']])
    open('data/search.json', 'w').write(_json.dumps(rows, separators=(',', ':'), ensure_ascii=False))
    return len(rows)
print('search entries', search_index())

def feed():
    """feed.xml: an RSS feed of the Center's issue briefs and research, Melnick's public appearances, and site updates."""
    import json as _json, datetime as _dt
    from email.utils import format_datetime
    X = lambda t: html.escape(str(t), quote=True)
    items = []
    for b in BRIEFS:
        if 'Melnick' in b.get('by', ''):
            items.append((b['date'], 'Issue brief: ' + b['title'], b['url'], b.get('summary', '')))
    for e in _json.load(open('data/events.json'))['items']:
        if e.get('date'):
            items.append((e['date'], '%s: %s (%s)' % (e['format'], e['title'], e['host']), e['url'], e.get('about', '')))
    for c in _json.load(open('data/changelog.json'))['items']:   # site updates
        items.append((c['date'], 'Site update: ' + c['title'], BASE + c['link'], c['what']))
    for r in RESEARCH:   # the Center's papers (a chart's data date moves on every rebuild, so charts are not listed)
        if 'Melnick' in r.get('by', ''):
            items.append((r['date'], 'Research: ' + r['title'], r['url'], r.get('by', '')))
    items = sorted(items, key=lambda x: x[0], reverse=True)[:40]
    day = lambda d: format_datetime(_dt.datetime.strptime(d[:10], '%Y-%m-%d').replace(tzinfo=_dt.timezone.utc))
    body = ''.join('<item><title>%s</title><link>%s</link><guid isPermaLink="false">%s|%s</guid><pubDate>%s</pubDate><description>%s</description></item>' % (X(t), X(u), X(u), X(d), day(d), X(sm)) for d, t, u, sm in items)
    open('feed.xml', 'w').write('<?xml version="1.0" encoding="UTF-8"?>\n<rss version="2.0"><channel><title>Hospital Price Watch</title><link>%s</link><description>New issue briefs and research from the USC Center for Health Financing, Policy, and Management, public appearances by Glenn Melnick, and updates to this site.</description><language>en-us</language>%s</channel></rss>\n' % (BASE, body))
    return len(items)
print('feed items', feed())
# 404: served at whatever address was missing, so links resolve from the site root
nf = head('Page not found | Hospital Price Watch', 'This page does not exist. Search the site or start from one of its five sections.', '404.html')
nf = nf.replace('<meta charset="utf-8">', '<meta charset="utf-8">\n<base href="%s">\n<meta name="robots" content="noindex">' % BASE, 1) + header('404.html')
nf += '''<main id="main"><div class="page-head"><div class="wrap"><h1>This page isn\u2019t here</h1><p class="lede">The address may be old or mistyped. Search for a hospital, county, ZIP code or topic, or start from a section below.</p>
<p style="margin-top:20px"><button type="button" class="btn" onclick="window.openSearch && window.openSearch('')">Search the site</button></p></div></div>
<section class="next-steps" style="margin-top:0"><div class="wrap"><div class="ns-grid">%s</div></div></section></main>
''' % ''.join('<a class="ns" href="%s"><b>%s</b><span>%s</span></a>' % (u, t, d) for u, t, d in [('index.html#topics', 'Topics', 'Five questions about California health care costs'), ('index.html#lookup', 'Look up', 'A hospital, county or district'), ('news.html', 'News', 'Coverage, Premium Watch and interviews'), ('briefs.html', 'Research', 'Issue briefs and reports'), ('about.html', 'About', 'Who is behind the site and how numbers are sourced')])
write('404.html', nf + tail())
print('sitemap pages', seo.sitemap(os.getcwd()))
print('built')
