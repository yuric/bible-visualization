"""Restore three missing 1864 pages when accepting the SG4B scan cache."""
import json
from pathlib import Path

import common


def restore_sg4b(book):
    if book["id"] != "SG4B":
        raise ValueError("SG4B restoration applied to another volume")
    chapters = {chapter["no"]: chapter for chapter in book["chapters"]}
    # All four boundary paragraphs are plain prose. Fail on a new segmentation,
    # a newly captured leaf, or apparatus that would require shifting offsets.
    boundaries = [
        ("44", "Prayer and Faith", -1, 11, "possess is vain, and un-"),
        ("45", "The Two Ways", 0, 14, "his anger, yet ye offend him daily."),
        ("50", "Parables", -1, 40, "and get into his ranks what"),
        ("51", "Surety, Oath-taking, etc.", 0, 42, "text, “Bear ye one another’s burdens.”"),
    ]
    for number, title, index, page, edge in boundaries:
        chapter = chapters[number]
        p = chapter["paras"][index]
        matches = p["t"].endswith(edge) if index == -1 else p["t"].startswith(edge)
        if chapter["title"] != title or p["pg"] != page or not matches or set(p) != {"pg", "t", "c"} or p["c"]:
            raise ValueError(f"SG4B chapter {number}, page {page} changed; review the source boundary")

    pages = json.loads(Path(__file__).with_name("SG4B-restored.json").read_text(encoding="utf-8"))["pages"]
    end11, form, young = pages["12"]
    end12, measuring, sacrifice, begin45 = pages["13"]
    end40, surety, partnership, begin42 = pages["41"]

    def paragraph(page, raw):
        text, refs, _, doubts = common.detach(common.clean(raw))
        if doubts:
            raise ValueError(f"Unresolved citation on SG4B page {page}: {doubts}")
        text, refs = common.tidy(text, common.named(text, refs))
        return {"pg": page, "t": text, "c": refs}

    prayer = chapters["44"]["paras"]
    ways = chapters["45"]["paras"]
    parables = chapters["50"]["paras"]
    oaths = chapters["51"]["paras"]
    # Paragraph locations identify the page on which each paragraph begins.
    # The page-11 syllable “un-” continues with “less” at the top of page 12.
    continued_prayer = paragraph(11, prayer[-1]["t"][:-1] + end11)
    prayer[-1:] = [continued_prayer, paragraph(12, form), paragraph(12, young + " " + end12),
                   paragraph(13, measuring), paragraph(13, sacrifice)]
    ways[0] = paragraph(13, begin45 + " " + ways[0]["t"])
    parables[-1] = paragraph(40, parables[-1]["t"] + " " + end40)
    oaths[:1] = [paragraph(41, surety), paragraph(41, partnership),
                 paragraph(41, begin42 + " " + oaths[0]["t"])]
    return book
