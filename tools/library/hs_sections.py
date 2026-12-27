"""Accept only the attributed 1886 contributions in Historical Sketches.

The scan cache is a proof of the printed sections, including quoted extracts.
All coordinates below and in scans/HS.json precede omissions. They count
chapters and paragraphs from one and Unicode characters from zero.
"""
import hashlib
import json


def signature(book):
    text = json.dumps(book, ensure_ascii=False, sort_keys=True, separators=(',', ':'))
    return hashlib.sha256(text.encode()).hexdigest()


# A canonical digest covers the original citation offsets, pages, paragraph
# divisions, headings and footnote, including material outside the cuts.
FULL = 'b0f1c5d5e482c677a39b2141c67a8a49fb50878acb3f242f692e3fa3000d9fd2'
# Pin the reviewed character boundaries and disclosure text separately.
CUTS = 'c527178f6063a589d6dd890eb1ec0ecb40504ddcf8ce550f720cde239672e95d'
REMOVED_CITATIONS = {(19, 14): 'Joel 2, and Rev. 14:6-8', (19, 17): 'Deut. 28:15-20'}


def select_sections(book, settings):
    if book.get('id') != 'HS':
        raise ValueError('Expected Historical Sketches')
    if signature(settings['omissions']) != CUTS:
        raise ValueError('HS reviewed omission coordinates changed')
    book['parts'] = settings['parts']
    chapters = [chapter['paras'] for chapter in book['chapters']]
    p = chapters[21][33]
    marker = 'both French and English.'
    if p['pg'] != 235 or p['t'].count(marker) != 1 or 'n' in p:
        raise ValueError('HS p. 235 author note shifted')
    p['n'] = [[p['t'].index(marker)+len(marker), settings['author_note']]]
    if signature(book) != FULL:
        raise ValueError('HS source changed. Review the 1886 text and citation positions.')

    # The first line of the prose quotation on p. 231 is indented. A line
    # break was mistaken for verse by the scanner. There is no printed slash.
    p = chapters[21][19]
    old = 'judgment, / and do justice'
    if p['pg'] != 231 or p['t'].count(old) != 1 or p['c']:
        raise ValueError('HS p. 231 Isaiah quotation shifted')
    p['t'] = p['t'].replace(old, 'judgment, and do justice')

    # Keep the two sides of a within-paragraph quotation together. If a
    # quotation begins a paragraph, anchor the note after the previous one.
    touched = set()
    for group in settings['omissions']:
        c, first = group['chapter'], group['first']
        paragraphs = chapters[c-1]
        spans = group['spans']
        for index, (page, start, stop, digest) in enumerate(spans):
            number = first + index
            p = paragraphs[number-1]
            t = p['t']
            if ((c, number) in touched or p['pg'] != page
                    or hashlib.sha256(t.encode()).hexdigest() != digest
                    or not 0 <= start < stop <= len(t)
                    or (index and start) or (index+1 != len(spans) and stop != len(t))
                    or p.get('h') or p.get('n')):
                raise ValueError(f'HS source boundary changed at {c}.{number}')
            touched.add((c, number))
            left, right = t[:start].rstrip(), t[stop:].lstrip()
            p['t'] = ' '.join(part for part in (left, right) if part)
            expected = REMOVED_CITATIONS.get((c, number))
            if [q[2] for q in p['c']] != ([expected] if expected else []) or (p['c'] and p['t']):
                raise ValueError(f'HS citation in omission at {c}.{number}')
            if index == 0:
                if not left and first == 1:
                    raise ValueError('HS omission before chapter opening')
                anchor = p if left else paragraphs[first-2]
                if not anchor['t'] or anchor.get('n') or not group['note']:
                    raise ValueError(f'HS omission note shifted at {c}.{number}')
                anchor['n'] = [[len(left or anchor['t']), group['note']]]
    for paragraphs in chapters:
        paragraphs[:] = [p for p in paragraphs if p['t']]
    all_paras = [p for rows in chapters for p in rows]
    if (len(touched) != 21 or len(all_paras) != 625
            or sum(len(p.get('n', [])) for p in all_paras) != 12
            or sum(len(p['c']) for p in all_paras) != 13):
        raise ValueError('HS incomplete selection')
    book['edition'] += ' Separately quoted accounts by others are omitted and marked.'
    return book
