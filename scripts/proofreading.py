"""Corrections to ScanRead.AI's text, checked against the scan: (scan page, OCR text, corrected text). The OCR text
must occur exactly once on that page. Used by scripts/text.py, which every other script reads the OCR through.

Markup in the corrected text: "$ ^{n} $" a note's reference mark; "\x0e" a line break (verse).
"""

PROOFREADING = [
    # p. 35: ScanRead lost the two lines of Dante and their mark
    (57, '$$ "" $$', "“. . . io vidi\x0eAmbo le corte del ciel manifeste.’ $ ^{2} $"),
    (109, "unto you.” $ ^{1} $", "unto you.” $ ^{2} $"),
    (158, 'amore langueo." $ ^{3} $', 'amore langueo." $ ^{2} $'),
    (169, "overtake the Sun.” $ ^{3} $", "overtake the Sun.” $ ^{2} $"),
    (193, "### “O, let me not exist! for Non-Existence Proclaims in organ tones, “To Him we shall return.””",
          "“O, let me not exist! for Non-Existence\x0eProclaims in organ tones, ‘To Him we shall return.’” $ ^{1} $"),
    (230, "Being of God.” 3 ", "Being of God.” $ ^{3} $ "),
    (230, "shall be saved.” 4\n", "shall be saved.” $ ^{4} $\n"),
    (245, "above all things.\n\nPain,", "above all things.’” $ ^{1} $\n\nPain,"),
    (258, "the Mountain.” $ ^{3} $", "the Mountain.” $ ^{2} $"),
    (258, "life translate.” 3\n", "life translate.” $ ^{3} $\n"),
    (273, 'ed arridi!" 3', 'ed arridi!" $ ^{3} $'),
    (309, "tanto superbe.” 1\n", "tanto superbe.” $ ^{1} $\n"),
    (333, "life of the All.” 3\n", "life of the All.” $ ^{3} $\n"),
    (352, "which he is.” “Te", "which he is.” $ ^{1} $ Te"),
    (353, "contemplative experience.¹", "contemplative experience.²"),
    (356, "division in man.” 2\n", "division in man.” $ ^{2} $\n"),
    (358, "had forsaken.” 1\n", "had forsaken.” $ ^{1} $\n"),
    (364, "grace confirmed?” 3 I", "grace confirmed?” $ ^{3} $ I"),
    (365, "never be broken.” 1\n", "never be broken.” $ ^{1} $\n"),
    (365, "endless joy.” 2\n", "endless joy.” $ ^{2} $\n"),
    (373, "great dark.’\n", "great dark.” $ ^{1} $\n"),
    (377, "when he wrote:—3\n", "when he wrote:— $ ^{3} $\n"),
    (379, "alone can give.” 3", "alone can give.” $ ^{3} $"),
    (386, "from the earth.\n", "from the earth. $ ^{3} $\n"),
    (403, "the soul:⁴", "the soul:¹"),
    (412, "life of grace?” 3\n", "life of grace?” $ ^{3} $\n"),
    (422, "been annihilated.’ As ", "been annihilated. $ ^{1} $ As "),
    (427, "Upper School.’”\n\ngo to an Upper Consul\n", "Upper School.’” $ ^{1} $\n"),   # a stray garbled line
    (428, "shall succeed.’”?", "shall succeed.’” $ ^{2} $"),
    (428, "of thy cross.’ Whe", "of thy cross. $ ^{1} $ Whe"),
    (434, 'voglie stesse,"\n', 'voglie stesse,” $ ^{2} $\n'),
    (438, "si poria.'\"\n", "si poria.’” $ ^{2} $\n"),
    (463, "lui si partiò.' \"\n", "lui si partiò.’” $ ^{1} $\n"),
    (50, "condition of unrest.” 3\n", "condition of unrest.” $ ^{3} $\n"),
    (232, "kingdom on earth.’”", "kingdom on earth.’"),
    (246, "delightsome.” $ ^{1} $", "delightsome.” $ ^{2} $"),
    (299, "instances of this:‡ but", "instances of this: $ ^{1} $ but"),
    (316, "none were forgotten!”’s I", "none were forgotten!” $ ^{5} $ I"),
    (348, "Adorable Artist.” 1\n", "Adorable Artist.” $ ^{1} $\n"),
    (350, "Freedom meet.” 1\n", "Freedom meet.” $ ^{1} $\n"),
    (368, "lovers lose themselves.” 1\n", "lovers lose themselves.” $ ^{1} $\n"),
    (363, "Angela of Foligno\n\nThus, in a striking passage of her revelations, Angela of Foligno", "Angela of Foligno"),
    (448, "writes, in one of 1 Jalalu 'd Din, \"The Festival of Spring\" (Hastie's translation, p. 10).",
          "writes, in one of"),      # note 1 is set into the text
    (199, "the  $ n $th degree", "the nth degree"),
    (231, "\n\n. \" 'I have never had ill luck.'", "\n\n\"'I have never had ill luck.'"),
    (232, "“ ‘Where is your kingdom?’\n\n“‘Where is your kingdom?’", "“ ‘Where is your kingdom?’"),     # doubled
    (232, "“‘What brought you to this perfection?’\n\n\" 'What brought you to this perfection?'",
          "“‘What brought you to this perfection?’"),
    (360, "\n\nddly enough, it is", "\n\nOddly enough, it is"),
    (370, "Not to see what appears to oneself.” $ ^{1} $", "Not to see what appears to oneself.” $ ^{2} $"),   # ² on the scan
    # words ScanRead misread, found where the Internet Archive's OCR and Apple Vision both read otherwise (worklist.md)
    (11, "a certain doubtless,", "a certain doubleness,"),
    (15, "contem-\n\nolatives", "contemplatives"),
    (39, "that of the determinants", "that of the determinists"),
    (40, "by the determinants", "by the determinists"),
    (41, "the determinants explain", "the determinists explain"),
    (49, "of the determinants", "of the determinists"),
    (189, "determinants", "determinists"),
    (79, "mysticism found its", "mysticism founds its"),
    (110, "nsecit", "nescit"),
    (127, "suprarrational", "suprarational"),
    (162, "caps. i. and v.", "caps. i. and x."),
    (216, "bidding open", "biding open"),
    (247, "leisureed", "leisured"),
    (266, "eye bath", "eye hath"),
    (291, "religious enthusiasm", "religious enthusiasms"),
    (295, "and encourages.", "and encouragements."),
    (357, "perce-\n\ntions", "perceptions"),
    (358, "parfitey", "parfitely"),
    (374, "broughttest", "broughtest"),
    (404, "Psychology of Religion” p. 41", "Psychology of Religion,” p. 24."),
    (408, "“Tnou hast", "“Thou hast"),
    (412, "forsakeness", "forsakenness"),
    (422, "even uniform thyself", "even unform thyself"),
    (453, "deep enthusiasm,", "deep enthusiasms,"),
    (461, "to insured,", "to inshed,"),
    (482, "Joachim found its", "Joachism found its"),
    (484, "inheritses", "inherits"),
    (492, "Whicheote", "Whichcote"),
    (472, "is come. From the deep", "is come. From the deeps"),
    (238, "misquoted epigrams", "misquoted of epigrams"),
    (229, "\n\n2d omne cosa", "\n\ned omne cosa"),
    # p. 124: ScanRead read the note's mark as "!", and lost it in the text
    (146, 'is in Jerusalem.”\n', 'is in Jerusalem.” $ ^{1} $\n'),
    (146, '! "De Itinerario', '1 "De Itinerario'),
    # p. 204: a garbled first copy of the note
    (226, '1 “Theologia Germanica”\n\n', ''),
    # page furniture and stray text ScanRead put into the text and notes, and two notes run together
    (121, "p. 140.  $ ^{2} $ Ennead vi. 9.", "p. 140."),
    (229, '\n\n"Theologia Germanica," cap. v.', '\n\n1 "Theologia Germanica," cap. v.'),
    (341, "\n\nSection, and humility.", ""),
    (407, "† Vie. can xviii.\n\n", ""),
    (407, "p. 233.\n\nCC\n\n", "p. 233.\n\n"),
    (429, "agitel”", "agite!”"),
    (472, "GG\n\n450", "450"),
    (110, "between a\n\n $ ^{1} $ They", "between a\n\n1 They"),     # note 1's number, not a mark
]

