"""Chart cards: a short card (topic, category, read time, date, headline, one line, why it matters, a small chart) that
opens a detail view (summary, why it matters, what it means, the full chart and numbers, the caveat, related news,
where to go next, source and downloads). Text comes from data/exhibit_notes.json; related news from data/news.json.
site.js opens the detail view from the card's <template>."""
import datetime, html, json, math, os, re
import sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), 'news'))
import badges

H = lambda s: html.escape(str(s), quote=True)
NOTES = {}
NEWS = []
EVENTS = []   # Melnick's interviews and quotes (data/events.json), tagged by chart sub-topic

# chart sub-topic -> the news feed's own sub-topics that count as a close match. No entry: no related news.
NEWS_MAP = {
    'affordability/employer': ['insurance/employer-coverage', 'insurance/premium-increases'],
    'affordability/marketplace': ['insurance/marketplace-premiums'],
    'affordability/strain': ['access/charity-medical-debt'],
    'spending/growth': ['prices/affordability-spending'],
    'spending/drivers': ['prices/affordability-spending'],
    'prices/paid': ['prices/commercial-rates', 'prices/price-transparency', 'prices/facility-fees'],
    'prices/national': ['prices/commercial-rates'],
    'prices/power': ['markets/mergers', 'markets/antitrust'],
    'finances/margins': ['finances/margins-profits', 'finances/distress-layoffs'],
    'finances/who': ['access/rural-safety-net'],
    'finances/free': ['access/charity-medical-debt'],
    'access/without': ['access/charity-medical-debt'],
    'access/closures': ['access/closures-service-cuts'],
    'access/er': ['emergency/emergency-rooms'],
}
# a few sub-topics are matched by words in the headline instead, because the feed has no sub-topic for them
NEWS_WORDS = {'access/births': r'matern|birth|labor and delivery|obstetric|\bl&d\b',
              'finances/revenue': r'outpatient|site-neutral|payer mix',
              'access/without': r'skip(ped|ping)? care|delay(ed|ing)? care|forgo|went without|can.t afford care'}
# and every match must also use the chart's own words in its headline or summary, because the feed's tags are broad
NEWS_NEED = {
    'affordability/employer': ('t', r'employer|job-based|workplace|benefits survey|deductible'),
    'affordability/marketplace': ('t', r'premium|subsid|tax credit|choices|enroll(ment|ees)? (drop|fall|declin|loss)'),
    'affordability/strain': ('t', r'medical debt|skip|delay|afford care|medical bills'),
    'spending/growth': r'spending|cost growth|cost target|premium (increase|growth|hike|rate)',
    'spending/drivers': r'spending|price growth|prices (rose|rise|rising)|hospital prices',
    'prices/paid': r'hospital.*(price|pay|rate|site-neutral)|(price|pay|rate|site-neutral).*hospital',
    'prices/national': r'hospital.*(price|pay|rate)|(price|pay|rate).*hospital',
    'prices/power': ('t', r'(hospital|health system).*(merger|acqui|antitrust|consolidat|market power)|(merger|acqui|antitrust|consolidat|market power).*(hospital|health system)|post-transaction'),
    'finances/margins': r'margin|lost money|losses|bankrupt|operating|deficit|distress|layoff',
    'finances/who': ('t', r'safety.net|public hospital|county hospital|district hospital|nonprofit hospital|for-profit|investor-owned|ownership'),
    'finances/revenue': r'outpatient|site-neutral|payer mix',
    'finances/free': ('t', r'charity|medical debt|uncompensated|bad debt|financial aid|financial assistance'),
    'access/closures': r'clos(e|es|ed|ing|ure)|shut|bankrupt',
    'access/er': r'emergency|\ber\b|\bed\b',
    'access/births': r'matern|birth|labor and delivery|obstetric',
    'access/without': ('t', r'skip|delay|forgo|went without|afford care|medical debt'),
}


