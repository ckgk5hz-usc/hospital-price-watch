"""dashboard.html: California at a glance. A few key numbers per topic, each with its trend or comparison, read straight from
the site's own charts (no number here that is not in a chart). Each card links to its chart, where the numbers and full
source are. Modeled on the Peterson-KFF Health System Dashboard: one figure, its period, how it moved, a small chart.

Modes:  trend  last value of a time series, a sparkline, and the change from the first value
        pair   the first value of a two-way comparison (California vs U.S., commercial vs Medicare), with the other beside it
        stat   the bold figure in the chart's one-line claim, when the chart is not a series or a pair"""
import re
import themes_page

usd = lambda v: '$' + format(round(v), ',')
pct0 = lambda v: '%.0f%%' % v
pct1 = lambda v: '%.1f%%' % v
sgn1 = lambda v: ('+' if v > 0 else '−' if v < 0 else '') + '%.1f%%' % abs(v)
num = lambda v: '%d' % v

# topic -> indicators. 'delta': rel = percent change since the first year; from = the first year's value; sum = total over the years
SPEC = [
 ('affordability', [
  dict(x='cafamily', mode='pair', fmt=usd, label='Employer family premium, per year', src='KFF and CHCF, California Health Benefits Survey'),
  dict(x='workershare', mode='trend', fmt=usd, delta='rel', label="Workers' share of the family premium, per year", src='AHRQ MEPS-IC', key='MEPS'),
  dict(x='deductible', mode='trend', fmt=usd, delta='rel', label='Average single deductible, employer plans', src='AHRQ MEPS-IC', key='MEPS'),
  dict(x='mkttrend', mode='trend', fmt=usd, delta='rel', label='Benchmark Marketplace premium, age 40, per month', src='Urban Institute, American Affordability Tracker'),
  dict(x='forgone', mode='pair', fmt=pct1, label='Adults who could not get care because of cost', src='SHADAC, from CDC BRFSS'),
  dict(x='bills', mode='pair', fmt=pct1, label='People with trouble paying medical bills', src='SHADAC, from the National Health Interview Survey', key='SHADAC')]),
 ('spending', [
  dict(x='ohcagrowth', mode='pair', fmt=pct1, label='Growth in commercial spending per member', src='HCAI Office of Health Care Affordability', key='Office of Health Care Affordability'),
  dict(x='dmhc', mode='trend', fmt=pct1, delta='from', label='Large-group premium rate increase', src='California DMHC', key='Managed Health Care')]),
 ('prices', [
  dict(x='ipprice', mode='pair', fmt=usd, flip=True, label='Paid per inpatient stay, median hospital', when='2023', src='HCAI hospital measurement data', key='HCAI'),
  dict(x='rand', mode='pair', fmt=pct0, flip=True, label='Private plans’ hospital prices, % of Medicare (state median)', src='RAND, Round 5.1', key='RAND'),
  dict(x='kffprices', mode='pair', fmt=pct0, label='Hospital price growth since April 2019', when='Apr 2019 to Apr 2026', src='KFF, from BLS Producer Price Index', key='KFF')]),
 ('finances', [
  dict(x='losing', mode='trend', fmt=pct0, delta='from', label='Hospitals losing money on operations', src='HCAI hospital financial disclosures', key='HCAI'),
  dict(x='margin', mode='trend', fmt=sgn1, delta='from', label='Median operating margin', src='HCAI hospital financial disclosures', key='HCAI'),
  dict(x='outpatient', mode='trend', fmt=pct0, delta='from', label='Outpatient share of patient revenue, median hospital', src='HCAI hospital financial disclosures', key='HCAI')]),
 ('access', [
  dict(x='maternity', mode='trend', fmt=num, delta='sum', label='Hospitals that stopped natural births', src='HCAI hospital financial disclosures', key='HCAI'),
  dict(x='closures', mode='stat', label='Hospitals that closed or ended inpatient care', when='Stopped filing 2012 to 2023', src='HCAI disclosures, checked case by case', key='HCAI'),
  dict(x='uncomp', mode='trend', fmt=pct1, delta='from', label='Charges written off as bad debt or charity, median hospital', src='HCAI hospital financial disclosures', key='HCAI')]),
]