# Reference marks ScanRead left out that scripts/collect_notes.py can't place, read from the scan: (scan page, number,
# the text the mark follows, once on the page's text)
MARKS = [
    (34, 1, "metaphysical salvation"),
    (61, 3, "personal first-hand type."),
    (63, 1, "Eternal Life of God.”"),
    (82, 5, "trivial or morbid"),
    (83, 1, "could not support it.”"),
    (83, 3, "is then given to the soul."),
    (89, 1, "the real or transcendental world."),
    (94, 1, "higher branches of intoxication"),
    (108, 2, "for what is there to know."),
    (166, 1, "highest ornament or glory,"),
    (215, 1, "as “Cosmic Consciousness”"),
    (229, 1, "purest love and desire.”"),
    (229, 2, "not yet made one within.”"),
    (238, 1, "its beauty had a like effect.”"),
    (238, 2, "to recollect the Presence of God.”"),
    (238, 3, "who were “impediments.”"),
    (242, 1, "into the depths of the sea."),
    (244, 1, "give the light.\""),
    (244, 2, "hindrances and griefs.\""),
    (258, 1, "enhancement of consciousness:"),
    (271, 2, "nel mio core,\""),
    (273, 1, "than our highest”;"),
    (277, 2, "in the soul and the clod.”"),
    (277, 5, "his collected works,"),
    (283, 1, "sanctity of St. Francis.\""),
    (283, 2, "addressed to the Lord.”"),
    (284, 2, "the whole consciousness.”"),
    (286, 1, "sickerly he shall die.”"),
    (291, 5, "or previous knowledge."),
    (307, 1, "with it great blessings.”"),
    (309, 2, "Lord of all Majesty.\""),
    (333, 1, "the light of perception.\""),
    (333, 2, "its flowers and fruits."),
    (336, 2, "King of Kings is guest”:"),
    (328, 1, "yearning of soul.\""),
    (341, 1, "than when at work.”"),
    (353, 1, "not able to feed.”"),
    (356, 1, "understand Truth by Truth."),
    (361, 1, "were one therewith,”"),
    (362, 1, "the psychology of God.”"),
    (377, 1, "God only to take heed.”"),
    (386, 1, "Julian of Norwich"),
    (386, 2, "St. Francis of Assisi"),
    (390, 1, "up to the Third Heaven,"),
    (396, 1, "la qual non ha colore.”"),
    (396, 2, "recere en abondanza.”"),
    (399, 1, "see that I was being lifted up.”"),
    (418, 3, "selfhood except in God.”"),
    (422, 2, "and senseless.”"),
    (424, 2, "(Cant. iii. 4).”"),
    (441, 1, "rather than a Person"),
    (453, 1, "loves with His love.” . . ."),
    (457, 1, "ch' io godo.\""),
]

