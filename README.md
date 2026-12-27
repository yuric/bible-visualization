# Bible visualization

The whole Bible as a galaxy you can search. Every verse is a star, 31,102 in all. Books by Ellen G. White can be added beside it, each as a galaxy of its own. Type any word to light up every place it appears, count it by book, and follow lines to the verses it touches, from Genesis to Revelation.

**[Open it](https://bible-visualization.yuric.workers.dev)**

![The word love across the galaxy](docs/love.jpg)

## What it does

- **Search** a word, a phrase ("son of man") or a reference ("John 3:16").
- **See the counts.** See how many times, in how many verses, book by book. Choose a book to light it up.
- **Zoom** from the whole Bible to a book, a chapter, a verse and its words.
- **Follow a word.** Choose any word inside a verse and lines run out to everywhere it appears.
- **Cross the Testaments.** See links from Old Testament verses to New, and 32 passages that Christians read as foretelling Jesus.
- **Look underneath.** See the Hebrew and Greek words behind each English one, related words, and words that often share a verse.
- **Read in Hebrew or Greek.** Switch at the top, choose a word in the original, and map that exact word in all its spellings, or one spelling alone. Hebrew covers the Old Testament with its few Aramaic passages, Greek the New.
- **Choose the books.** Choose the Old Testament, the New Testament and 41 books and selections by Ellen G. White, each on or off. Open a group or search by title to find a book. Find *Early Writings*, *Christian Experience and Teachings of Ellen G. White* and the autobiographical second volume of *Spiritual Gifts* under Her Life and Visions. *Early Writings* joins three separately paginated booklets from the 1893 fifth edition, including a later setting of the separately selectable *Spiritual Gifts*, volume 1. The other three volumes, all four volumes of *The Spirit of Prophecy*, and *Sketches from the Life of Paul* are under Earlier Tellings. Find *Testimonies for the Church*, volumes 1–5 and 9, under Testimonies and Ministry. Each group has a switch for all its books. The loading count shows how many selected books are still loading. Use “Only the Bible” to switch off the added books, or “Everything” to select every source. Every search, count and line follows the choice. The Bible alone is on when the page is opened for the first time.
- **See where she cites the Bible.** 7,821 references in her books are linked to their verses, and each verse lists the places that cite it.
- **See whom she quotes.** Read the 371 notes in *The Great Controversy* beneath the passages they document. *Counsels to Teachers* also includes 35 notes identifying sources and publication dates, and *Gospel Workers* includes 102 source credits. Thirteen notes in *Spiritual Gifts*, volume 2, mark where another writer’s contribution was omitted. Six notes in *Christian Experience and Teachings* identify omitted passages from Joseph Bates and James White.
- **Two shapes.** Milky Way gathers the sources into one galaxy. The Separate galaxies view gives each Testament and each added book a galaxy of its own.

![John 3:16 in Greek, with lines to the verses linked to it](docs/greek.jpg)

Addresses keep the chosen books and search. Whole groups can use their group id, such as `#twin-ot.nt.coa.sc-love`. `#all--love` opens everything with a search for love, and `#all-` opens everything without a search. Bare `#all` searches for the word “all”, and `#all-love` searches the Bible for the phrase “all love”. Older addresses that name books one by one still work.

The Bible is one HTML file, laid out for phones and computers. The added books are separate files in `books/` beside it, loaded when they are turned on, so they need the page to come from a web server. `EMBED=1 npm run build` puts everything into the one file instead. It needs WebGL 2 and a browser from 2023 or later (Safari 16.4). It was tested in Chrome and in Safari's engine, on a Mac and at phone sizes.

## How words are counted

Inflected spellings count together. "Sin" includes sins, sinned and sinning, while "sinner" is its own word. Names are kept apart from ordinary words that look the same, such as Job and job. Common words such as “the”, “and” and “not” have maps too. Pick a sense of “will” to distinguish a future action, a purpose or a testament. Verse links are reader-voted cross-references, and stronger links have more votes.

In Hebrew and Greek a word is its dictionary entry, identified by its Strong's number. The number of times an English word matches an original one comes from the translation tables of the Berean Standard Bible. English searches cover all 726,581 word positions. Where no Hebrew or Greek alignment is available, the English map still works.

In Ellen White's books the same groups of spellings are used, so that a search for "love" finds loved and loveth in both. Where her English gives a word another sense than the Bible translation does, her uses are counted under their own word. "Suffer" meaning allow is kept apart from "suffer" meaning feel pain. Her counts include the Bible words she quotes. The 41 volumes contain 4,683,429 printed words in 40,791 paragraphs. This total includes 37 books and four supplements. Both parts of a name like “Battle Creek” open the same map and count once. A separately reviewed supplement, *Appeals for Unity*, adds 3,978 words in 35 paragraphs from two 1912 addresses. The *Historical Sketches* supplement adds only White’s attributed selections from the collective 1886 book, not the full volume. The separate Series B shelf starts with *Letters to Physicians and Ministers*, six White letters as published in 1903, and includes only the White-attributed material from the enlarged 1905 No. 3. Titles, mottoes, margin headings, notes and publishers’ prefaces are not counted. The 35 source credits in *Counsels to Teachers, Parents, and Students* and the 102 in *Gospel Workers* are shown as notes beside the text and are not part of their word maps.

The grouping of spellings, the dictionary forms and the short meanings were written with AI models and checked against the tables by script. They are a study aid, not a lexicon. If you find a mistake, please open an issue.

## Build it

You need Node.js.

```bash
npm run build
```

This writes `dist/index.html` and `dist/books/`. To deploy to Cloudflare, first sign in with the [cf CLI](https://developers.cloudflare.com/cf/get-started/).

```bash
npm run deploy
```

| Folder | What is in it |
|---|---|
| `src/` | The page with its 3D scene (`engine.js`), English index (`words.js`), Hebrew and Greek index (`original.js`), added books (`library.js`), interface (`ui.js`) |
| `data/` | Texts, verse links and word indexes, ready to use |
| `tools/` | The build script, and `tools/index/`, which makes `data/` from the sources, and [`tools/library/`](tools/library/README.md), which makes the added books |
| `tests/` | An independent recount of every word, and a test of the page in a browser through `npm test`. The browser part needs `playwright-core` and is skipped without it. The Hebrew and Greek part needs a download, see [tools/index](tools/index/README.md) |

## Sources

English text, and the Hebrew, Aramaic and Greek words behind it, come from the public-domain [Berean Standard Bible](https://berean.bible/). Cross-references come from [OpenBible.info](https://www.openbible.info/labs/cross-references/) under CC BY. Ellen G. White’s books follow identified editions published before 1931, whose text is in the public domain in the United States. Some comparison scans are later printings, and a copyright year alone does not date a printing. The [source credits](THIRD-PARTY.md) identify the evidence and the limits of the comparison. This project is not made by or tied to the Ellen G. White Estate or the Seventh-day Adventist Church.
