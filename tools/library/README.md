# How the books by Ellen G. White are made

`data/library/` is ready to use. Use these tools to correct a text, a word group or a reference, or to prepare one additional book. The catalogue currently contains 41 books and selections. A downloaded scan or a draft transcription does not make another book ready for the catalogue.

## The current books

| ID | Book | Words | Bible reference records |
|---|---|---|---|
| PP | Patriarchs and Prophets | 267,354 | 907 |
| PK | Prophets and Kings | 172,548 | 1,064 |
| DA | The Desire of Ages | 281,473 | 850 |
| AA | The Acts of the Apostles | 152,879 | 452 |
| GC | The Great Controversy | 225,503 | 883 |
| SC | Steps to Christ | 29,923 | 192 |
| COL | Christ’s Object Lessons | 103,923 | 440 |
| MH | The Ministry of Healing | 119,539 | 565 |
| ED | Education | 75,212 | 438 |
| CT | Counsels to Teachers, Parents, and Students | 138,725 | 259 |
| GW | Gospel Workers | 131,309 | 333 |
| SG2 | Spiritual Gifts, Volume 2 | 69,851 | 18 |
| SG1 | Spiritual Gifts, Volume 1 | 47,770 | 2 |
| SG3 | Spiritual Gifts, Volume 3 | 68,965 | 0 |
| SG4 | Spiritual Gifts, Volume 4 | 110,760 | 71 |
| SP1 | The Spirit of Prophecy, Volume 1 | 117,397 | 4 |
| SP2 | The Spirit of Prophecy, Volume 2 | 110,060 | 4 |
| SP3 | The Spirit of Prophecy, Volume 3 | 108,347 | 4 |
| SP4 | The Spirit of Prophecy, Volume 4 | 127,498 | 347 |
| LS | Life Sketches of Ellen G. White (author section) | 64,459 | 44 |
| BS | Bible Sanctification | 21,545 | 1 |
| CTBH | Christian Temperance (Ellen G. White’s section) | 51,741 | 66 |
| WES | Words of Encouragement to Self-Supporting Workers (verified selections) | 6,513 | 0 |
| BCC | Testimony for the Battle Creek Church | 8,282 | 0 |
| EW | Early Writings | 83,546 | 61 |
| LP | Sketches from the Life of Paul | 91,602 | 4 |
| CET | Christian Experience and Teachings of Ellen G. White | 54,092 | 68 |
| T1 | Testimonies for the Church, Volume 1 | 237,660 | 125 |
| T2 | Testimonies for the Church, Volume 2 | 240,106 | 24 |
| T3 | Testimonies for the Church, Volume 3 | 209,074 | 3 |
| T4 | Testimonies for the Church, Volume 4 | 237,765 | 12 |
| T5 | Testimonies for the Church, Volume 5 | 263,480 | 1 |
| T9 | Testimonies for the Church, Volume 9 | 80,880 | 184 |
| MB | Thoughts from the Mount of Blessing | 40,350 | 267 |
| TM | Testimonies to Ministers and Gospel Workers | 151,127 | 39 |
| FE | Fundamentals of Christian Education | 174,400 | 28 |
| MYP | Messages to Young People | 103,046 | 21 |
| Original catalogue | 37 volumes | 4,578,704 | 7,781 |
| AFU | Appeals for Unity (separate supplement) | 3,978 | 1 |
| HS | Historical Sketches: White’s attributed selections (separate supplement) | 79,854 | 13 |
| STB1 | Letters to Physicians and Ministers (Series B, No. 1; separate supplement) | 7,851 | 24 |
| STB3 | To Sanitarium Workers (enlarged 1905 Series B, No. 3; White-only supplement) | 13,042 | 2 |
| Total with supplements | 41 titles | 4,683,429 | 7,821 |

The catalogue counts printed words, including common words. There are 2,022 chapter addresses (including section entries) and 40,791 paragraphs. The word mapper splits some hyphenated words. Of the 4,690,672 tokens it identifies, 4,686,955 belong to searchable word families. Another 1,232 parts of names and compounds link to a counted word through the paragraph’s `joins` entries. The remaining 2,485 pieces include initials, reference labels and numerical notation. See [the counting rules](words/README.md). A reference record can point to several Bible verses, and several records can point to the same verse. It is not a count of distinct cited verses.

