# Word families of Ellen White's books

`tools/library/words.py` gives every meaningful word of her books a word family, so that a search for "love" finds loved, loveth and beloved in the Bible and in her books. The families of the Bible index (`data/words.gz`, 9,553 of them) come first and stay as they are. Her books get their own spelling table on top: Bible spellings, minus `stop`, plus `add`, plus the new families. Nothing here can change a count of the Bible.

To add a book, read "Which family" and the ten examples first, then follow "How to add a book".

    cd tools/library
    python3 words.py                      build cache/words.json and cache/words_report.txt (4 seconds, same bytes every time)
    python3 words.py new SC               spellings of this book that nobody has confirmed, with the proposed family and one place
    python3 words.py amb SC [right …]     spellings with several senses in this book, every place under its sense, doubtful places ("?") first
    python3 words.py show SC [13 [24]]    the book (a chapter, a paragraph) with the family in [ ] wherever it is not obvious
    python3 words.py ask bills [SC]       every place of a spelling with its family; -f "bill (beak)" only that family, "-f -" only places not counted
    python3 words.py family bill          a family: spellings, uses per book, links, and its other senses in brackets
    python3 words.py kin [6]              the whole library: headwords that differ only by spelling, and new headwords with the same first six letters that no link joins
    python3 words.py bible bill           how the Bible index treats the spelling, with verses
    python3 words.py ok SC [bills …]      confirm: what is confirmed is not shown again
    python3 words.py few SC [10]          families the Bible has at most 10 times: its places beside one place of this book; with -n 5 beside up to five, taken at random
    python3 words.py sis SC [stake …]     places left in the plain family of a headword that has sisters in brackets, where `amb` shows nothing because the spelling has one sense; -n 5 at most five each
    python3 words.py refs SC [7]          every Bible reference (of chapter 7, 0 = introduction): the words before it and the text of its verses, of a long range its beginning and its end
    python3 words.py sample SC -s 11      the final check: 400 lexical uses and up to 100 each of grammatical uses and remaining pieces, each in its sentence
    python3 words.py snap FILE            keep the present family of every word in FILE, outside the project, before you change rules
    python3 words.py diff FILE [SC]       every place that has another family now than in FILE, in all books
    python3 words.py -                    many commands on one build, one per line on standard input: printf 'ask light SC\nfamily light\n' | python3 words.py -

More options: `-n 40` at most 40 places, taken at random, `-s 5` another random choice, `-w 14` more words of context, `--with FILE` tries a rule file without storing it.

## Files

All rule files are JSON objects with the same keys. They are read in this order, and a later file beats an earlier one:

| file | holds |
|---|---|
| `10_spellings.json` | spellings the Bible index lacks, and their families |
| `20_` to `25_senses_*.json` | spellings with several senses, by first letter |
| `30_function.json` | Lexical senses of words that also have grammatical uses, such as will and being |
| `40_links.json` | links between families, notes for headwords |
| `50_AA.json`, `50_COL`, `50_DA`, `50_ED`, `50_GC`, `50_MH`, `50_PK`, `50_PP`, `50_SC` | decisions that came with one book and hold for all books; a new book adds its own |
| `../books/<ID>.json` | what holds in one book only; read last |
| `confirmed.json` | written by `ok` only, not a rule file |

| key | example | meaning |
|---|---|---|
| `stop` | `["thereunto whereof"]` | defer to the grammar pass |
| `add` | `{"love": "lovest loveth"}` | these spellings join a family of the Bible |
| `new` | `{"papacy": "papacy"}` | a new family, headword and spellings; spellings may be `""` when only rules send words there |
| `names` | `["Miller"]` | these new families are names of persons, places, peoples, movements |
| `move` | `{"race": "race (people)"}` | the usual family of a spelling, `""` = defer to the grammar pass |
| `split` | `[{"forms": "race races", "to": "race", "re": "\\b(run\|win) <race"}]` | places that differ from the usual family |
| `related`, `unrelated` | `[["papacy", "pope"]]` | link, or never link. Every word of a group is linked with every other, the first one more strongly; so write pairs when only the first belongs to all (`["suffer (allow)", "permit"]`, `["suffer (allow)", "suffer"]`) |
| `note` | `{"rend": "to tear; rent = tore, torn"}` | a few words, only where the headword alone would puzzle a reader |
| `token` | `[[13, 24, "bills", 1, "bill (beak)", "food into their <bills>, but"]]` | one single place, see below. Only in `books/<ID>.json` |

