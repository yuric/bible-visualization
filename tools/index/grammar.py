"""Index English forms left after the lexical rules have selected their senses.

Apply this pass after tokenization. In particular it must never turn a multiword
name into a second occurrence, or change an original-language alignment.
"""
from collections import Counter, defaultdict
import re

# A contraction stays one printed word. Do not infer either of two possible
# expansions or assign a negative contraction to an affirmative verb.
GROUPS = {
    'be': 'am is are art was wast were wert be been being',
    'do': 'do doest dost does doeth doth did didst done doing',
    'have': 'have has hast hath had hadst having',
    'can (auxiliary)': 'can canst',
    'could': 'could couldest couldst',
    'will (auxiliary)': 'will wilt',
    'would': 'would wouldest wouldst',
    'may (auxiliary)': 'may mayest mayst',
    'might (auxiliary)': 'might mightest',
    'shall': 'shall shalt',
    'should': 'should shouldest shouldst',
    'must (auxiliary)': 'must',
    'ought': 'ought oughtest',
    'let (allow)': 'let lets letting lettest',
    'I': 'i',
    'a': 'a an',
    'one (pronoun)': 'one ones',
    'other': 'other others',
    'mine (possessive)': 'mine',
    'own (possessive)': 'own',
    'like (comparison)': 'like',
    'just (adverb)': 'just',
    'only (adverb)': 'only',
    'ever (adverb)': 'ever',
    'still (adverb)': 'still',
    'even (adverb)': 'even',
    'well (as well)': 'well',
    'back (adverb)': 'back',
    'order (purpose)': 'order',
    'course (of course)': 'course',
    'regard (in regard to)': 'regard',
    'regards (as regards)': 'regards',
    'save (except)': 'save saving',
    'used (used to)': 'used',
    'nothing (pronoun)': 'nothing',
    'despite (preposition)': 'despite',
    'inside (position)': 'inside',
    'outside (position)': 'outside',
    'opposite (position)': 'opposite',
    'round (around)': 'round',
    'till (until)': 'till',
    'on (preposition)': 'on',
    'touching (concerning)': 'touching',
    'seeing (since)': 'seeing',
    'provided (if)': 'provided',
    'needs (necessarily)': 'needs',
    'while': 'while whiles whilst',
    'except': 'except excepted excepting',
    'afterward': 'afterward afterwards',
    'toward': 'toward towards',
    'amid': 'amid amidst',
    'among': 'among amongst',
    'naught': 'naught nought',
    'over': 'over o’er',
    'very': 'very veriest',
    'theirs': 'theirs theres their’s',
    'right (directly)': 'right',
}

EXTRA = """
afore albeit anywise athwart aught betwixt else ere forasmuch forsomuch henceforward
henceforth herein hereof heretofore hereunto herewith hither hitherto howbeit
insomuch nay notwithstanding nowise nonetheless respecting soever sometime thee
thence thenceforth thereabout thereat therefrom thereinto thereon thereto thereunto
thereupon therewith thine thither thou thy thyself twas whence whensoever wherefore
wherein whereinto whereof whereon wheresoever whereto whereunto whereupon wherewith
wherewithal whither whithersoever whomsoever whosesoever whoso whosoever withal ye yonder
aren’t can’t couldn’t didn’t doesn’t don’t hasn’t haven’t isn’t it’s shouldn’t there’s
wasn’t won’t wouldn’t o’clock
"""

def table(stop):
    names = {s: s for s in set(stop) | set(EXTRA.split()) if s not in {'non', 'co'}}
    for h, forms in GROUPS.items():
        for s in forms.split():
            names[s] = h
    return names

def stem(raw):
    # The suffix is part of the printed pronoun or contraction in these forms.
    if raw.lower() in {'it’s', 'there’s', 'their’s'}:
        return raw
    return raw[:-2] if raw.lower().endswith('’s') else raw