def need(x, it, txt):
    r = NEWS_NEED.get(x, '.')
    if isinstance(r, tuple):   # ('t', regex): the headline alone must match
        return re.search(r[1], it['title'], re.I)
    return re.search(r, txt, re.I)


def load(root):
    global NOTES, NEWS, EVENTS
    p = os.path.join(root, 'data', 'exhibit_notes.json')
    NOTES = {k: v for k, v in json.load(open(p)).items() if not k.startswith('_')} if os.path.exists(p) else {}
    p = os.path.join(root, 'data', 'news.json')
    NEWS = [i for i in json.load(open(p))['items'] if i.get('section', 'news') == 'news'] if os.path.exists(p) else []   # news only; studies go to research.html
    p = os.path.join(root, 'data', 'events.json')
    EVENTS = [dict(title=e['title'], url=e['url'], source=e['host'], date=e.get('date') or '', summary=e['about'], subs=e.get('subs') or [])
              for e in (json.load(open(p))['items'] if os.path.exists(p) else [])]


def bold(s):
    return re.sub(r'\*\*(.+?)\*\*', r'<b>\1</b>', H(s))


def plain(s):
    return re.sub(r'\*\*', '', s)


def month(d, day=False):
    try:
        x = datetime.date.fromisoformat(d[:10])
    except ValueError:
        return d
    return x.strftime('%b ') + (str(x.day) + ', ' if day else '') + str(x.year)


def related(e, n=3):
    subs = ['%s/%s' % (g[0], g[2]) for g in e['tags'] if g[2]]
    want = {s for x in subs for s in NEWS_MAP.get(x, [])}
    words = [NEWS_WORDS[x] for x in subs if x in NEWS_WORDS]
    # Melnick's own interviews on the same sub-topic come first (at most two), newest first
    out = sorted([ev for ev in EVENTS if set(ev['subs']) & set(subs)], key=lambda ev: ev['date'], reverse=True)[:2]
    seen = {re.sub(r'\W+', ' ', ev['title'].lower()).strip() for ev in out}
    if not want and not words:
        return out
    for it in NEWS:
        txt = it['title'] + ' ' + (it.get('summary') or '')
        hit = [x for x in subs if (set(NEWS_MAP.get(x, [])) & set(it.get('subtopics') or []) or (x in NEWS_WORDS and re.search(NEWS_WORDS[x], it['title'], re.I)))
               and need(x, it, txt)]
        if not hit or it.get('place') == 'state':   # other states' news is not a close match for California charts
            continue
        k = re.sub(r'\W+', ' ', it['title'].lower()).strip()
        if k in seen:
            continue
        seen.add(k)
        out.append(it)
    mel = lambda it: 'melnick' in (it['title'] + ' ' + (it.get('summary') or '')).lower()
    ev, rest = [x for x in out if x in EVENTS], [x for x in out if x not in EVENTS]
    rest.sort(key=lambda it: (not mel(it), it.get('place') != 'california', ''.join(chr(255 - ord(c)) for c in it.get('date', ''))))
    return (ev + rest)[:n]


def mini(e, rows):
    """A small bar sketch of the chart's numbers, in the topic's color. Decorative: the card text carries the finding."""
    vals = [r[1] for r in rows if isinstance(r[1], (int, float))][:12]
    if not vals:
        return ''
    lo, hi = min(0, min(vals)), max(0, max(vals))
    span = (hi - lo) or 1
    w = 100 / len(vals); g = min(2.4, w * .25)
    base = 40 * hi / span
    bars = ''.join('<rect x="%.2f" y="%.2f" width="%.2f" height="%.2f" rx="1"/>' % (i * w + g / 2, base - max(v, 0) / span * 40 if v >= 0 else base, w - g, max(abs(v) / span * 40, .8))
                   for i, v in enumerate(vals))
    return '<svg class="xc-mini" viewBox="0 0 100 40" preserveAspectRatio="none" aria-hidden="true" focusable="false" style="max-width:%dpx">%s</svg>' % (len(vals) * 30, bars)