# Where the text ends and the notes begin, where collect_notes.py gets it wrong: (scan page, the start of the last
# paragraph of the text)
BODY = [
    (61, "We have seen that the mystical experience"),
    (63, "Over and over again—as Being and Becoming"),
    (229, "en spirito de libertate"),
    (231, "Op. cit., cap. xxii."),      # the source of the quotation, set under it
    (307, "(a) In the symbolic form"),
    (363, "Thus, in a striking passage"),
    (362, "e cede la memoria"),
    (396, "recere en abondanza"),
    (428, "Observe here, under"),
]

# Corrections to the notes collect_notes.py gathers: (scan page, note number, text). Text None takes the note out;
# a number not yet on the page adds the note.
NOTES = [
    (63, 1, "Op. cit., p. 387."),       # and a garbled copy of it
    (63, 2, None),
    (84, 1, "Boyce Gibson (“God with Us,” cap. iii.) has drawn a striking parallel between the ferment and “interior "
            "uproar” of adolescence and the profound disturbances which mark man’s entry into a conscious spiritual "
            "life. His remarks are even more applicable to the drastic rearrangement of personality which takes "
            "place in the case of the mystic, whose spiritual life is more intense than that of other men."),
    (110, 3, "P. 181."),
    # p. 97: ScanRead lost the note's last sentence, set as a paragraph of its own
    (119, 1, "“La gloria di colui che tutto move\x0eper l’universo penetra, e resplende\x0ein una parte più e meno "
             "altrove” (Par. i. 1–3).\x0eThe theological ground-plan of the Cantica is epitomized in this "
             "introductory verse."),
    (180, 2, "“Rituel de la Haute Magie,” p. 71."),
    (193, 1, "Quoted by R. A. Nicholson, “The Mystics of Islam,” p. 168."),
    (194, 1, "“Études sur le Mysticisme,” p. 235."),
    (229, 1, "“Theologia Germanica,” cap. v."),
    (281, 1, "“Letters of William Blake,” p. 111."),
    (281, 2, "Op. cit., p. 62."),
    (282, 6, "Ibid., cap. xxi."),
    (307, 3, '“For oft, when on my couch I lie\x0eIn vacant or in pensive mood,\x0eThey flash upon that inward eye\x0eWhich is the bliss of solitude:\x0eAnd then my heart with pleasure fills,\x0eAnd dances with the daffodils.”\x0eWordsworth, “The Daffodils.”'),     # a garbled copy of note 1 had come in as note 3
    (307, 4, None),
    (408, 2, "Leben, cap. xxii."),
    (413, 2, "“Noche Escura del Alma,” loc. cit."),
    (413, 3, "Instructive examples in De Caussade, op. cit., vol. ii., pp. 1–82."),
    # p. 412: ScanRead's unnumbered note 2 was taken for the end of a note of p. 411
    (434, 0, None),
    (434, 2, "Par. iii. 79. “Nay, it is essential to this blessed being, to hold ourselves within the Will Divine; "
             "that therewith our own wills be themselves made one.”"),
    (434, 3, "Loc. cit."),
    # p. 77: ScanRead's unnumbered note 1 was taken for the end of a note of p. 76
    (99, 0, None),
    (99, 1, 'I take from Hebert’s monograph “Le Divin” two examples of the analogy between mystical and musical emotion. First that of Gay, who had “the soul, the heart, and the head full of music, of another beauty than that which is formulated by sounds.” Next, that of Ruysbroeck, who, in a passage that might have been written by Keats, speaks of Contemplation and Love as “two heavenly pipes” which, blown upon by the Holy Spirit, play “ditties of no tone” (op. cit., p. 29).'),
    (99, 2, "Hugh of St. Victor, “Didascalicon de Studio Legendi.”"),
    (99, 3, "“Fioretti.” Delle Istimati. (Arnold’s translation.)"),
    (99, 4, 'Richard Rolle, “The Fire of Love” (Early English Text Society), bk. i. cap. xv. In this and subsequent quotations from Rolle’s Incendium Amoris I have usually adopted Misyn’s fifteenth-century translation; slightly modernizing the spelling, and, where necessary, correcting from the Latin his errors and obscurities.'),
]


