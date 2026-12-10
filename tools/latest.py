"""The home page's Latest rail: issue briefs, research, news and Melnick's interviews as one horizontal, snap-scrolling
row of cards (image, publisher, authors, date, title, key line). home.js runs the tabs, arrows, drag and scrubber.

Key line, by kind. Issue brief: the first sentence of our own summary. Interview: Melnick's quote as published, or our
one-line description. News and feed research: the first sentence of the publisher's own feed summary. Listed research: its summary, if any.
News and research come from the two sections of data/news.json (tools/news/sort_items.py), so the same item is never in both tabs.
Images: the publisher's preview image (data/media_images.json, tools/news/fetch_media.py), else a publisher tile."""
import datetime, html, json, os, re, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), 'news'))
import badges, themes_page

H = lambda s: html.escape(str(s), quote=True)
KINDS = [('brief', 'Issue brief', 'Issue briefs', 'briefs.html'), ('research', 'Research', 'Research', 'research.html'),
         ('news', 'News', 'News', 'news.html'), ('interview', 'Interview', 'Interviews', 'news.html#events')]
CAP = {'brief': 8, 'research': 8, 'news': 10, 'interview': 8}      # cards per tab
ALL = {'brief': 3, 'research': 2, 'news': 4, 'interview': 3}       # cards in the mixed "All" view


def first(s, n=170):
    s = ' '.join((s or '').split())
    m = re.match(r'(.+?[.!?])(\s|$)', s)
    s = m.group(1) if m else s
    return s if len(s) <= n else s[:n].rsplit(' ', 1)[0] + '…'


def day(d):
    try:
        x = datetime.date.fromisoformat((d or '')[:10])
    except ValueError:
        return d or ''
    return x.strftime('%b ') + str(x.day) + ', ' + str(x.year)


def split_by(by):
    """'A & B, USC Center ...' -> (A & B, USC Center ...); 'A, B. Journal' -> (A, B, Journal); 'KFF' -> ('', KFF)."""
    by = by or ''
    if ', ' in by and '. ' not in by:
        a, p = by.split(', ', 1)
        return a, p
    if '. ' in by:
        a, p = by.split('. ', 1)
        return a, p.split('. ')[0]
    return '', by


def items(root, BRIEFS, RESEARCH, NEWS):
    out, seen = [], set()

    def add(**k):
        if k['url'] in seen:
            return
        seen.add(k['url']); out.append(k)
    for b in BRIEFS:
        a, p = split_by(b.get('by'))
        add(kind='brief', url=b['url'], title=b['title'], pub=p, by=a, date=b['date'], line=first(b.get('summary')), quote=False)
    for r in RESEARCH:
        a, p = split_by(r.get('by'))
        add(kind='research', url=r['url'], title=r['title'], pub=p, by=a, date=r['date'], line=first(r.get('summary')), quote=False, chip='Peer-reviewed' if badges.JOURNAL.search(r['url']) else 'Report')
    # and the newest work from research groups in the daily feed (the research section of data/news.json)
    feed = json.load(open(os.path.join(root, 'data', 'news.json')))['items']
    for n in sorted([n for n in feed if n.get('section') == 'research'], key=lambda n: n.get('date') or '', reverse=True)[:4]:
        tg = themes_page.news_tags(n)
        add(kind='research', url=n['url'], title=n['title'], pub=n['source'], by='', date=n.get('date') or '', line=first(n.get('summary')), quote=False, chip=badges.kind(n),
            badges=badges.html_badges(n, (tg[0][3], tg[0][4]) if tg else None, show_kind=False))
    # news from every scope: the newest California, national and other-state stories (4, 4, 2)
    pick = []
    for sc, k in (('california', 4), ('national', 4), ('state', 2)):
        pick += sorted([n for n in NEWS if n.get('place') == sc and n.get('section', 'news') == 'news'], key=lambda n: n.get('date') or '', reverse=True)[:k]
    for n in pick:   # California first, then national, then other states; newest first within each
        tg = themes_page.news_tags(n)
        add(kind='news', url=n['url'], title=n['title'], pub=n['source'], by='', date=n.get('date') or '', line=first(n.get('summary')), quote=False, chip=badges.kind(n),
            badges=badges.html_badges(n, (tg[0][3], tg[0][4]) if tg else None, show_kind=False))
    for e in json.load(open(os.path.join(root, 'data', 'events.json')))['items']:
        add(kind='interview', url=e['url'], title=e['title'], pub=e['host'].split(' (')[0], by='Glenn Melnick', date=e.get('date') or '',
            line=e.get('quote') or first(e.get('about')), quote=bool(e.get('quote')))
    return out


