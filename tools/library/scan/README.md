# From page pictures to a clean book

This tool turns Internet Archive page scans into the text format of `../common.py`. It compares several OCR readings. Check disagreements against the printed page and record any editorial corrections in the book’s settings.
The goal is fewer than 1 wrong word in 5,000, no invented text, right paragraphs, right Bible references.
Measured on *The Ministry of Healing* (MH) and *Christ’s Object Lessons* (COL): see “Measure” below.

## In short

```sh
cd tools/library/scan                       # always python3 -I: the tool reads downloaded files
python3 -I scan.py start  ID "Title" "Short title" YEAR     # first scans/ID.json from sources/ID/sources.json
python3 -I scan.py fetch  ID                # selected PDFs and pinned archive OCR, one file at a time
python3 -I scan.py read   ID                # Vision (twice) and Tesseract read every page     (1–6 min, 8 processes)
python3 -I scan.py merge  ID                # all readings side by side, word by word          (1–5 min, 8 processes)
   … fill in chapters, pages, notes, pictures in scans/ID.json (see below)
python3 -I scan.py build  ID                # book, work list with sheets of crops, reports    (½–2 min, 1 process)
python3 -I scan.py answer ID answers.txt    # your decisions become entries of scans/ID.json; then build again
python3 -I scan.py check  ID                # references, shared quotations, look-alike words
python3 -I scan.py alone  ID                # what the first scan alone would give instead (books with two scans)
python3 -I scan.py whole  ID                # is everything there? the book against every engine's own reading and the ink (1–4 min)
python3 -I scan.py sample ID 40             # random pages for the final measuring; compare ID
python3 -I scan.py clean  ID                # throws the page pictures away (about 0.3–1 GB a book); `read` makes them again and keeps the readings; `merge` stops without them
```

For a book with settings in `../scans/`, begin with `python3 -I scan.py fetch MH`, replacing MH with its ID. The public Archive scans for MH, COL, CT, GW, SP1–SP4, SG1–SG3, SG4A and SG4B are listed in `archive-inputs.json`. Fetch stores PDFs in `../sources/ID/pdf/` and gzipped OCR in `../sources/ID/`. It checks the PDF header and verifies the size and SHA-256 of the uncompressed XML, including previously downloaded XML. A changed XML checksum or a failed download stops the pinned fetch. Other books retain the existing local source-manifest workflow.

For SP1, both title pages give Battle Creek, 1870. The accepted chapters cover pp. 17–414, after the introduction signed “J. W.” For SP2, both titles give Battle Creek, 1877. The accepted chapters cover pp. 9–396, after the publishers’ preface. Compare proposed corrections with both scans. The `text` entries keep the adopted reading and the reason, including the supplied “of” on SP2 pp. 216 and 356. [SP1 settings](../scans/SP1.json), [SP2 settings](../scans/SP2.json).

SP3 uses two 1878 scans for pp. 9–392. A third copy helped settle damaged type. On p. 157 exclude the unsigned footnote about Luke 23:43 and preserve the printed punctuation in the main text. SP4 uses two 1884 scans for pp. 17–492. Around pp. 386–401 the comparison scan has misplaced and repeated pages. Check their printed numbers before using them to resolve a reading. [SP3 settings](../scans/SP3.json), [SP4 settings](../scans/SP4.json).

### Rebuild the Spiritual Gifts volumes

SG1 and SG2 have preparation recipes. Their `fetch` step downloads the original files and prepares the working PDFs and OCR. SG1 uses leaves 23–225 of the photographic facsimile for its comparison. SG2 uses leaves 229–526 and reconstructs missing or misordered spreads in the primary scan. To repeat preparation from files already on disk, run `python3 -I scan.py prepare SG2 --offline`. A recipe requires both the volume settings and the corresponding entries in the archive manifest. The preparation guide identifies the inputs, supported commands and verification checks. [Preparation guide](PREPARATION.md).

For SG1, SG2 or SG3, run the ordinary `fetch`, `read`, `merge` and `build` commands for that ID, review the result, then run `python3 -I accept.py ID`. For SG2, acceptance adds 13 reader notes where other contributors’ words were removed. It also links the two printed mentions of “James, chapter v” to James 5. The paragraph containing the second mention starts on p. 142 and the citation itself is on p. 143.