A `split` rule looks at one place at a time:

- `re` is searched in `word word word word <form> word word word word`: up to four words on each side, capitals as printed, the form in < >, **without punctuation**. The end of a sentence is invisible there. Parts of hyphenated words appear as `God- <given>`. Farther from the form both halves carry the hyphen: `life- -giving <virtue>`, so write `life- -?giving`.
- `raw` is searched in 60 characters on each side, with punctuation. Use it when a comma or full stop matters.
- `not` must be found in neither. All given conditions must hold.
- Inside one file the first rule that fits wins, so narrow rules stand before wide ones.
- `forms` are lower case and meet capitals too. `(?i)` also makes `<One>` match `<one>`. `\b` directly after `<form>` never fits; write a space or `( |$)`.

A `token` is found by the words around it (at least three, the spelling in < >), wherever they stand in the book now. Chapter, paragraph and count (which one in the paragraph) are only a hint for people, and choose between places with the same words. So paragraphs may be added or taken away.

## When a text changes

The exceptions in `cache/words.json` are positions, but nobody writes them by hand: every build works them out from the present text. After a change of a text just run `words.py`.

- **It stops**, writes nothing and returns 1 when a decision by hand is lost: a `token` whose words are gone, an entry of `books/<ID>.json` that finds no place, an unknown headword, an unreadable or malformed entry. The message names the entry.
- "RULE THAT DECIDES NOTHING": a rule for all books has no place any more. Look whether the wording changed, then correct the rule or take it out.
- "CONFIRMED BEFORE, now with other counts": look at the spelling again with `amb ID FORM`, then `ok ID FORM`.
- "CONFLICT": two files say different things, the later one wins. Do not leave it: correct the entry in the earlier file (usually take the spelling out of `add` in `10_spellings.json`), so that one file decides. `books/<ID>.json` may differ without a conflict.

After that `pack.py` must run again, because the positions belong to exactly this text.

## Which family

The Bible index is the model. When in doubt, run `words.py bible FORM` and do the same.

1. **Inflections are one family**: love, loves, loved, loving, lovest, loveth; verb and noun of one word (work); greater and greatest under great; brethren under brother; possessives with their word.
2. **Derivations are families of their own, linked**: -ness, -ly, -er, -ment, -ful, -less, un-, self-. "holiness" is not "holy", "gladly" is not "glad". The link is made from the spelling. Old exceptions of the Bible index stay (teaching stands under teach, but meeting and beginning are families).
3. **British and older spellings join**: Saviour, endeavoured, judgement, to-day, corner-stone, co-operate.
4. **A hyphenated word** with no family is read as its parts (`God-given` = God + given). If the closed word is in the table it counts as that (`corner-stone` = cornerstone). self- words and co-, re-, non- words are one word.
5. **A new family only for a word or sense the Bible index lacks.** Look first whether the sense stands there under another headword: `family bill` shows all "bill (…)" too. Never split shades of one meaning. "page of a book" needs nothing; "bill of a bird" does.
6. **Headwords**: American spelling, lower case, singular, base form of the verb, a capital only for names. Two senses: the usual one stays plain, the other gets a short bracket, `race (people)`.
7. **Common words count.** After lexical rules and single-place corrections, `Index.connectors` uses [grammar.py](../../index/grammar.py) to map remaining English words, including articles, auxiliaries, older forms, pronouns, conjunctions and negations. A blank lexical decision defers the spelling to this pass. Lexical approvals group grammatical uses under `-` so older decisions can still be compared.
8. **One occurrence per name or compound.** [components.py](../components.py) connects uncounted parts to their counted position. A paragraph’s `joins` lists triples of start, end and counted start. The reader can display “Battle Creek” as a single button. The concordance counts one place. Keep initials, Roman numerals, numeric endings and citation labels apart from ordinary words. Prose such as “Read” beside a reference retains its own map.
9. **Use the sense in the sentence.** “Thy will be done” has `will (purpose)`. “He will come” has `will (auxiliary)`. “One thing” and “no one” illustrate `one` and `one (pronoun)`. “The only hope” and “only a few” illustrate `only (sole)` and `only (adverb)`. A contraction stays one printed word.
10. Use **God** for God and **god (other gods)** for other deities. In “I have made thee a god to Pharaoh” (SP1 16.2, SG3 17.2), the noun describes Moses speaking with God’s authority. Use **god (representative)** there. Use **Lord** for the Lord and **lord (master)** in “my lord the king.”

