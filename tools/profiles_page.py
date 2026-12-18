"""Hospital profiles: hospital.html plus one small data file per hospital (data/profiles/<oshpd_id>.json), an index for search,
and statewide medians for comparison. Every figure is copied or computed from data/hospitals.json (HCAI annual disclosures),
data/hospital_prices.json (HCAI Hospital Measurement dataset, CMS star ratings) and data/maternity.json. hospital.js renders."""
import json, os, re, statistics as st
from hospital_prices_page import pretty

FIELDS = ['operating_margin', 'total_margin', 'net_patient_revenue', 'total_operating_expenses', 'operating_income', 'net_income', 'uncompensated_care_rate',
          'outpatient_share', 'charge_ratio', 'discharges', 'avg_stay_days', 'medical_discharge_share', 'private_discharge_share', 'natural_births']
PEER = ['operating_margin', 'total_margin', 'uncompensated_care_rate', 'outpatient_share', 'charge_ratio', 'avg_stay_days', 'medical_discharge_share', 'private_discharge_share']


def build(root, H, head, header, tail, write):
    import hashlib
    ver = lambda f: hashlib.sha1(open(root + '/' + f, 'rb').read()).hexdigest()[:8]   # a changed file gets a new URL
    hosp = json.load(open(root + '/data/hospitals.json'))
    hp = json.load(open(root + '/data/hospital_prices.json'))
    mat = {m['oshpd_id']: m for m in json.load(open(root + '/data/maternity.json'))['items']}
    LOC = json.load(open(root + '/data/locations.json'))['hospitals'] if os.path.exists(root + '/data/locations.json') else {}   # CDPH exact locations
    price = {h['id']: h for h in hp['hospitals']}
    ga = [h for h in hosp['hospitals'] if h['is_general_acute'] is not False]
    years = sorted({y for h in hosp['hospitals'] for y in h['annual']})
    # statewide medians: the explorer's default cohort (general acute unless HCAI marks it otherwise), one value per hospital per year
    med = {}
    for f in PEER:
        med[f] = {}
        for y in years:
            v = [h['annual'][y][f] for h in ga if y in h['annual'] and h['annual'][y].get(f) is not None]
            if len(v) >= 30:
                med[f][y] = round(st.median(v), 5)
    own = {}
    for h in ga:
        o = (h.get('segments') or {}).get('ownership')
        a = h['annual'].get('2023')
        if o and a and a.get('operating_margin') is not None:
            own.setdefault(o, []).append(a['operating_margin'])
    peers = {'years': years, 'median': med, 'n_cohort': len(ga), 'ownership_2023': {k: [round(st.median(v), 5), len(v)] for k, v in own.items()},
             'price': {'ip': hp['summary']['ip'], 'ip_x': hp['summary']['ip_x'], 'op': hp['summary']['op'], 'op_x': hp['summary']['op_x'], 'year': hp['year']},
             'sources': {'hcai': hosp['source'], 'prices': hp['source'], 'cms_date': hp['cms_date'], 'generated': hosp['generated']}}
    # similar hospitals: general acute, same setting (rural, urban, teaching), closest in size; same ownership and county break ties
    import math
    def m23(h): return (h['annual'].get('2023') or {}).get('operating_margin')
    pool = [h for h in ga if h.get('licensed_beds') and m23(h) is not None and (h.get('segments') or {}).get('setting')]
    def similar(h):
        sg = h.get('segments') or {}
        if h['is_general_acute'] is False or not h.get('licensed_beds') or not sg.get('setting'):
            return []
        cand = [x for x in pool if x['oshpd_id'] != h['oshpd_id'] and (x.get('segments') or {}).get('setting') == sg['setting']]
        score = lambda x: abs(math.log(x['licensed_beds'] / h['licensed_beds'])) + (0 if (x.get('segments') or {}).get('ownership') == sg.get('ownership') else .35) + (0 if x['county'] == h['county'] else .2)
        out = []
        for x in sorted(cand, key=score)[:5]:
            p = price.get(x['oshpd_id']) or {}
            out.append([x['oshpd_id'], pretty(p['name']) if p else pretty(x['name']), x['city'].title(), x['county'], x['licensed_beds'], m23(x), p.get('ip_x')])
        return out
    # nearest general-acute hospitals by straight-line distance between exact locations (CDPH)
    def miles(a, b):
        la1, lo1, la2, lo2 = map(math.radians, (a['lat'], a['lon'], b['lat'], b['lon']))
        return 3958.8 * 2 * math.asin(math.sqrt(math.sin((la2 - la1) / 2) ** 2 + math.cos(la1) * math.cos(la2) * math.sin((lo2 - lo1) / 2) ** 2))
    near_pool = [x for x in hosp['hospitals'] if LOC.get(x['oshpd_id'], {}).get('er')]   # licensed emergency department at the hospital (CDPH); includes Kaiser
    def nearby(h):
        me = LOC.get(h['oshpd_id'])
        if not me:
            return []
        out = []
        for d, x in sorted(((miles(me, LOC[x['oshpd_id']]), x) for x in near_pool if x['oshpd_id'] != h['oshpd_id']), key=lambda t: t[0])[:5]:
            p = price.get(x['oshpd_id']) or {}
            out.append([x['oshpd_id'], pretty(p['name']) if p else pretty(x['name']), x['city'].title(), round(d, 1), m23(x), LOC[x['oshpd_id']]['er']])
        return out
    def slugify(x): return re.sub(r'[^a-z0-9]+', '-', x.lower()).strip('-')
    SLUG, seen = {}, set()
    for h in sorted(hosp['hospitals'], key=lambda h: h['oshpd_id']):
        p0 = price.get(h['oshpd_id']); nm = pretty(p0['name']) if p0 else pretty(h['name'])
        for cand in (slugify(nm), slugify(nm + ' ' + (h['city'] or '')), slugify(nm + ' ' + h['oshpd_id'])):
            if cand not in seen:
                break
        seen.add(cand); SLUG[h['oshpd_id']] = cand
    profs = []
    d = root + '/data/profiles'
    os.makedirs(d, exist_ok=True)
    index = []
    for h in hosp['hospitals']:
        i = h['oshpd_id']; p = price.get(i); sg = h.get('segments') or {}
        name = pretty(p['name']) if p else pretty(h['name'])
        prof = {'id': i, 'name': name, 'hcai_name': pretty(h['name']), 'city': h['city'].title(), 'county': h['county'], 'beds': h['licensed_beds'],
                'general_acute': h['is_general_acute'], 'ownership': sg.get('ownership'), 'system': sg.get('system'), 'safety_net': sg.get('safety_net'),
                'setting': sg.get('setting'), 'payer_mix_2023': h.get('payer_mix'), 'low_income_share': h.get('low_income_share'),
                'annual': {y: {f: a.get(f) for f in FIELDS} for y, a in sorted(h['annual'].items())},
                'price': {k: p.get(k) for k in ('period_end', 'ip', 'ip_mcr', 'ip_x', 'stays', 'op', 'op_mcr', 'op_x', 'visits', 'ccn', 'cah', 'stars', 'ip_odd', 'op_odd', 'high_cost')} if p else None,
                'maternity': mat.get(i), 'similar': similar(h), 'nearby': nearby(h),
                'loc': {k: LOC[i][k] for k in ('address', 'city', 'zip', 'trauma', 'trauma_ped', 'er')} if i in LOC else None}
        json.dump(prof, open('%s/%s.json' % (d, i), 'w'), separators=(',', ':'), allow_nan=False)
        last = max(h['annual']) if h['annual'] else None
        index.append([i, name, prof['city'], h['county'] or '', 1 if h['is_general_acute'] is not False else 0, last, SLUG[i]] + ([LOC[i]['lat'], LOC[i]['lon'], LOC[i]['er'][0]] if LOC.get(i, {}).get('er') else [None, None, None]))
        profs.append(prof)
    keep = {x[0] for x in index}
    for f in os.listdir(d):
        if f.endswith('.json') and f[:-5] not in keep and f not in ('list.json', 'peers.json'):
            os.remove(os.path.join(d, f))
    json.dump(sorted(index, key=lambda x: x[1]), open(d + '/list.json', 'w'), separators=(',', ':'))
    json.dump(peers, open(d + '/peers.json', 'w'), separators=(',', ':'), allow_nan=False)
    # one version stamp for every data file the page reads, so a browser never mixes a new page with old cached data
    hv = hashlib.sha1()
    for f in sorted(os.listdir(d)) + ['../zip_points.json']:
        if f.endswith('.json') and os.path.exists(os.path.join(d, f)): hv.update(open(os.path.join(d, f), 'rb').read())
    dv = hv.hexdigest()[:10]

    out = head('Hospital profiles: finances, prices and quality for each California hospital | Hospital Price Watch',
               'A profile of each California hospital: operating margin since 2012, payer mix, free care, commercial prices against Medicare and the CMS star rating, compared with the state median and with any other hospital.',
               'hospital.html', '<link rel="stylesheet" href="hospital-prices.css">\n<link rel="stylesheet" href="hospital.css?v=%s">\n<link rel="stylesheet" href="report.css">\n' % ver('hospital.css')) + header('hospital.html')
    out += '''<main id="main"><div class="page-head"><div class="wrap"><h1 id="hp-name">Hospital profiles</h1>
<p class="lede" id="hp-sub">Finances, prices and quality for each California hospital, from its own filings with the state, next to the state median.</p></div></div>
<div class="wrap hp" id="hp-root" data-v="%s">
<section aria-labelledby="pf-find"><h2 id="pf-find" class="sr">Find a hospital</h2>
<form class="hp-tools" id="pf-form" role="search"><label>Hospital name, city or ZIP code<input id="pf-q" list="pf-list" autocomplete="off" placeholder="e.g. Cedars-Sinai, Fresno, 90033"></label><datalist id="pf-list"></datalist>
<label id="pf-vs-wrap" hidden>Compare with<input id="pf-vs" list="pf-list" autocomplete="off" placeholder="Another hospital"></label>
<p class="sub" id="pf-msg" aria-live="polite"></p></form>
<ul class="pf-pick" id="pf-pick"></ul></section>
<div id="pf-body"></div>
<section aria-labelledby="pf-read"><h2 id="pf-read">How to read a profile</h2><ul class="gaps">
<li><b>Source.</b> Finances, volumes and payer mix come from each hospital's annual financial disclosure to HCAI. A fiscal year is the year the reporting period ends. Reports shorter than a full year are left out.</li>
<li><b>Operating margin</b> is income from patient care and other operations, divided by operating revenue. <b>Total margin</b> adds investment and other income. Hospitals in a system can book costs and income at the parent, so one facility's margin may not show the system's position.</li>
<li><b>State median</b> is the middle hospital among general-acute hospitals with data that year (the explorer's default group), so a few outliers do not move it.</li>
<li><b>Payer mix</b> is each payer's share of gross charges, not of payments; charges are list prices that few payers pay in full.</li>
<li><b>Prices</b> are what commercial insurers and Medicare actually paid per case-mix adjusted stay and per adjusted outpatient visit, from HCAI's Hospital Measurement dataset; shown only for hospitals with at least 100 commercial stays or 1,000 visits. <b>Stars</b> are the CMS Overall Hospital Quality Star Rating.</li>
<li><b>Address, emergency department and trauma level</b> come from the California Department of Public Health's licensed facility locations and services. Nearby lists include only hospitals licensed for emergency care at their own site (comprehensive, basic or standby), Kaiser hospitals included. Distances are straight lines between exact locations, or from the center of a ZIP code, so driving distances are longer.</li>
<li><b>Not shown:</b> days of cash on hand. Systems sweep cash to the parent, so a facility's own figure is misleading.</li>
</ul><p class="sub">Every hospital's figures can be downloaded from its profile. Profiles are rebuilt whenever the underlying data are refreshed.</p></section>
</div></main>
''' % dv
    write('hospital.html', out + tail('<script src="hospital.js?v=%s"></script>\n' % ver('hospital.js')))

    # ---- one page per hospital at h/<name>.html: its own title, description and key numbers in the page itself,
    # then the same interactive profile (hospital.js reads the ID from the page instead of the address bar)
    import seo
    os.makedirs(root + '/h', exist_ok=True)
    keep_pages = {SLUG[x['id']] + '.html' for x in profs}
    for f in os.listdir(root + '/h'):
        if f.endswith('.html') and f not in keep_pages:
            os.remove(os.path.join(root, 'h', f))
    main = out[out.index('<main id="main">'):]
    css = out[out.index('<link rel="stylesheet" href="hospital-prices.css">'):out.index('</head>')]
    sg = lambda v: ('+' if v >= 0 else '−') + '%.1f%%' % abs(100 * v)
    cslug = lambda c: re.sub(r'[^a-z0-9]+', '-', (c or '').lower()).strip('-')
    _nc = {}
    for _x in profs: _nc[(_x['name'], _x['city'])] = _nc.get((_x['name'], _x['city']), 0) + 1   # same name in the same city: tell them apart by street address in the title
    med = peers['median']['operating_margin'].get('2023')
    for x in profs:
        f = 'h/%s.html' % SLUG[x['id']]
        a23 = (x['annual'].get('2023') or {}); m = a23.get('operating_margin'); pr = x['price'] or {}
        where = '%s, %s County' % (x['city'], x['county']) if x['county'] else x['city']
        lc = x.get('loc') or {}
        facts = [('Address', '%s, %s, CA %s' % (lc['address'], lc['city'], lc['zip'])) if lc else ('Location', where), ('County', '%s County' % x['county'] if x['county'] else 'Not reported'), ('Ownership', x['ownership'] or 'Not reported'), ('System', x['system'] or 'Independent or not reported'), ('Licensed beds', format(x['beds'] or 0, ','))]
        if m is not None: facts.append(('Operating margin, FY2023', '%s (state median %s)' % (sg(m), sg(med))))
        if pr.get('ip') is not None: facts.append(('Commercial payment per adjusted stay', '$%s, %s times what Medicare paid' % (format(round(pr['ip']), ','), '%.2f' % pr['ip_x'] if pr.get('ip_x') is not None else 'n/a')))
        if lc: facts.append(('Emergency department', '%s (state license)' % lc['er'] if lc.get('er') else 'None licensed at this site'))
        if lc.get('trauma') or lc.get('trauma_ped'): facts.append(('Trauma center', ', '.join(b for b in (lc.get('trauma') and lc['trauma'] + ' (adult)', lc.get('trauma_ped') and lc['trauma_ped'] + ' (pediatric)') if b)))
        if pr.get('stars'): facts.append(('CMS overall quality rating', '%d of 5 stars' % pr['stars']))
        if x.get('maternity'): facts.append(('Births', 'Reported natural births fell to zero from FY%d' % x['maternity']['first_year_zero']))
        summary = '<section><h2>Key figures</h2><dl class="pf-facts">%s</dl>%s<p class="sub">Loading the full profile: margins since 2012, payer mix, prices and similar hospitals.</p></section>' % (''.join('<div><dt>%s</dt><dd>%s</dd></div>' % (H(k), H(v)) for k, v in facts),
            '<h3>Nearest hospitals with an emergency department</h3><ul class="co-static">%s</ul>' % ''.join('<li><a href="h/%s.html">%s</a> <span>%s, %s</span></li>' % (SLUG[n[0]], H(n[1]), H(n[2]), 'same campus' if n[3] < .05 else '%.1f miles' % n[3]) for n in x['nearby']) if x.get('nearby') else '')
        sub = '%s. %s%s.' % (where, x['ownership'] or 'Hospital', ', part of ' + x['system'] if x['system'] else '')
        body = (main.replace('<h1 id="hp-name">Hospital profiles</h1>', '<h1 id="hp-name">%s</h1>' % H(x['name']))
                    .replace(main[main.index('<p class="lede" id="hp-sub">'):main.index('</p>', main.index('<p class="lede" id="hp-sub">')) + 4], '<p class="lede" id="hp-sub">%s</p>' % H(sub))
                    .replace('<div id="pf-body"></div>', '<div id="pf-body">%s</div>' % summary))
        bits = [('FY2023 operating margin %s (state median %s)' % (sg(m), sg(med))) if m is not None else '', ('commercial insurers paid $%s per stay, %.2fx Medicare' % (format(round(pr['ip']), ','), pr['ip_x'])) if pr.get('ip') is not None and pr.get('ip_x') is not None else '', ('%d CMS stars' % pr['stars']) if pr.get('stars') else '']
        desc = '%s in %s: %s. Finances, prices and quality from state filings.' % (x['name'], where, '; '.join(b for b in bits if b) or 'finances and payer mix since 2012')
        ld = {'@context': 'https://schema.org', '@type': 'Hospital', 'name': x['name'], 'url': seo.BASE + f,
              'address': dict({'@type': 'PostalAddress', 'addressLocality': x['city'], 'addressRegion': 'CA', 'addressCountry': 'US'}, **({'streetAddress': lc['address'], 'postalCode': lc['zip']} if lc else {}))}
        if x['id'] in LOC: ld['geo'] = {'@type': 'GeoCoordinates', 'latitude': LOC[x['id']]['lat'], 'longitude': LOC[x['id']]['lon']}
        seo.EXTRA[f] = ([('Look up', 'index.html#lookup'), ('Hospitals', 'hospital.html')], x['name'])
        nxt = []
        if x['county']: nxt.append(('c/%s.html' % cslug(x['county']), '%s County' % x['county'], 'Every hospital in the county, next to the state'))
        if x.get('similar'): nxt.append(('h/%s.html?vs=%s' % (SLUG[x['id']], x['similar'][0][0]), 'Compare with %s' % x['similar'][0][1], 'The most similar hospital, side by side'))
        nxt.append(('hospital-prices.html', 'Compare every hospital’s prices', 'One sortable table of what insurers paid'))
        seo.EXTRA_NEXT[f] = nxt[:3]
        dup = _nc.get((x['name'], x['city']), 0) > 1
        where_t = x['city'] + ((', ' + lc['address'].title()) if dup and lc and lc.get('address') else (' (HCAI %s)' % x['id']) if dup else '')
        page = head('%s, %s: prices and finances | Hospital Price Watch' % (x['name'], where_t), desc, f, css + seo.ld_tag(ld)) + header(f) + body
        write(f, page + tail('<script>window.HPW_ID = "%s";</script>\n<script src="hospital.js"></script>\n' % x['id']))
    return len(index), SLUG
