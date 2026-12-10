#!/usr/bin/env python3
"""Weekly check for data the site cannot refresh by itself. Writes data/watch_report.json for the review issue.

1. HCAI hospital annual financial data. The hospital panel (data/hospitals.json) is built from local files (tools/data/build_panel.py),
   so GitHub Actions cannot rebuild it. This asks the state's open-data portal (CKAN) which annual extracts are
   posted, and reports any fiscal year newer than the site's, or any extract posted since the site's data was built.
2. Published findings typed from recurring reports (KFF, CHCF, OHCA, DMHC, RAND). Each has a cadence; one older than its
   cadence plus two months is listed so someone checks for the new edition. One-off studies are not listed.
Stdlib only. Run from the repo root. It never changes site data."""
import datetime as dt, json, os, re, sys, urllib.request

ROOT = os.getcwd()
sys.path.insert(0, os.path.join(ROOT, 'tools'))
OUT = os.path.join(ROOT, 'data', 'watch_report.json')
UA = {'User-Agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0 Safari/537.36'}
CKAN = 'https://data.chhs.ca.gov/api/3/action/package_show?id='
PACKAGES = [('Annual financial disclosure', 'hospital-annual-financial-disclosure-report-complete-data-set')]   # the site does not use the quarterly files
# exhibit id -> (months between editions, where the next edition appears)
RECURRING = {'premium': (12, 'KFF Employer Health Benefits Survey, each October'),
             'cafamily': (12, 'KFF and CHCF California Health Benefits Survey'),
             'chcfskip': (12, 'CHCF California Health Policy Survey, each winter'),
             'ohcagrowth': (12, 'HCAI Office of Health Care Affordability spending report'),
             'ohcaregions': (12, 'HCAI Office of Health Care Affordability spending report'),
             'ohcashares': (12, 'HCAI Office of Health Care Affordability spending report'),
             'dmhc': (12, 'DMHC aggregate premium rate report, each fall'),
             'kffprices': (12, 'KFF / Peterson-KFF hospital price analysis'),
             'rand': (24, 'RAND hospital price transparency study, next round')}


# Fiscal years deliberately not on the site yet. Each is shown in the queue as "on hold" (not an open item) until its recheck date.
HOLD = {2025: ('2027-03-01', 'HCAI\'s first CY2025 release (Nov 13, 2026) had 85 of 437 hospital reports final and 352 In Process, which under-report '
                             'Medi-Cal revenue and charity care. Add FY2025 once most reports are final.')}


def ckan():
    hosp = json.load(open(os.path.join(ROOT, 'data', 'hospitals.json')))
    site_fy = max(int(y) for h in hosp['hospitals'] for y in h['annual'])
    built = hosp.get('generated') or hosp.get('updated') or ''
    out = []
    for label, pid in PACKAGES:
        r = json.load(urllib.request.urlopen(urllib.request.Request(CKAN + pid, headers=UA), timeout=60))['result']
        for x in r['resources']:
            m = re.search(r'(20\d\d)\s*-\s*(20\d\d) Fiscal Year', x['name'])
            if not m:
                continue
            posted = (x.get('last_modified') or x.get('created') or '')[:10]
            fy = int(m.group(2))   # '2024 - 2025 Fiscal Year' holds reporting periods ending in 2025: the site's FY2025
            newer = fy > site_fy
            since_build = bool(built) and posted > built[:10]
            if newer or since_build:
                hold = HOLD.get(fy)
                held = bool(hold) and dt.date.today().isoformat() < hold[0]
                out.append({'dataset': label, 'name': x['name'], 'posted': posted, 'fiscal_year': fy, 'newer_than_site': newer, 'url': x.get('url'),
                            'on_hold_until': hold[0] if held else None, 'hold_reason': hold[1] if held else None})
    out.sort(key=lambda r: r['posted'], reverse=True)
    return {'site_latest_fy': site_fy, 'site_built': built[:10], 'new': out[:8]}


def stale_published():
    import content, exhibits as X
    ex = X.computed(ROOT) + [dict(e, kind='published') for e in content.EXHIBITS if e['id'] not in {'losing', 'margin', 'uncomp', 'premium'}]   # as tools/build.py does
    today = dt.date.today()
    out = []
    for e in ex:
        if e['id'] not in RECURRING or e.get('kind') != 'published':
            continue
        months, where = RECURRING[e['id']]
        d = dt.date.fromisoformat(e['date'][:10])
        age = (today.year - d.year) * 12 + today.month - d.month
        if age >= months + 2:
            out.append({'id': e['id'], 'date': e['date'][:10], 'months_old': age, 'look_for': where, 'claim': re.sub(r'\*\*', '', e['claim'])})
    return out


def main():
    rep, errors = {'generated': dt.datetime.now(dt.timezone.utc).isoformat(timespec='seconds')}, []
    try:
        rep['hcai'] = ckan()
    except Exception as e:
        errors.append('HCAI portal: %s' % str(e)[:120])
    try:
        rep['published'] = stale_published()
    except Exception as e:
        errors.append('published findings: %s' % str(e)[:120])
    rep['errors'] = errors
    json.dump(rep, open(OUT, 'w'), indent=1, ensure_ascii=False)
    print('watch: %d new HCAI extracts, %d published findings due for a check, %d errors' % (
        len(rep.get('hcai', {}).get('new', [])), len(rep.get('published', [])), len(errors)), file=sys.stderr)


if __name__ == '__main__':
    main()
