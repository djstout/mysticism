<p align="center">
  <img src="artwork/cover.jpg" alt="Cover of the Anamnesis Edition: Mysticism, by Evelyn Underhill, 1930" width="260">
</p>

<h1 align="center">Mysticism</h1>

<p align="center">
  <em>A Study in the Nature and Development of Man's Spiritual Consciousness, by Evelyn Underhill<br>
  Twelfth edition, revised (1930): the author's last revision</em><br>
  An Anamnesis Edition for phones, e-readers and print
</p>

<p align="center">
  <a href="https://github.com/djstout/mysticism/releases/latest/download/Mysticism.epub"><b>Anamnesis Edition EPUB</b></a> ·
  <a href="https://github.com/djstout/mysticism/releases/latest/download/Mysticism.pdf"><b>Anamnesis Edition PDF</b></a> ·
  <a href="https://github.com/djstout/mysticism/releases/latest/download/Mysticism.mobi"><b>Kindle MOBI</b></a><br>
  <a href="https://archive.org/download/mysticism0000evel_s2q6/mysticism0000evel_s2q6.pdf">Original book (PDF)</a> ·
  <a href="https://github.com/djstout/mysticism/releases">All releases</a>
</p>

---

*Mysticism* is Evelyn Underhill's study of the mystical life, first published in 1911 and still the standard work
in English. Part One, "The Mystic Fact", asks what mysticism is and how it differs from philosophy, theology and
magic. Part Two, "The Mystic Way", follows the stages the mystics describe, from the awakening of the self through
purgation, illumination and the dark night of the soul to the unitive life. Underhill quotes hundreds of them, from
Plotinus and Dionysius to St. Teresa, Ruysbroeck, Jacob Boehme and Blake. An appendix sketches the history of
European mysticism, and a bibliography lists their works. By 1930 it had reached its twelfth edition, which Underhill
revised for the last time. This Anamnesis Edition rebuilds that edition from a scan, so you can read it comfortably on a phone or e-reader, or
print it.

## Downloads

### The Anamnesis Edition

