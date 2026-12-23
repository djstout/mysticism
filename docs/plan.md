# Mysticism (1930): plan

## The book

Evelyn Underhill, *Mysticism: A Study in the Nature and Development of Man's Spiritual Consciousness*. First published
by Methuen in 1911. The **twelfth edition, revised** (Methuen, 1930) is Underhill's last revision: a new Preface to the
Twelfth Edition, a "Note to the 12th Edition" in Part One, and a bibliography brought up to date (works of 1926–1927
are cited). Every later printing reprints it.

## Edition and scans

- **Primary scan:** Internet Archive `mysticismstudyin0000unde`, School of Theology at Claremont. Dutton's US issue of
  the revised edition: "Revised edition. New York: E. P. Dutton and Company Inc.", "Printed in Great Britain" (by Unwin
  Brothers, the Methuen printers), so the Methuen sheets. The Library of Congress card pasted in at the end (scan 545)
  reads "Rev. ed. New York, E. P. Dutton and company, inc. [1930]". Greyscale, 360 ppi, with the Archive's hOCR.
  No 1948 foreword (the later Dutton "sixteenth edition" printings add one; they are not used).
- **Second witness:** Internet Archive `in.ernet.dli.2015.24525` (Digital Library of India, from the Asiatic Society,
  Kolkata): the Methuen "Twelfth Edition, Revised", 1930, first printing of the revision. Bitonal, 600 ppi. Its OCR
  text is kept in `original/`; the scan can be fetched for doubtful readings.
- **Third reading for doubtful words:** Internet Archive `mysticismstudyin1911unde`, the 1911 first edition (OCR text
  only). The 1930 text differs in places, so it settles spellings and quotations, not wording.

## Scan change (2026-12-22)

The Claremont scan (`mysticismstudyin0000unde`, files `Mysticism (1930) - …` in `original/`) turned out to have text
cut off at the gutter on nearly every page, and the first ScanRead.AI run on it is unusable. The edition is built
instead from Internet Archive `mysticism0000evel_s2q6` (files `Mysticism (1930 text, Dutton reprint) - …`): a later
Dutton printing from the same plates, page for page, with full margins. It is a printing of the thirteenth edition
(1940), which adds only a four-page "Bibliographical Note to the Thirteenth Edition" (pp. 505–508, books of 1930–40)
before the index. That note is left out: its US status is uncertain, and without it the text is the 1930 one. The
index therefore runs pp. 509–519 in this printing against 505–513 in 1930: its page references to the text are the
same. `tools/check_scan_edges.py` passes this scan except pp. xi (preface) and xviii (contents), whose edges are
cut: their text comes from the Methuen 1930 scan (DLI) during proofreading. Scan page = printed page + 22 in the body.
The Claremont files stay as a further reading of the 1930 printing.

## Existing free editions

- Not on Project Gutenberg or Standard Ebooks (they have only *Practical Mysticism*, 1914).
- sacred-texts.com has the 1911 first edition, without the 1930 revision, page numbers or linked notes.
- LibriVox has an audio reading. Commercial ebooks are mostly from the 1911 text, often without the notes.

## Rights

- **United States:** published 1930. Works published in 1930 entered the public domain on 1 January 2026.
- **UK, EU and life + 70 countries:** Underhill died in 1941; public domain since 1 January 2012.
- The edition has no other contributor (no translator, editor or introduction). Public domain everywhere.

## Scan map