# The index, as scripts/read_index.py reads it into proofreading/index.md, read against the scan where its three
# readings disagree or a line's level does not suit its text: (scan, the line as read, the line as printed, or None
# to drop it). "1|" before the new text sets the line's level (0 main entry, 1 sub-entry, 2 run over).
INDEX = [
    (531, "S€]., 273 seq., 332", "seq., 273 seq., 332"),
    (531, "*Attar, 131, 132, 226, 462", "‘Attar, 131, 132, 226, 462"),
    (531, "TOI, 192, 222, 234, 238, 258, 367,", "101, 192, 222, 234, 238, 258, 367,"),
    (531, "50.9", None),
    (531, "461,.470", "461, 470"),                                     # a printer's mark
    (533, "367, 309, 412, 415 seq., 418 seq.,", "367, 369, 412, 415 seq., 418 seq.,"),
    (533, "Per-", None),                                     # read out of order: it ends the line below
    (533, "Disintegrated Personality, see", "Disintegrated Personality, see Per-"),
    (534, "460, 467 p", "460, 467"),                         # specks
    (534, "Gardiner, Edmund, 59, 268, 294", "Gardner, Edmund, 59, 268, 294"),   # misprint: the notes' Gardner
    (535, "Hébert, M. 71 ;", "Hébert, M., 71"),
    (536, "ve—", "0|Love—"),
    (538, "341, 346, 423 h", "341, 346, 423"),
    (539, "in Dark Night, 385 seq.«", "in Dark Night, 385 seq."),
    (540, "Süfis, 63, 80, 83, 92, 96, 108, 127, 130,", "Sūfis, 63, 80, 83, 92, 96, 108, 127, 130,"),
    (540, "Thomas & Kempis, 19, 217, 278, 437,", "Thomas à Kempis, 19, 217, 278, 437,"),
    (541, "423 in", "423"),
    (534, "ae", "464"),
    (534, "as Being, 37 seq., 127, 249; 337s", "as Being, 37 seq., 127, 249, 337,"),
    (534, "immanent, 99 seq., 103, 128, 263,", "1|immanent, 99 seq., 103, 128, 263,"),   # set further in than its fellows
    (535, "LL", None),                                       # a printer's mark
    (535, "6", None),                                        # the end of "306", read twice
    (535, "303", "363"),
    (535, "642", "426"),
    (536, "Lucidity, Mystic, 58 seq., 1977, 238,", "Lucidity, Mystic, 58 seq., 177, 238,"),
    (536, "Macarius of Egypt, St.,", "Macarius of Egypt, St., 457"),
    (536, "Maeterlinck, Mee aoe", "Maeterlinck, M., 340"),
    (536, "69", "469"),
    (537, "I", None),                                        # "381" read twice
    (537, "6", None),
    (537, "393", "363"),
    (538, "Poiret; P1472", "Poiret, P., 472"),
    (538, "RAsr‘A, 85, 248, 462", "Rābi‘a, 85, 248, 462"),
    (538, "Pratt, J. B., 52, 138, 1775 209 nsegey", "Pratt, J. B., 52, 138, 177, 269 seq.,"),
    (538, "288", "2|288"),
    (539, "on contemplation, 117, seq.", "on contemplation, 117, 333, 345 seq."),
    (539, "on Birth of Son, Ha eae gene", "on Birth of Son, 119, 122"),
    (539, "conversion of, see etme", "conversion of, see Conversion"),
    (541, "sciousness x", "sciousness"),
    (541, "sense, 56 seq., 70 seq.", "sense, 56 seq., 70 seq.\n1|powers, 63\n1|life, 213"),    # lines the hOCR lost
]


