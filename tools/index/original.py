"""Build the Hebrew and Greek texts of the Bible page (the format is described in README.md).
usage: python3 -I original.py      (about 10 s; run english.py before)
Reads dictionary.json (dictionary forms and meanings) and roman.json (transliterations). Writes ../../data/{heb.gz,grk.gz}, and beside this script:
  cache/translit.json     {number: transliteration of its dictionary form}
  corrections.json  [[verse, line of bsb_tables.tsv counted from 0 after the heading, number there, right number], ...]
  cache/newkeys.json      {number the source does not have (its own keys and corrected ones): [dictionary form, transliteration, meaning]}

Every correction to the source is a line of the tables below.
"""
import sys,os,re,csv,json,gzip,glob,struct,pickle,unicodedata,collections
HERE=os.path.dirname(os.path.abspath(__file__)); DATA=os.path.normpath(HERE+'/../../data'); csv.field_size_limit(10**9)

# ====================================================================== corrections
# [verse, form, wrong number, right number]  or  [verse, form, wrong number, new key, dictionary form, transliteration, meaning]
# verse "*" = wherever that form carries that number. Greek forms are compared with their accents (grave = acute, capitals ignored), Hebrew ones by their consonants;
# a form that begins with ^ is a pattern for the consonants.
# Right number "0" = no number; wrong number "" = the source has none.
FIX=[
 ['Job 9:32', 'יַחְדָּו', 'H935', 'H3162'],
 ['Jeremiah 5:13', 'וְהַדִּבֵּר', 'H1699', 'H1699b', 'דִּבֵּר', 'dibbêr', 'the word, God’s message'],
 ['Job 9:32', 'נָבוֹא', 'H3162', 'H935'],
 ['Jeremiah 41:17', 'כְּמוֹהֶם', 'H3644', 'H3643'],
 ['Hosea 8:12', 'לוֹ', 'H3789', '0'],
 ['Exodus 7:11', 'בְּלַהֲטֵיהֶם', 'H3814', 'H3858'],
 ['Psalm 21:2', 'תַּאֲוַת', 'H3966', 'H8378'],
 ['2 Kings 5:18', 'נא', 'H4494', 'H4994'],
 ['Genesis 40:13', 'כַּמִּשְׁפָּט', 'H4639', 'H4941'],
 ['Deuteronomy 17:9', 'הַמִּשְׁפָּט', 'H4639', 'H4941'],
 ['Job 13:18', 'מִשְׁפָּט', 'H4639', 'H4941'],
 ['Job 40:8', 'מִשְׁפָּטִי', 'H4639', 'H4941'],
 ['Psalm 119:84', 'מִשְׁפָּט', 'H4639', 'H4941'],
 ['Proverbs 13:23', 'מִשְׁפָּט', 'H4639', 'H4941'],
 ['Proverbs 16:8', 'מִשְׁפָּט', 'H4639', 'H4941'],
 ['Isaiah 34:5', 'לְמִשְׁפָּט', 'H4639', 'H4941'],
 ['Isaiah 50:8', 'מִשְׁפָּטִי', 'H4639', 'H4941'],
 ['Jeremiah 12:1', 'מִשְׁפָּטִים', 'H4639', 'H4941'],
 ['Jeremiah 22:13', 'מִשְׁפָּט', 'H4639', 'H4941'],
 ['1 Samuel 30:6', 'מָרָה', 'H4784', 'H4843'],
 ['1 Samuel 2:10', 'יֵחַתּוּ', 'H5181', 'H2865'],
 ['Isaiah 44:17', 'לוֹ', 'H5456', '0'],
 ['1 Chronicles 7:28', 'עַיָּה', 'H5804', 'H5804b', 'עַיָּה', 'ʿAyyāh', 'Ayyah, a town in Ephraim'],
 ['Isaiah 19:20', 'וָרָב', 'H7227', 'H7378'],
 ['1 Chronicles 4:12', 'רֵכָה', 'H7397', 'H7397b', 'רֵכָה', 'Rêḵāh', 'Recah, a place in Judah'],
 ['1 Samuel 22:15', 'לוֹ', 'H7592', '0'],
 ['1 Chronicles 18:10', 'לוֹ', 'H7592', '0'],
 ['Proverbs 23:24', 'בּוֹ', 'H8055', '0'],
 ['Psalm 89:28', 'לוֹ', 'H8104', '0'],
 ['Exodus 16:8', 'מַלִּינִם', 'H8519', 'H3885'],
 ['1 Samuel 25:3', 'כְלִבּוֹ', 'H3820', 'H3614', 'כָּלִבִּי', 'Kālibbî', 'Calebite, of the family of Caleb'],
 ['1 Samuel 18:9', 'עָוֹן', 'H5771', 'H5770', 'עָוַן', 'ʿāwan', 'to eye, to watch with jealousy'],
 ['Daniel 3:29', 'וּמִנִּי', '', 'H4481'],
 ['*', '^.', 'H3069', 'H3068'],
 ['*', '^ו?הנ.', 'H2005', 'H2009'],
 ['*', '^.*אנש', 'H376', 'H582'],
 ['Job 30:29', '^.*תנ', 'H8577', 'H8565'],
 ['Psalm 44:19', '^.*תנ', 'H8577', 'H8565'],
 ['Isaiah 13:22', '^.*תנ', 'H8577', 'H8565'],
 ['Isaiah 34:13', '^.*תנ', 'H8577', 'H8565'],
 ['Isaiah 35:7', '^.*תנ', 'H8577', 'H8565'],
 ['Isaiah 43:20', '^.*תנ', 'H8577', 'H8565'],
 ['Jeremiah 9:11', '^.*תנ', 'H8577', 'H8565'],
 ['Jeremiah 10:22', '^.*תנ', 'H8577', 'H8565'],
 ['Jeremiah 14:6', '^.*תנ', 'H8577', 'H8565'],
 ['Jeremiah 49:33', '^.*תנ', 'H8577', 'H8565'],
 ['Jeremiah 51:37', '^.*תנ', 'H8577', 'H8565'],
 ['Lamentations 4:3', '^.*תנ', 'H8577', 'H8565'],
 ['Micah 1:8', '^.*תנ', 'H8577', 'H8565'],
 ['Daniel 4:15', '^.*עשב', 'H6211', 'H6211b', 'עֲשַׂב', 'ʿăśaḇ', 'grass, plants'],
 ['Daniel 4:25', '^.*עשב', 'H6211', 'H6211b', 'עֲשַׂב', 'ʿăśaḇ', 'grass, plants'],
 ['Daniel 4:32', '^.*עשב', 'H6211', 'H6211b', 'עֲשַׂב', 'ʿăśaḇ', 'grass, plants'],
 ['Daniel 4:33', '^.*עשב', 'H6211', 'H6211b', 'עֲשַׂב', 'ʿăśaḇ', 'grass, plants'],
 ['Daniel 5:21', '^.*עשב', 'H6211', 'H6211b', 'עֲשַׂב', 'ʿăśaḇ', 'grass, plants'],
 ['Esther 3:12', 'סֹפְרֵי', 'H5613', 'H5608'],
 ['Esther 8:9', 'סֹפְרֵי', 'H5613', 'H5608'],
 ['Proverbs 23:3', 'תִּתְאָו', 'H8376', 'H183'],
 ['Proverbs 23:6', 'תִּתְאָו', 'H8376', 'H183'],
 ['Zephaniah 1:1', 'כּוּשִׁי', 'H3569', 'H3570'],
 ['Genesis 10:11', 'עִיר', 'H5893', 'H7344'],
 ['Genesis 18:3', 'אֲדֹנָי', 'H113', 'H136'],
 ['Joshua 3:11', 'אֲדוֹן', 'H136', 'H113'],
 ['Joshua 3:13', 'אֲדוֹן', 'H136', 'H113'],
 ['1 Chronicles 15:7', 'גֵּרְשׁוֹם', 'H1648', 'H1647'],
 ['*', 'לָהֵן', 'H2006', 'H3861'],
 ['1 Kings 20:40', 'וָהֵנָּה', 'H2007', 'H2008'],
 ['1 Kings 20:40', 'הֵנָּה', 'H2007', 'H2008'],
 ['Genesis 36:30', 'הַחֹרִי', 'H2753', 'H2752'],
 ['*', '^.', 'H2890', 'H2889'],
 ['*', '^.', 'H2941', 'H2942'],
 ['1 Samuel 9:1', 'יְמִינִי', 'H3227', 'H1145'],
 ['1 Samuel 9:4', 'יְמִינִי', 'H3227', 'H1145'],
 ['1 Samuel 22:7', 'יְמִינִי', 'H3227', 'H1145'],
 ['2 Samuel 20:1', 'יְמִינִי', 'H3228', 'H1145'],
 ['1 Chronicles 12:4', '^ו?יוחנן', 'H3076', 'H3110'],
 ['1 Chronicles 12:12', '^ו?יוחנן', 'H3076', 'H3110'],
 ['Nehemiah 12:39', 'הַיְשָׁנָה', 'H3466', 'H3465'],
 ['Ezekiel 9:11', 'לְבֻשׁ', 'H3830', 'H3847'],
 ['*', '^הלוי$', 'H3878', 'H3881'],
 ['Exodus 6:16', '^ל?לוי$', 'H3881', 'H3878'],
 ['Numbers 3:6', '^ל?לוי$', 'H3881', 'H3878'],
 ['Numbers 16:1', '^ל?לוי$', 'H3881', 'H3878'],
 ['Deuteronomy 10:9', '^ל?לוי$', 'H3881', 'H3878'],
 ['Deuteronomy 31:9', '^ל?לוי$', 'H3881', 'H3878'],
 ['Ezra 8:15', '^ל?לוי$', 'H3881', 'H3878'],
 ['Ezra 8:18', '^ל?לוי$', 'H3881', 'H3878'],
 ['Ezekiel 48:31', '^ל?לוי$', 'H3881', 'H3878'],
 ['Numbers 3:33', '^ל?מררי', 'H4848', 'H4847'],
 ['Numbers 3:35', '^ל?מררי', 'H4848', 'H4847'],
 ['Psalm 16:5', 'מְנָת', 'H4490', 'H4521'],
 ['Psalm 74:20', 'נְאוֹת', 'H5116', 'H4999'],
 ['Lamentations 2:2', 'נְאוֹת', 'H5116', 'H4999'],
 ['2 Chronicles 6:22', 'וְנָשָׁא', 'H5375', 'H5378'],
 ['Psalm 149:6', 'פִּיפִיּוֹת', 'H6366', 'H6374'],
 ['Isaiah 30:22', 'צֵא', 'H6627', 'H3318'],
 ['2 Chronicles 6:28', 'יָצַר', 'H6696', 'H6887'],
 ['Exodus 39:4', 'קִצְווֹתוֹ', 'H7098', 'H7117'],
 ['Job 30:18', 'בְּרָב', 'H7227', 'H7230'],
 ['Job 36:18', 'וְרָב', 'H7227', 'H7230'],
 ['*', '^ב?רמ?ו?ת$', 'H7418', 'H7433'],
 ['1 Samuel 30:27', 'בְּרָמוֹת', 'H7418', 'H7418'],
 ['Jeremiah 12:11', 'לִשְׁמָמָה', 'H8076', 'H8077'],
 ['*', 'ἴδε', 'G2400', 'G2396', 'ἴδε', 'ide', 'see! look!'],
 ['Acts 21:6', 'ἐνέβημεν', 'G305', 'G1684'],
 ['Luke 4:17', 'οὗ', 'G3739', 'G3757'],
 ['Luke 10:1', 'οὗ', 'G3739', 'G3757'],
 ['Luke 23:53', 'οὗ', 'G3739', 'G3757'],
 ['Romans 9:26', 'οὗ', 'G3739', 'G3757'],
 ['Acts 8:30', 'ἆρά', 'G686', 'G687'],
 ['John 8:6', 'κατέγραφεν', 'G1125', 'G1125b', 'καταγράφω', 'katagraphō', 'to write, to draw'],
 ['James 5:4', 'ἀφυστερημένος', 'G650', 'G650b', 'ἀφυστερέω', 'aphystereō', 'to withhold'],
 ['Luke 10:41', 'θορυβάζῃ', 'G2350', 'G2350b', 'θορυβάζω', 'thorybazō', 'to trouble, to upset'],
 ['Hebrews 5:4', 'καθώσπερ', 'G2531', 'G2531b', 'καθώσπερ', 'kathōsper', 'just as'],
 ['James 4:5', 'κατῴκισεν', 'G2730', 'G2730b', 'κατοικίζω', 'katoikizō', 'to cause to dwell'],
 ['Luke 3:26', 'Ἰωσὴχ', 'G2501', 'G2501b', 'Ἰωσήχ', 'Iōsēch', 'Josech, a man in the family line of Jesus'],
 ['John 10:40', 'πρῶτον', 'G4413', 'G4412'],
 ['John 12:16', 'πρῶτον', 'G4413', 'G4412'],
 ['John 19:39', 'πρῶτον', 'G4413', 'G4412'],
 ['Acts 19:39', 'περαιτέρω', 'G4008', 'G4008b', 'περαιτέρω', 'peraiterō', 'further, beyond'],
 ['Acts 21:28', 'πανταχῇ', 'G3837', 'G3837b', 'πανταχῇ', 'pantachē', 'everywhere'],
 ['James 4:9', 'μετατραπήτω', 'G3344', 'G3344b', 'μετατρέπω', 'metatrepō', 'to turn'],
 ['Matthew 24:45', 'οἰκετείας', 'G3610', 'G3610b', 'οἰκετεία', 'oiketeia', 'household servants'],
 ['Acts 7:12', 'σιτία', 'G4621', 'G4621b', 'σιτίον', 'sition', 'grain, food'],
 ['2 Corinthians 12:13', 'ἡσσώθητε', 'G2274', 'G2274b', 'ἡσσόομαι', 'hēssoomai', 'to be inferior'],
 ['*', 'ὠτάριον', 'G5621', 'G5621b', 'ὠτάριον', 'ōtarion', 'ear'],
 ['Matthew 13:48', 'ἄγγη', 'G30', 'G30b', 'ἄγγος', 'angos', 'container, vessel'],
 ['Mark 1:38', 'ἀλλαχοῦ', 'G237', 'G237b', 'ἀλλαχοῦ', 'allachou', 'elsewhere'],
 ['Revelation 18:13', 'ἄμωμον', 'G299', 'G299b', 'ἄμωμον', 'amōmon', 'amomum, a spice'],
 ['John 20:18', 'ἀγγέλλουσα', 'G518', 'G518b', 'ἀγγέλλω', 'angellō', 'to announce, to bring news'],
 ['Luke 24:49', 'ἐξαποστέλλω', 'G649', 'G1821'],
 ['Luke 22:55', 'Περιαψάντων', 'G681', 'G681b', 'περιάπτω', 'periaptō', 'to kindle'],
 ['Galatians 2:17', 'ἆρα', 'G686', 'G687'],
 ['*', 'ἄρα', 'G687', 'G686'],
 ['Luke 3:33', 'Ἀδμὶν', 'G689', 'G689b', 'Ἀδμίν', 'Admin', 'Admin, a man in the family line of Jesus'],
 ['Luke 3:33', 'Ἀρνὶ', 'G689', 'G689c', 'Ἀρνί', 'Arni', 'Arni, a man in the family line of Jesus'],
 ['Acts 21:6', 'ἀπησπασάμεθα', 'G782', 'G782b', 'ἀπασπάζομαι', 'apaspazomai', 'to say farewell'],
 ['Titus 2:7', 'ἀφθορίαν', 'G861', 'G861b', 'ἀφθορία', 'aphthoria', 'integrity'],
 ['2 Peter 2:17', 'ὁμίχλαι', 'G887', 'G887b', 'ὁμίχλη', 'homichlē', 'mist, fog'],
 ['Mark 1:16', 'ἀμφιβάλλοντας', 'G906', 'G906b', 'ἀμφιβάλλω', 'amphiballō', 'to cast a net'],
 ['Luke 18:25', 'βελόνης', 'G956', 'G956b', 'βελόνη', 'belonē', 'needle'],
 ['Luke 20:34', 'γαμίσκονται', 'G1061', 'G1061b', 'γαμίσκω', 'gamiskō', 'to give in marriage'],
 ['*', 'γενήματος', 'G1081', 'G1081b', 'γένημα', 'genēma', 'fruit, harvest'],
 ['2 Corinthians 9:10', 'γενήματα', 'G1081', 'G1081b', 'γένημα', 'genēma', 'fruit, harvest'],
 ['Hebrews 12:28', 'δέους', 'G1169', 'G1169b', 'δέος', 'deos', 'awe, reverence'],
 ['Luke 3:17', 'διακαθᾶραι', 'G1245', 'G1245b', 'διακαθαίρω', 'diakathairō', 'to clear out'],
 ['Revelation 21:21', 'διαυγής', 'G1306', 'G1306b', 'διαυγής', 'diaugēs', 'clear, transparent'],
 ['Acts 24:2', 'διορθωμάτων', 'G1357', 'G1357b', 'διόρθωμα', 'diorthōma', 'reform, improvement'],
 ['Revelation 9:16', 'δισμυριάδες', 'G1364', 'G1364b', 'δισμυριάς', 'dismyrias', 'double ten thousand'],
 ['Hebrews 3:9', 'δοκιμασίᾳ', 'G1382', 'G1382b', 'δοκιμασία', 'dokimasia', 'testing'],
 ['1 Corinthians 4:13', 'δυσφημούμενοι', 'G1426', 'G1426b', 'δυσφημέω', 'dysphēmeō', 'to slander'],
 ['1 Corinthians 10:28', 'ἱερόθυτόν', 'G1494', 'G1494b', 'ἱερόθυτος', 'hierothytos', 'offered in sacrifice'],
 ['Mark 10:50', 'ἀναπηδήσας', 'G1530', 'G1530b', 'ἀναπηδάω', 'anapēdaō', 'to jump up'],
 ['Acts 14:14', 'ἐξεπήδησαν', 'G1530', 'G1530c', 'ἐκπηδάω', 'ekpēdaō', 'to rush out'],
 ['Hebrews 11:15', 'ἐξέβησαν', 'G1545', 'G1545b', 'ἐκβαίνω', 'ekbainō', 'to leave, to go out'],
 ['2 Timothy 3:16', 'ἐλεγμόν', 'G1650', 'G1650b', 'ἐλεγμός', 'elegmos', 'reproof, conviction'],
 ['2 Peter 3:3', 'ἐμπαιγμονῇ', 'G1701', 'G1701b', 'ἐμπαιγμονή', 'empaigmonē', 'mockery, scoffing'],
 ['Acts 10:19', 'διενθυμουμένου', 'G1760', 'G1760b', 'διενθυμέομαι', 'dienthymeomai', 'to ponder'],
 ['Luke 21:35', 'ἐπεισελεύσεται', 'G1904', 'G1904b', 'ἐπεισέρχομαι', 'epeiserchomai', 'to come upon'],
 ['John 7:49', 'ἐπάρατοί', 'G1944', 'G1944b', 'ἐπάρατος', 'eparatos', 'accursed'],
 ['Acts 18:23', 'στηρίζων', 'G1991', 'G4741'],
 ['*', 'ἔλεγον', 'G2036', 'G3004'],
 ['*', 'ἔλεγεν', 'G2036', 'G3004'],
 ['*', 'ἐλέγετε', 'G2036', 'G3004'],
 ['*', 'εὐθύς', 'G2112', 'G2112b', 'εὐθύς', 'euthys', 'immediately, at once'],
 ['Acts 24:10', 'εὐθύμως', 'G2115', 'G2115b', 'εὐθύμως', 'euthymōs', 'cheerfully'],
 ['Mark 10:16', 'κατευλόγει', 'G2127', 'G2127b', 'κατευλογέω', 'kateulogeō', 'to bless'],
 ['1 Timothy 1:4', 'ἐκζητήσεις', 'G2214', 'G2214b', 'ἐκζήτησις', 'ekzētēsis', 'speculation'],
 ['Mark 12:17', 'ἐξεθαύμαζον', 'G2296', 'G2296b', 'ἐκθαυμάζω', 'ekthaumazō', 'to marvel greatly'],
 ['Luke 3:26', 'Ἰωδὰ', 'G2448', 'G2448b', 'Ἰωδά', 'Iōda', 'Joda, a man in the family line of Jesus'],
 ['Mark 14:40', 'καταβαρυνόμενοι', 'G2599', 'G2599b', 'καταβαρύνω', 'katabarynō', 'to weigh down'],
 ['Acts 25:15', 'καταδίκην', 'G2613', 'G2613b', 'καταδίκη', 'katadikē', 'condemnation, sentence'],
 ['Revelation 12:10', 'κατήγωρ', 'G2725', 'G2725b', 'κατήγωρ', 'katēgōr', 'accuser'],
 ['Acts 5:15', 'κλιναρίων', 'G2826', 'G2826b', 'κλινάριον', 'klinarion', 'cot, small bed'],
 ['Luke 13:8', 'κόπρια', 'G2874', 'G2874b', 'κόπριον', 'koprion', 'manure'],
 ['Matthew 27:6', 'κορβανᾶν', 'G2878', 'G2878b', 'κορβανᾶς', 'korbanas', 'temple treasury'],
 ['Matthew 6:18', 'κρυφαίῳ', 'G2927', 'G2927b', 'κρυφαῖος', 'kryphaios', 'hidden'],
 ['Revelation 18:21', 'μύλινον', 'G3458', 'G3458b', 'μύλινος', 'mylinos', 'of a mill'],
 ['1 Thessalonians 2:7', 'ἤπιοι', 'G3516', 'G2261'],
 ['Acts 4:11', 'οἰκοδόμων', 'G3618', 'G3618b', 'οἰκοδόμος', 'oikodomos', 'builder'],
 ['Matthew 17:20', 'ὀλιγοπιστίαν', 'G3640', 'G3640b', 'ὀλιγοπιστία', 'oligopistia', 'little faith'],
 ['2 Peter 2:18', 'ὀλίγως', 'G3641', 'G3641b', 'ὀλίγως', 'oligōs', 'barely'],
 ['2 Thessalonians 1:4', 'ἐνκαυχᾶσθαι', 'G2744', 'G2744b', 'ἐγκαυχάομαι', 'enkauchaomai', 'to boast of'],
 ['1 Thessalonians 5:27', 'Ἐνορκίζω', 'G3726', 'G3726b', 'ἐνορκίζω', 'enorkizō', 'to charge under oath'],
 ['John 8:10', 'οἱ', 'G3739', 'G3588'],
 ['Luke 6:3', 'ὁπότε', 'G3753', 'G3698', 'ὁπότε', 'hopote', 'when'],
 ['Luke 19:43', 'παρεμβαλοῦσιν', 'G3925', 'G3925b', 'παρεμβάλλω', 'paremballō', 'to set up against'],
 ['Romans 4:1', 'προπάτορα', 'G3962', 'G3962b', 'προπάτωρ', 'propatōr', 'forefather'],
 ['*', 'περισσοτέρως', 'G4057', 'G4056', 'περισσοτέρως', 'perissoterōs', 'more, all the more, especially'],
 ['Mark 14:31', 'ἐκπερισσῶς', 'G4057', 'G4057b', 'ἐκπερισσῶς', 'ekperissōs', 'insistently, emphatically'],
 ['Luke 6:49', 'συνέπεσεν', 'G4098', 'G4098b', 'συμπίπτω', 'sympiptō', 'to collapse'],
 ['*', 'ποτε', 'G4219', 'G4218'],
 ['Matthew 5:25', 'ποτέ', 'G4219', 'G4218'],
 ['*', 'ποῦ', 'G4225', 'G4226'],
 ['Hebrews 2:16', 'που', 'G4226', 'G4225'],
 ['John 9:8', 'προσαιτῶν', 'G4319', 'G4319b', 'προσαιτέω', 'prosaiteō', 'to beg'],
 ['Acts 5:36', 'προσεκλίθη', 'G4346', 'G4346b', 'προσκλίνω', 'prosklinō', 'to join, to side with'],
 ['Acts 11:26', 'πρώτως', 'G4413', 'G4413b', 'πρώτως', 'prōtōs', 'first'],
 ['Acts 20:4', 'Πύρρου', 'G4450', 'G4450b', 'Πύρρος', 'Pyrros', 'Pyrrhus, father of Sopater'],
 ['Matthew 13:25', 'ἐπέσπειρεν', 'G4687', 'G4687b', 'ἐπισπείρω', 'epispeirō', 'to sow on top'],
 ['Luke 1:36', 'συγγενίς', 'G4773', 'G4773b', 'συγγενίς', 'syngenis', 'female relative'],
 ['*', 'σύμφορον', 'G4851', 'G4851b', 'σύμφορος', 'symphoros', 'benefit'],
 ['Luke 24:33', 'ἠθροισμένους', 'G4867', 'G4867b', 'ἀθροίζω', 'athroizō', 'to gather'],
 ['Acts 24:9', 'Συνεπέθεντο', 'G4934', 'G4934b', 'συνεπιτίθημι', 'synepitithēmi', 'to join in attacking'],
 ['1 Peter 3:8', 'ταπεινόφρονες', 'G5012', 'G5012b', 'ταπεινόφρων', 'tapeinophrōn', 'humble-minded'],
 ['Mark 16:17', 'παρακολουθήσει', 'G5023', 'G3877'],
 ['Mark 4:22', 'τι', 'G5101', 'G5100'],
 ['Colossians 3:17', 'τι', 'G5101', 'G5100'],
 ['Acts 24:18', 'τινὲς', 'G5101', 'G5100'],
 ['1 Peter 5:8', 'τινα', 'G5101', 'G5100'],
 ['Luke 18:25', 'τρήματος', 'G5169', 'G5169b', 'τρῆμα', 'trēma', 'eye of a needle, hole'],
 ['1 Corinthians 10:11', 'τυπικῶς', 'G5179', 'G5179b', 'τυπικῶς', 'typikōs', 'as an example'],
 ['*', 'ὑπερεκπερισσοῦ', 'G5228', 'G5228b', 'ὑπερεκπερισσοῦ', 'hyperekperissou', 'far beyond, most earnestly'],
 ['*', 'ὑπερλίαν', 'G5228', 'G5228c', 'ὑπερλίαν', 'hyperlian', 'exceedingly, super-'],
 ['Romans 9:27', 'ὑπόλειμμα', 'G5275', 'G5275b', 'ὑπόλειμμα', 'hypoleimma', 'remnant'],
 ['Revelation 9:21', 'φαρμάκων', 'G5333', 'G5333b', 'φάρμακον', 'pharmakon', 'sorcery, magic potion'],
 ['1 Corinthians 9:9', 'κημώσεις', 'G5392', 'G5392b', 'κημόω', 'kēmoō', 'to muzzle'],
 ['Acts 2:13', 'διαχλευάζοντες', 'G5512', 'G5512b', 'διαχλευάζω', 'diachleuazō', 'to mock'],
]
# rows of the source that hold two words: [verse, form as printed there] -> [word, number], [word, number]
SPLIT={
 ('Mark 3:4','ἀγαθὸν¦ποιῆσαι'):[('ἀγαθὸν','G18'),('ποιῆσαι','G4160')],
 ('John 8:8','κάτω¦κύψας'):[('κάτω','G2736'),('κύψας','G2955')],
}
# two rows that are one word: (verse, first form as printed) -> [word, number]; the next row is dropped
MERGE={('Colossians 4:13','Ἱερα‿'):('Ἱεραπόλει','G2404')}
# dictionary form and meaning where the dictionary has none, or where a correction above changed what the number holds
NEW={'G2404':['Ἱεράπολις','Hierapolis, a city in Phrygia'],'H3858':['לַהַט','flame; secret arts'],'H7397':['רֵכָבִי','Rechabite, a descendant of Rechab'],
 'H3814':['לָאט','quietness, secrecy'],'G2878':['κορβᾶν','corban, a gift to God'],'G4450':['πυρρός','fiery red'],
 'H582':['אֱנוֹשׁ','man, mankind; its plural means “men” and serves as the plural of אִישׁ too'],'H2009':['הִנֵּה','behold, look, here is'],'H2005':['הֵן','behold, look; if'],
 'H8565':['תַּן','jackal'],'H8577':['תַּנִּין','sea monster, serpent, dragon'],'H6211':['עָשׁ','moth'],'H3861':['לָהֵן','but, except, unless; therefore'],
 'H530':['אֱמוּנָה','faithfulness, faith, truth'],'H5162':['נִחַם','to comfort, to relent, to repent'],'H7725':['שׁוּב','to return, to turn back, to repent'],'H6942':['קָדַשׁ','to be holy, to consecrate, to sanctify'],'H4899':['מָשִׁיחַ','anointed one, Messiah'],
 'H3227':['יְמִינִי','right, on the right; southern'],'H3228':['יְמִינִי','Jaminite, a descendant of Jamin'],'H2942':['טְעֵם','decree, order; report; tact'],
 'H7418':['רָמוֹת','Ramoth of the Negev, a town in the south'],'H7433':['רָמֹת','Ramoth, a city in Gilead'],'H1145':['בֶּן־יְמִינִי','Benjamite, a man of the tribe of Benjamin']}
