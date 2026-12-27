# Rebuilding prepared scan inputs

Run the commands in this guide from `tools/library/scan`. The required Python version is 3.11 or later. The reference build used pypdf 6.7.5, Pillow 12.1.1 and Poppler 26.10.0. Install Poppler so that `pdfinfo` and `pdftoppm` are on PATH. The local OCR and LP reread steps use macOS Vision and the existing Swift helper. Downloading uses the scanner’s existing curl transport.

The table also documents recipes for volumes still under review. A volume is ready to rebuild when this checkout contains both its settings in `../scans/` and the matching entries in `archive-inputs.json`.

For a volume with a preparation recipe, `python3 -I scan.py fetch SG2` obtains the upstream files and prepares the working copies. `python3 -I scan.py prepare SG2 --offline` runs the same recipe using already available inputs. To supply the originals locally, put the PDFs in `../sources/SG2/upstream/<archive-item>.pdf` and the gzipped XML in `../sources/SG2/upstream/<archive-item>_djvu.xml.gz`. A verified original that already occupies its usual local path can also be used. A final scan index restricts the request to that witness, for example `python3 -I scan.py fetch SG2 1 --offline`.

The preparation hashes identify exact source PDFs and uncompressed XML. Prepared PDFs and uncompressed XML must match the reviewed hashes before installation. Some older, already verified PDFs serialize the same pages differently and have separate accepted hashes. Each output is installed atomically. An existing output with different contents stops the run and reports its path. Place it aside for comparison and run preparation again. Source downloads remain subject to the Archive’s access rules.

| Volume | Prepared input |
|---|---|
| SG1 | Facsimile PDF leaves 23–225, counted from one. |
| SG2 | Facsimile leaves 229–526. The reconstruction inserts the missing spreads 124–125 and 210–211, and uses two portions of leaf 146 in their reading order. The OCR boxes are remapped to the prepared pages. |
| WES | The two oversized cover pages are reduced to the scale of the interior. |
| BCC | The two single covers are placed in half-width spreads and their archive OCR page widths are corrected. |
| T1, T2 | Two crops of each original page are generated at the designated sizes. The first pass uses transformed archive boxes and the second uses a different OCR segmentation setting. Every PNG is checked against its expected grayscale dimensions and pixel hash. These volumes require substantial disk space for the normal page pictures. |
| T3, T4 | The combined second witness supplies leaves 1–580 for T3 and 599–1275 for T4. After the initial read, run the volume-specific column reread below. The merge checks the reviewed signatures for both witnesses. |
| LP | The second witness has margins added to its archive coordinates. Run the extra local reread and the guarded merge described below. |

For LP, run `python3 -I scan.py read LP`, then `python3 -I scan.py reread LP`, then `python3 -I scan.py merge LP`. The reread puts white space between close-set lines on the 337 selected scan pages, runs the installed Vision engine and maps the word boxes back. The merge verifies every expected rereading before generating output. Only the reviewed leaf numbers and hashes ship with the recipe. An engine version that produces different output stops at that leaf. Check the reading against the print before adopting any new result.

The LP settings record the worn final t and the speck at the line edge on printed p. 99. This removes the spurious comma only if it occurs. The original and freshly merged readings both produce the same 791 paragraphs and references with this decision.

Source and geometry checks establish which material was processed. The full OCR and editorial rebuild still depends on the scanner version, local OCR, starting vocabulary, settings, and the decisions recorded against the printed pages.

## Column readings for T3 and T4

Run `python3 -I scan.py read T3`, then `python3 -I scan.py reread T3`, then `python3 -I scan.py merge T3`. Substitute T4 for the other volume. For T4, follow the initial merge with `python3 -I scan.py merge T4 pictures` to place the configured picture exclusions using printed page numbers.

The archive and Tesseract boxes locate the type column. The local helper splits a tall column at an ink minimum near its midpoint, adds the original 30-pixel borders, and rereads the pieces with Vision. It moves every word and line box back to the page coordinates, preserving both language-correction settings, alternatives and confidence scores.