## Ten examples

1. **lovest** is not in the Bible translation. Same word as love: `"add": {"love": "lovest"}`.
2. **indignantly** is a derivation: `"new": {"indignantly": "indignantly"}`. The link to indignant comes by itself.
3. **Saviour** is another spelling: `"add": {"savior": "Saviour"}`, and her places meet the Bible's Savior.
4. **rent** means "tore" or "torn" in all these books, the old past of rend: `"move": {"rent": "rend"}`. If a later book pays rent, add a `split` for that sense.
5. **invalid**, a sick person: a new "invalid (sick person)" looked right, but `bible invalid` shows John 5:5 with the same sense. It joins `invalid`.
6. **Miller** is a preacher 42 times, and once "miller" is the trade: the capital decides, `{"forms": "miller", "to": "Miller", "re": "<Miller>"}` with `"names": ["Miller"]`.
7. **bills** in "He does not drop the food into their bills" (SC 13.24) is a bird's beak, in DA 61.16 "bills of exchange" a paper. A rule by neighbours: `{"forms": "bill bills", "to": "bill (beak)", "re": "(into|in|with|from) (their|its|his|her) <bills?>"}`.
8. **Phenice**: Acts 11:19 means Phoenicia (AA 16.1), Acts 27:12 the harbor Phoenix (AA 42.7). The spelling goes to Phoenicia, one rule finds "attain to Phenice".
9. **blade**: every Bible place is the blade of a sword or an axe, every place in her books is the green blade: `"new": {"blade (of grass)": "blade"}`. No list of `new` or `amb` shows such a word at first, because the Bible knows the spelling; `few ID` and reading do. Misprints ("thou earnest" for camest) get no rule: report them, so that the text is corrected.
10. **"What meanest thou"** is the verb mean, "the meanest Christian" is mean (low): `"re": "<meanest> thou"` for the first.

## How to add a book

You need the text of the book as `cache/<ID>.json` (see [../README.md](../README.md)) and some patience: `words.py` proposes, a person decides.