| File | Description |
|---|---|
| [**EPUB**](https://github.com/djstout/mysticism/releases/latest/download/Mysticism.epub) | For a phone, tablet or e-reader: Apple Books, KOReader, Kobo, Moon+ Reader, ReadEra, Thorium and others. This is the edition at its best: the footnotes pop up, and every page number in the index is a link. |
| [**PDF**](https://github.com/djstout/mysticism/releases/latest/download/Mysticism.pdf) | For a computer, or for printing: 733 pages at 6 × 9 inches, with every link working. |
| [**MOBI**](https://github.com/djstout/mysticism/releases/latest/download/Mysticism.mobi) | For a Kindle: its web browser downloads this file straight to the Kindle (a Kindle's browser will not download an EPUB). It reads like the EPUB, with the same links and notes. |

### The original book

| File | Description |
|---|---|
| [**PDF**](https://archive.org/download/mysticism0000evel_s2q6/mysticism0000evel_s2q6.pdf) | The book as scanned, page by page. Use it to check anything in this edition. |

It comes from the [Internet Archive's copy](https://archive.org/details/mysticism0000evel_s2q6), a later Dutton
printing from the plates of the 1930 edition. The AI OCR text this edition is built from (made with ScanRead.AI) and
the Archive's own OCR are in [`original/`](original/).

## Why this edition

The twelfth edition of 1930 is Underhill's last revision. It has a new preface, a revised text, and a bibliography
brought up to date. Every later printing reprints it. Yet the free texts online follow the first edition of 1911: the
book isn't on Project Gutenberg or Standard Ebooks, and the transcription at sacred-texts.com is the 1911 text, without
page numbers or linked notes. Commercial ebooks are mostly from the 1911 text too, often without the notes.

The book has more than nine hundred footnotes, and much of its argument is carried by the passages it quotes, so an
edition that loses the notes, the verse or the italics loses a good deal of the book.

## What the edition adds

- **Footnotes that pop up.** All 910, linked both ways and numbered through each chapter. Each gives the page it is
  printed on. A note that runs on to the next page is given whole.
- **The index, linked.** All 2,883 page numbers in the index are links to their pages. Entries and sub-entries keep
  their places.
- **The bibliography as printed.** Its four parts, its authors and their works, are set as the book sets them,
  read from the layout of the printed lines.
- **The italics.** None of the OCR keeps them. They were recovered by measuring the slant of every word on the scan,
  and every one was checked by eye: titles, foreign words, and Underhill's emphasis.
- **The verse.** Dante, Jacopone da Todi, St. John of the Cross, Blake and the rest are set line by line.
- **The 1930 page numbers.** Each original page is marked, so "go to page" in your reader uses the printed numbers,
  and the index and the notes match them.
- **A layout that adapts.** Your reader's font, size and day, sepia and dark modes are respected.

The later printing scanned here adds a "Bibliographical Note to the Thirteenth Edition" (1940). It is left out, so
the text is the 1930 one.

## How accurate is it?

The text comes from an AI reading (OCR) of the scan, made with ScanRead.AI. Every word has then been compared with two
independent readings of the same scan, the Internet Archive's OCR and Apple Vision. Every place where both disagreed
with the edition was checked against the scan.

- The corrections live in [`scripts/proofreading.py`](scripts/proofreading.py), each checked against the scan:
  91 to the text, 25 to the notes, and 68 to the index and bibliography. The OCR had "corrected" some words into
  others (*determinants* for Underhill's *determinists*, five times). It had also dropped letters and words, and
  invented a footnote that isn't on the page. It ran page numbers and printer's marks into the text.
- The OCR's footnotes were unreliable on this scan. Every page's notes were read again from the scan and checked.
  About 120 reference marks it had left out of the text were put back, found in the other readings or placed by eye.
- Obvious misprints are corrected: *seemes*, *Vide* for *Vida*, *Gardiner* for Gardner in the index, and *Thcughts*
  and *Louvian* in the bibliography. They are listed in [`proofreading/book-errors.md`](proofreading/book-errors.md)
  with the word as printed, so the book as printed can be recovered. Underhill's spellings, and those of the old
  texts she quotes, are kept.
- [`proofreading/worklist.md`](proofreading/worklist.md), the word-by-word comparison, has no disagreements left. Its
  "missing" and "only in the edition" lists were all checked. They are chapter titles, running heads and printer's
  signatures, lines both readings garble, and footnotes given whole.
- The word-by-word comparison can't see a passage the OCR skipped when the same words occur elsewhere on the page.
  So `scripts/find_dropped_text.py` also looks for runs of the scan's words that appear nowhere in the edition. It
  found the last sentence of a note on p. 97, now restored.

A misreading that all three readings share can still slip through. Before you quote the book, check the scan: every
page is marked.

### Found a mistake?

[Open an issue](https://github.com/djstout/mysticism/issues) with the page number, what the edition says, and what
the scan says. Corrections confirmed against the scan go into the next release.

## Building it yourself

Everything is built from the ScanRead.AI OCR file in `original/`, which is never edited. All corrections live in the
scripts and the lists in `proofreading/`, so every change to the text can be traced.

You'll need Python 3. The EPUB needs nothing else. The PDF needs [WeasyPrint](https://weasyprint.org), and checking
needs [EPUBCheck](https://www.w3.org/publishing/epubcheck/). Remaking the readings of the scan needs macOS (for Apple
Vision), Pillow, OpenJPEG and the scan's page images (see `scripts/read_scan.py`).

```sh
python3 scripts/collect_notes.py      # the text and the notes, from the OCR and the corrections
python3 scripts/build_epub.py         # the EPUB, in a few seconds
python3 scripts/check_epub.py         # XML errors, broken links and leftovers
python3 scripts/build_pdf.py          # the PDF (brew install weasyprint)
python3 scripts/find_ocr_errors.py    # the proofreading worklist
python3 scripts/find_dropped_text.py  # passages the OCR may have skipped
epubcheck build/Mysticism.epub        # the official validator (brew install epubcheck)
```

### What's where

```
original/        the scan's OCR texts (ScanRead.AI's and the Internet Archive's), and those of the 1930 Methuen
                 printing and the 1911 first edition, used as further readings
artwork/         the cover
scripts/
  proofreading.py      every correction to the OCR, checked against the scan
  text.py              the OCR with those corrections, which every other script reads
  collect_notes.py     sorts each page into text and notes, and puts back reference marks the OCR lost
  restore_notes.py     reads the notes again from the scan's lines (note_fixes.py holds its corrections)
  layout.py            reads the page layout from the Archive's hOCR: sizes of type, verse, indents
  read_index.py        reads the index from the scan's lines
  read_bibliography.py reads the bibliography from the scan's lines
  build_epub.py        turns all that into the EPUB
  build_pdf.py         typesets the EPUB as a PDF
  check_epub.py        checks a build and counts known problems
  find_ocr_errors.py   the proofreading worklist: the edition against two other readings of the scan
  find_dropped_text.py text on the scan that the edition may have lost
  read_scan.py         those two readings (the Internet Archive's OCR and Apple Vision)
  read_slant.py        measures how much every word on the scan leans
  find_italics.py      turns that into the list of italics
  make_release.py      builds, checks and publishes a GitHub release
  tools/               the Apple Vision helpers the scripts compile
proofreading/    the text and notes as corrected, the worklist, the book's own mistakes, the italics, the index
                 and bibliography as read, the note on the text, and the scan readings
docs/            the plan
build/           the EPUB (the PDF is attached to releases instead)
```

## Copyright and sources

**This edition is in the public domain in the United States and in countries where copyright lasts for the author's
life plus seventy years or less.** The book was published in 1930; works published in the United States in 1930
entered the public domain on 1 January 2026. Evelyn Underhill died in 1941.

The scan comes from the [Internet Archive](https://archive.org/details/mysticism0000evel_s2q6).
