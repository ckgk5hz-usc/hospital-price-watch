"""Renders news.html (static, SEO-friendly): the news section of data/news.json, Premium Watch and data/events.json.
feed() is shared with the Research page (tools/research_page.py).
Called from tools/build.py. JS (news.js) only switches tabs and filters; with JS off every section is visible."""
import json, os, sys, datetime as dt
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from classify import SUBGROUPS, TAX
import badges
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import themes_page


def feed(H, items, fid, noun, types, url_state=False):
    """One filterable list of feed items (news or research): scope, theme, sub-topic and type. news.js runs every .feed on a page;
    the one marked data-url keeps its filters in the address."""
    def pretty(d):
        try:
            return dt.date.fromisoformat(d).strftime('%B %-d, %Y')
        except Exception:
            return d
    def chips(i):
        c = badges.html_badges(i)
        tg = themes_page.news_tags(i)[:2]
        c += ''.join('<a class="chip ttag" style="--tc:%s" href="theme-%s.html#s-%s"><b>%s</b><span class="ts">%s</span></a>' % (g[4], g[0], g[2], H(g[1]), H(g[3])) for g in tg) or '<span class="chip">Policy</span>'
        return '<div class="tags">%s</div>' % c
    def row(i):
        summ = '<p>%s</p>' % H(i['summary']) if i.get('summary') else ''
        tg = themes_page.news_tags(i)
        th = ' '.join(sorted({g[0] for g in tg} | {g[0] + '/' + g[2] for g in tg})) or 'policy'
        sc = 'california' if i['place'] == 'california' else ('state' if i['place'] == 'state' else 'national')
        return ('<li class="row" data-kind="%s" data-scope="%s" data-state="%s" data-themes="%s"><div><div class="meta" style="font-weight:600;color:var(--accent-ink);margin-bottom:4px">%s</div>'
                '<h3><a href="%s" target="_blank" rel="noopener">%s</a></h3>%s%s</div><div class="side">%s</div></li>') % (
            badges.kind(i).lower(), sc, H(i.get('state') or ''), th, H(i['source']), H(i['url']), H(i['title']), summ, chips(i), H(pretty(i['date'])))
    n = lambda sc: sum(1 for i in items if i['place'] == sc)
    states = sorted({i['state'] for i in items if i['place'] == 'state' and i.get('state')})
    tcount = {}
    for i in items:
        tg = themes_page.news_tags(i)
        for k in ({g[0] for g in tg} | {g[0] + '/' + g[2] for g in tg}) or {'policy'}:
            tcount[k] = tcount.get(k, 0) + 1
    theme_bar = '<div class="news-themes" role="group" aria-label="Theme"><button type="button" class="nt on" data-nt="" aria-pressed="true">All themes</button>' + ''.join(
        '<button type="button" class="nt" data-nt="%s" aria-pressed="false" style="--tc:%s">%s <span class="count">%d</span></button>' % (t['slug'], t['color'], H(t['name']), tcount.get(t['slug'], 0)) for t in themes_page.THEMES if tcount.get(t['slug'])) + (
        '<button type="button" class="nt" data-nt="policy" aria-pressed="false" style="--tc:#6b7485">Policy <span class="count">%d</span></button>' % tcount['policy'] if tcount.get('policy') else '') + '</div>'
    sub_opts = '<option value="">All sub-topics</option>' + ''.join('<option value="%s/%s" data-parent="%s">%s (%d)</option>' % (t['slug'], sl, t['slug'], H(nm), tcount[t['slug'] + '/' + sl])
        for t in themes_page.THEMES for sl, nm, _, _ in themes_page.SUBS[t['slug']] if tcount.get(t['slug'] + '/' + sl))
    kc = {}
    for i in items: kc[badges.kind(i)] = kc.get(badges.kind(i), 0) + 1
    kind_opts = '<option value="">All types</option>' + ''.join('<option value="%s">%s (%d)</option>' % (k.lower(), k, kc[k]) for k in types if kc.get(k))
    return ('<div class="feed" id="%s"%s><div class="seg" role="group" aria-label="Scope"><button type="button" class="opt" data-scope="all" aria-pressed="true">All <span class="count">%d</span></button>'
      '<button type="button" class="opt" data-scope="national" aria-pressed="false">National <span class="count">%d</span></button>'
      '<button type="button" class="opt" data-scope="california" aria-pressed="false">California <span class="count">%d</span></button>'
      '<button type="button" class="opt" data-scope="state" aria-pressed="false">By state <span class="count">%d</span></button>'
      '<label class="state-pick" hidden><span class="sr">Choose a state</span><select class="f-state"><option value="">All states</option>%s</select></label>'
      '<label class="topic-pick f-subpick" hidden><span class="sr">Filter by sub-topic</span><select class="f-sub">%s</select></label>'
      '<label class="topic-pick"><span class="sr">Filter by type</span><select class="f-kind">%s</select></label></div>%s'
      '<ul class="rows f-list">%s</ul><p class="empty f-empty" hidden>No %s matches these filters. The feeds are checked daily.</p></div>') % (
        fid, ' data-url' if url_state else '', len(items), n('national'), n('california'), n('state'), ''.join('<option>%s</option>' % H(x) for x in states), sub_opts, kind_opts, theme_bar,
        ''.join(row(i) for i in items), noun)