# The bibliography, as scripts/read_bibliography.py reads it into proofreading/bibliography.md, read against the
# scan where the readings disagree: (scan, text in one entry of that page, what the page prints, or None to drop the
# entry). A misprint the edition corrects is marked so; the note on the text lists them.
BIBLIOGRAPHY = [
    (497, "Beate Angele", "Beatæ Angelæ"),
    (501, "sources, qt. lie ee aieh, ae yiat,", "sources, T. I. Paris, 1921."),
    (502, "Minor The Convivio of Dante. Translated by P. H. Wicksteed. (Temple works, Classics.)",
          "Minor works.|The Convivio of Dante. Translated by P. H. Wicksteed. (Temple Classics.)"),   # label|text
    (501, "Text. Lettere.", "Text.|Lettere."),                          # label|text
    (502, "Text & The Hell of Dante. Edited, with Translation and Notes, by A. J.",
          "Text & Trans.|The Hell of Dante. Edited, with Translation and Notes, by A. J. Butler. London, 1892."),
    (502, "Butler. London, 1892.", None),                                # read as an entry of its own
    (502, "Pevez,", "Perez,"),
    (505, "eo aeh P.", "Sabatier, P."),
    (507, "Brow.", "Brou."),
    (507, "See Part IT.)", "See Part II.)"),
    (508, "486 JALÁLU'DDĕN RŮMĖ", "JALÁLU’DDĪN RŪMĪ"),
    (508, "Jaldlu", "Jalálu"),
    (508, "Lawa’ih: a treatise on Sufiism.", "Lawā’ih: a treatise on Sùfiism."),
    (509, "ce tesa a Berrueta", "Dominiguez Berrueta"),
    (509, "The Ee eeion of Revelations", "The Revelation of Revelations"),
    (509, "The Tree of Faith, London", "The Tree of Faith. London"),
    (510, "tha Latin", "the Latin"),
    (510, "Text. | Opere.", "Text.|Opere."),
    (512, "1 orie lepon of roinus, a dis yonyde guigy.", None),          # show-through from the next page
    (512, "E�ited", "Edited"),
    (512, "Thcughts", "Thoughts"),                                       # misprint
    (514, "Louvian", "Louvain"),                                         # misprint
    (517, "De Montmorency. J. G.", "De Montmorency, J. G."),
    (519, "Otto. Rudolf.", "Otto, Rudolf."),
    (520, "ror11z.", "1911."),
    (521, "Cairi,", "Caird,"),
    (523, "SP aes with", "Republic, with"),
    (526, "IQII.", "1911."),
]