The complete JSON for each repaired reading must match its reviewed SHA-256 before installation. The original recognition file stays available. Valid replacement readings live under `../sources/ID/work/column-readings/ITEM/`. Interrupted runs resume from completed pages, including older workspaces whose original recognition file already holds the reviewed result. A Vision version or image that produces a different signature stops the reread. Its page must be checked against the print before changing the reviewed record. The published inventory contains only item IDs, leaf numbers and hashes.

The T3 and T4 settings place anonymous name blanks using decisions already checked against the print. The layout retains the automatic stroke measurements for inspection and uses the reviewed placements. For T3 p. 383, either of two observed OCR readings resolves to the same printed quotation. A correction with a list of alternate body readings requires at most one alternative on that page. Two different matches produce a review warning. The p. 451 correction removes an isolated slash only when it occurs between the recorded words.

## Print-faithful T4 text replay

After column reread and comparison, the frozen, already-reviewed T4 scanner JSON
is the input to a separate guarded text preparation. For the exact reviewed input
whose SHA-256 is `bf4166576a094aa9e25da0ec9f6a21ab6be04949cd0db641e94776db4af85774`,
save that JSON under a separate name, then run from this directory:

```sh
python3 -B prepare_t4_print.py /path/to/reviewed-T4-original.json ../cache_scan/T4.json
python3 -I accept.py T4
```

The helper verifies each chapter, paragraph, page and old spelling before
restoring the eight witnessed spellings or capitalizations, then verifies the
exact prepared SHA-256
`1a44055145915c501c72603ab1d74bbbcd0eb3a2b72734ab2e44b94745465b92`.
A different scanner result is not approved by this recipe. Inspect it against
the photographed printing rather than changing the expected digest. The
following acceptance step applies the separately recorded contributor, dateline
and edition-note boundaries.

## Joining the three T5 pamphlets

Keep the independently reviewed T5A, T5B and T5C scan caches under
`cache_scan/`. Those inputs represent testimony nos. 31 (1882), 32 (1885)
and 33 (1889) and each has its own printed page sequence. From this
directory, run:

```sh
python3 -I -B accept.py T5
python3 -B verify_t5_source.py
```

The verifier checks the exact author selection against the three inputs
and the accepted hash. It verifies that only three separately credited
verse paragraphs are withheld, that two reader credits are inserted,
and that the running chapter numbers preserve all other text and notes.

## Accepting T9

The approved source is No. 37, copyright 1909, likely printed in 1911
(the title date is damaged). Use Internet Archive item
`testimoniesforch0009elle`, local PDF SHA-256
`6934ac21a1de60d93c476b23b6bd56a638151f206e1c3ea5bfcf50652ee154d4`.
Four OCR readings share that physical witness. Independent periodical reports
from September 1909 substantiate initial publication, not this copy’s date.

Retain 37 author articles on printed pp. 11–288, PDF leaves 15–292.
Exclude W. C. White’s signed preface, outside section epigraphs,
editorial publication/source footers, indexes, advertisements and terminal
matter. Keep the author’s letters, datelines and Scripture quotations.
The faint initial of “treasury” (p. 55) was restored; terminal stops on
pp. 98 and 222 were supplied. On p. 98, the damaged line-end letter in
“but in comparison” is inferred as n; the prior OCR read “is.” Keep the printed “in these souls” (p. 134),
“broken promises” (p. 286), and “Matt. 11:20-30.” (p. 266).

From `tools/library`, with the independently reviewed `cache_scan/T9.json`
(SHA-256 `baa90aef2575942a095ee55113140a1c67f7a74858881ef3eee976040f5ce7be`):

```sh
python3 -I -B scan/accept.py T9
python3 -I -B scan/verify_t9_source.py
```

The verifier requires that the only changes are the resolved Matthew
11:28–30 link target at 33.13 and the p. 98 exact equal-width OCR repair
at 11.4. The accepted cache is
`a0a62d365e89cbf810f0eb602bd3e5b0f862ddec7542dd1cc827f3ecfd2530b9`:
37 chapters, 885 paragraphs, 80,880 words, and 184 citation records.

## Accepting MB