def card(e, attrs, chart, ex_rows, table, acts, kind_label, tags_html):
    n = NOTES.get(e['id'], {})
    th = e['tags'][0]
    head = n.get('h') or plain(e['claim'])
    words = len(' '.join([e['claim'], n.get('sum', ''), n.get('why', ''), n.get('impact', ''), n.get('but', '')]).split())
    mins = max(1, math.ceil(words / 200))
    meta = lambda day: '<span class="meta"><span class="topic">%s</span><span class="cat">%s</span><span>%d min read</span><span>Updated %s</span></span>' % (
        H(th[1]), kind_label, mins, month(e['date'], day))
    hd, rows = ex_rows(e)
    news = related(e)
    t, u = e['link']
    ext = lambda x: ' target="_blank" rel="noopener"' if x.startswith('http') else ''
    deeper = ['<a href="%s"%s>%s</a>' % (H(u), ext(u), H(t))]
    for g in e['tags'][:2]:
        deeper.append('<a href="theme-%s.html">%s: all charts</a>' % (g[0], H(g[1])))
    deeper.append('<a href="report-%s.html">Simple report</a>' % th[0])
    detail = ''.join([
        '<h2 class="sh-h">%s</h2>' % H(head),
        '<p class="sh-sum">%s</p>' % bold(n.get('sum') or e['claim']),
        '<div class="sh-why"><b>Why it matters</b>%s</div>' % H(n['why']) if n.get('why') else '',
        '<h3>What it means for you</h3><p>%s</p>' % bold(n['impact']) if n.get('impact') else '',
        '<figure class="sh-fig"><figcaption>%s</figcaption>%s</figure>' % (bold(e['claim']), chart(e)),
        '<details class="sh-tbl"><summary>The numbers</summary>%s</details>' % table,
        '<h3>Yes, but</h3><p>%s</p>' % H(n['but']) if n.get('but') else '',
        ('<h3>Related news</h3><ul class="sh-news">%s</ul>' % ''.join(
            '<li><a href="%s" target="_blank" rel="noopener">%s</a>%s<span class="src">%s · %s</span></li>' % (
                H(it['url']), H(it['title']), '<span class="gm">Melnick</span>' if it in EVENTS or 'melnick' in (it['title'] + ' ' + (it.get('summary') or '')).lower() else badges.html_badges(it),
                H(it['source']), month(it.get('date', ''), True)) for it in news)) if news else '',
        '<h3>Go deeper</h3><div class="sh-deeper">%s</div>' % ''.join(deeper),
        '<div class="sh-foot"><p>Source: %s</p>%s%s</div>' % (H(e['source']), acts, tags_html),
    ])
    return ('<article class="ex xc" id="{id}" {attrs} style="--tc:{c}">{meta}'
            '<h2 class="xc-h"><button type="button" class="xc-open" data-sheet="{id}" aria-haspopup="dialog">{head}</button></h2>'
            '<p class="xc-lede">{lede}</p>{why}{mini}'
            '<span class="xc-go" aria-hidden="true">See the data, what it means{news}<svg width="16" height="16" viewBox="0 0 20 20"><path d="M7 4l6 6-6 6" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/></svg></span>'
            '<template id="x-{id}"><div class="sh-meta">{meta_day}</div>{detail}</template></article>').format(
        id=e['id'], attrs=attrs, c=th[4], meta=meta(False), head=H(head), lede=bold(e['claim']),
        why='<p class="xc-why"><b>Why it matters:</b> %s</p>' % H(n['why']) if n.get('why') else '', mini=mini(e, rows),
        news=' and related news' if news else '', meta_day=meta(True), detail=detail)


def unreviewed():
    return sorted(k for k, v in NOTES.items() if not v.get('reviewed'))
