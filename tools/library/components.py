"""Reader links from a reviewed, uncounted word to the position of its counted family."""

from collections import defaultdict


# Families whose name matches the printed words.
_NAMES = """
Adams Center | Advent Review | Advent Tidende | Abbie Winegar-Simpson | Allegan County
American Sunday-school Union | American Tract Society | Ann Arbor | Ballard Vale
Ballston Spa | Baltic Sea | Battle Creek | Beethoven Hall | Berrien Springs
Black Hawk | Boulder City | Buck’s Bridge | Canada East | Casco Street | Cecilie Dahl
Christian Science | Christine Neilson | College View | Columbia River | Crane’s Grove
Engelbrekt Slott | General Conference | George Washington | Goguac Lake | Golden Gate
Good Templars | Grand Prairie | Gratiot County | Great Controversy | Green Springs
Green Vale | Harlan Page | Hudson’s Bay | Lake Maggiore | Les Signes des Temps
Loma Linda | Los Angeles | Los Angeles County | Lovett’s Grove | Madison County
Messenger of Truth | Mill Grove | Montcalm County | Mount Hope | National City
New Bedford | New England | New Hampshire | New Haven | New Ipswich | New Jersey
New York | New Zealand | North America | North Brookfield | North Cape | Oak Hill
Olympic Games | Paradise Valley | Piano Tondo | Port Byron | Port Gibson
Review and Herald | Robinson Crusoe | Rocky Hill | Round Grove | Saginaw County
San Bernardino | San Diego | San Diego County | San Fernando | San Francisco | San Jose | San Pasqual
Saratoga Springs | Signs of the Times | South America | South Lancaster
South Lancaster Academy | Southern Pacific Railway | Spiritual Gifts | St. Helena
St. Kilda Road | Star Chamber | Takoma Park | Te Deum | Testimonies for the Church
Torre Pellice | Tuscola County | Uncle Tom’s Cabin | United States | Van Horn
Walling’s Mills | West Enosburgh | West Indies | West Milton
Woman’s Christian Temperance Union | nux vomica | public house
"""

# Families with additional printed forms, including compounds split by the tokenizer.
_VARIANTS = """
Britain = Great Britain
Frederikshavn = Fredericks-haven
Mason–Dixon line = Mason and Dixon’s line
New York = New York City
Review and Herald = Advent Review and Sabbath Herald
Takoma Park = Tacoma Park
Testimonies for the Church = Testimony for the Church | Testimony to the Church | Testimonies to the Church
United States = United States of America
aloe = lign aloes
firstfruits = first fruit | first fruits
Godspeed = God speed
halfhearted = half-heartedly
haphazard = hap hazard
housekeeping = house keeping
hundredfold = hundred fold
meetinghouse = meeting house
minuteman = minute men
public house = public houses
stronghold = strong hold | strong holds
tenfold = ten fold
thousandfold = thousand fold
whatnot (stand) = what-nots
St. Helena (island) = St. Helena
Saint Albans = St. Albans
Saint Gotthard = St. Gotthard
Peter = St. Peter’s
St. Peter = St. Peter’s
"""


def _patterns():
    by_word = defaultdict(list)

    def add(head, phrase):
        # Keep hyphen boundaries and the period on St. visible to the matcher.
        parts = tuple((word.rstrip(".").lower(), word.endswith("."), i > 0)
                      for group in phrase.split() for i, word in enumerate(group.split("-")))
        for i, (word, _, _) in enumerate(parts):
            if word not in {"and", "for", "of", "the", "to"}:
                by_word[word].append((parts, i, head))

    for line in _NAMES.strip().splitlines():
        for name in line.split(" | "):
            add(name, name)
    for line in _VARIANTS.strip().splitlines():
        head, forms = line.split(" = ")
        for variant in forms.split(" | "):
            add(head, variant)

    # These specific saint and place names occur under shorter historical labels.
    for name in ("Angelo", "Bartholomew", "Charles", "Helena", "Louis", "Matthew", "Peter", "Simeon"):
        add(name, "St. " + name)
        if name != "Helena":
            add("St. " + name, "St. " + name)
    return by_word


_BY_WORD = _patterns()


def _matches(window, parts, text):
    for k, ((raw, joined, _, q), (word, dotted, hyphenated)) in enumerate(zip(window, parts)):
        if raw.lower() != word or (dotted and raw != "St"):
            return False
        if k > 0:
            previous, _, _, previous_q = window[k - 1]
            end = previous_q + len(previous)
            previous_dotted = parts[k - 1][1]
            if joined != hyphenated:
                return False
            if text is None:
                if q - end != (2 if previous_dotted else 1):
                    return False
            else:
                separator = text[end:q]
                if previous_dotted:
                    if not separator.startswith("."):
                        return False
                    separator = separator[1:]
                if not (separator == "-" if hyphenated else separator.isspace()):
                    return False
    return True


def attachments(tokens, families, text=None):
    """Return [start, end, counted_start] for blank parts; text verifies punctuation."""
    if "" not in families:
        return []
    links = []
    for j, family in enumerate(families):
        if family:
            continue
        raw, _, _, q = tokens[j]
        anchors = set()
        for parts, offset, head in _BY_WORD.get(raw.lower(), ()):
            start = j - offset
            if start < 0 or start + len(parts) > len(tokens):
                continue
            window = tokens[start:start + len(parts)]
            if _matches(window, parts, text):
                for k, counted in enumerate(families[start:start + len(parts)]):
                    if counted == head:
                        anchors.add(window[k][3])
        if len(anchors) == 1:
            links.append([q, q + len(raw), anchors.pop()])
    return links
