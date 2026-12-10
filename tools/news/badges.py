"""Where a feed item belongs, and its badges. One rule, used by the sorting step (sort_items.py), the News and Research pages,
the home Latest rail and the chart detail views.

  Section:  research  the publisher is a research or policy group, a journal, or a government agency (RESEARCH_SOURCES, or a
                      .gov / ca.gov link). Its work is a study, report, survey, brief or analysis.
            news      everything else: newsrooms and trade press, including their opinion pages.
            drop      sponsored posts (a publisher's paid "spons" or "sponsored" pages).
  Scope:    National, California, or the other state's name (from the feed pipeline's place label).
  Type:     News items:     News, or Commentary (the link sits under /opinion/, /commentary/, /op-ed/, /perspective/, or
                            the headline starts "Opinion:").
            Research items: Peer-reviewed (a journal article: a DOI link or a journal's article path), Government (an agency
                            site), Commentary (Health Affairs Forefront and other blog-style analysis), else Analysis.
  Paywall:  the headline is marked STAT+.
Set by rules on the publisher and the link, never by reading the article."""
import html, re

H = lambda s: html.escape(str(s), quote=True)
RESEARCH_SOURCES = {'KFF', 'Peterson-KFF Health System Tracker', 'Health Affairs', 'Commonwealth Fund', 'California Health Care Foundation',
                    'National Academy for State Health Policy', 'Georgetown CHIR', 'California HCAI', 'Urban Institute', 'RAND',
                    'Health Care Cost Institute', 'Altarum', 'JAMA Health Forum', 'NBER'}
GOV = re.compile(r'https?://[^/]*\.gov(/|$)|https?://[^/]*\.ca\.gov(/|$)', re.I)
SPONSORED = re.compile(r'/spons/|/sponsored/|/sponsored-content/', re.I)
OPINION = re.compile(r'/(commentary|opinion|opinions|op-ed|perspective|first-opinion)/', re.I)
JOURNAL = re.compile(r'doi\.org/|/doi/(abs/|full/)?10\.|jamanetwork\.com/journals/|nejm\.org/doi/', re.I)
BLOG = re.compile(r'/content/forefront/|/blog/', re.I)
NEWS_TYPES = ['News', 'Commentary']
RESEARCH_TYPES = ['Peer-reviewed', 'Analysis', 'Commentary', 'Government']
TYPES = ['News', 'Peer-reviewed', 'Analysis', 'Commentary', 'Government']


def section(i):
    u, s = i.get('url', ''), i.get('source', '')
    if SPONSORED.search(u):
        return 'drop'
    if s in RESEARCH_SOURCES or GOV.search(u):
        return 'research'
    return 'news'


def scope(i):
    p = i.get('place')
    if p == 'california':
        return 'california', 'California'
    if p == 'state':
        return 'state', i.get('state') or 'Other state'
    return 'national', 'National'


def kind(i):
    u, t = i.get('url', ''), i.get('title') or ''
    if (i.get('section') or section(i)) == 'research':
        if GOV.search(u):
            return 'Government'
        if JOURNAL.search(u):
            return 'Peer-reviewed'
        if BLOG.search(u) or OPINION.search(u):
            return 'Commentary'
        return 'Analysis'
    if OPINION.search(u) or re.match(r'(Opinion|Commentary|Op-ed)\s*:', t, re.I):
        return 'Commentary'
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