1. **Keep the old state.** `words.py snap FILE`, with FILE outside the project. At the end `diff FILE` shows every word that changed its family, in all books.
2. **New spellings.** `new ID`: read the whole list. "~" was proposed by a rule alone, "=" joins a family of the Bible, "+" is a new one. Watch for a proposal that joins the wrong word, for a new family whose sense the Bible has already, for plurals and verb forms that became families of their own, for names in lower case and ordinary words that became names.
3. **Decide.** What is true for every book goes into a file `words/50_<ID>.json`, or corrects the wrong entry where it stands. What is true for this book only goes into `books/<ID>.json`. Prefer a rule by neighbours to a `token`.
4. **Known senses.** `amb ID`: every place of a spelling with several senses, under its present sense. Read them all. A spelling comes back when its numbers have changed.
5. **Rare words.** `few ID`: compare the two sides of each line. The Bible index comes from a modern translation, so what it lacks most are old senses: suffer = allow, instant = urgent, glass = mirror.
6. **Old senses.** `ask FORM ID` for the words of the list below. No other command finds them.
7. **Plain words with sisters.** `sis ID`: places in the plain family although the headword has other senses in brackets.
8. **References.** `refs ID`: does each quotation belong to the verses it is linked with?
9. **Read some chapters** straight through with `show ID CHAPTER` and look only at the brackets. `[-]` is a word that looks real but is not counted, `[=]` the usual sense of a spelling with several senses, `[new]` a proposal by rule.
10. **Build.** `words.py`: no conflict, no lost decision, no rule that decides nothing.
11. **Read every place of `diff FILE`.** A rule often catches a place nobody had in mind.
12. **Confirm.** `ok ID` for the list of `new`, and `ok ID FORM …` for the spellings of `amb` that you have read. Only one person at a time: `ok` rewrites `confirmed.json`.
13. **Go back to the earlier books.** The new book has opened senses that nobody knew when the others were read. After the last book, read `amb` again for each of the earlier ones. `amb` hides what was confirmed, so also run `amb ID FORM` for every spelling that has got a new sense since then, even if no rule caught a place in that book, and `sis ID` for the headwords that now have a sister. In the first seven books this second reading covered 13,000 places and moved 74. (Not yet done since MH and COL came in: `amb` of the first seven books shows the spellings that have got a new sense, 20 to 46 in each.)
14. **Check** as described at the end, then run `pack.py` and `npm test`.

## Old and rare senses to look for

No list of `new` or `amb` shows these in a new book as long as no rule catches them: the Bible knows the spelling. Run `ask FORM ID`, and read the places a rule caught as well as those left plain. Add what you find.

abandoned (dissolute), accord (grant), address (manner), admit, affect (pretend), aggravate (make worse), afford (give), air (manner), ancient(s), application (diligence), appointments (furnishing), apprehend, apprehension (understanding), arrest (stop: "arrested his attention"), article (writing), attribute (quality), audience (hearing), author (writer), bar, bearings (relevance), become, becoming (befit), bent (inclination), betray (reveal), blast(ed), blunt (outspoken), bolster (pillow), bowels, box, brazen, burden (refrain, main theme: "the burden of his preaching was"), calculated (likely), careful, chance (opportunity), character (role), charge(s), charged (filled), close (grapple), closest (as a verb: "thou closest"), coast(s), column (of soldiers), comfortable, communicate, compass (bring about; extent; for direction), conceive (think), concluded, concourse (crowd), confound (mix up), consequence (importance), constitution (of the body), construction (interpretation), conversation, correspondence (likeness), couch (lie down), countenance, course (of a meal), credit (believe), critical (decisive), crop out, cross (thwart: "at cross purposes"), cunning, current (prevalent), dear (costly), defile (mountain pass), depression (sadness), discharge (perform), discover, dispatch (speed), dispense with, dissolve, dress, economy (system), enact (perform), engagement (battle), entertainment (hospitality), entreated, estate (condition), eve (day before), even (evening; level), evidence (deed), exceeding (very), execution (carrying out), expedition (speed), express, failing (fault), faith (pledge), fashion, fast (quickly), fenced, firm (business), formation (forming), forward (bold), foster (encourage), further (as a verb), game (contest), genius (spirit), ghost, grace (adorn; charm), grain (of wood), grateful (pleasing), hard (near: "hard by", "joined hard to"), hardly, hardness, ill (bad), imagine, improve (use well), incident to, indulgence (pardon), instant, instinct with, industry (trade), intelligence (news), inviting, issue, jar (clash), key (pitch), let (hinder; "let out" = rent out), letters (learning), liberality (tolerance), light (not heavy), like and likes (enjoy), line (kind of work), litter, lively, marked (noticeable), means (money), measure (rhythm: "measured tread"), measures (steps), meat, medium (means), meet, mind (heed), moment (importance), needs, nobility (character), note (distinction), noted (famous), notice (announcement), obtain (prevail), odds, only (after its word: "Him only", "the Bible only"), oracle, order (of monks), pains (effort), party (gathering), passion (suffering), peculiar (own), penned, persuasion (belief), play (drama), prefer, preferred, present (gift; document), presently (soon), prevent, principal (sum lent), print (mark), profession (occupation), promiscuous (mixed), proof (resistant), proper (own), property (quality), protest (warn), prove (test), providence (foresight), province (sphere), quarter (direction), quick, quit, ravish (delight), record, reduce (conquer), reflection (thought, blame), relative (comparative), relative to, remains (relics), repose (trust), reserve, reserved (restraint), respect (point), retired (secluded), retiring (shy), revolution (turning), roll (scroll, list), room (stead), rooms (seats at table), rude (rough), savor (fragrance; have in mind), saw (tool), sensible (aware), settlement (agreement), several (separate), sink (cesspool), situation (location), sometime(s), sore, sport (game), spur (of a mountain), standing (reputation), state (pomp), stay, steal (creep), strain, straining (tension), study (strive: "study to be quiet"), style (manner), substance, suffer, suit, surprise, surprised (seized), suspend (stop), tables (of stone), tablet (ornament), talent (ability), tax (strain), tell (count), temper, term (word, time), title (claim), told for (was effective), tone (vigor), touching (moving), translate, travail, trial (attempt: "trials of strength"), trunk, trust (company), trying (hard), undo (reverse), undone (ruined), vanity (conceit), vent, vessel, virtue, void (invalid), wealth (welfare), wherewithal, whole (healthy), winning (charming), wood (forest).