*Thoughts from the Mount of Blessing* first appeared in 1896, but this
selection uses the Pacific Press print witness dated 1928, Internet
Archive item `bwb_S0-BXH-722` (PDF SHA-256
`97cdb29d844b152389e3d862ea7624508e3589e8eddb5b5cad14c92e2bd797fb`).
No 1896 facsimile was used and no readings were imported from the 1948
comparison copy. Keep the 6 chapters on pp. 11–159, including the p. 46
prose continuation without the plate caption or its Gabriel Max credit.
Leave out the unsigned preface and separately printed editorial verse,
illustrations and captions. The two Whittier lines introduced by her
prose on p. 157 remain quoted, not original author words.

From `tools/library`, use reviewed `cache_scan/MB.json` SHA-256
`6c11d70288995866698114cc6301da01f28fec6007eb0234f7eae6a5aeac62ae`:

```sh
python3 -I -B scan/accept.py MB
python3 -I -B scan/verify_mb_source.py
```

The source retains “John 17:40” (link to John 17:4). The verifier
permits only the two correction targets in MB 3.36: first Jude 9 remains,
second Jude 9 links to Revelation 12:10 (“accuser”), printed Revelation
12:10 links to Jude 9 (rebuke). The accepted cache SHA-256 is
`dd06b67a1ee4390792402cc814acfdbc9cb49a52ad396ff13de7fe3422136bb8`:
6 chapters, 401 paragraphs, 40,350 printed words, 267 reference records.

## Accepting TM

Use the Pacific Press collected 1923 edition in an undated printing
(not a verified first impression). Primary item `testimoniestomin0000elle`,
local PDF SHA-256 `1e3a85334a99e3eea6e53719a18a056738a7dfbeef8cf427af6f557997fd1b1c`.
The collection was selected after White’s death from tracts and other sources.
The selection is printed pp. 15–520 (PDF leaves 19–524); exclude the
publishers’ preface, source matter, indexes, editorial lists and later additions.
Retain White’s prose and embedded quotations. The p. 494 transition has
an early parallel but not independently established authorship. The first-person
wording on p. 327 and other documented witness variants are retained.

At TM 22.5–6 (p. 183), exclude only the two separately set Charles Wesley
hymn excerpts, with a reader attribution anchored at the end of 22.4.
The following independent article, “Idleness,” remains. This is one physical
witness and an early parallel is not a second exact printing. Worn minor
marks on pp. 24 and 498 remain interpretive.

From `tools/library`, use reviewed raw SHA-256
`4b7b73ab6a5e6d1065ec57f123d927a3acaaa108159a23d0a853876c94b4f624`:

```sh
python3 -I -B scan/accept.py TM
python3 -I -B scan/verify_tm_source.py
```

The source verifier permits only the two guarded exclusions and one reader
note, plus one guarded spacing repair at TM 55.6, p. 393. PDF leaf 397
shows “What a work!” with a visible gap omitted by OCR. No letters,
notes or citations change. Accepted SHA-256
`eef46e6407cf78c61ce473c0fcc99993dac2e986073af5932fd033fdd772961b`:
73 chapters, 1,287 paragraphs, 151,127 printed words, 39 citation records.

## Accepting FE

*Fundamentals of Christian Education* follows the 1923 Southern Publishing
Association setting, not a verified first impression. Both physical copies
are undated; period announcements, the committee preface, chapter order,
pagination and signed final article establish the 1923 setting. Primary
item `fundamentalsofch0000elle_y4u2`, PDF SHA-256
`b5aec68a67b27bba50cbaa8889ca9691ac487437ec8eb9d716982b6513a1df23`;
comparison `fundamentalsofch0000elle_m3x7`. This is not a line-by-line
collation with a separately dated copy.

Keep 74 articles on pp. 15–549, including the two manuscript selections
the preface identifies. Exclude the preface, W. C. White's signed
introduction on p. 533, uncertain bracketed date on p. 521, italic source
credits, bibliographies, and indexes. The short p. 166 and p. 389 prose
continuations belong to the preceding paragraphs. Persist the attested
“Son of Righteousness” p. 472 rather than copying the early periodical's
“Sun.” The documented scan preparation corrected clear print slips on
pp. 57, 331, 332, 388, 395, 410 and 468, and supplied missing marks.
The only newly restored witness detail is the visible space in “up as”
on p. 161 (primary PDF leaf 165, paragraph starts p. 160). The guarded
spacing change has no overlapping notes or reference anchors.