The PDF has 546 pages; scan page N (as in the OCR file's `<!-- Page N -->` markers) is hOCR leaf N and page image `_N`.

| Scan | Printed | Contents |
|---|---|---|
| 1 | — | front cover (dropped) |
| 2 | — | library bookplate (dropped) |
| 3–6 | — | blank (dropped) |
| 7 | — | half-title |
| 8 | — | "By the same author" |
| 9 | — | title page (Dutton, Revised edition) |
| 10 | — | "Printed in Great Britain" |
| 11 | — | dedication: In honorem omnium animarum mysticarum |
| 12 | — | epigraphs (Ruysbroeck, Eucken) |
| 13–22 | vii–xvi | Preface to the Twelfth Edition |
| 23–24 | xvii–xviii | Contents |
| 25–26 | — | blank |
| 27 | 1 | Part One: The Mystic Fact |
| 28 | 2 | epigraphs |
| 29–189 | 3–163 | Part One, chapters I–VII |
| 190–191 | 165–166 | Part Two: The Mystic Way, epigraphs |
| 192–468 | 167–442 | Part Two, chapters I–X |
| 469–477 | 443–451 | Conclusion |
| 478–499 | 453–473 | Appendix: historical sketch of European mysticism |
| 500–530 | 475–504 | Bibliography |
| 531–539 | 505–513 | Index |
| 540 | — | printer's imprint |
| 541–546 | — | blanks, catalogue card, back cover (dropped) |

Body: printed page = scan − 26. No plates, figures or fold-outs.

## Structure to recover

- Footnotes on almost every page, numbered from 1 on each page: link both ways, joined where they run over a page.
- Many block quotations in smaller type; verse quotations line by line.
- Chapter openings: "CHAPTER N", title, epigraphs.
- Greek, Latin, French, German, Italian, Spanish quotations: accents and Greek must survive.
- Bibliography: hanging entries by section. Index: page references to link to the 1930 page anchors.
- Italics (titles, foreign words, emphasis) from the slant of the scan.

## Steps

1. ScanRead.AI OCR from `build/ocr-pack/for-scanread.pdf` (267 upload pages; 12 non-book pages dropped).
2. Unpack to `original/Mysticism (1930) - OCR.md`.
3. Readings: Internet Archive OCR, Apple Vision; the DLI OCR as a third.
4. Build, proofread to zero, notes, italics, index links, bibliography.
5. Cover via Antigravity (`tools/make_cover.py`), approval, release.

## Footnotes (2026-12-22)

ScanRead.AI dropped the footnotes on many pages, as the first run had. `scripts/restore_notes.py` takes them from
the scan: the hOCR's small type marks the note area, Apple Vision gives the text and its layout, and the hOCR and
the Claremont scan settle disagreements. Every restored note was then checked by eye against crops of the scan,
and corrections are kept in `scripts/note_fixes.py` (the generated `proofreading/restored-notes.md` is not edited
by hand). Result: 670 notes on 250 pages.

Two audits over every page: `scripts/audit_note_coverage.py` (every scan line is in ScanRead's text or the
restored notes; three known exceptions) and `scripts/audit_note_numbers.py` (note numbers against the body's
reference marks; the remaining flags are ScanRead's own wrong or missing note numbers, kept in
`proofreading/notes-audit.txt`). Faults in ScanRead's own note text are in `proofreading/scanread-notes-issues.md`;
the build fixes them.

In the build: renumber ScanRead's notes by the page's reference marks, drop ScanRead's broken copies where the
issues list says so, join `+ ` continuations to the last note of the page before, and take pp. xi and xviii from
the DLI scan.

## Status (2026-12-23)

Built and proofread; ready for release 1.0.

- Text: the worklist (`find_ocr_errors.py`) has no disagreements; its other lists are checked
  (`proofreading/book-errors.md`). `find_dropped_text.py` found one lost sentence (p. 97, a note), restored.
- pp. xi and xviii: p. xi as read agrees word for word with the Methuen 1930 (DLI) text, so the DLI scan was not
  needed; p. xviii is the contents, which the edition rebuilds.
- Notes: 910, linked both ways. Index: 2,883 links. Bibliography: read from the line geometry
  (`read_bibliography.py`), Parts I–IV.
- Italics: from the slant of every word (`read_slant.py`, `find_italics.py`); all candidates checked by eye on the
  scan (`proofreading/italics.md`).
- Small print: the prose quotations are in the body type; only the synopses and verse are smaller
  (`proofreading/small-print.md`).
- Checks: `check_epub.py` clean, EPUBCheck 0 errors 0 warnings. PDF: 733 pages.