SG4 has two scan IDs and one catalogue ID. Run these commands from this directory.

```sh
python3 -I scan.py fetch SG4A
python3 -I scan.py read SG4A
python3 -I scan.py merge SG4A
python3 -I scan.py build SG4A

python3 -I scan.py fetch SG4B
python3 -I scan.py read SG4B
python3 -I scan.py merge SG4B
python3 -I scan.py merge SG4B pictures
python3 -I scan.py build SG4B
```

Review each part with `check`, `whole` and `sample` using its scan ID. Then run `python3 -I accept.py SG4`. The second merge for SG4B applies the picture exclusions. Its scan has no images of pp. 12, 13 or 41 and repeats p. 43. At acceptance the restoration checks its joins against the surviving paragraphs, completes the openings of chapters 45 and 51, and restores two Proverbs references. The combined volume keeps both page sequences, including page value 0 for the unnumbered “Remarks.” [Part I settings](../scans/SG4A.json), [part II settings](../scans/SG4B.json), [restoration text and sources](../SG4B-restored.json).

### Accept the reviewed text

After building and reviewing a volume, run `python3 -I accept.py ID` from this directory. For a chapter reference given in words, a `prose_links` entry names the chapter, one-based paragraph, exact phrase and Bible target. Acceptance requires the phrase to occur once in that paragraph, parses the target, checks for an overlap with any existing reference and adds the link in reading order. Examples are SP3 p. 89 (John 15–17) and SP4 p. 189 (Revelation 22). For a printed label with the wrong destination, `citation_fixes` checks the existing label before changing its target, as on SP4 p. 285. Run `python3 -I test_scan.py` here to exercise the scanner and acceptance checks.

The pinned XML and compound counts let a clean checkout use the same archive OCR and line-end evidence. A fresh OCR run also depends on the PDF supplied by the Archive, macOS Vision, Swift, Tesseract, Poppler, installed dictionaries and which of the seven finished books have been built in `../cache/`. These can change word votes. Compare fresh output with the published book and inspect differences against the printed pages.

Run `read`, `merge` and long builds **in the background**. `read` and `merge` start 8 processes; with several helpers at work use fewer: `JOBS=4 python3 -I scan.py merge ID`.

To look at things:

| command | gives |
|---|---|
| `page ID 41,50-52` | the finished text of these printed pages, notes in brackets |
| `picture ID 41 OUT.png` | the picture of the page |
| `crops ID OUT.png "41:words of the line" …` | the lines with these words, first and second scan side by side – **the way to decide any single doubt** |
| `rulers ID 17-25 OUT.png [height] [across]` | pages side by side with rulers in pixels, to measure picture rectangles |
| `lines ID 41` | how the tool sees the lines of a page: kind, place, text, why |
| `answer ID FILE whole` | your decisions on the list of `whole` become entries of the settings |
| `feet ID [p,q-r]` | the notes at the foot of all pages on a few sheets |
| `merge ID 41,50-52` | merges only these pages again · `merge ID pictures` after changing `pictures` (10 s) · `merge ID dots` measures the dots and the long strokes that stand for a name again (needed once for a book merged before this version) |

What you may change: `scans/ID.json` (all decisions live there, so that a rebuild gives the same book) and nothing in `scan/`. If a rule of the tool is
wrong for your book, report it with page and example.
Never edit `cache_scan/ID.json` by hand: the next build overwrites it.

## How it works

1. **pages.py** makes a grey picture of every page (about 2,400 pixels high; a `half` picture is cut in the widest white strip) and collects the readings: `a` the archive’s own OCR, `v` Apple’s Vision with
   language correction, `u` Vision without, `t` Tesseract. A second scan of the same setting gives `A V U T`.
   Where Vision has fewer than 93 % of the words on which the archive and Tesseract agree (wide margins), `read` lets it read the page again, cropped to the type (`NNNN.first`
   is the first reading; the better one stays). Boxes of the archive that lie off the picture are moved onto Tesseract’s (`fit`).
