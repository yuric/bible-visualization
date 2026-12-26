# Bible visualization

The whole Bible as a galaxy you can search. Every verse is a star, 31,102 in all. Books by Ellen G. White can be added beside it, each as a galaxy of its own. Type any word to light up every place it appears, count it by book, and follow lines to the verses it touches, from Genesis to Revelation.

**[Open it](https://bible-visualization.yuric.workers.dev)**

![The word love across the galaxy](docs/love.jpg)

## What it does

- **Search** a word, a phrase ("son of man") or a reference ("John 3:16").
- **See the counts**: how many times, in how many verses, book by book. Choose a book to light it up.
- **Zoom** from the whole Bible to a book, a chapter, a verse and its words.
- **Follow a word**: choose any word inside a verse and lines run out to everywhere it appears.
- **Cross the Testaments**: links from Old Testament verses to New, and 32 passages that Christians read as foretelling Jesus.
- **Look underneath**: the Hebrew and Greek words behind each English one, related words, and words that often share a verse.
- **Read in Hebrew or Greek**: switch at the top, choose a word in the original, and map that exact word in all its spellings, or one spelling alone. Hebrew covers the Old Testament with its few Aramaic passages, Greek the New.
- **Choose the books**: the Old Testament, the New Testament and seven books by Ellen G. White, each on or off. Every search, count and line follows the choice. The Bible alone is on when the page is opened for the first time.
- **See where she cites the Bible**: 4,785 references in her books are linked to their verses, and each verse lists the places that cite it.
- **See whom she quotes**: the 371 notes in *The Great Controversy* that name a historical source stand under their paragraphs.
- **Two shapes**: Milky Way, one galaxy whose four arms are Law, History, Poetry and Prophets, and the New Testament; or Separate galaxies, one for each Testament and each added book.

![John 3:16 in Greek, with lines to the verses linked to it](docs/greek.jpg)

The Bible is one HTML file, laid out for phones and computers. The added books are separate files in `books/` beside it, loaded when they are turned on, so they need the page to come from a web server; `EMBED=1 npm run build` puts everything into the one file instead. It needs WebGL 2 and a browser from 2023 or later (Safari 16.4). It was tested in Chrome and in Safari's engine, on a Mac and at phone sizes.

## How words are counted

Inflected spellings count together: "sin" includes sins, sinned and sinning, while "sinner" is its own word. Names are kept apart from ordinary words that look the same, such as Job and job. Function words like "the" and "and" are left out. Verse links are reader-voted cross-references, and stronger links have more votes.

In Hebrew and Greek a word is its dictionary entry, identified by its Strong's number. The number of times an English word matches an original one comes from the translation tables of the Berean Standard Bible. Where translators added a word that has no single counterpart, the page says so.

In Ellen White's books the same groups of spellings are used, so that a search for "love" finds loved and loveth in both. Where her English gives a word another sense than the Bible translation does, her uses are counted under their own word: "suffer" meaning allow is kept apart from "suffer" meaning feel pain. Her counts include the Bible words she quotes. Titles, mottoes, margin headings, notes and prefaces are not counted.

The grouping of spellings, the dictionary forms and the short meanings were written with AI models and checked against the tables by script. They are a study aid, not a lexicon. If you find a mistake, please open an issue.

## Build it

You need Node.js.

```bash
npm run build
```

This writes `dist/index.html` and `dist/books/`. To deploy to Cloudflare, sign in with the [cf CLI](https://developers.cloudflare.com/cf/get-started/) first:

```bash
npm run deploy
```

| Folder | What is in it |
|---|---|
| `src/` | The page: 3D scene (`engine.js`), English index (`words.js`), Hebrew and Greek index (`original.js`), added books (`library.js`), interface (`ui.js`) |
| `data/` | Texts, verse links and word indexes, ready to use |
| `tools/` | The build script, and `tools/index/`, which makes `data/` from the sources, and [`tools/library/`](tools/library/README.md), which makes the added books |
| `tests/` | An independent recount of every word, and a test of the page in a browser: `npm test`. The browser part needs `playwright-core` and is skipped without it. The Hebrew and Greek part needs a download, see [tools/index](tools/index/README.md) |

## Sources

English text, and the Hebrew, Aramaic and Greek words behind it: [Berean Standard Bible](https://berean.bible/), public domain. Cross-references: [OpenBible.info](https://www.openbible.info/labs/cross-references/), CC BY. The words of Ellen G. White's books are those of printings from before 1931, free of copyright in the United States. This project is not made by or tied to the Ellen G. White Estate or the Seventh-day Adventist Church. See [THIRD-PARTY.md](THIRD-PARTY.md).