# names of two words whose second word has another number in the source: it continues the word before it
JOIN={('Genesis 10:11','עיר')}
# written with a small comma so that it stays one word: the pronoun ὅστις, not the conjunction ὅτι
HOTI={'Mark 6:23','John 8:25','John 14:13','John 15:16','1 Corinthians 16:2'}
# paragraph mark ס that the source glued to the word, where no other spelling proves it
SAMEKH={('2 Samuel 23:36','מצבהס')}
# transliteration that no rule gives
SAY={'H3068':'Yahweh','H3389':'Yərūšālaim'}
# the number a curated English key opens (the word it is named after)
OPEN={}; JOINED=set()

# names that the source mostly parses as common nouns
NAMES=set('H206 H438 H439 H930 H1056 H1117 H1120 H1336 H1628 H2510 H3466 H3685 H3882 H4036 H4610 H4632 H4706 H4755 H4850 H4965 H5316 H5893 H6077 H6152 H6307 H6559 H6713 H6831 H7204 H7293 H7294 H7418 H7740 H7975 H8310'.split())

# ====================================================================== spelling
nfc=lambda s:unicodedata.normalize('NFC',s)
def strip_heb(s): return nfc(re.sub('[\u0591-\u05af\u05bd\u05bf\u05c0\u05c4-\u05c6\u200c-\u200f\u034f]','',s).replace('\u05ba','\u05b9').replace('\u05c7','\u05b8'))
bare=lambda s:''.join(c for c in s if 'א'<=c<='ת')
tone=lambda s:nfc(unicodedata.normalize('NFD',s.lower()).replace('\u0300','\u0301'))
def fold(s,g): return bare(s) if not g else ''.join(c for c in unicodedata.normalize('NFD',s.lower()) if c.isalpha()).replace('ς','σ')