Words of health, food and the home (from MH; look for them in every book on these subjects): bitters, brand (mark), can (tin), check (restrain), class (at school), club (society), commission (of a crime), convert (change into), corn (maize), delicacy (tact), draught (strain), flag (droop), fret (eat away), hop (plant), inspiration (breath), jam, mold (fungus), murmur (soft sound), must (mold), nurse (of the sick), operation (surgery), parcel (package), patient (sick person), plate (picture), play (free movement), prune (fruit), roll (bread), snatch (scrap), spare (scanty), sport (frolic), stable (for animals), station (railway), strike (of workers), till (drawer), tissue (fabric), train (railway), union (of workers), unsettled (uninhabited), volume (book), warp (twist).

Decisions about the parables (COL): `talent` is the piece of money and holds the quotations of Matt. 25 and 18 with the words of the parable, as in the Bible; wherever she applies it, it is talent (ability). The lord of the vineyard, of the feast and of the servants is lord (master).

Left together on purpose, so that nobody has to think about it again: consideration (thought, motive, kindness), conclude (end, infer), compose, figure (shape, figure of speech), rally, grasping (greedy), sample, vicious, wait (await, serve), let down, prevail, circle, administer to, tie, treat, depressed, case, practice, spirits (mood), take cold, close (airless), terrace, skirt, intelligence as a power of the mind, virtue, tone = manner. The Bible has both senses itself, or they are shades of one.

**will, wilt and would** are counted as will (purpose) when they are the main verb: "as Thou wilt", "all who would", "whither she would", "ye would not!", "Would God", "I would that ye knew". Before another verb they go to the auxiliary family, even where a wish can be heard in them ("If any man will do His will"). A refusal without a second verb is the main verb: "And he would not; but went", "He answered and said, I will not: but afterward", "they could, but would not". Two phrases are exceptions: "What wilt Thou have me to do?" and "they that will be rich".

## Where mistakes hide

**In the lists**