From `tools/library`, with reviewed raw `cache_scan/FE.json` SHA-256
`eb3cfd47c5437d9ace80b52485f0f282dde7ccdf92bf6f4397c9a150f3e63868`:

```sh
python3 -I -B scan/accept.py FE
python3 -I -B scan/verify_fe_source.py
```

Six exact already-present reference phrases gain links, and one printed space is restored. The accepted
cache SHA-256 is `3e7a81555f1317fb0e53327c2fed45e79f16f03f0555bc2c618b1e859935fc75`:
74 chapters, 1,205 paragraphs, 174,400 words, 28 references, zero page warnings.

## Accepting MYP

Use *Messages to Young People*, Southern Publishing Association, underlying
1930 publication, not a verified 1930 impression. The primary undated
printing is `messagestoyoungp00whit`, PDF SHA-256
`be0755ab60043e12c15528cd6c0b559fc921ecdfeaefbd51bdb88979ca8abf09`.
The later comparison copy identifies Nashville postal zone 8; no text
was taken from it. The 1930 copyright leaf and contemporary title notice
identify the edition and configuration, not the physical printing date.

Retain the author's attributed selections on pp. 15–466, including the 15
Roman section-introduction addresses, not the compiler headings as prose.
Exclude M. E. Kern’s signed preface, compiler footnotes on pp. 287, 339 and
437, index beginning p. 467 and later matter (including the supplementary
reference index). Preserve the source credit at the end of the final article
as a reader note. Separate source research supports attribution of the two
selections credited to the multi-author *A Solemn Appeal* rather than
assuming the shared title establishes authorship.

From `tools/library`, with reviewed raw `cache_scan/MYP.json` SHA-256
`4cab842831110862e8473d9da50e36ec718bf8912fa2be5a6a4509188f672f5f`:

```sh
python3 -I -B scan/accept.py MYP
python3 -I -B scan/verify_myp_source.py
```

The only differences are 272 source credits moved from suffixes to
anchored reader notes; the verifier reverses those moves and compares
the entire object. Accepted SHA-256
`8e8ba998136581cf260999af9b3e26f8cf353829f070fe81825f79ca1dbb517b`:
157 numbered articles plus 15 Roman section entries, 1,173 paragraphs,
103,046 printed words and 21 references, zero page warnings.

## Accepting AFU

*Appeals for Unity* is a separate supplemental 1912 College Press pamphlet,
catalogued PH014, not one of the original 37 volumes. The linked bound
scan’s title photograph is leaf n410; the reviewed derivative uses PDF
spreads 412–419. See [afu-source.json](afu-source.json) for exact upstream
PDF/XML and prepared-derivative pins. Accept the reviewed cache offline;
the bound-volume preparation adapter and page-transcription evidence are
separate source-review materials, not prerequisites to this acceptance.

Keep White’s March 28 address “Growth in Grace Essential” (pp. 3–8) and
April 16 address “An Appeal for Unity and Confidence” (pp. 8–16). Exclude
title matter and mottoes, the separate meeting footnotes, and the second
address reporter’s introduction through “Mrs. White said:”. White’s
own Matthew 6 reference on p. 13 is retained independently of the earlier
reporter’s reference. The alternate B17A business report quotes a shorter
March 28 address with differing wording; no text from that setting is
used here. One physical AFU copy underlies the photographic review.

From `tools/library`, verify the reviewed raw cache first and never fill in
from the overlapping witness:

```sh
python3 -I -B scan/accept.py AFU
python3 -I -B scan/verify_afu_source.py
```

Raw and accepted cache must be byte-identical, SHA-256
`ad63b70e4cef66eedd6d0e51c7f2de64c804d05793513230ad7c4db951364f18`:
2 chapters, 35 paragraphs, 3,978 printed words, one citation, no page warnings.

## Accepting HS

Use White’s attributed sections of the collective 1886 Imprimerie
Polyglotte, Basle edition of *Historical Sketches*. See
[hs-source.json](hs-source.json) for the single accepted publication witness
and reviewed source pins. Keep Practical Addresses, Notes of Travel, and
Appeals for Our Missions on pp. 119–249 and 280–294. The printed leaves
203, 229 and 246 contain illustrations only; caption, publisher, other
contributor matter, and handwriting on the closing page are outside the
word map. The physically verified prose on pp. 170 and 177 continues the
paragraphs that begin respectively on pp. 169 and 176.

