"""data/downloads/hospital-price-watch-charts.xlsx: every chart's numbers in one workbook. An Index sheet lists each chart's
finding, topic, source and link; then one sheet per chart with the same rows as its CSV. Written with the standard library
(an .xlsx is zipped XML), with fixed zip timestamps so an unchanged chart set gives a byte-identical file."""
import re, zipfile
from xml.sax.saxutils import escape

STAMP = (2026, 1, 1, 0, 0, 0)


def col(i):
    s = ''
    i += 1
    while i:
        i, r = divmod(i - 1, 26)
        s = chr(65 + r) + s
    return s


def cell(r, c, v, style=0):
    ref = '%s%d' % (col(c), r + 1)
    st = ' s="%d"' % style if style else ''
    if isinstance(v, bool) or v is None:
        v = '' if v is None else str(v)
    if isinstance(v, (int, float)):
        return '<c r="%s"%s><v>%s</v></c>' % (ref, st, repr(round(v, 6)) if isinstance(v, float) else v)
    v = re.sub(r'[\x00-\x08\x0b\x0c\x0e-\x1f]', '', str(v))
    return '<c r="%s" t="inlineStr"%s><is><t xml:space="preserve">%s</t></is></c>' % (ref, st, escape(v))


def sheet(rows, widths, bold_rows=()):
    cols = ''.join('<col min="%d" max="%d" width="%d" customWidth="1"/>' % (i + 1, i + 1, w) for i, w in enumerate(widths))
    body = ''.join('<row r="%d">%s</row>' % (r + 1, ''.join(cell(r, c, v, 1 if r in bold_rows else 0) for c, v in enumerate(row))) for r, row in enumerate(rows))
    return ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
            '<worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main"><cols>%s</cols><sheetData>%s</sheetData></worksheet>') % (cols, body)


def build(path, exhibits, ex_rows, base, plain, topic_of):
    """exhibits: the site's chart list in reading order. ex_rows(e) -> (header, rows), as for the CSVs."""
    names = ['Index'] + [e['id'][:31] for e in exhibits]
    idx = [['Hospital Price Watch: every chart\'s numbers'], ['Each chart has its own sheet, named by the chart ID. Cite the source named for each chart.'], [],
           ['Chart ID', 'Topic', 'Finding', 'Source', 'Link']]
    for e in exhibits:
        idx.append([e['id'], topic_of(e), plain(e['claim']), e['source'], '%sexhibits.html#%s' % (base, e['id'])])
    sheets = [sheet(idx, [14, 18, 70, 70, 50], bold_rows=(0, 3))]
    for e in exhibits:
        hd, rows = ex_rows(e)
        top = [[plain(e['claim'])], ['Source: ' + e['source']], ['Link: %sexhibits.html#%s' % (base, e['id'])], [], hd]
        sheets.append(sheet(top + [list(r) for r in rows], [26] + [14] * (len(hd) - 2) + [60], bold_rows=(0, 4)))
    wb = ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?><workbook xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main" '
          'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships"><sheets>%s</sheets></workbook>') % ''.join(
        '<sheet name="%s" sheetId="%d" r:id="rId%d"/>' % (escape(n), i + 1, i + 1) for i, n in enumerate(names))
    rels = ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">%s'
            '<Relationship Id="rId%d" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/styles" Target="styles.xml"/></Relationships>') % (''.join(
        '<Relationship Id="rId%d" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/worksheet" Target="worksheets/sheet%d.xml"/>' % (i + 1, i + 1) for i in range(len(names))), len(names) + 1)
    styles = ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?><styleSheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">'
              '<fonts count="2"><font><sz val="11"/><name val="Arial"/></font><font><b/><sz val="11"/><name val="Arial"/></font></fonts>'
              '<fills count="2"><fill><patternFill patternType="none"/></fill><fill><patternFill patternType="gray125"/></fill></fills>'
              '<borders count="1"><border><left/><right/><top/><bottom/><diagonal/></border></borders>'
              '<cellStyleXfs count="1"><xf numFmtId="0" fontId="0" fillId="0" borderId="0"/></cellStyleXfs>'
              '<cellXfs count="2"><xf numFmtId="0" fontId="0" fillId="0" borderId="0" xfId="0"/><xf numFmtId="0" fontId="1" fillId="0" borderId="0" xfId="0" applyFont="1"/></cellXfs><cellStyles count="1"><cellStyle name="Normal" xfId="0" builtinId="0"/></cellStyles>'
              '</styleSheet>')
    ct = ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?><Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
          '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="xml" ContentType="application/xml"/>'
          '<Override PartName="/xl/workbook.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml"/>'
          '<Override PartName="/xl/styles.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.styles+xml"/>%s</Types>') % ''.join(
        '<Override PartName="/xl/worksheets/sheet%d.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/>' % (i + 1) for i in range(len(names)))
    root = ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
            '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="xl/workbook.xml"/></Relationships>')
    parts = [('[Content_Types].xml', ct), ('_rels/.rels', root), ('xl/workbook.xml', wb), ('xl/_rels/workbook.xml.rels', rels), ('xl/styles.xml', styles)]
    parts += [('xl/worksheets/sheet%d.xml' % (i + 1), s) for i, s in enumerate(sheets)]
    with zipfile.ZipFile(path, 'w', zipfile.ZIP_DEFLATED) as z:
        for n, data in parts:
            zi = zipfile.ZipInfo(n, STAMP)
            zi.compress_type = zipfile.ZIP_DEFLATED
            z.writestr(zi, data)
    return len(exhibits)