2. **merge.py / vote.py** lay the readings of a line beside each other word by word → `sources/ID/pdf/merged.json.gz`. The first scan gives pages, lines and
   places; the second only adds votes: a word that only the second scan has is never text, it becomes a question.
   `merge` also looks whether both scans show the **same paper copy** (the same specks at the same places). Then the second is no witness: its engines count as more readings of
   the first, and the marks and words on which only it was relied are asked. `same_copy` in the settings overrules this.
3. **layout.py** says what each line is (B body, V poetry, T subheading, X chapter title, N note at the foot, H running head, M motto, C caption, J junk) and
   where paragraphs begin (indent, short last line, across pages and beside pictures). A `half` book (two pages in a picture) is cut in the middle white.
4. **build.py** votes on every word in three parts: marks before, word, marks after. It uses the weight of each engine, the words of the Bible, the
   seven finished books and the book itself, and the neighbours. **lexicon.py** also flags words that are right letters but sit badly (he/be, modem/modern).
   Words divided at a line end are joined or keep their hyphen as the old books write them in the middle of a line (`scan/hyphens.json`, the published counts from the original raw OCR collection).
   To generate local counts from the OCR text files you have installed under `../sources/*/*_djvu.txt`, run `python3 -I scan.py hyphens`. This writes an override to `../cache_scan/hyphens.json`. Remove the override to return to the published counts. A different OCR text collection can give different counts.
5. **ink.py** looks at the pictures themselves for dots (`....` or `...`), small marks, and the long strokes that stand for a name (`Bro. ——`), with the mark behind
   and the letters that touch them.
6. **finish.py** makes paragraphs, sets quotation marks, puts notes at their places, applies the hand decisions, finds references with `common.py`, saves.

## The settings file `scans/ID.json`

Only what a book needs. Pages are always *printed* page numbers. Lists have one entry a line.

| key | meaning |
|---|---|
| `id title short year edition source` | as in the finished books. Look at the title page: the edition may be another than the plan says (T1!) |
| `scans` | `[{"item": …}, {"item": …}]`: the best first (complete, sharp, right edition), at most one second of **the same setting of type**. Extras: `"half": true` two book pages in one picture · `"cuts": {"17": 0.52}` where to cut picture 17 of the file · `"xml": false` no archive OCR · `"xml_shift": 1` its pages are shifted against the PDF (found by itself; set it only if the tool guesses wrong) · `"dpi"`, `"psm"`, `"pdf"`, `"url"` |
| `leaves` | `[from, to]` leaves of the file to read at all |
| `page_of_leaf` | `{"23": 17}` where the printed numbers are not found or wrong |
| `chapters` | `[["1", "Title as printed", first page], …]` from the table of contents, compared with the chapter heads. A chapter begins where its title stands, also in the middle of a page; several may begin on one page (TM, T1–T5). A line `CHAPTER II.` above the title is dropped |
| `pages` | `[first, last]` page of her text |
| `leave_out` | `[[28, 32, "title leaf of a part, and a plate"], …]` page ranges that are not hers or no text, each with the reason |
| `heads` | words of running heads the tool does not find by itself |
| `pictures` | `[[page, x0, y0, x1, y1, "caption"], …]` rectangles whose words are no text: captions, words in pictures, mottoes in decorations. **After every change: `merge ID pictures`**, or words beside the picture may be lost without a question (`CHECK picture … its edge cuts` warns of it) |
| `out` | `[[page, "first words", "last words", "why"], …]` a stretch of lines that is no text (a hymn with music) |
| `drop` | `[["For further study", "why"], …]` lists in small type that are no text, wherever they stand: out from the line that begins with these words to the next line of ordinary type. Also for the editor’s notes at the foot (“The articles in this section are from …”, TM), which would otherwise run into the sentence |
| `roles` | `[[page, "text in the line", "T", "why"], …]` changes the role of a line. The selector normally matches a substring. Use `=Elder` to match the whole line “Elder” without also matching “and Elders.” A selector must identify exactly one line on that page. |
| `breaks` | `[[page, "first words of the line", true], …]` a paragraph begins here (`true`) or not (`false`) |
| `text` | `[[page, "printed context", "right context", "why"], …]` corrections. The context must stand on the page exactly once |
| `seen` | `[[page, "context", "why it was asked"], …]` looked at, right as it is; not asked again |
| `notes` | how notes work, if there are numbered notes: `"at the foot of each page"`, `"table at the end of the book, pages 519-524"`, `"numbered through the chapter"`. Leave the key out if the references stand in the text |
| `note_list` | `[[page, number, "Matt. 8:17"], …]` all notes typed off (table at the end, or from the `feet` sheets). Without it the notes at the foot are read by the engines; `foot_notes` in the same form corrects single ones |
| `marks` | `[[page, number, "words before the mark", "why"], …]` where a note belongs whose number no engine could read |
| `note_places` | `{"Ps. 105:23": "Ps. 105:2, 3"}` misprinted references: the printed label stays, the right verse is linked |
| `based` | `[[chapter page, "Luke 8:4-15"], …]` “This chapter is based on …” |
| `places` | the same as in the finished books for places `common.py` can not read |
| `checked` | `[[page, "words"], …]` lines of `check` and `whole` that were looked at and are right |
| `same_copy` | `true` or `false`: both scans show one and the same paper copy. Only needed if `merge` did not find it out, or for a book merged before this version |
| `margin`, `least` | how sure the vote must be (5), and the smallest weight of a question that is shown; leave them alone |