def build(ROOT, H, head, header, tail, write, TOPICS, BRIEFS, BRIEFS_ALSO):
    def load(name, default):
        try:
            return json.load(open(os.path.join(ROOT, 'data', name), encoding='utf-8'))
        except Exception:
            return default
    news = load('news.json', {'items': [], 'feeds': [], 'mode': 'unknown', 'generated': ''})
    events = load('events.json', {'items': []})['items']
    items = sorted(news['items'], key=lambda i: i['date'], reverse=True)

    def pretty(d):
        try:
            return dt.date.fromisoformat(d).strftime('%B %-d, %Y')
        except Exception:
            return d
    def place_label(i): return i['state'] if i['place'] == 'state' else ('California' if i['place'] == 'california' else 'National')
    def chips(i, topics=True):
        c = badges.html_badges(i)
        if topics:
            tg = themes_page.news_tags(i)[:2]
            c += ''.join('<a class="chip ttag" style="--tc:%s" href="theme-%s.html#s-%s"><b>%s</b><span class="ts">%s</span></a>' % (g[4], g[0], g[2], H(g[1]), H(g[3])) for g in tg) or '<span class="chip">Policy</span>'
        return '<div class="tags">%s</div>' % c
    def news_row(i):
        summ = '<p>%s</p>' % H(i['summary']) if i.get('summary') else ''
        ver = {'llm-verified': 'Labels checked by a model', 'rules-only': 'Labels set by keyword rules', 'hand-checked': 'Picked and checked by hand'}.get(i.get('verified_by'), '')
        tg = themes_page.news_tags(i)
        th = ' '.join(sorted({g[0] for g in tg} | {g[0] + '/' + g[2] for g in tg})) or 'policy'
        return ('<li class="row" data-kind="' + badges.kind(i).lower() + '" data-scope="%s" data-state="%s" data-topics="%s" data-subs="%s" data-themes="' + th + '"><div><div class="meta" style="font-weight:600;color:var(--accent-ink);margin-bottom:4px">%s</div>'
                '<h3><a href="%s" target="_blank" rel="noopener">%s</a></h3>%s%s</div><div class="side">%s<br><span title="%s">%s</span></div></li>') % (
            'california' if i['place'] == 'california' else ('state' if i['place'] == 'state' else 'national'), H(i.get('state') or ''), H(' '.join(i.get('topics', []))), H(' '.join(i.get('subtopics', []))), H(i['source']),
            H(i['url']), H(i['title']), summ, chips(i), H(pretty(i['date'])), H(ver), H({'llm-verified': 'model-checked', 'rules-only': 'rules-checked', 'hand-checked': 'hand-checked'}.get(i.get('verified_by'), '')))
    items = [i for i in items if (i.get('section') or badges.section(i)) == 'news']
    gen = pretty(news.get('generated', '')[:10]) if news.get('generated') else 'not yet'
    mode = news.get('mode', '')
    mode_txt = 'A model double-checked each item\'s relevance and labels.' if mode.startswith('llm') else 'Items were labeled by keyword rules.'
    bad = [f['name'] for f in news.get('feeds', []) if not f.get('ok')]
    feeds_txt = ', '.join(sorted({f['name'] for f in news.get('feeds', []) if f.get('ok') and f['name'] not in badges.RESEARCH_SOURCES}))
    current = ('<section class="panel" id="news" data-panel="news"><h2 class="ph">Coverage</h2>'
      '<p class="lede2">Reporting from newsrooms and the health care trade press. Studies, reports and analyses from research groups are on the <a href="research.html#latest">Research</a> page.</p>%s'
      '<p class="src" style="margin-top:20px;max-width:75ch">Updated %s from public RSS feeds (%s). Headlines, snippets and dates are the publisher\'s own. Only stories about hospital prices and finances, insurance costs and affordability are kept, and a daily sorting step sends work from research groups to the Research page, drops sponsored posts and removes duplicates. Badges: where the story is about; News or Commentary (opinion pages); Subscriber when it is behind a paywall. %s%s</p></section>') % (
        feed(H, items, 'news-feed', 'story', badges.NEWS_TYPES, url_state=True), H(gen), H(feeds_txt), H(mode_txt), (' Feeds that failed on the last run: %s.' % H(', '.join(bad))) if bad else '')

    def ev_row(e):
        links = ''.join(' <a href="%s" target="_blank" rel="noopener">%s</a>' % (H(l['url']), H(l['label'])) for l in e.get('links', []))
        note = '<div class="by">%s</div>' % H(e['check_note']) if e.get('check_note') else ''
        if e.get('quote'): note = '<blockquote class="ev-q">%s</blockquote>' % H(e['quote']) + note
        return ('<li class="row"><div><div class="meta" style="font-weight:600;color:var(--accent-ink);margin-bottom:4px">%s</div><h3><a href="%s" target="_blank" rel="noopener">%s</a></h3>'
                '<div class="by">%s</div><p>%s%s</p>%s</div><div class="side">%s</div></li>') % (H(e['format']), H(e['url']), H(e['title']), H(e['host']), H(e['about']), (' Slides:' + links) if links else '', note, H(e['datelabel']))
    evs = sorted(events, key=lambda x: x.get('date') or '0000', reverse=True)
    eventsec = ('<section class="panel" id="events" data-panel="events"><h2 class="ph">Melnick in the press: interviews, quotes and talks</h2>'
      '<p class="lede2">Public appearances by Glenn Melnick and the Center: interviews, testimony, podcasts, workshops and seminars. Only material anyone can open is listed. Each entry was opened and read before it was added.</p>'
      '<ul class="rows">%s</ul><p class="src" style="margin-top:20px;max-width:75ch">Hand-checked. A weekly scan of Google News and the USC Schaeffer and Price feeds lists possible new appearances in a review queue, and nothing is listed here until someone has opened it and confirmed it.</p></section>') % ''.join(ev_row(e) for e in evs)

    prem = load('premiums.json', {'items': [], 'generated': ''})
    TIER_LABEL = load('source_policy.json', {'labels': {}})['labels']
    import sort_items
    on_research = {sort_items.norm_u(i['url']) for i in news['items'] if i.get('section') == 'research'}
    pitems = sorted([i for i in prem['items'] if sort_items.norm_u(i['url']) not in on_research], key=lambda i: i['date'], reverse=True)   # a study already on Research is not repeated here
    cov = load('coveredca_data.json', {'items': []})['items']
    def prem_row(i):
        pl = 'california' if i['place'] == 'california' else ('state' if i['place'] == 'state' else 'national')
        chips = '<span class="chip accent">%s</span>' % H(place_label(i))
        if i['place'] == 'california': chips += '<span class="chip%s">%s</span>' % (' strong' if i.get('kind', 'premium') == 'premium' else '', 'Premium increase' if i.get('kind', 'premium') == 'premium' else 'Costs and coverage')
        if i.get('tier') in TIER_LABEL: chips += '<span class="chip">%s</span>' % H(TIER_LABEL[i['tier']])
        if i.get('figure'): chips += '<span class="chip">%s in headline</span>' % H(i['figure'])
        if i.get('found_via') == 'hand-checked': chips += '<span class="chip">hand-checked</span>'
        return ('<li class="row" data-scope="%s" data-state="%s"><div><div class="meta" style="font-weight:600;color:var(--accent-ink);margin-bottom:4px">%s</div>'
                '<h3><a href="%s" target="_blank" rel="noopener">%s</a></h3><div class="tags">%s</div></div><div class="side">%s</div></li>') % (
            pl, H(i.get('state') or ''), H(i['source']), H(i['url']), H(i['title']), chips, H(pretty(i['date'])))
    p_ca = sum(1 for i in pitems if i['place'] == 'california'); p_st = sum(1 for i in pitems if i['place'] == 'state'); p_na = sum(1 for i in pitems if i['place'] == 'national')
    p_states = sorted({i['state'] for i in pitems if i['place'] == 'state' and i.get('state')})
    p_opts = '<option value="">All states</option>' + ''.join('<option>%s</option>' % H(x) for x in p_states)
    def cov_group(title, rows):
        return '<h3 style="font-size:1rem;margin:14px 0 6px">%s</h3><ul class="plain">%s</ul>' % (H(title), ''.join(
            '<li><a href="%s" target="_blank" rel="noopener">%s</a>%s</li>' % (H(r['url']), H(r['title']), (' <span class="small">added %s</span>' % H(pretty(r['first_seen']))) if r['first_seen'] not in ('baseline',) else '') for r in rows))
    secs = {}
    for r in cov: secs.setdefault(r['section'], []).append(r)
    # Plan files run back a decade, so show the two newest plan years; the page's other sections are linked in full.
    prod = secs.get('Products, Networks, & Premiums', [])
    pyears = sorted({r['title'][:4] for r in prod if r['title'][:4].isdigit()}, reverse=True)[:2]
    cov_html = cov_group('Products, networks and premiums, ' + ' and '.join(reversed(pyears)), [r for r in prod if r['title'][:4] in pyears]) if pyears else ''
    cov_html += ''.join(cov_group(k, secs[k]) for k in ('Enrollment Dashboards', 'Enrollment Data Snapshots', 'Health Plan Performance Report') if k in secs)
    if not cov_html:
        cov_html = '<p class="src">The document list could not be read from Covered California\'s page. <a href="https://hbex.coveredca.com/data-research/" target="_blank" rel="noopener">Open the page directly</a>.</p>'
    premiums = ('<section class="panel" id="premiums" data-panel="premiums"><h2 class="ph">Premium watch</h2>'
      '<p class="lede2">Stories announcing or measuring health insurance premium increases: Covered California and other individual-market rates, employer plans, Medicare and federal-employee premiums. The California tab also carries California stories on health costs, coverage and affordability, marked &ldquo;Costs and coverage&rdquo;; the other tabs list premium increases only.</p>'
      '<div class="seg" role="group" aria-label="Scope"><button type="button" class="opt" data-pscope="california" aria-pressed="true">California <span class="count">%d</span></button>'
      '<button type="button" class="opt" data-pscope="state" aria-pressed="false">Other states <span class="count">%d</span></button>'
      '<button type="button" class="opt" data-pscope="national" aria-pressed="false">National and employer <span class="count">%d</span></button>'
      '<label class="state-pick" hidden><span class="sr">Choose a state</span><select id="pstate-select">%s</select></label></div>'
      '<ul class="rows" id="prem-list">%s</ul><p class="empty" id="prem-empty" hidden>Nothing here yet.</p>'
      '<div class="also"><h3>Covered California data and research</h3><p class="src" style="margin:0 0 4px;max-width:75ch">Links copied from <a href="https://hbex.coveredca.com/data-research/" target="_blank" rel="noopener">Covered California\'s Data &amp; Research page</a>, which is checked daily. The page shows no dates; &ldquo;added&rdquo; is the day this site first saw a link.</p>%s</div>'
      '<p class="src" style="margin-top:20px;max-width:75ch">Updated %s. Only publishers on <a href="sources.html#news">our source list</a> appear here. Headlines, publisher names and dates are copied from Google News search results and from publishers\' own feeds; each link goes to the publisher, and some stories are behind a paywall. We keep a headline only when it matches fixed rules for premium increases (or, on the California tab, for health costs and coverage) (published in <a href="https://github.com/ckgk5hz-usc/hospital-price-watch/blob/main/tools/news/taxonomy.json" target="_blank" rel="noopener">taxonomy.json</a>). No model writes or edits anything shown here. A figure in a headline is the publisher\'s, not ours, and rates described in different stories may not be comparable.</p></section>') % (
        p_ca, p_st, p_na, p_opts, ''.join(prem_row(i) for i in pitems), cov_html, H(pretty(prem.get('generated', '')[:10])) if prem.get('generated') else 'not yet')

    tabs = [('news', 'Coverage', len(items)), ('premiums', 'Premium watch', len(pitems)), ('events', 'Melnick in the press', len(evs))]
    tabbar = '<div class="tabbar" role="tablist" aria-label="News sections">%s</div>' % ''.join(
        '<a role="tab" class="tab" href="#%s" data-tab="%s" aria-selected="false">%s <span class="count">%d</span></a>' % (i, i, H(t), n) for i, t, n in tabs)

    page = head('News on hospital prices and health costs | Hospital Price Watch', 'Daily coverage of hospital prices, finances and health care affordability (national, California, by state), premium increase stories, and Glenn Melnick in the press.', 'news.html',
                '<link rel="stylesheet" href="news.css">\n')
    page += header('news.html')
    page += ('<main id="main"><div class="page-head"><div class="wrap"><h1>News</h1><p class="lede">What newsrooms are reporting on hospital prices, health costs and coverage, updated daily, and Glenn Melnick in the press. For studies and reports, see <a href="research.html">Research</a>.</p></div></div>'
             '<div class="wrap news-wrap">%s%s%s%s</div></main>') % (tabbar, current, premiums, eventsec)
    page += tail('<script src="news.js"></script>\n')
    write('news.html', page)
    return {'premiums': len(pitems), 'items': len(items), 'events': len(evs)}