Christian Temperance retains White’s 19 chapters on pp. 7–162. The printed short citation labels remain as printed; three destinations extend through the next quoted verse.

EW joins EWA, EWB and EWC into one catalogue volume. Their 72 chapters are numbered consecutively, and the three original page sequences remain identified by part. Accept the reviewed parts with `python3 -I scan/accept.py EW`. Do not accept the component IDs as separate catalogue books.

## Rebuild an electronic text

Run these commands from `tools/library/`. Fetch the source files identified in the first lines of the relevant script into `sources/<ID>/` before running it. The source credits and edition qualifications are in [THIRD-PARTY.md](../../THIRD-PARTY.md).

| Books | Build command | Compare with source OCR |
|---|---|---|
| PP | `python3 pp.py` | `python3 pp.py --check` |
| GC | `python3 gc.py` | `python3 gc.py --check` |
| ED | `python3 ed.py` | `python3 ed.py --check` |
| PK, DA, AA, SC | `python3 thml.py` | `python3 thml.py --check` |

The scripts write `cache/<ID>.json`. Corrections to the typed texts are recorded with reasons in their scripts, including the tables named `MENDS`, `EARLY` and `NOTES`. A correction that no longer matches the expected text stops the run. The AA p. 566 reading follows the early printed “without merit”. A later electronic reading was not adopted without an eligible early printed witness.

## Prepare one scan transcription

MH, COL, CT, GW, SP1–SP4 and SG1–SG4 use the [scan tool](scan/README.md). It uses macOS Vision through a compiled Swift helper, Tesseract 5, Poppler’s PDF tools, Python, NumPy and Pillow. The detailed guide describes the source layout, settings and review sheets. Use `python3 -I` for that tool because it reads downloaded files.

Work on one book at a time. First identify the exact edition and inspect its title, copyright and printer’s leaves. Record whether the scan is a dated printing, an undated copy of an early setting, or a later comparison witness. The selected scans have download addresses and OCR checksums in `scan/archive-inputs.json`. For a new book, record the archive metadata in `sources/<ID>/sources.json` before running `start`. An old copyright notice alone does not date a printing. Include only text traced to an eligible early edition. Exclude later editorial additions.

For a book with an existing `scans/<ID>.json`, run the following from `tools/library/scan/`, replacing `MH` with its id. Starting a new book uses `python3 -I scan.py start ID "Title" "Short title" YEAR` to create initial settings, which still need review.

```bash
python3 -I scan.py fetch MH
python3 -I scan.py read MH
python3 -I scan.py merge MH
python3 -I scan.py build MH
python3 -I scan.py check MH
python3 -I scan.py alone MH
python3 -I scan.py whole MH
python3 -I scan.py sample MH 40
```

`read` and `merge` use several processes. `JOBS=4` limits their concurrency. `alone` compares the result with the primary scan alone when a second scan is available. CT and GW each have only one scan witness. Multiple OCR readings of one copy do not provide independent printed evidence, and two scans can photograph the same copy.

Review every work-list item against the page image. Put decisions in `scans/<ID>.json`, or use `python3 -I scan.py answer ID answers.txt`, then rebuild and rerun the checks. Never edit `cache_scan/<ID>.json` by hand. Read the whole text for sense, inspect the whole-book report and compare a fresh sample with the printed pages. Check page coverage and paragraph boundaries as well as words and punctuation. A clean sample is useful evidence but cannot establish that the whole text is error-free.

Keep a copy of the accepted output and compare it with a second build made from the same inputs and settings. The text, paragraph boundaries, references and notes should agree. Review any difference before accepting the book.

When the text and its selection are ready, run this from `tools/library/` to copy that one book into `cache/`.

```bash
python3 -I scan/accept.py MH
```

