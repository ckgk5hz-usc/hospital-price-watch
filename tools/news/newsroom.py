"""The Coverage tab on news.html, laid out as a newsroom feed rather than a list:

  - stories grouped under day headings (Today, Yesterday, then the date)
  - stories about the same event folded together: one lead headline, "Also covered by" the other outlets
    (headline word overlap within three days; a rule, not a model)
  - a side column: what was covered most this week (by theme), the outlets in the feed, and an RSS link
  - the first 40 stories show; "Show more" reveals the rest (news.js)
Rows keep the data attributes news.js filters on (scope, state, type, themes) plus the outlet."""
import datetime as dt, re, zlib
import badges, themes_page

STOP = set('''a an the and or of to in on for with from by at as is are was were be been its it this that these those than into over under
after before about amid new says say said could would will may can how why what who when where more most less just also not no
health care healthcare hospital hospitals insurance plan plans state states california us u.s. report study million billion percent'''.split())
MARKS = ['#7a2b2b', '#2b4a7a', '#2f6b4f', '#6b4a1f', '#4f3a7a', '#3d5c66', '#7a3d5c', '#55602a']


def words(t):
    return {w for w in re.findall(r"[a-z0-9$%]+", (t or '').lower().replace('stat+:', '')) if len(w) > 2 and w not in STOP}


def clusters(items):
    """Greedy: each story joins the first earlier lead (within 3 days) that shares at least 40% of its headline words."""
    out = []
    for i in items:
        w, d = words(i['title']), dt.date.fromisoformat(i['date'])
        for c in out:
            lw = c['w']
            if abs((c['d'] - d).days) <= 3 and len(w & lw) >= 3 and len(w & lw) / max(1, min(len(w), len(lw))) >= .4 and i['source'] != c['lead']['source']:
                c['also'].append(i); break
        else:
            out.append({'lead': i, 'also': [], 'w': w, 'd': d})
    return out


def mark(H, source):
    initials = ''.join(x[0] for x in re.findall(r"[A-Z][a-zA-Z']*", source)[:2]) or source[:1].upper()
    return '<span class="om" style="--om:%s" aria-hidden="true">%s</span>' % (MARKS[zlib.crc32(source.encode()) % len(MARKS)], H(initials))


def day_label(d, today):
    k = (today - d).days
    return 'Today' if k == 0 else 'Yesterday' if k == 1 else d.strftime('%A, %B %-d') if k < 7 else d.strftime('%B %-d, %Y')