def rail(root, BRIEFS, RESEARCH, NEWS):
    p = os.path.join(root, 'data', 'media_images.json')
    imgs = json.load(open(p)) if os.path.exists(p) else {}
    its = items(root, BRIEFS, RESEARCH, NEWS)
    lists = []
    for k, _, _, _ in KINDS:
        mine = [i for i in its if i['kind'] == k]
        if k != 'news':   # news keeps its scope order
            mine.sort(key=lambda i: i['date'], reverse=True)
        mine = mine[:CAP[k]]
        for j, i in enumerate(mine):
            i['all'] = j < ALL[k]
        lists.append(mine)
    # one of each kind in turn (brief, research, news, interview), newest first within a kind
    show = [x for row in __import__('itertools').zip_longest(*lists) for x in row if x]
    label = {k: l for k, l, _, _ in KINDS}

    def card(i):
        ext = i['url'].startswith('http')
        img = (imgs.get(i['url']) or {}).get('img')
        pub = i['pub'] or label[i['kind']]
        media = ('<img src="%s" alt="" loading="lazy" decoding="async" referrerpolicy="no-referrer">' % H(img)) if img else ''
        line = ''
        if i['line']:
            line = ('<blockquote class="lc-q">%s</blockquote>' if i['quote'] else '<p class="lc-d">%s</p>') % H(i['line'])
        return ('<li class="lc k-%s" data-kind="%s"%s><a href="%s"%s>'
                '<div class="lc-m"><div class="lc-tile" aria-hidden="true"><b>%s</b><span>%s</span></div>%s<span class="lc-k">%s</span></div>'
                '<div class="lc-b"><p class="lc-p"><span>%s</span><time datetime="%s">%s</time></p>%s<h3>%s</h3>%s%s</div></a></li>') % (
            i['kind'], i['kind'], ' data-all' if i['all'] else '', H(i['url']), ' target="_blank" rel="noopener"' if ext else '',
            H(pub[:1]), H(pub), media, i.get('chip') or label[i['kind']], H(pub), H(i['date'][:10]), day(i['date']), i.get('badges', ''), H(i['title']), line,
            '<p class="lc-by">%s</p>' % H(i['by']) if i['by'] else '')
    tabs = '<button type="button" class="lt" aria-pressed="true" data-k="all" data-href="news.html">All</button>' + ''.join(
        '<button type="button" class="lt" aria-pressed="false" data-k="%s" data-href="%s">%s</button>' % (k, h, t) for k, _, t, h in KINDS)
    return ('<section class="band latest" id="latest" aria-labelledby="latest-h"><div class="wrap">'
            '<div class="lr-head"><h2 id="latest-h">Latest</h2><div class="lr-tabs" role="group" aria-label="Show">%s</div>'
            '<div class="lr-nav"><a class="lr-all" href="news.html">See all</a>'
            '<button type="button" class="lr-btn" data-d="-1" aria-label="Scroll back"><svg width="18" height="18" viewBox="0 0 20 20" aria-hidden="true"><path d="M12.5 4l-6 6 6 6" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/></svg></button>'
            '<button type="button" class="lr-btn" data-d="1" aria-label="Scroll forward"><svg width="18" height="18" viewBox="0 0 20 20" aria-hidden="true"><path d="M7.5 4l6 6-6 6" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/></svg></button></div></div>'
            '<p class="band-lede">Issue briefs and research from the Center, the day\'s coverage, and Glenn Melnick in the press. Images are each publisher\'s own preview.</p>'
            '</div><div class="lr-wrap"><ul class="lr" tabindex="0" aria-label="Latest briefs, research, news and interviews">%s</ul></div>'
            '<div class="wrap"><div class="lr-scrub" aria-hidden="true"><span class="lr-thumb"></span></div><p class="lr-count" aria-live="polite"></p></div></section>') % (
        tabs, ''.join(card(i) for i in show))
