"""whats-new.html: what changed on the site and what the Center published, newest first, for the last twelve months.
Site updates come from data/changelog.json (one entry per user-facing change, dated by the commit that shipped it);
issue briefs and research by Glenn Melnick and the Center from content.py; interviews from data/events.json."""
import datetime, json, os

KINDS = [('site', 'Site update'), ('brief', 'Issue brief'), ('research', 'Research'), ('interview', 'In the press')]


def entries(root, BRIEFS, RESEARCH):
    out = [dict(k='site', date=c['date'], title=c['title'], what=c['what'], url=c['link'])
           for c in json.load(open(os.path.join(root, 'data', 'changelog.json')))['items']]
    out += [dict(k='brief', date=b['date'], title=b['title'], what=b.get('summary', ''), url=b['url']) for b in BRIEFS if 'Melnick' in b.get('by', '')]
    out += [dict(k='research', date=r['date'], title=r['title'], what=r.get('by', ''), url=r['url']) for r in RESEARCH if 'Melnick' in r.get('by', '')]
    out += [dict(k='interview', date=e['date'], title=e['title'], what='%s, %s. %s' % (e['format'], e['host'], e.get('about', '')), url=e['url'])
            for e in json.load(open(os.path.join(root, 'data', 'events.json')))['items'] if e.get('date')]
    return sorted(out, key=lambda x: x['date'], reverse=True)


def build(root, H, head, header, tail, write, BRIEFS, RESEARCH):
    since = (datetime.date.today() - datetime.timedelta(days=365)).isoformat()
    rows = [x for x in entries(root, BRIEFS, RESEARCH) if x['date'] >= since]
    label = dict(KINDS)
    months, cur = [], None
    for x in rows:
        m = x['date'][:7]
        if m != cur:
            months.append((m, [])); cur = m
        months[-1][1].append(x)
    mname = lambda m: datetime.date(int(m[:4]), int(m[5:]), 1).strftime('%B %Y')
    day = lambda d: datetime.date.fromisoformat(d[:10]).strftime('%b ') + str(int(d[8:10]))
    ext = lambda u: ' target="_blank" rel="noopener"' if u.startswith('http') else ''
    what = lambda s: s if len(s) <= 220 else s[:220].rsplit(' ', 1)[0] + '…'
    body = ''.join('<section class="wn-m"><h2>%s</h2><ol class="wn">%s</ol></section>' % (mname(m), ''.join(
        '<li class="wn-%s" data-k="%s"><time datetime="%s">%s</time><span class="wn-k">%s</span><div><a href="%s"%s>%s</a>%s</div></li>' % (
            x['k'], x['k'], x['date'][:10], day(x['date']), label[x['k']], H(x['url']), ext(x['url']), H(x['title']),
            '<p>%s</p>' % H(what(x['what'])) if x['what'] else '') for x in xs)) for m, xs in months)
    counts = {k: sum(1 for x in rows if x['k'] == k) for k, _ in KINDS}
    chips = '<button type="button" aria-pressed="true" data-k="all">All <span>%d</span></button>' % len(rows) + ''.join(
        '<button type="button" aria-pressed="false" data-k="%s">%s <span>%d</span></button>' % (k, l, counts[k]) for k, l in KINDS if counts[k])
    out = head("What's new | Hospital Price Watch", "What changed on Hospital Price Watch and what the USC Center for Health Financing, Policy, and Management published in the last twelve months.",
               'whats-new.html', '<link rel="stylesheet" href="whatsnew.css">\n') + header('whats-new.html')
    out += ('<main id="main"><div class="page-head"><div class="wrap"><h1>What\'s new</h1>'
            '<p class="lede">New pages and tools on this site, the Center\'s new issue briefs and research, and Glenn Melnick in the press, newest first. <a href="feed.xml">Follow by RSS</a>.</p>'
            '<div class="wn-f" role="group" aria-label="Show">%s</div></div></div><div class="wrap wn-body">%s'
            '<p class="sub">The last twelve months. Older work: <a href="briefs.html">issue briefs</a>, <a href="research.html">research</a> and <a href="news.html#events">interviews</a>. When each dataset was last refreshed: <a href="sources.html#freshness">data freshness</a>.</p></div></main>\n'
            '<script>(function(){var bs=[].slice.call(document.querySelectorAll(".wn-f button"));bs.forEach(function(b){b.addEventListener("click",function(){'
            'bs.forEach(function(x){x.setAttribute("aria-pressed",x===b?"true":"false")});var k=b.dataset.k;'
            '[].forEach.call(document.querySelectorAll(".wn li"),function(li){li.hidden=k!=="all"&&li.dataset.k!==k});'
            '[].forEach.call(document.querySelectorAll(".wn-m"),function(s){s.hidden=!s.querySelector("li:not([hidden])")});});});})();</script>\n') % (chips, body)
    write('whats-new.html', out + tail())
    return len(rows)
