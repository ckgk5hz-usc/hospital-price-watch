"""Badges for a news item, shared by the News page, the home Latest rail and the chart detail views.

  Scope: National, California, or the other state's name (from the feed pipeline's place label).
  Type:  set by rules on the publisher and the link, never by reading the article:
         Commentary  the link sits under /commentary/, /opinion/, /op-ed/ or Health Affairs Forefront
         Government  a state or federal agency's own site
         Analysis    research and policy groups (KFF, Peterson-KFF, Health Affairs, NASHP, Georgetown CHIR, CHCF)
         News        everything else (newsrooms and trade press)
  Paywall: the headline is marked STAT+."""
import html, re

H = lambda s: html.escape(str(s), quote=True)
ANALYSIS = {'KFF', 'Peterson-KFF Health System Tracker', 'Health Affairs', 'National Academy for State Health Policy',
            'Georgetown CHIR', 'California Health Care Foundation'}
GOV = re.compile(r'\.gov/|\.ca\.gov|hcai\.ca|\bHCAI\b|\bCMS\b$', re.I)
OPINION = re.compile(r'/(commentary|opinion|op-ed|opinions|perspective)/|/content/forefront/', re.I)
TYPES = ['News', 'Analysis', 'Commentary', 'Government']


def scope(i):
    p = i.get('place')
    if p == 'california':
        return 'california', 'California'
    if p == 'state':
        return 'state', i.get('state') or 'Other state'
    return 'national', 'National'


def kind(i):
    u, s = i.get('url', ''), i.get('source', '')
    if OPINION.search(u):
        return 'Commentary'
    if GOV.search(u) or GOV.search(s):
        return 'Government'
    if s in ANALYSIS:
        return 'Analysis'
    return 'News'


def paywall(i):
    return (i.get('title') or '').startswith('STAT+')


def html_badges(i, topic=None, show_kind=True):
    """Scope, type, an optional topic (name, color), and a paywall mark, as small badges."""
    sk, sl = scope(i)
    out = '<span class="nb nb-%s">%s</span>' % (sk, H(sl)) + ('<span class="nb nb-k">%s</span>' % kind(i) if show_kind else '')
    if topic:
        out += '<span class="nb nb-t" style="--tc:%s">%s</span>' % (topic[1], H(topic[0]))
    if paywall(i):
        out += '<span class="nb nb-pay">Subscriber</span>'
    return '<span class="nbs">%s</span>' % out