# ====================================================================== romanising: Greek
GL=dict(zip('αβγδεζηθικλμνξοπρσςτυφχψω',['a','b','g','d','e','z','ē','th','i','k','l','m','n','x','o','p','r','s','s','t','y','ph','ch','ps','ō']))
def roman_g(w):
    cl=[]
    for c in unicodedata.normalize('NFD',w):
        if unicodedata.combining(c): cl[-1][1]+=c
        else: cl.append([c,''])
    out='';up=False
    for i,(c,m) in enumerate(cl):
        l=c.lower(); r=GL.get(l,' ' if c==' ' else ''); p=cl[i-1][0].lower() if i else ''; first=i==0 or cl[i-1][0]==' '
        if l=='υ' and (p and p in 'αεοηω' or p=='ι' and '\u0308' in m or i+1<len(cl) and cl[i+1][0]=='ι'): r='u'      # the source writes Mōusēs, praus, ischui
        if l=='γ' and i+1<len(cl) and cl[i+1][0] in 'γκξχ': r='n'
        if l=='ρ' and '\u0314' in m: r='rh'
        elif '\u0314' in m:
            if first: r='h'+r
            else: r='\x00'+r          # rough breathing on the second vowel of a diphthong
        if first: up=c.isupper()
        if r.startswith('\x00'):
            j=max(out.rfind(' '),-1)+1; out=out[:j]+'h'+out[j].lower()+out[j+1:]; r=r[1:]; 
            if up: out=out[:j]+'H'+out[j+1:]
        elif first and up: r=r[:1].upper()+r[1:]
        out+=r
    return out