def year(l):
    """Chart axis labels to plain years: '16 -> 2016, FY24* -> FY2024*."""
    m = re.match(r"^'(\d\d)$", l)
    if m:
        return '20' + m.group(1)
    m = re.match(r'^FY(\d\d)(\*?)$', l)
    return 'FY20%s%s' % m.groups() if m else l


def when(e):
    """The period of a pair or stat card, from the chart's own claim: the first year it names (a card can override it)."""
    ys = re.findall(r'\b(20\d\d(?:[-–]20?\d\d)?)\b', re.sub(r'\*\*', '', e['claim']))
    return ys[0] if ys else ''


def theme_of(x):
    for t in themes_page.THEMES:
        if x in t['exhibits']:
            return t['slug']


def spark(items, kind, fmt, H, color):
    """A small sketch of the series: a line with the last point marked, or bars for counts. Hover shows each value."""
    W, Hh, p = 160, 44, 4
    vals = [it[1] for it in items]
    lo, hi = min(0, min(vals)), max(vals)
    span = (hi - lo) or 1
    y = lambda v: p + (hi - v) / span * (Hh - 2 * p)
    aria = ', '.join('%s %s' % (year(it[0]), fmt(it[1])) for it in items)
    o = ['<svg class="chart dsp" viewBox="0 0 %d %d" role="img" aria-label="%s" style="--tc:%s">' % (W, Hh, H(aria), color)]
    n = len(items)
    if kind == 'bars':
        w = min(W / n, 18)
        for i, it in enumerate(items):
            v = it[1]
            o.append('<rect class="dsp-b%s" x="%.1f" y="%.1f" width="%.1f" height="%.1f" rx="1.5"/>' % (' last' if i == n - 1 else '', i * w + 1.5, min(y(v), y(0)), w - 3, max(abs(y(v) - y(0)), 1)))
            o.append('<rect class="tip" data-tip="%s" x="%.1f" y="0" width="%.1f" height="%d" fill="transparent"/>' % (H('%s: %s' % (year(it[0]), fmt(v))), i * w, w, Hh))
    else:
        X = lambda i: p + i * (W - 2 * p) / (n - 1)
        pts = ' '.join('%.1f,%.1f' % (X(i), y(it[1])) for i, it in enumerate(items))
        if lo < 0:
            o.append('<line class="dsp-0" x1="0" x2="%d" y1="%.1f" y2="%.1f"/>' % (W, y(0), y(0)))
        o.append('<polygon class="dsp-a" points="%.1f,%.1f %s %.1f,%.1f"/>' % (X(0), y(lo), pts, X(n - 1), y(lo)))
        o.append('<polyline class="dsp-l" points="%s"/>' % pts)
        o.append('<circle class="dsp-d" cx="%.1f" cy="%.1f" r="3.2"/>' % (X(n - 1), y(items[-1][1])))
        for i, it in enumerate(items):
            o.append('<rect class="tip" data-tip="%s" x="%.1f" y="0" width="%.1f" height="%d" fill="transparent"/>' % (H('%s: %s' % (year(it[0]), fmt(it[1]))), X(i) - (W - 2 * p) / (n - 1) / 2, (W - 2 * p) / (n - 1), Hh))
    return ''.join(o) + '</svg>'