def render(H, items, feeds_txt, gen, mode_txt, bad):
    today = dt.date.today()
    items = sorted(items, key=lambda i: i['date'], reverse=True)
    cl = clusters(items)

    def attrs(c):
        all_ = [c['lead']] + c['also']
        th, sc, stt, kinds = set(), set(), set(), set()
        for i in all_:
            tg = themes_page.news_tags(i)
            th |= ({g[0] for g in tg} | {g[0] + '/' + g[2] for g in tg}) or {'policy'}
            sc.add('california' if i['place'] == 'california' else 'state' if i['place'] == 'state' else 'national')
            if i.get('state'): stt.add(i['state'])
            kinds.add(badges.kind(i).lower())
        return 'data-scope="%s" data-state="%s" data-themes="%s" data-kind="%s" data-outlets="%s"' % (
            ' '.join(sorted(sc)), H('|'.join(sorted(stt))), ' '.join(sorted(th)), ' '.join(sorted(kinds)), H('|'.join(sorted({i['source'] for i in all_}))))

    def story(c, lead=False):
        i = c['lead']
        tg = themes_page.news_tags(i)
        topic = ''.join('<a class="st-t" style="--tc:%s" href="theme-%s.html#s-%s">%s</a>' % (g[4], g[0], g[2], H(g[3])) for g in tg[:2])
        sk, sl = badges.scope(i)
        meta = '<span class="st-scope st-%s">%s</span>' % (sk, H(sl)) + ('<span class="st-k">Opinion</span>' if badges.kind(i) == 'Commentary' else '') + (
            '<span class="st-pay">Subscriber</span>' if badges.paywall(i) else '')
        also = ''
        if c['also']:
            also = '<p class="st-also"><span>Also covered by</span> %s</p>' % ', '.join(
                '<a href="%s" target="_blank" rel="noopener" title="%s">%s</a>' % (H(a['url']), H(a['title']), H(a['source'])) for a in c['also'])
        summ = '<p class="st-sum">%s</p>' % H(i['summary']) if i.get('summary') else ''
        return ('<li class="story%s" %s><div class="st-src">%s<span class="st-out">%s</span>%s</div>'
                '<h3><a href="%s" target="_blank" rel="noopener">%s</a></h3>%s%s<div class="st-foot">%s</div></li>') % (
            ' lead' if lead else '', attrs(c), mark(H, i['source']), H(i['source']), meta, H(i['url']), H(i['title']), summ, also, topic)

    body, cur, n = [], None, 0
    for k, c in enumerate(cl):
        d = c['d']
        if d != cur:
            if cur is not None: body.append('</ul></section>')
            body.append('<section class="day" data-day="%s"><h3 class="day-h"><span>%s</span></h3><ul class="stories">' % (d.isoformat(), H(day_label(d, today))))
            cur = d
        body.append(story(c, lead=(k == 0)))
    if cur is not None: body.append('</ul></section>')

    # side column: this week, by theme; outlets; follow
    wk = [i for i in items if (today - dt.date.fromisoformat(i['date'])).days < 7]
    tc = {}
    for i in wk:
        for s in {g[0] for g in themes_page.news_tags(i)}:
            tc[s] = tc.get(s, 0) + 1
    top = max(tc.values()) if tc else 1
    tl = {t['slug']: t for t in themes_page.THEMES}
    week = ''.join('<li><button type="button" class="wk" data-nt="%s" style="--tc:%s"><span class="wk-n">%s</span><span class="wk-bar"><i style="width:%.0f%%"></i></span><span class="wk-c">%d</span></button></li>' % (
        s, tl[s]['color'], H(tl[s]['name']), 100 * n / top, n) for s, n in sorted(tc.items(), key=lambda x: -x[1]) if s in tl)
    oc = {}
    for i in items: oc[i['source']] = oc.get(i['source'], 0) + 1
    outlets = ''.join('<li><button type="button" class="ol" data-outlet="%s">%s<span>%s</span><b>%d</b></button></li>' % (H(o), mark(H, o), H(o), n) for o, n in sorted(oc.items(), key=lambda x: -x[1]))
    aside = ('<aside class="nr-side" aria-label="About this feed"><section><h3>This week</h3><p class="nr-note">%d stories in the last seven days, by theme. Choose one to filter.</p><ul class="wk-list">%s</ul></section>'
             '<section><h3>Outlets</h3><ul class="ol-list"><li><button type="button" class="ol ol-all on" data-outlet="">All outlets<b>%d</b></button></li>%s</ul></section>'
             '<section><h3>Follow</h3><p class="nr-note"><a href="news.xml">News RSS feed</a> for any feed reader. Studies and reports have their own: <a href="research.xml">Research RSS</a>.</p></section></aside>') % (
        len(wk), week or '<li class="nr-note">None yet this week.</li>', len(items), outlets)

    folded = sum(len(c['also']) for c in cl)
    return ('<div class="nr">%s<div class="nr-main"><p class="nr-count"><span class="nr-shown"></span></p>%s<!--/feed-->'
            '<p class="empty f-empty" hidden>No story matches these filters. The feeds are checked twice a day.</p>'
            '<button type="button" class="btn ghost nr-more" hidden>Show more stories</button>'
            '<p class="src" style="margin-top:28px;max-width:75ch">Updated %s from public RSS feeds (%s). Headlines, snippets and dates are the publisher\'s own; dates are the day published. '
            '%d stories that repeat another outlet\'s headline on the same event within three days are folded under it as "Also covered by". Work from research groups is on the Research page, sponsored posts are dropped. %s%s</p></div></div>') % (
        aside, ''.join(body), H(gen), H(feeds_txt), folded, H(mode_txt), (' Feeds that failed on the last run: %s.' % H(', '.join(bad))) if bad else '')