# ====================================================================== romanising: Hebrew, in the source's manner
CON=dict(zip('אבגדהוזחטיךכלםמןנסעףפץצקרשת',['ʾ','ḇ','ḡ','ḏ','h','w','z','ḥ','ṭ','y','ḵ','ḵ','l','m','m','n','n','s','ʿ','p̄','p̄','ṣ','ṣ','q','r','š','ṯ']))
HARD=dict(zip('בגדךכףפת','bgdkkppt'))
VOW={'\u05b0':'ə','\u05b1':'ĕ','\u05b2':'ă','\u05b3':'o','\u05b4':'i','\u05b5':'ê','\u05b6':'e','\u05b7':'a','\u05b8':'ā','\u05b9':'ō','\u05bb':'u'}
LONG={'ā','ê','ō','ōw','ū','î'}
def roman_h1(w):
    cl=[]
    for c in unicodedata.normalize('NFD',w):
        if 'א'<=c<='ת': cl.append([c,set(),''])
        elif cl:
            if c=='\u05bc': cl[-1][1].add('d')
            elif c=='\u05c2': cl[-1][1].add('s')
            elif c=='\u05c1': cl[-1][1].add('S')
            elif c in VOW: cl[-1][2]+=c
    # vowel letters
    L=[];i=0
    for i,(c,m,v) in enumerate(cl):
        prev=L[-1] if L else None; last=i==len(cl)-1; nxt=cl[i+1] if not last else None
        vs=[VOW[x] for x in v]
        if c=='ו' and 'd' in m and not v and (prev is None or not prev['v']):
            if prev is None: L.append(dict(c='',v='ū',f=0,k='')) ; continue
            prev['v']='ū'; continue
        if c=='ו' and v=='\u05b9' and 'd' not in m and prev and not prev['v']: prev['v']='ōw'; continue
        if c=='ו' and not v and 'd' not in m and prev and prev['v']=='ō' : prev['v']='ōw'; continue
        if c=='י' and not v and 'd' not in m and prev:
            if prev['v']=='i': prev['v']='î'; continue
            if prev['v'] in('ê','e'): continue
            if prev['v']=='ā' and nxt and nxt[0]=='ו' and 'd' not in nxt[1] and not nxt[2] and i+1==len(cl)-1: continue
        if c=='א' and not v and prev and not(nxt and nxt[0]=='ו' and (nxt[2]=='\u05b9' or 'd' in nxt[1] and not nxt[2])): continue
        x=CON[c]; hard='d' in m and c in HARD
        if hard: x=HARD[c]
        if c=='ש' and 's' in m: x='ś'
        if c=='ש' and not m&{'s','S'} and prev and prev['c']=='ש' : continue     # Issachar
        dbl='d' in m and c not in 'אהחער' and prev is not None and prev['v'] and prev['v'] not in('ə','ĕ','ă')
        vv=vs[0] if vs else ''
        if len(vs)==2 and set(vs)=={'i','a'} : vv='ai'
        if len(vs)==2 and set(vs)=={'i','ā'} : vv='āi'
        if last and v=='\u05b7' and prev and prev['v'] and (c in 'חע' or (c=='ה' and 'd' in m)): L.append(dict(c=c,v='',f=0,k='a'+x)); continue
        if last and vv=='ə': dbl=False
        if c=='י' and dbl and prev['v']=='i': prev['v']='î'; dbl=False      # the source writes ṣîyōwn
        L.append(dict(c=c,v=vv,f=dbl,k=x))
    # shewa: spoken or not
    out=''
    for i,t in enumerate(L):
        v=t['v']
        if v=='ə':
            p=L[i-1] if i else None; n=L[i+1] if i+1<len(L) else None
            if i==0 or t['f']: pass
            elif n is None: v=''
            elif p['v']=='' : v='ə'
            elif p['v'] in LONG: v='ə'
            elif n['k']==t['k'] and not n['f']: v='ə'
            else: v=''; t['v']=''
        out+=(t['k']*2 if t['f'] else t['k'])+v
    return out