def card(s, e, color, H):
    items = e['chart'][1]
    th = theme_of(s['x'])
    href = ('theme-%s.html#%s' % (th, s['x'])) if th else 'exhibits.html#' + s['x']
    if s['mode'] == 'trend':
        f = s['fmt']; a, b = items[0], items[-1]
        val, per = f(b[1]), year(b[0])
        if s['delta'] == 'rel':
            ch = (b[1] / a[1] - 1) * 100
            delta = '%s%.0f%% since %s' % ('+' if ch >= 0 else '−', abs(ch), year(a[0]))
        elif s['delta'] == 'sum':   # the total leads; the latest year is the change line
            val, per, delta = f(sum(it[1] for it in items)), '%s to %s' % (year(a[0]), year(b[0])), '%s in %s' % (f(b[1]), year(b[0]))
        else:
            delta = 'From %s in %s' % (f(a[1]), year(a[0]))
        viz = spark(items, e['chart'][0], f, H, color)
    elif s['mode'] == 'pair':
        f = s['fmt']
        me, other = (items[1], items[0]) if s.get('flip') else (items[0], items[1])
        val, per = f(me[1]), when(e)
        delta = ''
        hi = max(me[1], other[1]) or 1
        bar = lambda it, cls: '<div class="dpr %s"><span>%s</span><i style="width:%.1f%%"></i><b>%s</b></div>' % (cls, H(it[0]), 100 * max(it[1], 0) / hi, H(f(it[1])))
        viz = '<div class="dpair" style="--tc:%s">%s%s</div>' % (color, bar(me, 'me'), bar(other, 'ot'))
    else:
        val, per, viz = themes_page.stat_of(e), when(e), ''
        delta = re.sub(r'\*\*', '', e['claim'])
    lab = s['label']
    per = s.get('when', per)
    return ('<article class="dc"><h3>%s</h3><p class="dv"><b>%s</b><span>%s</span></p>%s%s'
            '<p class="dsrc">%s</p><a class="dgo" href="%s">Chart, numbers and source</a></article>') % (
        H(lab), H(val), H(per), '<p class="dd">%s</p>' % H(delta) if delta else '', viz, H(s['src']), href)


def check(EXN):
    """Every indicator names a chart that exists, of the right shape, and its short source matches the chart's own."""
    bad = []
    for _, rows in SPEC:
        for s in rows:
            e = EXN.get(s['x'])
            if not e:
                bad.append('%s: no such chart' % s['x']); continue
            k = s.get('key') or s['src'].split(',')[0].split(' ')[0]
            if k.lower() not in e['source'].lower():
                bad.append('%s: source %r not in %r' % (s['x'], k, e['source'][:80]))
            if s['mode'] == 'pair' and len(e['chart'][1]) != 2:
                bad.append('%s: not a pair' % s['x'])
            if s['mode'] == 'trend' and len(e['chart'][1]) < 3:
                bad.append('%s: too short for a trend' % s['x'])
            if s['x'] == 'maternity' and str(sum(it[1] for it in e['chart'][1])) != themes_page.stat_of(e):
                bad.append('maternity: yearly counts do not add up to the claim')
    if bad:
        raise SystemExit('dashboard: ' + '; '.join(bad))


def build(H, head, header, tail, write, EXN):
    check(EXN)
    T = {t['slug']: t for t in themes_page.THEMES}
    secs, toc = [], []
    for slug, rows in SPEC:
        t = T[slug]
        toc.append('<a href="#d-%s" style="--tc:%s">%s</a>' % (slug, t['color'], H(t['name'])))
        secs.append('<section class="dsec" id="d-%s" style="--tc:%s"><div class="dsec-h"><h2>%s</h2><p>%s</p><a href="theme-%s.html">All %s charts</a></div><div class="dgrid">%s</div></section>' % (
            slug, t['color'], H(t['name']), H(t['q']), slug, H(t['name'].lower()), ''.join(card(s, EXN[s['x']], t['color'], H) for s in rows)))
    n = sum(len(r) for _, r in SPEC)
    out = head('California health costs at a glance | Hospital Price Watch',
               'Key numbers on what Californians pay for coverage, health spending, hospital prices, hospital finances and access to care, each with its trend and source.',
               'dashboard.html', '<link rel="stylesheet" href="dashboard.css">\n') + header('dashboard.html')
    out += ('<main id="main"><div class="page-head"><div class="wrap"><h1>At a glance</h1>'
            '<p class="lede">%d numbers that track what Californians pay for care and how hospitals are doing. Each comes from a chart on this site; open it for the full numbers and source.</p>'
            '<nav class="dtoc" aria-label="Topics">%s</nav></div></div><div class="wrap">%s'
            '<p class="sub dnote">Years are those of the latest data each source has published, so they differ from card to card. FY means a hospital\'s fiscal year; * marks preliminary figures. Changes are measured from the first year shown in the small chart. <a href="data/downloads/hospital-price-watch-charts.xlsx" download>Download every chart\'s numbers (Excel)</a>.</p></div></main>\n') % (
        n, ''.join(toc), ''.join(secs))
    write('dashboard.html', out + tail())
    return n
