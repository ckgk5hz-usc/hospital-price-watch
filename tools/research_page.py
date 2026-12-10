"""research.html: studies, reports and analyses, kept apart from the news.

  From the Center      papers by Glenn Melnick and the Center (RESEARCH entries that name him), newest first
  Reports we've read   other studies and reports the site cites or recommends, each opened and read: RESEARCH entries by
                       others and data/external_briefs.json
  New this month       the research section of the daily feed (data/news.json, sorted by tools/news/sort_items.py): new work
                       from KFF, Health Affairs, CHCF, NASHP, Georgetown CHIR, Peterson-KFF, HCAI and other research groups
The Center's issue briefs have their own page (briefs.html)."""
import datetime as dt, json, os, re, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), 'news'))
import badges, build_news, themes_page


def build(root, H, head, header, tail, write, RESEARCH, BRIEFS):
    feed = json.load(open(os.path.join(root, 'data', 'news.json')))
    latest = sorted([i for i in feed['items'] if (i.get('section') or badges.section(i)) == 'research'], key=lambda i: i['date'], reverse=True)
    ext = json.load(open(os.path.join(root, 'data', 'external_briefs.json')))['items']
    center = sorted([r for r in RESEARCH if 'Melnick' in r.get('by', '')], key=lambda r: r['date'], reverse=True)
    others = [dict(r, org=r['by'].split('. ', 1)[1] if '. ' in r['by'] else r['by'], authors=r['by'].split('. ', 1)[0] if '. ' in r['by'] else '')
              for r in RESEARCH if 'Melnick' not in r.get('by', '')]
    others += [dict(e, by=e['authors'], place='ca') for e in ext]
    others.sort(key=lambda r: r['date'], reverse=True)
    rtype = lambda r: 'Peer-reviewed' if badges.JOURNAL.search(r['url']) else 'Government' if badges.GOV.search(r['url']) else 'Report'

    def tags(r):
        tg = themes_page.read_tags(r)
        place = {'ca': 'California', 'us': 'National'}.get(r.get('place'), '')
        return '<div class="tags"><span class="nbs">%s<span class="nb nb-k">%s</span></span>%s</div>' % (
            '<span class="nb nb-%s">%s</span>' % ('california' if place == 'California' else 'national', place) if place else '', rtype(r),
            ''.join('<a class="chip ttag" style="--tc:%s" href="theme-%s.html"><b>%s</b></a>' % (g[4], g[0], H(g[1])) for g in tg[:2]))

    def row(r, org):
        summ = '<p>%s</p>' % H(r['summary']) if r.get('summary') else ''
        return ('<li class="row"><div><div class="meta" style="font-weight:600;color:var(--accent-ink);margin-bottom:4px">%s</div><h3><a href="%s" target="_blank" rel="noopener">%s</a></h3>%s'
                '<div class="by">%s</div>%s</div><div class="side">%s</div></li>') % (H(org), H(r['url']), H(r['title']), summ, H(r.get('authors') or r['by']), tags(r), H(r['datelabel']))

    center_rows = ''.join(row(r, r['by'].split('. ', 1)[1] if '. ' in r['by'] else 'USC Center for Health Financing, Policy, and Management') for r in center)
    other_rows = ''.join(row(r, r['org']) for r in others)
    month_ago = (dt.date.today() - dt.timedelta(days=31)).isoformat()
    n_month = sum(1 for i in latest if i['date'] >= month_ago)
    jump = ''.join('<a href="#%s">%s <span class="count">%d</span></a>' % (a, t, n) for a, t, n in (
        ('center', 'From the Center', len(center)), ('read', "Reports we've read", len(others)), ('latest', 'New from research groups', len(latest))))
    gen = feed.get('generated', '')[:10]
    out = head('Research on hospital prices, finances and health costs | Hospital Price Watch',
               'Studies and reports on hospital prices, finances and health care affordability: the USC Center\'s papers, reports we have read, and new work from research groups, updated daily.',
               'research.html', '<link rel="stylesheet" href="news.css">\n')
    out += header('research.html')
    out += ('<main id="main"><div class="page-head"><div class="wrap"><h1>Research</h1><p class="lede">Studies, reports and analyses, as opposed to news coverage. '
            'The Center\'s own papers, the reports this site relies on, and new work from research groups as it comes out.</p><nav class="jump" aria-label="On this page">%s</nav></div></div>'
            '<div class="wrap news-wrap">'
            '<section class="rsec" id="center"><h2 class="ph">From the Center</h2><p class="lede2">Peer-reviewed papers and journal commentary by Glenn Melnick and colleagues at the USC Center for Health Financing, Policy, and Management. '
            'Short data reads are on the <a href="briefs.html">issue briefs</a> page.</p><ul class="rows">%s</ul>'
            '<p style="margin-top:16px"><a class="btn ghost sm" href="https://sites.usc.edu/improvinghealth/publications/" target="_blank" rel="noopener">All Center publications</a></p></section>'
            '<section class="rsec" id="read"><h2 class="ph">Reports we\'ve read</h2><p class="lede2">Studies and reports from other researchers, agencies and foundations that charts on this site cite or that bear directly on California hospital prices and costs. Each was opened and read before it was listed.</p><ul class="rows">%s</ul></section>'
            '<section class="rsec" id="latest"><h2 class="ph">New from research groups</h2><p class="lede2">%d new in the last month. Listed automatically from the feeds of research groups, journals and agencies, then kept only if on topic. Not read by us before listing: titles and summaries are the publisher\'s own.</p>%s'
            '<p class="src" style="margin-top:20px;max-width:75ch">Updated %s. Types: Peer-reviewed (a journal article), Analysis (a research group\'s report or brief), Commentary (blog-style analysis such as Health Affairs Forefront), Government (an agency\'s own site). News coverage is on the <a href="news.html">News</a> page.</p></section>'
            '</div></main>') % (jump, center_rows, other_rows, n_month, build_news.feed(H, latest, 'research-feed', 'study', badges.RESEARCH_TYPES), H(gen))
    write('research.html', out + tail('<script src="news.js"></script>\n'))
    return {'center': len(center), 'read': len(others), 'latest': len(latest)}