The eleven separable third-party extracts, including the lighthouse story,
Luther letter and historical extracts, externally reported testimony and
the quoted histories, are excluded while White’s introductions and
resumption remain. The eleven notes outside the word map disclose those
cuts without inferring unidentified authors. The separate p. 235 author
footnote remains visible after “both French and English.” The slash
removed at p. 231 was an OCR artefact, not a printed character. Embedded
quotations integrated with White’s own prose remain attributed as
quotations, not as her original words.

From `tools/library`, use the pinned reviewed offline raw:

```sh
python3 -I -B scan/accept.py HS
python3 -I -B scan/verify_hs_source.py
```

The strict helper validates the accepted source’s raw and omission
coordinates before altering text. Expected final SHA-256
`f5307aadf84f5a39cc236101317e0e22faa262e4ccf5b907605095aab56f56ce`,
26 chapters, 625 paragraphs, 79,854 printed words, 35 headings, 12 source
and author notes, 13 Scripture anchors encompassing 14 ranges, and no
page warnings.

## Accepting STB1

Use the [1903 bound archive witness](https://archive.org/details/EllenG.WhiteSpecialTestimoniesSeriesb/page/n3/mode/1up), only one-based spreads 5–20, pp. 3–32. The preceding cover establishes the issue and imprint. Its six printed communications and three author tailpieces are complete; exclude the facing advertisement, cover mottoes, running heads, folios, rules, readers’ marks and No. 2. The first three letters overlap later Testimonies 8 excerpts (pp. 195–200, 163–165 and 177–179). Other parallels include CT p. 14, No. 8 p. 31 and LS p. 87. The p. 12 tailpiece is not in the T8 parallel. Preserve the exact 1903 wording.

Use the [STB1 scanner settings](../scans/STB1.json) with the pinned archive inputs and reviewed prepared output in [stb1-source.json](stb1-source.json). Keep the lexical hyphen at the p. 5 line break in Law-giver as an editorial reading. Repair the printed singular “human being” in the plural sentence on p. 19 and remove the isolated dot after “save”; repair the two misprinted identification forms on p. 26 and the p. 30 “At all time” to “At all times,” supported by the photographed 1915 parallel. Keep the printed Revelation 14:16 label linked to 14:6. In tools/library, replay offline acceptance from the already prepared cache with:

```sh
python3 -I -B scan/accept.py STB1
python3 -I -B scan/verify_stb1_source.py
```

The verifier authenticates the saved inputs and exact accepted text; it does not run OCR. Do not include the source scan in the data pack.

## Accepting STB3

Use the [enlarged 1905 Mountain View printing](https://archive.org/details/EllenG.WhiteSpecialTestimoniesSeriesb/page/n62/mode/1up) of Series B No. 3, not the 24-page setting. The photographed title is on one-based spread 63; prepared inputs use spreads 64–85. The author-only material spans 40 printed folios (paragraphs may continue a later folio without beginning there). Retain the four attributable p. 2 paragraphs but not the unassigned lead sentence; keep White’s pp. 3–22 material, pp. 25–33 through “knock,” pp. 35–39 replies, and pp. 39–44 through White’s signature. Exclude the title epigraph, pp. 12 and 16 editorial notes, Ballenger pp. 23–24, Burden’s incoming letter from p. 33 to his p. 35 signature, and Irwin from his p. 44 heading to the pamphlet’s end. The short edition was a comparison only for clipped or stained pp. 4–5; it supplied no replacement passage.

Use [the reviewed scanner settings](../scans/STB3.json) and [pinned sources](stb3-source.json) with the prepared cache. The guard on p. 36 checks the exact printed label, including “sixty-sixth,” before repointing to Isaiah 55–56 as confirmed by the adjacent quotations. The entire prepared snapshot and accepted output differ only in that target range. The six documented typesetting repairs are company, established, and enjoyed, important, sympathetic, and similitude; the p. 35 unclosed quotation and photographed punctuation are retained.

```sh
python3 -I -B scan/accept.py STB3
python3 -I -B scan/verify_stb3_source.py
```

The existing prepared-cache verifier runs offline and does not rerun OCR.