## Order of work

**1. Look at the book first.** `rulers ID 1-12 x.png` after `merge` (or `pdftoppm`): title page and edition, table of contents, how references are given,
running heads, pictures, two columns, two pages in a picture, other writers’ parts, adverts, an index. Does the second scan really have the same line ends?
If not it still helps for words, but paragraph and hyphen comparison do not; if the wording differs, leave it out.

**2. Settings:** `chapters`, `pages`, `leave_out`, `notes`, `note_list`. Books with pictures: look at every page with a picture (`rulers`, six pages a sheet) and
set rectangles around captions and words in decorations. A forgotten caption becomes a false subheading in the middle of a sentence.

**3. `build`**, until the first lines show no `CHECK` and 0 page warnings. The first line counts chapters, paragraphs, words and references: compare the
number of references with the number of notes.

**4. The work list:** `sources/ID/work/list.txt` and `sheet01.png …` (numbered crops) and `sheet_paragraphs01.png …` (does a paragraph begin at the marked line?).
Look at every crop. Write one line for each into a file:

```
12 ok                                  the text between « » is right
12 = wrought upon  # reason            the words between « » are printed like this
12 =                                   they are not in the book
31 new        31 same                  a paragraph begins at the marked line, or not
40 at peace of God.”                   note 40 stands behind these words
```

- **What is printed counts, not what should be there** – you know these texts by heart, so look at each letter. If the crop is too small: `crops`.
- A clear misprint of the book (`coveteousness`, `the the`) is corrected, with the reason “misprint of the book”.
- Marks that did not print (worn type, end of the line) may come from the second scan, with the reason. No mark is added because it would be nicer.
- “the scans differ in the mark”: look at both scans. One of them has a speck or a worn mark. Printings also differ on purpose: then the first scan counts.
- “the other scan has a word here”: usually a shifted line; put the word in only if the first scan shows it or has a hole there.
- Quotation marks: after `=` look at the place in the finished text (`page ID …`): a mark next to the replaced words must not be there twice.
- “only the second scan reads so”: the word is broken in the first scan and taken from the second. It must be the same word of the same line, not one of the next page.
- “unknown word”: met neither in the Bible nor in the finished books, or read alike by all engines but odd (`vour`, `tne`): names are `ok`.
- “a rare word; “and”?”: `ana`, `tor`, `chat` – worn letters that all engines read alike. Often it is the right word after all (`cars`, `lore`, `hoar`): look, do not guess.
- “a hole in the line: did a word not print?”: the line begins or ends short, or two words stand far apart. If a word is lost there, only a second copy can tell which; if there is none, say so in your report. Most often it is only a wide blank: `ok`.
- “a divided word?”, “a hyphen inside a line”: two halves whose hyphen did not print, or a hyphen of the line end that got into the line.
- “a stop before a small letter”, “a comma before a capital letter”, “a mark after a small word”, “no mark at the end of a paragraph”: a speck, or a worn mark.
- “a figure among the words”: `1` for “I”, or a note number that got into the line.
- “word left out: …”: two engines read more words here than the text has. Usually a word from the line above; sometimes a real one.
- If something is not to be decided even at the picture: keep what most engines read, and report it.