Acceptance checks chapter identifiers and preserves source credits outside the word map. CT’s 35 source credits and GW’s 102 source credits are notes. Titles, subheadings, mottoes and publishers’ prefaces are not counted as prose. SP1 omits the introduction signed “J. W.” and starts on p. 17. SP2 and SP3 start on p. 9 after the publishers’ prefaces. SP3 omits the unsigned note on Luke 23:43 on p. 157. SP4 starts on p. 17 and ends before the appended material. SG2 retains White’s narrative and places 13 omission notes outside the map. For SG4, prepare SG4A and SG4B independently, then run `python3 -I scan/accept.py SG4`. Acceptance restores the three missing pages in part II and joins the parts. Their page numbers recur. Part II’s unnumbered “Remarks” has page value 0. The [scan guide](scan/README.md) gives the commands. The settings hold page selections, exclusions and reading decisions. Do not accept the next book yet. `words.py` processes every book it finds in `cache/`.

## Map, pack and verify

Run these commands from `tools/library/` after accepting the single book being added.

```bash
python3 words.py
python3 words.py new MH
python3 words.py amb MH
python3 words.py sample MH
python3 words.py refs MH
```

Resolve new spellings and doubtful senses, inspect the references against the quotations and printed labels, and rerun the word build. The [word guide](words/README.md) explains the rule files and how to compare a mapping before and after a change. Check changes to existing books as well as the new one.

```bash
python3 pack.py
python3 -I scan/test_scan.py
```

Then run the project checks from the repository root.

```bash
node tests/library-index.mjs
npm test
npm run build
```

The scanner tests use Python, NumPy and Pillow with local fixtures. They run without source PDFs, OCR engines or network access. For the preparation tests, run `python3 -I scan/test_prepare.py` using the dependencies in the [preparation guide](scan/PREPARATION.md). The JavaScript suite independently recounts words, checks references and notes, and checks library loading and indexing. Its browser checks need `playwright-core`, and its original-language source comparison needs the download described in [tools/index](../index/README.md). Check the output for skipped tests. Review the resulting book in the page before proceeding to another book.

`pack.py` writes the catalogue and book files in `data/library/`. Each book filename contains a content hash. `sources/`, `cache_scan/` and `cache/` are working inputs and are not committed with the packed library.

## Printed references and editorial choices

A printed reference label stays visible even when its link is corrected to the verse whose words are quoted. Twelve link records represent eleven corrected printed labels. The Genesis label occupies two records because its target crosses a chapter boundary.

| Book and printed page | Printed label | Linked verses |
|---|---|---|
| PP 47 | Gen. 2:1–3 and 1:31 | Genesis 1:31–2:1 and 2:2–3 |
| PP 520 | John 17:20 | John 13:35 |
| MH 101 | Ps. 105:23 | Psalm 105:2 and 105:3 |
| MH 287 | Matt. 5:42, 43 | Matthew 25:42 and 25:43 |
| ED 68 | Prov. 8:8 | Proverbs 8:18 |
| CT 282 | Matt. 11:28 | Matthew 11:29 |
| SP4 80 | Matt. 11:23 | Matthew 11:28 |
| SP4 285 | Isa. 58:12, 13 | Isaiah 58:12–14 |
| SG4 part II, 75 | 2 Pet. ii, 2 | 2 Peter 2:20 |
| SG4 part II, 90 | 2 Thess. ii, 11, 12 | 2 Thessalonians 2:10–11 |
| SG4 part II, 109 | Matt. vii, 19–24 | Matthew 6:19–24 |

SG2 has two different passages numbered 294 and 295. Search for `SG2 p 294` to see both, or add `Autobiography` or `First printing appeal` before the page number to choose one.

On SG4 part II p. 63 the instruction “Read verse 25” refers back to Isaiah 3 and links to Isaiah 3:25. On p. 74 the words “from the 6th to the 15th verse” link to 1 Corinthians 10:6–15 after a separate link to the whole chapter. SG2 twice names “James, chapter v,” on pp. 43 and 143. Both links cover James 5 in full. Other chapter references are spelled out in the prose. SP3 p. 89 links to John 15–17. SP4 p. 189 links to Revelation 22 and retains the nearby note pointing to Revelation 22:18–19. The scanner’s acceptance step adds the whole-chapter links to the original wording.

