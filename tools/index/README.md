# How the word indexes are made

`data/` already holds the result. You need this folder only to change how words are grouped, or to check the work.

## Run it

Needs Python 3.10 or later, nothing to install. Put three public files in `tools/index/sources/`:

| File | From |
|---|---|
| `bsb.txt` | https://bereanbible.com/bsb.txt |
| `bsb_tables.tsv` | https://bereanbible.com/bsb_tables.tsv |
| `cross_references.txt` | unzip https://a.openbible.info/data/cross-references.zip |

Then run `./build.sh`. It takes under a minute and writes the same bytes every time. If a source has changed since December 2026, the checks in the scripts may stop and say so.

| Step | Script | What it does |
|---|---|---|
| 1 | `base.py` | Books, English text, verse links, and the 32 passages that Christians read as foretelling Jesus |
| 2 | `align.py` | Finds which row of the translation tables each English word came from |
| 3 | `english.py` | Groups English spellings into words and puts the Hebrew or Greek word behind each use |
| 4 | `original.py` | The Hebrew and Greek texts, their dictionary words and spellings |

## What people can correct

- `fixes/*.json`: which spelling belongs to which word, and which original word stands behind it. The top of `english.py` explains the keys.
- The table at the top of `original.py`: wrong Strong's numbers in the source. `corrections.json` lists every place it changed.
- `dictionary.json`: the dictionary form and short meaning of each Hebrew, Aramaic and Greek word. `roman.json`: how it is written in Latin letters.
- `lemmas.gz`: a first guess at the base form of each English word, made on a Mac with `tag.swift`.

The groupings, dictionary forms, transliterations and meanings were written with AI models and checked by script against the tables.

## Counting rules

- A word is a run of letters, with inner hyphens and apostrophes: `/[A-Za-z]+(?:[’\-][A-Za-z]+)*/`. A hyphenated word that is not in the index counts as its parts. Possessive “’s” is dropped. Contractions such as “it’s” keep their final letters.
- Inflected spellings are one word (sin, sins, sinned, sinning). Other derivations are their own word and are linked as related (sinner, sinful).
- `grammar.py` adds articles, pronouns, prepositions, conjunctions, auxiliaries and negations after the lexical rules. The new families carry `grammar: true`. Existing family numbers and their original-language matches stay fixed. Each newly mapped position gets the unaligned byte 255.
- Names stay apart from ordinary words that look the same (Job and job), and so do words with two unrelated senses (well, and a well of water).
- An original word is shown only where the tables give one. Words the translators added, printed there in brackets, have none.

## Format of `data/`

- `data.json`: `books` (name, short name, verses in each chapter), `sections`, `otVerses`, `stats`, `foretold`.
- `text.gz`: 31,102 lines, one verse each.
- `xref.gz`, little endian: `u32 n`, `u32 offset[31103]`, `u16 target[n]`, `u16 votes[n]`. Each pair is stored once, on the earlier verse.
- `words.gz`: JSON `{ fam, lex, over }`.
  - `fam`, most frequent first: `h` headword, `f` spellings, `fo` spellings that belong to it only in places listed in `over`, `p` 1 for names, `g` the original words behind it as `[key, uses]`, `r` related words, `note`.
  - `lex`: `{ key: [transliteration, language, description] }`. Keys are Strong's numbers, or a name for a few hand-made groups. Those groups have a fourth part, the dictionary words inside: `[[number, transliteration, uses], …]`.
  - `over`: `verse, word, family` for single places that differ from the spelling table. The primary pass uses -1 to defer a position. Every English position has a family after the grammar pass.
- `orig.gz`: one byte for each counted word in reading order, its place in `g`, or 255 for none.
- `heb.gz`, `grk.gz`, little endian: `u32` length and JSON, `u32` length and text, each padded to 4 bytes, then a `u16` for every word: its place in `lex` plus 1, or 0 for no number. In the JSON, `lex` is `[number, word, transliteration, meaning, kind, English words, English phrases]`, `join` marks words that continue a name, `aram` the Aramaic passages, `part` verses that change language, `open` the word that a hand-made group opens. A number with a letter (`G2112b`) is ours, for a word that shares its Strong's number with another.