def roman_h(w,name=False):
    p=[roman_h1(x) for x in re.split('[ ־]',w) if x]; s=('-' if '־' in w else ' ').join(p)
    return cap(s) if name else s
def cap(s): return re.sub(r'(^|[ -])([ʾʿ]?)(\w)',lambda m:m[1]+m[2]+m[3].upper(),s)
def soft(s):   # what two transliterations must share to be the same form
    return re.sub('[əăĕŏ]|\u0306|[-]','',nfc(s.lower())).replace('ā','a').replace('ō','o').replace('o','a').replace(' ','')
def clean_tr(s):   # the source's own column
    if re.search('[åɛʾʿīē]',s): return ''
    return s.replace('·','').replace('’','ʾ').replace('‘','ʿ').strip(' -')

# ====================================================================== reading the sources
def main(B):
    J=json.load(open(B+'/data.json',encoding='utf8')); OT=J['otVerses']; vix={}
    for b in J['books']:
        for c,n in enumerate(b['c']):
            for v in range(n): vix[f"{b['r']} {c+1}:{v+1}"]=len(vix)
    N=len(vix); assert N==31102
    W=json.loads(gzip.open(B+'/words.gz').read()); eng=gzip.open(B+'/orig.gz').read()
    A=pickle.load(open(HERE+'/cache/align.pkl','rb'))
    rows=[];al=[];vid=None      # al[i] = row of the table behind row i of the alignment
    with open(HERE+'/sources/bsb_tables.tsv',encoding='utf-8-sig',newline='') as f:
        r=csv.reader(f,delimiter='\t',quoting=csv.QUOTE_NONE); next(r)
        for line,row in enumerate(r):
            if len(row)<19: continue
            if row[12].strip(): vid=vix[row[12].strip()]
            s=('H'+row[10].strip()) if row[10].strip() else ('G'+row[11].strip() if row[11].strip() else ''); w=row[5].strip()
            if s or row[18].strip(): al.append((len(rows) if w else -1,s,row[18].strip()))
            if not w: continue
            g=row[4]=='Greek'; rows.append(dict(l=line,o=float(row[1] if g else row[0]),v=vid,w=w,g=g,a=row[4]=='Aramaic',s=s,p=row[8].strip(),t=row[7].strip(),e=row[18].strip()))
    assert len(al)==len(A['rows']) and all(x[1]==y[0] and x[2]==y[4] for x,y in zip(al,A['rows'])),'the alignment cache does not fit the table'
    att=collections.defaultdict(set)
    for r in rows:
        if not r['g']: att[r['s']].add(bare(re.split('׃| ',r['w'])[0]))
    names=list(vix); fixes=collections.defaultdict(list); wide=collections.defaultdict(list); lexnew=dict(NEW); used=collections.Counter(); changed=[]
    for f in FIX:
        if f[1][0]=='^': wide[f[2]].append(f)
        else: fixes[(f[2],tone(f[1]) if f[2][:1]=='G' else bare(f[1]))].append(f)
        if len(f)>4: lexnew[f[3]]=[f[4],f[6],f[5]]
    # ---------- each row: its words as [text, number]
    for r in rows:
        w=r['w']; at=names[r['v']]
        if r['g']:
            if (at,w) in SPLIT: r['x']=[(nfc(a),b) for a,b in SPLIT[(at,w)]]; continue
            if (at,w) in MERGE: r['x']=[MERGE[(at,w)]]; r['eat']=1; continue
            if at in HOTI and '¦' in w: r['x']=[(nfc(w.replace('¦',',')),'G3748')]; continue
            if '¦' in w: a,b=w.split('¦'); w=a+b.lower()
            w=nfc(re.sub('[‿\\s]','',w).replace('\u1fbd','’'))
        else:
            w=w.split('׃')[0]+('־' if re.search('־׃',w) else '') if '׃' in w else re.sub(' פ$','',w)
            w=strip_heb(w); b=bare(w)
            if b[-1]=='ס' and '׃' not in r['w'] and not w.endswith('־') and (b[:-1] in att[r['s']] and len(b)>2 or b[-2:-1] in tuple('םןץףך') or (at,b) in SAMEKH): w=w[:w.rindex('ס')]
            w=w.replace('־־','־')
        n=r['s']
        for f in fixes.get((n,tone(w) if r['g'] else bare(w)),[])+[f for f in wide.get(n,()) if re.search(f[1],bare(w))]:
            if f[0] in('*',at): n='' if f[3]=='0' else f[3]; used[tuple(f[:4])]+=1; break
        assert w and not re.search(r'[\s׃׀]',w) and re.fullmatch('[^־]+־?',w),(at,r['w'],w); r['x']=[(w,n)]
    for r in rows:
        k=r['x'][0][1]
        if r['s'] not in [x[1] for x in r['x']]: changed.append([names[r['v']],r['l'],r['s'],k])
    for f in FIX:
        if not used[tuple(f[:4])]: print('  correction fits nothing:',f)
    # ---------- dictionary forms, meanings and transliterations
    dic=json.load(open(HERE+'/dictionary.json',encoding='utf8')); roman=json.load(open(HERE+'/roman.json',encoding='utf8'))
    trs={}; res=[]
    # ---------- English: which families each row became
    fam=W['fam']; form={}
    for i,f in enumerate(fam):
        for x in f['f']: form[x]=i
    sys.path.insert(0,HERE)
    import grammar
    def look(raw):
        s=grammar.stem(raw)
        for c in(s,s.lower(),s[0].upper()+s[1:].lower()):
            if c in form: return form[c]
        return -1
    over={(W['over'][i],W['over'][i+1]):W['over'][i+2] for i in range(0,len(W['over']),3)}; became=collections.defaultdict(set); runs=collections.defaultdict(list); group=collections.defaultdict(collections.Counter); outside={}; moved=collections.Counter(); p=0
    for v,toks in enumerate(A['A']):
        i=0; before=None      # before: the row and the family of the word just before this one
        for w,_,k in toks:
            last,before=before,None
            for q in ([w] if '-' not in w or look(w)>=0 else w.split('-')):
                f=over.get((v,i),look(q)); i+=1
                if f<0: continue
                g=eng[p]; p+=1
                if k<0 or al[k][0]<0: continue
                if k not in outside: outside[k]=set(re.findall(r"[^\W_]+(?:[’'-][^\W_]+)*",re.sub(r'\[[^\]]*\]',' ',al[k][2]).lower().replace("'",'’')))
                if '[' in al[k][2] and not {w.lower(),q.lower()}&outside[k]: continue                 # the translators supplied it
                key=fam[f]['g'][g][0] if g!=255 else ''; cur=W['lex'].get(key) and not re.match(r'[HG]\d',key)
                if g==255 and not any(not re.match(r'[HG]\d',x[0]) for x in fam[f]['g']): continue     # a false match the English index took out
                if g!=255 and not cur and key!=al[k][1]: moved[(f,key)]+=1; continue                   # it was given to another word
                if cur: group[key][al[k][1]]+=1
                x=al[k][0]; became[x].add(f)
                if last and last[0]==x and last[1]!=f and re.search(r'(?<!\w)'+re.escape(last[2]+' '+q)+r'(?!\w)',al[k][2],re.I): runs[x][-1][0].append(f); runs[x][-1][1]+=' '+q
                else: runs[x].append([[f],q])
                before=(x,f,q)
    assert p==len(eng),('orig.gz does not fit words.gz',p,len(eng))
    OPEN.update({c:min(L,key=lambda k:(-L[k],k)) for c,L in group.items()})      # for every hand-made group of the English index: its most frequent word
    JOINED.update((vix[a],b) for a,b in JOIN)
    for g,name in((False,'heb'),(True,'grk')): res.append(one(g,name,B,rows,OT,N,dic,roman,trs,lexnew,became,moved,fam,W,runs))
    json.dump(dict(sorted(trs.items(),key=lambda t:(t[0][0],int(re.sub(r'\D','',t[0])),t[0]))),open(HERE+'/cache/translit.json','w',encoding='utf8'),ensure_ascii=False,indent=0)
    open(HERE+'/corrections.json','w',encoding='utf8').write('[\n'+',\n'.join(json.dumps(x,ensure_ascii=False) for x in changed)+'\n]\n')
    lx={x[0]:x for q in res for x in q['lex']}; nk={k:lx[k][1:4] for k in sorted({c[3] for c in changed if c[3]}) if k[-1] in 'bc' or k not in W['lex']}
    json.dump(nk,open(HERE+'/cache/newkeys.json','w',encoding='utf8'),ensure_ascii=False,indent=0)
    print('translit.json',len(trs),'| corrections.json',len(changed),'rows | newkeys.json',len(nk))
    return rows,res