GW follows the 1915 revised and enlarged compilation, not the 1892 volume. Its printed p. 398 attributes the Acts 10:34 quotation to Paul, although Peter speaks that verse. The printed attribution and reference label remain, and the link continues to Acts 10:34. This source inconsistency does not add another corrected link record. The [source credits](../../THIRD-PARTY.md) describe its editorial punctuation readings and corrected misprints.

The source credits describe remaining OCR uncertainties and the limits of each witness. Spelling and punctuation are normalized in places, and a few documented plain misprints are corrected. Historical citations in GC and source notes in CT and GW are displayed separately from the word map. The project’s bracketed expansions of repeated GC citations are editorial additions.

LP retains 32 chapters and 791 paragraphs. Its two configured files show the same photographed copy. Rebuilding requires the extra `reread LP` step before the guarded merge, as described in the [preparation guide](scan/PREPARATION.md). The primary contains pp. 144–145, which are missing only from the comparison file.

CET retains 40 chapters and 591 author passages on pp. 13–236. Acceptance removes six complete paragraphs and portions of two others, with six notes preserving the contributor credits. These notes and the excluded appendix are outside the word map. Run `python3 -I scan/accept.py CET`. The [source credits](../../THIRD-PARTY.md) identify the editions, retained pages and omissions.

T1 uses the collected 1885 third edition. Acceptance retains 119 chapters and 1,680 author paragraphs; 11 reader notes remain outside the word map. Run `python3 -I scan/accept.py T1` after the prepared scan review to apply the guarded contributor exclusions. See the [preparation guide](scan/PREPARATION.md) and [source credits](../../THIRD-PARTY.md).

T2 retains 84 chapters and 1,581 author paragraphs. Its guarded acceptance removes an incoming reply while preserving White’s introduction and a separate reader note. Use the two checked grayscale crops of one witness for preparation, followed by `python3 -I scan/accept.py T2`. See the [preparation guide](scan/PREPARATION.md) and [source credits](../../THIRD-PARTY.md).

T3 retains 93 chapters and 1,493 paragraphs from the consulted 1887 printing, with the Black Hawk dateline preserved as a separate reader note. Follow the guarded T3 column reread in the [preparation guide](scan/PREPARATION.md), then run `python3 -I scan/accept.py T3`.

T4 retains 93 chapters and 1,893 paragraphs, with five reader notes outside the word map. After guarded column reread, use the exact [T4 print replay recipe](scan/PREPARATION.md) and `python3 -I scan/accept.py T4`.

T5 joins the 1882, 1885 and 1889 pamphlets, with 90 chapters and 2,066 paragraphs. See the [T5 preparation and verification recipe](scan/PREPARATION.md) for the separate source page sequences and guarded contributor exclusions.

T9 retains the 37 author articles from No. 37, copyright 1909, in a likely 1911 printing. See the [T9 source recipe](scan/PREPARATION.md) for limits and the verified Scripture-target correction.

MB uses the 1928 Pacific Press print witness, distinguished from the first publication (1896). See the [MB source recipe](scan/PREPARATION.md#accepting-mb).

TM uses the undated printing of the 1923 Pacific Press collected edition. See the [TM source recipe and attribution](scan/PREPARATION.md#accepting-tm).

FE uses the 1923 Southern Publishing Association text setting from two undated physical impressions. See the [FE source recipe and limits](scan/PREPARATION.md#accepting-fe).

MYP uses the 1930 Southern Publishing Association edition in an undated primary printing, with 272 source credits as reader notes. See the [MYP source recipe](scan/PREPARATION.md#accepting-myp).

AFU is a supplemental 1912 pamphlet with two addresses. See the [AFU source recipe and overlap caveat](scan/PREPARATION.md#accepting-afu).

HS is an author-only selection from the 1886 collective book on a separate supplemental shelf. See the [HS source recipe and attribution](scan/PREPARATION.md#accepting-hs).

STB1 separately indexes all six communications from the 1903 Series B No. 1 pamphlet. See the [STB1 source recipe and attribution](scan/PREPARATION.md#accepting-stb1).

STB3 is the White-only selection from the enlarged 1905 Series B No. 3, on the same supplemental shelf as STB1. [Source recipe and attribution](scan/PREPARATION.md#accepting-stb3).
