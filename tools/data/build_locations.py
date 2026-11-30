"""Exact hospital locations and ZIP code points, for "hospitals near a ZIP code", nearest-hospital lists and the maps.
Run from the repo root.

  Hospitals: CDPH Licensed and Certified Healthcare Facility Locations (CHHS Open Data), matched to HCAI facilities by
             the file's own HCAI_ID column (then by CMS certification number). Gives latitude/longitude, street address,
             ZIP code and the trauma-center level.
  Emergency departments: CDPH Licensed and Certified Healthcare Facility Services, the licensed emergency medical service
             at the hospital's own site (comprehensive, basic or standby).
  ZIP codes: U.S. Census Bureau 2020 Gazetteer, ZIP Code Tabulation Areas (internal point of each ZCTA), California only.

Writes data/locations.json and data/zip_points.json. If a download fails, the files already in data/ are kept and the
script prints LOCATIONS_STALE, so the site keeps working with the last good copy."""
import csv, io, json, os, sys, urllib.request, zipfile

ROOT = os.getcwd()
CACHE = os.path.join(ROOT, 'tools', 'data', '.cache')
CDPH = 'https://data.chhs.ca.gov/dataset/3b5b80e8-6b8d-4715-b3c0-2699af6e72e5/resource/f0ae5731-fef8-417f-839d-54a0ed3a126e/download/health_facility_locations.csv'
CDPH_PAGE = 'https://data.chhs.ca.gov/dataset/healthcare-facility-locations'
SVC = 'https://data.chhs.ca.gov/dataset/6dacdf5b-fde6-4d0e-ab83-4c062fd9c382/resource/96d94608-e9d7-4fa8-b818-db848432360f/download/healthcare_facility_services.csv'
SVC_PAGE = 'https://data.chhs.ca.gov/dataset/healthcare-facility-services'
ER = {'COMPREHENSIVE EMERGENCY MEDICAL SERVICES': 'Comprehensive', 'BASIC EMERGENCY MEDICAL': 'Basic', 'STANDBY EMERGENCY MEDICAL SERVICES': 'Standby'}
GAZ = 'https://www2.census.gov/geo/docs/maps-data/data/gazetteer/2020_Gazetteer/2020_Gaz_zcta_national.zip'
GAZ_PAGE = 'https://www.census.gov/geographies/reference-files/time-series/geo/gazetteer-files.html'


def fetch(url, path, refresh):
    if os.path.exists(path) and not refresh:
        return open(path, 'rb').read()
    req = urllib.request.Request(url, headers={'User-Agent': 'hospital-price-watch-data-build'})
    b = urllib.request.urlopen(req, timeout=120).read()
    os.makedirs(os.path.dirname(path), exist_ok=True)
    open(path, 'wb').write(b)
    return b


def lvl(x):   # 'LEVEL II' -> 'Level II'
    x = x.strip()
    return 'Level ' + x.split()[-1] if x else None


def main(refresh):
    hosp = json.load(open(os.path.join(ROOT, 'data', 'hospitals.json')))['hospitals']
    prices = {h['id']: h for h in json.load(open(os.path.join(ROOT, 'data', 'hospital_prices.json')))['hospitals']}
    raw = fetch(CDPH, os.path.join(CACHE, 'health_facility_locations.csv'), refresh).decode('utf-8-sig')
    rows = [r for r in csv.DictReader(io.StringIO(raw)) if r.get('LATITUDE') and r.get('LONGITUDE')]
    er = {}
    for r in csv.DictReader(io.StringIO(fetch(SVC, os.path.join(CACHE, 'healthcare_facility_services.csv'), refresh).decode('utf-8-sig'))):
        if r['SERVICE_TYPE_NAME'] in ER and r['IS_OFFSITE_SERVICE'] == '0':
            lv = ER[r['SERVICE_TYPE_NAME']]; old = er.get(r['FACID'])
            if old is None or list(ER.values()).index(lv) < list(ER.values()).index(old):
                er[r['FACID']] = lv   # the highest level when a license lists two
    by_id, by_ccn = {}, {}
    for r in rows:
        by_id.setdefault(r['HCAI_ID'].strip(), []).append(r)
        if r['CCN'].strip():
            by_ccn.setdefault(r['CCN'].strip(), []).append(r)
    out, how = {}, {'hcai_id': 0, 'ccn': 0}
    for h in hosp:
        i = h['oshpd_id']; c = (prices.get(i) or {}).get('ccn')
        m = by_id.get(i); k = 'hcai_id'
        if not m and c:
            m = by_ccn.get(c); k = 'ccn'
        if not m:
            continue
        m = sorted(m, key=lambda r: r['ISFACMAIN'] != 'Y')[0]   # the main license when a facility has several
        lat, lon = float(m['LATITUDE']), float(m['LONGITUDE'])
        if not (32 < lat < 42.1 and -124.6 < lon < -114):
            continue
        how[k] += 1
        out[i] = {'lat': round(lat, 5), 'lon': round(lon, 5), 'address': ' '.join(m['ADDRESS'].split()).title(),
                  'city': m['CITY'].title(), 'zip': m['ZIP'][:5], 'gach': m['FAC_TYPE_CODE'] == 'GACH', 'er': er.get(m['FACID']), 'trauma': lvl(m['TRAUMA_CTR']), 'trauma_ped': lvl(m['TRAUMA_PED_CTR'].replace(' PED', ''))}
    date = rows[0].get('DATA_DATE') if rows else None
    if date and '/' in date:
        mo, dy, yr = date.split('/'); date = '%s-%s-%s' % (yr, mo, dy)   # ISO, like the other data files
    json.dump({'source': 'California Department of Public Health, Licensed and Certified Healthcare Facility Locations (CHHS Open Data)', 'url': CDPH_PAGE,
               'services_url': SVC_PAGE, 'data_date': date, 'matched': how, 'hospitals': out}, open(os.path.join(ROOT, 'data', 'locations.json'), 'w'), separators=(',', ':'))

    z = fetch(GAZ, os.path.join(CACHE, 'gaz', 'zcta.zip'), refresh)
    txt = zipfile.ZipFile(io.BytesIO(z)).read('2020_Gaz_zcta_national.txt').decode('utf-8')
    zips = {}
    for r in csv.DictReader(io.StringIO(txt), delimiter='\t'):
        r = {k.strip(): v.strip() for k, v in r.items()}
        g = r['GEOID']
        if '90000' <= g <= '96199':
            zips[g] = [round(float(r['INTPTLAT']), 4), round(float(r['INTPTLONG']), 4)]
    json.dump({'source': 'U.S. Census Bureau, 2020 Gazetteer Files, ZIP Code Tabulation Areas (internal points)', 'url': GAZ_PAGE, 'zips': zips},
              open(os.path.join(ROOT, 'data', 'zip_points.json'), 'w'), separators=(',', ':'))
    print('locations: %d of %d hospitals (%s), data date %s; %d California ZIP codes' % (len(out), len(hosp), how, date, len(zips)))


if __name__ == '__main__':
    try:
        main('--refresh' in sys.argv)
    except Exception as e:   # keep the last good files
        if os.path.exists(os.path.join(ROOT, 'data', 'locations.json')):
            print('LOCATIONS_STALE: %s; kept the last good files' % e)
        else:
            raise