**5. `build` again** and go through the list until it is empty. Then read `sources/ID/work/report.txt` from top to bottom – these are decisions the tool made
alone:
- *LINES LEFT OUT* – is every line really a head, a caption, a printer’s mark?
- *SUBHEADINGS* – every one real? None missing? (Small capitals at the top of a page can be taken for a running head.) Subheadings printed in capitals are saved as `Title Case`.
- *SMALL TYPE TAKEN INTO THE TEXT* – hers (a quotation, a letter), or an editor’s note or date line?
- *PUT RIGHT* – words mended without a question: joined halves, specks taken out, a stop before a small letter read as the comma another engine saw
- *dots …, stop from the other scan, the other scan reads, quotes, not clean* – read, and look at what seems odd
- *notes on another page*, *note without a mark, placed by its verse* – check at the picture
- *a pair of marks, one read as single, one as double* (`‘Education,”`): made double; compare a few with the picture
- lines `LOOK AT THE PICTURE` under the build, with their crops in `sheet_quotes01.png …`: a quotation that is not closed, or closed twice, is nearly always an
  error (a small note number read as a mark, a lost opening mark). If it is printed like that: a `seen` entry with words that stand there, and it is not shown again.

**6. `check ID`**, whole list in `sources/ID/work/check.txt`:
- *references that may not fit*: our Bible text is a modern translation, so quotations can look strange. Compare in your head with the King James wording; a wrong
  number is decided at the picture (OCR slip → `foot_notes`/`text`; misprint of the book → `note_places`)
- *other words in a quotation the finished books share*, *another word would sit better here*: most are right; look at those that could be a misreading
- *words found nowhere else*, *words known only by their endings*: read once, slips stand out
- *only the second scan has these words*: mostly running heads and captions; a sentence of the text here means that the first scan has lost a line
- *double words*, *the same words twice*, *odd pieces*, *a note in an odd place*: look at each

**6b. `alone ID`** (two scans only): `sources/ID/work/alone.txt` lists every place where the first scan by itself gives something else. Read each line: the finished book must be right.
This is the cheapest way to find what the second scan spoiled (a word of a neighbouring page, a lost paragraph).

**6c. `whole ID [n]`**: `sources/ID/work/whole.txt` and `whole/sheet01.png …`: the finished book against each engine’s own reading of every page and against the ink. It finds what the work list
never asks: words at line ends, lines of one word, marks (the `n` likeliest, 400), paragraph beginnings, and it names **every line of the first scan that is no text, with the reason**.
Work it off with the crops; write the answers as for `build` and give them to `answer ID FILE whole`, build, and run `whole` once more: nothing may be left.

**7. Read two whole chapters** with `page` as a reader: sense, paragraphs, marks, notes. Read with suspicion where the sense is odd.

**8. Measure.** `sample ID 40` puts 40 random pages and `RULES.txt` into `sources/ID/work/measure/`. A fresh helper who has not seen the text types them letter by letter
(20 pages a helper), `compare ID` shows every difference. Decide each at the picture; typists err too. Every error of ours: correct it, **and ask which other
places could have the same cause**. More than 1 wrong word in 5,000: look for the cause, correct, measure 40 other pages.
Differences that are no errors: misprints you corrected, mottoes and headings left out, capitals of the opening words, `Cæsar` → `Caesar` (house style).

New questions of this version: “a capital follows, but no stop is seen” (a stop that did not print), “a word found nowhere else” (all engines read it alike, but neither the Bible, the finished books nor the
word list has it), “a long dash that one engine saw: does it stand for a name?”, “a sign among the words”.
`CHECK text … both stand there; is it settled?`: the old and the new words of a `text` entry both stand on the page: give the entry more words. `answer` refuses words that stand nowhere or more than once.

## House style (as in the seven finished books)

`,—` without blanks · `....` after the end of a sentence, `...` within one, as the picture shows them · poetry in one paragraph, lines parted by ` / `, joined to the paragraph before if that ends in `:` or `,—` ·
opening words of chapters in normal letters · chapter mottoes, captions, dedication, hymns with music left out · subheadings in the key `h` of the paragraph that follows ·
notes are entries of length 0 at their place; “Based on” has place −1 · notes that only say `R. V.` or `margin` are left out.

