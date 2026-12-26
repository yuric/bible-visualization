# Sources and credits

| What | Where from | Terms |
|---|---|---|
| English Bible text, and the translation tables with the Hebrew, Aramaic and Greek words, their Strong's numbers and parsing | [Berean Standard Bible](https://berean.bible/terms.htm) | Public domain |
| Cross-references between verses | [OpenBible.info](https://www.openbible.info/labs/cross-references/) | [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Changed here: links voted down were dropped, a link to a range of verses leads to its first verse, and each pair is kept once |
| 3D rendering | [Three.js](https://threejs.org/) r188 | MIT, full text at the end of this page |

The word indexes of the Bible in `data/` were built from the first two. Spelling groups, dictionary forms, transliterations of dictionary forms and short meanings were written with AI models and checked by script against the tables. In 1,072 places a Strong's number in the tables was wrong, or differed from the number the same word has elsewhere, and was changed; the list is in [`tools/index/corrections.json`](tools/index/corrections.json). The 32 "Foretold" passages are an editorial selection of Old Testament passages that Christians read as pointing to Jesus. Each pair also appears in the OpenBible.info data.

## Books by Ellen G. White (1827 to 1915)

These books were printed in the United States before 1931, so they are free of copyright there. In other countries, check the law before copying them.

| Book | First published | Text of the | Electronic text from | Scans it was compared with |
|---|---|---|---|---|
| Patriarchs and Prophets | 1890 | 1913 edition | [Project Gutenberg 79498](https://www.gutenberg.org/ebooks/79498) | archive.org, copies of the editions of 1913 and 1890, and a printing of 1925 |
| Prophets and Kings | 1917 | 1917 edition | [CCEL](https://www.ccel.org/ccel/white/prophets.html) | archive.org, one copy of 1917, and a later printing where the scan of 1917 can not be read |
| The Desire of Ages | 1898 | 1898 edition | [CCEL](https://www.ccel.org/ccel/white/desire.html) | archive.org, copies of 1898 and 1900 |
| The Acts of the Apostles | 1911 | 1911 edition | [CCEL](https://www.ccel.org/ccel/white/acts.html) | archive.org, copies of 1911 |
| The Great Controversy | 1888, revised 1911 | 1911 edition | [Project Gutenberg 25833](https://www.gutenberg.org/ebooks/25833) | archive.org, copies of the 1911 edition |
| Steps to Christ | 1892 | 1908 edition | [CCEL](https://www.ccel.org/ccel/white/steps.html) | archive.org, printings of 1898 and 1908 |
| Education | 1903 | 1903 edition | [Project Gutenberg 62102](https://www.gutenberg.org/ebooks/62102) | archive.org, copies of 1903 |

- Thanks to Project Gutenberg and its volunteers (three books) and to the Christian Classics Ethereal Library, CCEL (four books). Their notices, introductions and pictures are not used here. The texts here were changed and are not editions of either.
- The CCEL files say that their raw text was provided by the Trustees of Ellen G. White Publications and is in the public domain. That is no approval of this project. CCEL asks to be contacted by anyone who wants to republish its editions or use them commercially.
- *Prophets and Kings* appeared in 1917, two years after the author's death. Its title page reads *The Captivity and Restoration of Israel: The Conflict of the Ages Illustrated in the Lives of Prophets and Kings*.
- The electronic texts were compared word by word with the scans by script, and the differences were looked at. Where the words differed, the early printing was followed, except for a few plain misprints. Each change is listed with its reason in [`tools/library/`](tools/library/README.md). Spelling, capitals and punctuation can still differ from the printed page.
- Page numbers are the ones these books are commonly cited by. *Steps to Christ* had fewer lines on a page in 1908, so its paragraphs stand up to six pages later there. In *The Desire of Ages* about one paragraph in ten begins a page earlier or later in the scans, in the other books almost none.
- *The Great Controversy* names its historical sources in footnotes. The 371 of them that name a book or a paper are shown under their paragraphs. Where a note says only "Ibid." or "Idem", the source it refers to was added in brackets, except for one doubtful place. The appendix and the notes that point to it are left out.
- The word groups for these books were made with AI models, book by book, and checked on random samples.

This project is not made by, approved by or tied to the Ellen G. White Estate or the Seventh-day Adventist Church.

## License of Three.js

The MIT License

Copyright © 2010-2026 three.js authors

Permission is hereby granted, free of charge, to any person obtaining a copy of this software and associated documentation files (the "Software"), to deal in the Software without restriction, including without limitation the rights to use, copy, modify, merge, publish, distribute, sublicense, and/or sell copies of the Software, and to permit persons to whom the Software is furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY, FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM, OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE SOFTWARE.
