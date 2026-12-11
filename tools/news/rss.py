"""news.xml and research.xml: RSS feeds of the two sections of data/news.json (sorted by tools/news/sort_items.py), newest 60 each.
Titles, links, dates and summaries are the publishers' own."""
import datetime as dt, json, os
from xml.sax.saxutils import escape as X


def write(root, base):
    d = json.load(open(os.path.join(root, 'data', 'news.json')))
    for sec, fn, title, desc in (
            ('news', 'news.xml', 'Hospital Price Watch: news', 'Reporting from newsrooms and the trade press on hospital prices, finances and health care affordability.'),
            ('research', 'research.xml', 'Hospital Price Watch: research', 'New studies, reports and analyses on hospital prices, finances and health costs from research groups, journals and agencies.')):
        items = sorted([i for i in d['items'] if i.get('section') == sec], key=lambda i: i['date'], reverse=True)[:60]
        body = ''.join('<item><title>%s</title><link>%s</link><guid isPermaLink="true">%s</guid><pubDate>%s</pubDate><source url="%s">%s</source>%s</item>' % (
            X(i['title']), X(i['url']), X(i['url']), dt.datetime.fromisoformat(i['date']).strftime('%a, %d %b %Y 12:00:00 +0000'), X(base + fn), X(i['source']),
            ('<description>%s</description>' % X(i['summary'])) if i.get('summary') else '') for i in items)
        open(os.path.join(root, fn), 'w', encoding='utf-8').write(
            '<?xml version="1.0" encoding="UTF-8"?>\n<rss version="2.0"><channel><title>%s</title><link>%s</link><description>%s</description><language>en-us</language>%s</channel></rss>\n' % (
                X(title), X(base + ('news.html' if sec == 'news' else 'research.html#latest')), X(desc), body))
    return 2