## Known limits

- Name blanks are written `——`. Where the stroke is broken or very short the tool asks or misses it: compare the count with the picture.
- Still not seen by the build itself, only by `whole` or a reader: a word no engine read (SP2 p. 321 “joy.”), bold subheadings in the size of the text, the second column of a list, verse whose lines are as wide as the text.
- A paragraph of nothing but references is set behind the paragraph before it and named in the report.

- The blind samples do not see everything. In MH, with 0 wrong words in the second sample, `check`, `alone` and reading still found 2 invented words, 1 wrong word,
  4 lost paragraph beginnings and 3 lost subheadings (all mended, and the causes in the tool too). Do steps 5 to 7 whole, also when the sample is clean.
- Two printings of one book are often not the same text. Differences worth knowing go into the report of the helper, not into the text.
- Stamps of the scanner (“Digitized by Google”, “Hosted by Google”) are taken out before the readings are compared; other stamps need `heads` or `out`.
- Books without a second scan have no comparison of marks between scans: worn full stops and commas are then the most likely errors, and a word that did not
  print at all is seen by nobody (MH p. 382 “will” is worn away in one scan). Look for a second scan of the same setting before you begin.
- The tool does not handle tables or real columns by itself: `lines` shows them, `out`/`roles` or `text` settle them.

## Measure

Fresh helpers typed random pages from the pictures without seeing our text; a program compared every word and mark; each difference was decided at the picture.

| | pages | words / marks | wrong words | wrong marks | paragraphs, stanzas, subheadings |
|---|---|---|---|---|---|
| MH, first 40 pages | 40 | 10,028 / 1,704 | 2 (hyphen at a line end) | 1 doubtful | 0 |
| COL, first 40 pages | 40 | 10,778 / 1,649 | 1 (hyphen at a line end) | 1 | 3 |
| MH, 40 other pages after mending | 40 | 9,393 / 1,573 | 0 | 0 | 3 |
| COL, 40 other pages after mending | 40 | 10,876 / 1,768 | 0 | 0 | 0 |

Both books were also built from their first scan alone and compared with the finished text, to see what a book with **one** scan can reach. The work list then asks
about 200 to 300 places. Not asked about, and wrong: in MH 13 places with wrong or missing words (most of them printed like that in this
copy: `occuring`, `he` for `He`, a whole line set twice on p. 484), in COL 5; and about 50 and 40 marks (0.4 for 1,000 words). `check` shows some of these (double words, words twice, words known only by their endings).
So: words about 1 wrong in 10,000, marks clearly weaker than with two scans.


### Early Writings: three scan parts, one catalogue volume

EW has three scan IDs and one catalogue ID. Review EWA, EWB and EWC separately with the ordinary `fetch`, `read`, `merge`, `build`, `check`, `whole` and `sample` commands. The primary is the 1893 fifth edition and the comparison is the 1899 eighth edition. After reviewing all three parts, run the following command from this directory.

```sh
python3 -I accept.py EW
```

Acceptance joins the parts and numbers their chapters from 1 to 72. The part labels preserve their separate page sequences. Keep White’s final dream through “my benighted soul” on first-part p. 70. The following William Miller dream is outside the selection. [Joined settings](../scans/EW.json), [first part](../scans/EWA.json), [supplement](../scans/EWB.json), [third part](../scans/EWC.json).

### Sketches from the Life of Paul

LP requires preparation and an additional local reread. Its two digital files reproduce the same photographed copy. Run the following commands before the normal review steps.

```sh
python3 -I scan.py fetch LP
python3 -I scan.py read LP
python3 -I scan.py reread LP
python3 -I scan.py merge LP
python3 -I scan.py build LP
```

The merge verifies the prepared rereadings. Follow the [preparation guide](PREPARATION.md) if an engine produces a different result. Review `check`, `whole` and a fresh `sample`, then run `python3 -I accept.py LP`. Keep the 1883 text on pp. 9–334. The comparison lacks pp. 144–145, but the primary contains them. [LP settings](../scans/LP.json).

### Christian Experience and Teachings of Ellen G. White