def bible(words, alignment, verses, stop):
    """Append families without renumbering any existing family or original row."""
    families = words['fam']
    if any(f.get('grammar') for f in families):
        raise ValueError('Expected the primary English index')
    spelling = {s: k for k, f in enumerate(families) for s in f['f']}
    heads = {f['h']: k for k, f in enumerate(families)}
    grammar = table(stop)
    override = {(v, i): k for v, i, k in zip(*[iter(words['over'])]*3)}
    tokens = re.compile(r'[A-Za-z]+(?:[’\-][A-Za-z]+)*')
    def lookup(raw):
        w = stem(raw)
        return spelling.get(w, spelling.get(w.lower(), spelling.get(w.capitalize(), -1)))
    def walk():
        for v, t in enumerate(verses):
            i = 0
            for m in tokens.finditer(t):
                w = m.group()
                for r in w.split('-') if '-' in w and lookup(w) < 0 else [w]:
                    yield v, i, r, w
                    i += 1
    uses = defaultdict(Counter)
    aligned = bytearray()
    old = 0
    changes = []
    for v, i, r, word in walk():
        before = lookup(r)
        k = override.get((v, i), before)
        if k >= 0:
            aligned.append(alignment[old])
            old += 1
            if before != k:
                changes.append((v, i, k))
            continue
        s = stem(r).lower()
        # Some previously unaligned positions are lexical. Keep the existing family.
        lexical = None
        if s == 'one' and word.lower() in {'twenty-one', 'thirty-one', 'forty-one'}:
            lexical = 'one'
        elif r == 'Being' and 'the Divine Being' in verses[v]:
            lexical = 'being (creature)'
        if lexical:
            changes.append((v, i, heads[lexical]))
            aligned.append(255)
            continue
        if s == 'co':  # co-heirs, already split by the Bible tokenizer
            h = 'co (prefix)'
        else:
            h = grammar[s]
        if h in heads:
            raise ValueError(f'Additional family would replace an existing sense of {h}')
        uses[h][s] += 1
        aligned.append(255)
        if before >= 0 or s in spelling or s.capitalize() in spelling:
            changes.append((v, i, h))
    assert old == len(alignment)
    ids = {}
    for h in sorted(uses, key=lambda h: (-sum(uses[h].values()), h)):
        ids[h] = len(families)
        f = dict(h=h, f=[], g=[], p=0, grammar=True)
        for s, count in uses[h].most_common():
            if s in spelling or s.capitalize() in spelling:
                f.setdefault('fo', []).append(s)
            else:
                f['f'].append(s)
        families.append(f)
    families[heads['one']]['note'] = 'The number one, including compound numbers such as twenty-one. See “one (pronoun)” for uses such as “no one”.'
    words['over'] = [n for v,i,k in changes for n in (v,i,ids[k] if isinstance(k,str) else k)]
    return words, bytes(aligned)

# Additional readings from the library, including words in quoted passages.
LIBRARY = {
    'account': 'account (on account of)',
    'en': 'en (en route)',
    'de': 'de (name particle)',
    'deum': 'Te Deum',
    'vive': 'vive (French)',
    'la': 'la (French article)',
    'raison': 'raison (French)',
    'messieurs': 'messieurs',
    'bro': 'brother (title)',
    'brn': 'brother (title)',
    'sr': 'sister (title)',
    'jr': 'junior (title)',
    'eld': 'elder (title)',
    'dr': 'doctor (title)',
    'prof': 'professor (title)',
    'mr': 'Mr',
    'mrs': 'Mrs',
    'etc': 'etc',
    'viz': 'viz',
}

# These abbreviations occur with a full stop in this edition. Expand them
# only in that setting, after the contextual rules have had the first choice.
ABBREVIATIONS = {
    'jan': 'January', 'feb': 'February', 'aug': 'August (month)', 'sept': 'September',
    'oct': 'October', 'nov': 'November', 'dec': 'December',
    'cal': 'California', 'conn': 'Connecticut', 'ct': 'Connecticut',
    'ill': 'Illinois', 'ills': 'Illinois', 'ind': 'Indiana', 'mass': 'Massachusetts',
    'mich': 'Michigan', 'wis': 'Wisconsin', 'vt': 'Vermont',
    'wm': 'William', 'co': 'county', 'mt': 'mount', 'vol': 'volume (book)',
}

def component(raw, key, text, q, left, right):
    """Keep initials, Roman numerals and the parts of a compound together."""
    if raw == 'i' and re.search(r'(?:Prov\.|Titus,) $', text[:q]) and re.match(r', \d', text[q+1:]):
        return True
    if key == 'round' and text.startswith('Round Grove', q):
        return True
    if key == 'what' and right:
        return True
    if key not in ('a', 'i', 'o') or not raw[0].isupper():
        return False
    before, after = text[max(0,q-24):q], text[q+1:q+24]
    if (raw.endswith('’s') or re.search(r'\b(?:Bro(?:ther)?|Sister|Eld(?:er)?|Mrs?|Dr|Prof)\.? $',before)
            or re.match(r'\. ?[A-Z]\.',after)):
        return True
    if key == 'a':
        return bool(re.match(r'\.|(?:,| and)? [BCDOH]\b',after))
    if key == 'i':
        return bool(re.search(r'\b(?:Francis|Agrippa|Vol\.|R\.|H and) $',before)
                    or re.match(r' and J\b',after))
    return before.endswith('Brn. N and ')