FUNC_H={'Prep','Conj','Pro','DirObjM','Interrog','Art','Pr','Pd','Interjection','Pg'}
FUNC_G={'Art','Conj','PPro','Prep','DPro','RelPro','IPro','RefPro','RecPro','Prtcl','IntPrtcl','I'}
SUFF=re.compile(r'^([123][mfc]?[spd]e?2?(, ?Pn)?|Pn|)$')
def core(p,g):
    """part of speech of the word itself, without its prefixes and suffixes"""
    if g: return p.split('-')[0]
    P=[x for x in (y.strip() for y in p.split('|')) if not SUFF.match(x)]
    return re.split('[-,]',P[-1])[0] if P else ''

def isupper(q,fam,t): return any(fam[f].get('p') for f in t)
def phrases(L,en,n):
    """renderings of several English words, such as “loving devotion”: [[text, places, [families]] …], each place in one of them only"""
    out=[]
    for t,c in sorted(L.items(),key=lambda x:(-sum(x[1].values()),x[0])):
        m=sum(c.values())
        if m<3 or m*20<n: break
        out.append([min(c,key=lambda q:(-c[q],q)),m,sorted(t,key=lambda f:(-en[f],f))])
        if len(out)==4: break
    return out
def one(g,name,B,rows,OT,N,dic,roman,trs,lexnew,became,moved,fam,W,runs):
    a0,b0=(OT,N) if g else (0,OT); lines=[[] for _ in range(N)]; L=sorted([(r['o'],i) for i,r in enumerate(rows) if r['g']==g]); eat=False
    for _,i in L:
        if eat: eat=False; continue
        r=rows[i]; assert a0<=r['v']<b0; eat='eat' in r
        for w,n in r['x']: lines[r['v']].append((w,n,i))
    n=collections.Counter(); spell=collections.defaultdict(collections.Counter); pos=collections.defaultdict(collections.Counter); aram=collections.Counter(); prop=collections.Counter(); en=collections.defaultdict(collections.Counter); eng=collections.defaultdict(collections.Counter); two=collections.defaultdict(lambda:collections.defaultdict(collections.Counter))
    for l in lines:
        for w,k,i in l:
            if not k: continue
            r=rows[i]; n[k]+=1; spell[k][(w.rstrip('־'),r['t'],r['p'])]+=1; pos[k][core(r['p'],g)]+=1; aram[k]+=r['a']; prop[k]+='N-proper' in r['p']
            for f in became.get(i,()): en[k][f]+=1
            for t,q in {tuple(sorted(set(t))):q for t,q in runs.get(i,()) if len(set(t))>1}.items(): two[k][t][q if isupper(q,fam,t) else q.lower()]+=1
            e=re.sub(r'\[[^\]]*\]|\{[^}]*\}','',r['e']).strip(' -.,;:!?“”‘’').lower()
            if e and e not in('. . .','vvv'): eng[k][e]+=1
    for (f,k),c in moved.items():
        if k in n: en[k][f]+=c
    keys=sorted(n,key=lambda k:(-n[k],k[0],int(re.sub(r'\D','',k)),k)); lex=[]; miss=[];missT=[];differ=[]
    for k in keys:
        top=sorted(spell[k].items(),key=lambda t:(-t[1],t[0]))
        if k in lexnew: word,mean=lexnew[k][:2]
        elif k in dic: word,mean=dic[k]
        else:
            miss.append(k); word=top[0][0][0]; mean=(eng[k].most_common(1) or [['',0]])[0][0]
        word=nfc(word.strip()) if g else strip_heb(word.strip()); mean=re.sub(r"(^|[ (])'",r'\1‘',mean.lstrip('~ ').strip()).replace("'",'’')
        ph=pos[k].most_common(1)[0][0]; isname=k in NAMES or (word[0].isupper() if g else prop[k]*2>n[k] or prop[k]>0 and bool(re.search('[ ־]',word)))
        adv=ph=='Adv' and sum(en[k].values())<.2*n[k]
        kind='n' if isname else 'f' if ph in(FUNC_G if g else FUNC_H) or adv else ''
        if aram[k]*2>n[k]: kind+='a'
        d=roman_g(word) if g else roman_h(word,isname); h=roman.get(k) or ''; t=d
        if not h: missT.append(k)
        if k in lexnew and len(lexnew[k])>2:
            t=lexnew[k][2]; assert soft(t)==soft(cap(d) if isname else d),(k,word,t,d)
        elif k in SAY: t=SAY[k]
        elif not g:
            own=[clean_tr(tr) for (w,tr,p),c in top if w==word]; own=[cap(x) if isname else x for x in own if x]
            for x in [h]+own:
                if x and soft(x)==soft(d) and len(x.split())==len(d.split()): t=x[0].lower()+x[1:] if not isname and x[0]!=x[0].lower() else x; break
            t=cap(t) if isname else t.lower()
        if h and soft(h)!=soft(t): differ.append((k,word,h,t))
        t=nfc(t); trs[k]=t; best=sorted(en[k].items(),key=lambda x:(-x[1],x[0])); lex.append([k,word,t,mean,kind,[[f,c] for f,c in best]]+([ph2] if (ph2:=phrases(two[k],en[k],n[k])) else []))
    ix={k:i+1 for i,k in enumerate(keys)}; ids=[];text=[];join=[]
    # ---------- names of several words (Bethel, Beersheba) count once: positions of the words that only continue one
    pieces={k:[fold(x,g) for x in re.split('[ ־]',lex[ix[k]-1][1])] for k in keys}
    for l in lines[a0:b0]:
        s=''
        for j,(w,k,i) in enumerate(l):
            if j==len(l)-1: w=w.rstrip('־')
            s+=('' if not s or s[-1]=='־' else ' ')+w
            ids.append(ix.get(k,0))
        text.append(s)
        j=0; base=len(ids)-len(l)
        while j<len(l):
            k=l[j][1]; m=len(pieces.get(k,[1])); q=j+1
            if k and m>1:
                while q<len(l) and q-j<m and l[q][1]==k and [fold(x[0],g) for x in l[j:q]].count(fold(l[q][0],g))<max(1,pieces[k].count(fold(l[q][0],g))): join.append(base+q); q+=1
            if k and m==1:      # a name of one word that the source prints in two parts, such as Chedorlaomer in Genesis 14:17
                one=bare(lex[ix[k]-1][1])
                if q<len(l) and l[q][1]==k and not g and one in bare(l[j][0])+bare(l[q][0]) and one not in bare(l[j][0]) and one not in bare(l[q][0]) and len(bare(l[q][0]))<len(one): join.append(base+q); q+=1
            j=q
        for j,(w,k,i) in enumerate(l):
            if (rows[i]['v'],bare(w)) in JOINED: join.append(base+j)
        join.sort()
    A=[v for v,l in enumerate(lines) if l and all(rows[i]['a'] for *_,i in l)]; part=[v for v,l in enumerate(lines) if v not in set(A) and any(rows[i]['a'] for *_,i in l)]; runsA=[]
    for v in A:
        if runsA and sum(runsA[-1])==v: runsA[-1][1]+=1
        else: runsA.append([v,1])
    op={c:k for c,k in OPEN.items() if k in ix}
    js=json.dumps(dict(first=a0,n=b0-a0,lex=lex,open=op,join=[b-a for a,b in zip([0]+join,join)],**({} if g else dict(aram=runsA,part=part))),ensure_ascii=False,separators=(',',':')).encode()
    tx='\n'.join(text).encode(); pad=lambda b:b+b'\0'*(-len(b)%4)
    assert len(ids)==sum(len(re.findall('[^ ־]+־?',s)) for s in text) and len(text)==b0-a0 and len(lex)<65535
    blob=struct.pack('<I',len(js))+pad(js)+struct.pack('<I',len(tx))+pad(tx)+struct.pack(f'<{len(ids)}H',*ids)
    z=gzip.compress(blob,9,mtime=0); open(f'{B}/{name}.gz','wb').write(z)
    print(f"{name}.gz {len(z):,} bytes | {len(text):,} verses, {len(ids):,} words, {ids.count(0):,} without a number, {len(lex):,} numbers, {len(join):,} words continue a name | dictionary form missing: {len(miss)} {miss[:12]} | no roman transliteration: {len(missT)} | transliteration taken from the word instead of the roman's: {len(differ)}")
    return dict(lex=lex,ids=ids,text=text,spell=spell,differ=differ,miss=miss,missT=missT,join=join,lines=lines)
if __name__=='__main__': main(DATA)