CET has one configured 1922 scan. Use the ordinary scanner commands for CET, then run `python3 -I accept.py CET` after review. Acceptance keeps the forty chapters on pp. 13–236 and adds six contributor notes while removing the corresponding outside passages. The appendix starts on p. 237 and is not selected. Check the subheading “Pressing On” on p. 145 and the cropped text on pp. 172–173 against the earlier *Early Writings* parallel on third-part pp. 129–130. [CET settings](../scans/CET.json), [1922 source](https://archive.org/details/christianexperie00whit), [1893 parallel](https://archive.org/details/earlywritingsofm00whit).

### Testimonies for the Church, Volume 1

T1 uses the 1885 third edition: biographical sketch and testimony nos. 1–14. Use the [T1 preparation recipe](PREPARATION.md), with two OCR passes of the same photographed copy, then review `check`, `whole`, and a fresh `sample`. Run `python3 -I accept.py T1` from this directory to apply the guarded author exclusions. The ordinary scanner output is not ready for the catalogue until this step is complete. Acceptance is limited to pp. 9–712 and preserves 11 notes outside the indexed text. [T1 settings](../scans/T1.json).

### Testimonies for the Church, Volume 2

T2 uses the collected 1885 edition of testimony nos. 15–20. Follow the [T2 preparation recipe](PREPARATION.md) for the two crop and OCR passes of the same physical witness. Review `check`, `whole`, and a fresh `sample`; then run `python3 -I accept.py T2` from this directory. Acceptance limits the indexed text to pp. 9–711 and guards the incoming-letter exclusion at T2 2.19. The text before the quoted reply and the separate source note remain. [T2 settings](../scans/T2.json).

### Testimonies for the Church, Volume 3

T3 uses the consulted 1887 collected printing of testimony nos. 21–25. The [T3 preparation recipe](PREPARATION.md) specifies the comparison PDF leaves and guarded Vision column reread. After review, run `python3 -I accept.py T3` from this directory. This keeps pp. 9–575 and moves the separately set Black Hawk dateline to a reader note without changing the adjacent text. [T3 settings](../scans/T3.json).

### Testimonies for the Church, Volume 4

T4 follows the collected 1885 printing of testimony nos. 26–30. Use the [T4 preparation recipe](PREPARATION.md), including the guarded column reread and the precise text-replay step after comparing the print. Run `python3 -I accept.py T4` to apply the separate contribution, dateline and edition-note boundaries. The final selection is pp. 9–657 and has five note records outside the word map. [T4 settings](../scans/T4.json).

### Testimonies for the Church, Volume 5

Review T5A, T5B and T5C as the distinct 1882, 1885 and 1889 pamphlets. [Accept and verify the joined selection](PREPARATION.md), which retains their separate page runs and adds two credit notes for the omitted verse passages. [Join settings](../scans/T5.json), [No. 31 settings](../scans/T5A.json), [No. 32 settings](../scans/T5B.json), [No. 33 settings](../scans/T5C.json).

T9 uses No. 37 (1909 copyright; likely 1911 printing), keeping 37 articles on pp. 11–288. [Source acceptance and limits](PREPARATION.md#accepting-t9), [scan settings](../scans/T9.json).

MB follows the 1928 Pacific Press witness, pp. 11–159. [Source acceptance and limits](PREPARATION.md#accepting-mb), [scan settings](../scans/MB.json).

TM follows the 1923 Pacific Press edition, undated printing, pp. 15–520. [Source acceptance and limits](PREPARATION.md#accepting-tm), [scan settings](../scans/TM.json).

FE follows the 1923 Southern Publishing Association setting from two undated impressions, pp. 15–549. [Source acceptance and limits](PREPARATION.md#accepting-fe), [scan settings](../scans/FE.json).

MYP follows the 1930 Southern Publishing Association edition, undated printing, pp. 15–466. [Source acceptance and limits](PREPARATION.md#accepting-myp), [scan settings](../scans/MYP.json).

AFU is a separate 1912 supplemental title with two addresses. [Source acceptance and overlap limits](PREPARATION.md#accepting-afu), [scan settings](../scans/AFU.json).

HS is a separate 1886 supplemental author-only selection. [Source acceptance and witness boundaries](PREPARATION.md#accepting-hs), [scan settings](../scans/HS.json).
