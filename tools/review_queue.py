#!/usr/bin/env python3
"""Turns the weekly scans into one GitHub issue body (review_queue.md): possible new Melnick appearances, possible new papers,
new HCAI data the site does not have yet, and published findings due for a new edition. Prints the number of open items;
the workflow closes the issue when it is 0. Everything listed needs a person (or Claude, asked in a session) to open the
source and check it before anything is published. Stdlib only."""
import json, os

ROOT = os.getcwd()
load = lambda f: json.load(open(os.path.join(ROOT, 'data', f))) if os.path.exists(os.path.join(ROOT, 'data', f)) else {}


def main():
    ev, rs, w = load('events_candidates.json'), load('research_candidates.json'), load('watch_report.json')
    parts, n = [], 0
    c = ev.get('candidates', [])
    if c:
        n += len(c)
        parts.append('## Possible Melnick appearances (%d)\nOpen each one. If it quotes or features him, add it to `data/events.json` with a quote, a one-line description and its sub-topics. If not, add the link to `data/review_dismissed.json`.\n\n%s' % (
            len(c), '\n'.join('- [ ] %s **%s** (%s) %s' % (x.get('date') or 'no date', x['title'], x['source'], x['url']) for x in c)))
    c = rs.get('candidates', [])
    if c:
        n += len(c)
        parts.append('## Possible new papers (%d)\nFrom PubMed and Crossref. Add a confirmed one to `RESEARCH` in `tools/content.py`; otherwise dismiss it.\n\n%s' % (
            len(c), '\n'.join('- [ ] %s **%s**. %s. *%s* %s' % (x['date'], x['title'], x['by'], x['venue'], x['url']) for x in c)))
    allh = (w.get('hcai') or {}).get('new', [])
    held = [x for x in allh if x.get('on_hold_until')]
    h = [x for x in allh if not x.get('on_hold_until')]
    if held:
        parts.append('## On hold (not counted)\n' + '\n'.join('- FY%d: %s Recheck after %s.' % (x['fiscal_year'], x['hold_reason'], x['on_hold_until']) for x in held))
    if h:
        n += len(h)
        parts.append('## New HCAI hospital data (%d)\nThe site has fiscal years through FY%s. The hospital panel is built from local files, so run it on the Mac: download the extract (`hcai-data` skill), rebuild panel v2 (`Issue Brief Project/code/build_panel_v2.py`), then `tools/data/build_panel.py`, `build_maternity.py`, `tools/build.py`.\n\n%s' % (
            len(h), w['hcai']['site_latest_fy'], '\n'.join('- [ ] %s, posted %s (FY%d%s) %s' % (x['name'], x['posted'], x['fiscal_year'], ', newer than the site' if x['newer_than_site'] else '', x['url'] or '') for x in h)))
    p = w.get('published', [])
    if p:
        n += len(p)
        parts.append('## Published findings due for a new edition (%d)\nTyped from a recurring report. Check for the newer edition and update `tools/content.py` or `tools/exhibits.py`.\n\n%s' % (
            len(p), '\n'.join('- [ ] `%s` dated %s (%d months): %s. Look for: %s' % (x['id'], x['date'], x['months_old'], x['claim'], x['look_for']) for x in p)))
    errs = (w.get('errors') or []) + ['%s: %s' % (f['feed'], f.get('error')) for f in ev.get('feeds', []) if not f.get('ok')] + [
        '%s: %s' % (i['index'], i.get('error')) for i in rs.get('indexes', []) if not i.get('ok')]
    if errs:
        parts.append('## Scans that failed this week\n' + '\n'.join('- ' + e for e in errs))
    body = ('Updated weekly by the Freshness workflow. Nothing below is on the site yet: each item needs to be opened and checked first. '
            'In a Claude session you can say "work through the review queue".\n\n' + '\n\n'.join(parts)) if parts else 'Nothing to review this week.'
    open(os.path.join(ROOT, 'review_queue.md'), 'w').write(body + '\n')
    print(n)


if __name__ == '__main__':
    main()
