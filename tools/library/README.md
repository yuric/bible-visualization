# How the books by Ellen G. White are made

`data/library/` is ready to use. You need this folder only to change a text, a word group or a reference, or to add a book.

| Step | Command (in this folder) | Writes |
|---|---|---|
| 1. Put the typed texts into `sources/<ID>/` | download by hand, see the first lines of each script and [THIRD-PARTY.md](../../THIRD-PARTY.md) | |
| 2. Read them | `python3 pp.py`, `gc.py`, `ed.py`, `thml.py` | `cache/<ID>.json` |
| 3. Check them | the same with `--check` | |
| 4. Group the words | `python3 words.py` | `cache/words.json` |
| 5. Pack | `python3 pack.py` | `data/library/` |
| 6. Recount | `npm test` in the main folder | |

`sources/` and `cache/` are not in the repository.

- **Texts**: every correction to a typed text stands in a table at the top of its script (`MENDS`, `EARLY`, `NOTES`), with the reason. A line that no longer fits exactly once stops the run, so no correction can be lost or applied twice.
- **References**: "Matt. 5:3" is taken out of the sentence and linked to its verses. Verse numbers are checked against the real length of every chapter. Four references misprinted in the books keep their printed label and lead to the verse whose words are quoted; `pack.py` lists them.
- **Words**: see [words/README.md](words/README.md).
- **Files**: `index.json` is the catalogue. The name of each book file holds a sum of its content, so browsers may keep it for good.