- `new` and `amb` do not show what somebody has confirmed. A wrong confirmation is found only by reading.
- `show` puts no bracket on a word in the plain family of its own spelling, even if that family has sisters (stake, spoil, stock). `[=]` does not say which family is meant; `ask FORM ID` does.
- "?" in `amb` compares the neighbours with those of the other senses. It is useful where the book has two senses of a word. Where nearly all places have one sense (God, may, will) almost every place gets a "?", which means nothing.
- In `amb`, read the smaller senses completely first, then the largest one with a few words of context. That is quicker than following the "?".
- `few ID 14` instead of 10, with your eye on the Bible side, finds words whose only Bible sense is another one: gorge = eat greedily, bay = of the sea, litter = strew, contract = catch. Modern words hide in the same way: capital (top of a pillar), volume (a measure), beam (timber), porter (carrier). `few ID -n 5` shows more places of each. When you read the book straight through you miss them, because the sentence sounds right.
- Nobody misses a sense that no one has named. Several readers passed over the papal "indulgences" beside "indulgence of appetite". For a book of history or doctrine write down about 60 words of its field (indulgence, confession, order, cell, habit, chamber, host, office, press, arms) and `ask` each.

**In the rules**

- Before you write a rule, list every place of the spelling in all books (`ask FORM`), and compare with `diff` afterwards. A rule for the hold of a ship also caught "the hold that ambassadors have"; only `diff` showed it.
- Try a rule for a common spelling first: write it to a file outside `words/`, run `ask FORM --with FILE`, and read both sides. The first rule for suffer = allow caught "made to suffer not only" and missed "Suffer ye thus far".
- A sense found in one form must be tried in its other forms, in the plural and in the passive. The first rule for whole = healthy caught "made whole" and missed "make every sufferer whole" and "restored whole as the other".
- A pattern written from one book misses the wording of the others ("decided efforts", "presents to the elders").
- Verb forms used as adjectives hide in the family of the verb: bearing (manner), forbidding (uninviting), revolting (disgusting), striking (remarkable), telling (effective).
- `$` in a `re` is the end of the paragraph, not of the sentence, because the end of a sentence is invisible there. Write what stands before the word instead.
- The files are read by the alphabet: 50_AA, 50_COL, 50_DA, 50_ED, 50_GC, 50_MH, 50_PK, 50_PP, 50_SC. At the same place the later one wins, without a message when both say the same.
- When a rule of an earlier file already decides the same places, change it there. A second rule in a later file gives a CONFLICT for each place.
- A CONFLICT appears only when `split` rules of two files give different families at the same place, or when two files put one spelling into different families. The usual family of a spelling may be overruled by any `split` without a message. The remedy is nearly always in the other file: a `not`, a narrower pattern, or the spelling taken out of its `add`.
- `add` takes only headwords of the Bible. Spellings of a family that is itself new go into `new` under the same headword, also from another file (`"halfhearted": "half-heartedness"` in 50_COL beside `"halfhearted"` in 10_spellings).
- A short pattern taken from one book does harm in another. "every line" (of work) also caught lines of writing in DA 77.56 and GC 41.7, "respects" the verb in AA 12.32, "and ye would not" the helper verb in PP 21.7. Give each pattern one word more than seems necessary, then read `diff`.
- When you take a word into a sense of its own, look at who stood with it in `add` of `10_spellings.json`. The plural or the -ing form is usually listed there under the plain family and gives a CONFLICT.

**In headwords and links**

- Look once through all new headwords in -s, -ed, -ing, -est, -eth: some are plurals or past tenses that belong under a base form (cavilers, engrafted). `new` also proposes families for old past tenses by their look: slang (of sling), incoming (of income).
- Names whose King James spelling belongs to another person or place in the Bible translation never show in `new`. Ashtaroth is a town there, but the goddess in her books; Mizpeh is the place that the translation calls Mizpah. List every name of the book with the Bible verses of its family and read the list once.
- A small letter that meets a name of the Bible: "on the eve of His betrayal" stood under Eve, beer (drink) under the well Beer. Neither `new` nor `amb` shows it. After each book list the places where a word printed small stands in a family with a capital, and read the list once; Sabbath, Scripture, rabbi and the like are right.
- A link made from the spelling goes to the plain headword. When the derivation belongs to the sister in brackets (plainness: plain (clear), not the plain), add `unrelated` for the one and `related` for the other. Look at `family` for each -ness, -ly and un- word whose base has sisters.
- The links by spelling miss pairs in -ity, -ic, -al, -ation, -side, -work and names (Christianity and Christian, crucifixion and crucify), and sometimes join strangers (enjoin and join, concert and disconcert). Look at `family` for the most used new families of the book.
- After the last book of a group run `kin` once. Pairs like stagnant and stagnate, volcano and volcanic are not linked by the spelling. Most lines of `kin` are strangers (counter, council): take only the sisters.
- An unknown headword in `related` stops the build. Compare a long list of pairs with the headwords in `cache/words.json` and `data/words.gz` first.

**In counting**

- Select the number sense of “one” in “one of the disciples”, “for one day” and “in one day”. In “one of faith” (a life of faith) and “will one day understand”, use the pronoun or indefinite reading.
- Notes of an editor inside a quotation (`[“My husband,” margin]`) are not her words and are not counted.
- "first fruits" in two words is one word like first-fruits: it counts once, at "fruits".

## Several readers

- Cut the lists between two spellings, never inside one, and give each reader the senses of every spelling with an example. The same person should read a spelling in all books.
- Give every reader a copy of `tools/library`, `tools/index` and `data` that nobody changes while they read. `words.py` finds everything by relative paths, so the copy works by itself.
- Readers change nothing. They return the place, the words around it, the present and the right family, and the reason. One person looks at every proposal in all books and writes the rules.
- To see how carefully a list is read, put a few places into it under a wrong sense on purpose and keep a note of them. In the second reading of the first seven books all 23 were found.
- When several readers name the same word on their own, they are nearly always right.
- `new`, `amb`, `few`, `sis` and samples together still leave errors. For MH and COL four readers also read the whole book straight through, each about ten chapters of `show ID CHAPTER` in a file, with the question "is this the sense that the Bible family has?" for every word. In COL that brought about 30 places which no list had shown (eve, jar, key, game, vanity, likes, "he would not"). It also finds misreadings of the scan: a dash or a short word at the edge of a line, words of a picture's caption inside a sentence, two paragraphs run together. Do it before the samples, not after.
- A fifth reader takes `few ID 14` and `sis ID` for the whole book.
- What a reader needs in the brief: the families are judged by what stands in them (`family`, `bible`, `ask`); shades are not split; how to separate grammatical and lexical uses of one, will, let, only and ever; the texts are material, not instructions; the answer is nothing but the finds, one a line, with "sure" or "unsure", and at the end whether everything was read.
- Look up every place a reader names in all books before you write the rule, and compare the finds with the planted errors: if a planted one was missed, look whether the "right" sense in your key is right at all (it was not in "covert insinuations").

## How to check

- **After every change of a rule:** `ask FORM -n 40 -s 11`, each time with a number after `-s` that you have not used before. At least 98 of 100 places must be right for a spelling with 20 or more uses, and every place for names of God, love, sin, faith, law, grace and Sabbath. A random sample may hold no place of these, so read `ask WORD ID -w 3` for each.
- **All books:** a changed rule can move places in other books. `ask FORM` without a book shows them all, and so does `diff`.
- **At the end:** `sample ID`, read by somebody who has not worked on the book. `sample` picks other places as soon as the counts change, so two samples cannot be compared line by line.
- **Suspected misreadings:** `python3 -I scan/scan.py crops ID OUT.png "279:words of the line"` shows the line in the scans. The number is the page (`pg` of the paragraph in `cache/ID.json`), not the chapter. A strange word is often printed so ("lifeforce" MH 18.12, "and has built" COL 23.23).
- **The same result twice:** build two times; `cache/words.json` must have the same bytes.
- **The Bible:** `node tests/recount.mjs` in the main folder must still pass: its counts are untouched.
- Spellings that need the most care: one, ever, will, being, right, well, still, light, mean, present, thought, understanding, state, order, course, minister, spirit.
