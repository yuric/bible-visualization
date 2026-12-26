"""Ellen G. White's books from the Christian Classics Ethereal Library (ThML).   python3 thml.py [--check] [ID …]
A file is read as a stream of page marks, headings, paragraphs and block quotations. What the web edition typed wrongly is mended in the tables below, one line for each
place with its reason, so that every change can be reviewed; a line that does not fit exactly once stops the run.

What was compared: the text of ccel.org follows a later standard printing. It was laid word by word beside scans from archive.org: Steps to Christ, 1898 and three copies of the
printing copyrighted in 1908; The Desire of Ages, two copies of 1898 and one of 1900; The Acts of the Apostles, three copies of 1911; Prophets and Kings, one copy of 1917 (then named
The Captivity and Restoration of Israel) with a printing of 1947 from the same plates to clear up what the scan has blurred. Words, figures and references are now those of the early
printing (table EARLY, NOTES); spelling, hyphens, capitals, points and the way references are written, in the line and not at the foot of the page, are still those of ccel.org.
The comparison is with the machine-read text of the scans; page pictures were looked at only where that left a doubt."""
import re,sys,html
from common import *
CCEL='https://www.ccel.org/ccel/white/'
BOOK_LIST=dict(
 SC=('steps',dict(title='Steps to Christ',short='Steps to Christ',year=1892,edition='1908',pages='now',source=CCEL+'steps.html'),13),
 DA=('desire',dict(title='The Desire of Ages',short='Desire of Ages',year=1898,edition='1898',source=CCEL+'desire.html'),87),
 AA=('acts',dict(title='The Acts of the Apostles',short='Acts of the Apostles',year=1911,edition='1911',source=CCEL+'acts.html'),58),
 PK=('prophets',dict(title='Prophets and Kings',short='Prophets and Kings',year=1917,edition='1917',source=CCEL+'prophets.html'),60))
# page marks typed wrongly, in the file itself: (id, old, new, reason)
SOURCE=dict(
 DA=[('<pb n="2" id="xii-Page_2" />','<pb n="92" id="xii-Page_2" />','follows 91; 93 to 96 are leaves of pictures, 97 comes next'),
     ('<pb n="8" id="xiii-Page_8" />','<pb n="98" id="xiii-Page_8" />','between 97 and 99')],
 PK=[('<pb n="683" id="xi.i-Page_683_1" />','<pb n="684" id="xi.i-Page_683_1" />','a second 683, one page before 685')])
# typing slips of the web edition: (as typed, as it must be, reason). “\j” joins a paragraph to the one before it, “\p523 ” begins a new one there, on that page.
# “scan 1917 p. 30”: so reads the printed book, looked at in a scan of a printing of that year (archive.org); pages are those of our edition
MENDS=dict(
 SC=[
  ('invites,”Come unto Me','invites, “Come unto Me','quotation mark'),
  ('received Him—”Lo','received Him—“Lo','quotation mark'),
  ('of the New,—”They','of the New,—“They','quotation mark'),
  ('Psalm 139: 23','Psalm 139:23','space too many'),
  ('Acts 26: 10','Acts 26:10','space too many'),
  ('John 17:15, 16:33','John 17:15; 16:33','another chapter'),
  ('Unceasing prayer is the unbroken','\jUnceasing prayer is the unbroken','one paragraph in all four scans (1898–1913), broken in two here'),
 ],
 DA=[
  ('Luke 18:32–34','Luke 18:31–34','the passage begins at 31; so the file’s own tag'),
  ('Luke 22:29–53','Luke 22:39–53','Gethsemane begins at 39; so the file’s own tag'),
  ('John 201–18','John 20:1–18','colon lost'),
  ('John 13:31–;','John 13:31–38;','end lost; so the file’s own tag'),
  ('And Jesus being full of the Holy Ghost returned','“And Jesus being full of the Holy Ghost returned','the opening mark, not typed where a chapter opens with Scripture; the closing one stands'),
  ('Then spake Jesus again unto them, saying, I am the light','“Then spake Jesus again unto them, saying, I am the light','the same'),
  ('And when He was gone forth into the way','“And when He was gone forth into the way','the same'),
  ('And there were certain Greeks among them','“And there were certain Greeks among them','the same'),
  ('When the Son of man shall come in His glory, and all the holy angels with Him, then shall He sit upon the throne of His glory: and before Him shall be gathered all nations: and He','“When the Son of man shall come in His glory, and all the holy angels with Him, then shall He sit upon the throne of His glory: and before Him shall be gathered all nations: and He','the same'),
  ('sacrifice, yet in the glad triumph','\\jsacrifice, yet in the glad triumph','one paragraph broken in two'),
  ('grateful hearts hey could','grateful hearts they could','letter lost'),
  ('that were I am, there','that where I am, there','John 14:3'),
  ('attention.Through','attention. Through','space lost'),
  ('at hand”?Had','at hand”? Had','space lost'),
  ('desert”?Have','desert”? Have','space lost'),
  ('chambers”?This','chambers”? This','space lost'),
  ('unto Me”!How','unto Me”! How','space lost'),
  ('Barabbas”!“What','Barabbas”! “What','space lost'),
  ('laid Him”!To','laid Him”! To','space lost'),
  ('branch, (Mal. 4:1),—','branch (Mal. 4:1),—','a second comma, left over from the reference'),
  ('“Crown Him Lord of all!','“Crown Him Lord of all!”','closing mark lost'),
  ('I am. It was He who in','I Am. It was He who in','the name of God, as in chapter 1'),
  ('deliver the godly,” 2 Peter','deliver the godly.” 2 Peter','end of the sentence'),
  ('Luke 19:45–48 20:1–19','Luke 19:45–48; 20:1–19','semicolon lost'),
  ('the rabbis They','the rabbis. They','full stop missing'),
  ('the true His','the true. His','full stop missing'),
  ('garden?” Gen 3:1.','garden?” Gen. 3:1.','the point after “Gen” is missing'),
  ('“By the world of Thy','“By the word of Thy','Ps. 17:4'),
  ('Then the devil','“Then the devil','Matt. 4:5, 6'),
  ('need.” Heb 4:14–16.','need.” Heb. 4:14–16.','the point after “Heb” is missing'),
  ('the temple He','the temple. He','full stop missing'),
  ('was proclaimed. “The','was proclaimed, “The','full stop where a comma should lead into the quoted message'),
  ('servants and prophets.”','servants the prophets.”','Amos 3:7'),
  ('Isaiah has beheld','Isaiah had beheld','wrong tense'),
  ('a synagogue. He','a synagogue, He','full stop in the middle of the sentence'),
  ('asked, “It is lawful','asked, “Is it lawful','Mark 3:4'),
  ('rest.” Matt 11:28.','rest.” Matt. 11:28.','the point after “Matt” is missing'),
  ('the fisherman of','the fishermen of','more than one was called'),
  ('touch she was','touch was','“she” does not belong'),
  ('said, “if ye','said, “If ye','John 8:31'),
  ('if he went','if He went','“he” is Christ, capital lost'),
  ('He asked, “They','He asked. “They','John 11:34'),
  ('They say how,','They saw how,','wrong word, say/saw'),
  ('in alarm. “The','in alarm, “The','John 12:19'),
  ('called master: for','called masters: for','Matt. 23:10'),
  ('this desertion, “Behold,”','this desertion. “Behold,”','comma for full stop between two sentences'),
  ('land of Zebulon and','land of Zebulun and','scans 1898, 1900 p. 245'),
  ('Joseph of Arimathaea and Nicodemus offered','Joseph of Arimathea and Nicodemus offered','scans 1898, 1900 p. 560'),
  ('Joseph of Arimathaea and Nicodemus were','Joseph of Arimathea and Nicodemus were','scans 1898, 1900 p. 698'),
  ('Joseph of Arimathaea and Nicodemus came','Joseph of Arimathea and Nicodemus came','scans 1898, 1900 p. 773'),
  ('and deaf receive their','the deaf receive their','scans 1898, 1900 p. 592'),
  ('seen in our lives; not','seen in our life; not','scans 1898, 1900 p. 676'),
  ('Oh that today the human','O that today the human','scans 1898, 1900 p. 48'),
  ('The Prince of Peace.” Isa. 11:1','the Prince of Peace.” Isa. 11:1','scans 1898, 1900 p. 56'),
  ('of the newborn king. Their','of the newborn King. Their','scans 1898, 1900 p. 60'),
  ('understood the Scriptures to which','understood the scriptures to which','scans 1898, 1900 p. 82'),
  ('beautiful Vale of Shechem','beautiful vale of Shechem','scans 1898, 1900 p. 183'),
  ('trouble not Thyself: for','trouble not Thyself; for','scans 1898, 1900 p. 316'),
  ('reaching out to Christ Himself the','reaching out to Christ, Himself the','scans 1898, 1900 p. 369'),
  ('to live a humble, homeless','to live, a humble, homeless','scans 1898, 1900 p. 417'),
  ('not done in it.”','not done in it?”','scans 1898, 1900 p. 596; Isa. 5:4'),
  ('of the Sacrament was to','of the sacrament was to','scans 1898, 1900 p. 656'),
  ('be with Me in paradise.','be with Me in Paradise.','scans 1898, 1900 p. 750'),
  ('He declares: Father, it','He declares, Father, it','scans 1898, 1900 p. 834'),
  ('To them did light spring up.” R. V.','To them did light spring up.” Matt. 4:15, 16, R. V.','reference lost; so a later printing, and the footnote of 1898'),
  ('Thousands are passing through this ordeal','\p523 Thousands are passing through this ordeal','a paragraph of its own in all scans, p. 523'),
  ('afterward an hungred','afterward an hungered','scans 1898, 1900 p. 117; no printing has the other'),
 ],
 AA=[
  ('Matthew 25;34','Matthew 25:34','colon'),
  ('Acts 21:17 to 23:35..','Acts 21:17 to 23:35.','full stop typed twice'),
  ('In those days, when the number of the disciples was multiplied','“In those days, when the number of the disciples was multiplied','opening mark, as in The Desire of Ages'),
  ('When we were come to Jerusalem, the brethren','“When we were come to Jerusalem, the brethren','the same'),
  ('Thou has sent Me','Thou hast sent Me','John 17:23'),
  ('none of these thing are','none of these things are','Acts 26:26'),
  ('concealed form their','concealed from their','letters changed round'),
  ('From them Her requires','From them He requires','letter too many'),
  ('withersoever','whithersoever','Revelation 14:4'),
  ('self- denial','self-denial','space too many'),
  ('found in a fashion as a man','found in fashion as a man','Philippians 2:8'),
  ('out-stripping','outstripping','hyphen of a line end'),
  ('busy-bodies','busybodies','hyphen of a line end; 2 Thessalonians 3:11'),
  ('declare we unto you.:','declare we unto you.”','closing mark typed as a colon'),
  ('our report? “the prophet inquires, “and','our report?” the prophet inquires, “and','quotation mark'),
  ('to be ” strengthened','to be “strengthened','quotation mark'),
  ('is not this the Christ? They went','is not this the Christ?” They went','closing mark lost'),
  ('And again: I will sow her','And again: “I will sow her','opening mark lost'),
  ('came to his mind: “These men are the servants of the most high God, which show unto us the way of salvation.','came to his mind: “These men are the servants of the most high God, which show unto us the way of salvation.”','closing mark lost'),
  ('latter rain,” Zechariah','latter rain.” Zechariah','end of the paragraph'),
  ('of strongholds,” 2 Corinthians','of strongholds.” 2 Corinthians','end of the sentence'),
  ('of Holy life,','of holy life,','wrong capital'),
  ('“for If I','“for if I','John 16:7'),
  ('they hear Peter','they heard Peter','wrong tense, letters lost'),
  ('As The disciples','As the disciples','wrong capital in the middle of a sentence'),
  ('value them earthly','value than earthly','wrong word: them/than'),
  ('were no eager','were now eager','letter lost: no/now, sense turned round'),
  ('is fatal','is a fatal','word missing: a'),
  ('divine grave;','divine grace;','wrong word: grave/grace'),
  ('inanimate day.','inanimate clay.','wrong word: day/clay'),
  ('country be hungered','country he hungered','wrong word: be/he'),
  ('descending unto them,','descending unto him,','Acts 10:11'),
  ('heard the world.','heard the word.','Acts 10:44'),
  ('passed our from','passed out from','wrong word: our/out'),
  ('they believe to','they believed to','letter lost, the sentence is in the past'),
  ('animals that has been strangled,','animals that had been strangled,','wrong word: has/had'),
  ('line of Saviour','line the Saviour','wrong word: of/the'),
  ('oppressed, and he was afflicted,','oppressed, and He was afflicted,','Isaiah 53:7'),
  ('every had sanctuaries','every hand sanctuaries','letter lost: had/hand'),
  ('at the Athens','at Athens','1 Thessalonians 3:1'),
  ('know thereof what','know therefore what','Acts 17:20'),
  ('ye receive the','ye received the','1 Thessalonians 2:13'),
  ('in “Spirit and','in “spirit and','1 Thessalonians 5:23'),
  ('good work and','good word and','2 Thessalonians 2:17'),
  ('manner to teaching','manner of teaching','wrong word: to/of'),
  ('“I, brethren could','“I, brethren, could','1 Corinthians 3:1'),
  ('with blinds eyes,','with blind eyes,','letter too many: blinds/blind'),
  ('time had been','time been','word doubled: had'),
  ('“are well all','“are we all','1 Corinthians 12:13'),
  ('sacrifice, he turned','sacrifice, He turned','small letter for Christ, He in the same sentence'),
  ('grace also,” “Now','grace also.” “Now','2 Corinthians 8:7'),
  ('establish his principle','establish this principle','letter lost: his/this'),
  ('to self exaltation, but','to self-exaltation, but','hyphen missing'),
  ('placed this dependence','placed his dependence','wrong word: this/his'),
  ('in fastings; but pureness','in fastings; by pureness','2 Corinthians 6:6'),
  ('by long suffering, by','by long-suffering, by','2 Corinthians 6:6'),
  ('God had concluded','God hath concluded','Romans 11:32'),
  ('of children','of the children','Romans 9:27'),
  ('the low of','the law of','wrong word: low/law'),
  ('had no designed','had not designed','letter lost: no/not'),
  ('hence upon the','hence unto the','Acts 22:21'),
  ('“I wish not,','“I wist not,','Acts 23:5'),
  ('unto his nation','unto this nation','Acts 24:2'),
  ('Christ, will all','Christ, with all','Acts 28:31'),
  ('every circumstances are','every circumstance are','extra letter: circumstances/circumstance'),
  ('walk yet in','walk ye in','Colossians 2:6'),
  ('bonds with Christ','bonds in Christ','Philippians 1:13'),
  ('to do His good','to do of His good','Philippians 2:13'),
  ('his attentions from','his attention from','extra letter: attentions/attention'),
  ('a cord that','a chord that','letter lost: cord/chord'),
  ('many those','many of those','word missing: of'),
  ('by peter to','by Peter to','small letter in a name'),
  ('to go unto perfection,','to go on unto perfection,','Hebrews 6:1'),
  ('rebuked this self-seeking,','rebuked his self-seeking,','wrong word: this/his'),
  ('history of the word.','history of the world.','letter lost: word/world'),
  ('God’s fortress. His city','God’s fortress, His city','full stop inside a sentence'),
  ('beloved for the father’s sakes','beloved for the fathers’ sakes','Romans 11:28'),
  ('“Let them there ...','“Let them therefore ...','Acts 25:5'),
  ('Paul’s sermon’s, but','Paul’s sermons, but','apostrophe too many'),
  ('miracles while he did','miracles which he did','scans 1911 p. 106; Acts 8:6'),
  ('I was also standing by','I also was standing by','scans 1911 p. 130; Acts 22:20'),
  ('yet I am not hereby','yet am I not hereby','scans 1911 p. 276; 1 Cor. 4:4'),
  ('to the experience of ancient Israel, to','to the experiences of ancient Israel, to','scans 1911 p. 315'),
  ('to be susceptible to the','to be so susceptible to the','scans 1911 p. 361'),
  ('judgment had seemed possible','judgment had deemed possible','scans 1911 p. 362'),
  ('their sacred trusts. For','their sacred trust. For','scans 1911 p. 395'),
  ('aside from his duty','aside from this duty','scans 1911 p. 456'),
  ('enables its followers to suffer','enables its follower to suffer','scans 1911 p. 467'),
  ('the prize of his calling','the prize of his high calling','scans 1911 p. 483'),
  ('The apostles exhorted the','The apostle exhorted the','scans 1911 p. 521'),
  ('Saul heard, “a voice','Saul heard “a voice','scans 1911 p. 114'),
  ('Judas and Silas, “exhorted','Judas and Silas “exhorted','scans 1911 p. 197'),
  ('and sensualism, were','and sensualism were','scans 1911 p. 300'),
  ('Saviour said, “Cut it','Saviour said, “cut it','scans 1911 p. 312'),
  ('Israelites, to whom','Israelites; to whom','scans 1911 p. 374'),
  ('my chain; but','my chain: but','scans 1911 p. 491'),
  ('his relatives, and friends','his relatives and friends','scans 1911 p. 575'),
  ('“And I heard a great voice out','\p592 “And I heard a great voice out','a paragraph of its own in all scans, p. 592'),
 ],
 PK=[
  ('17:8–24; 28:1–19','17:8–24; 18:1–19','28 is no chapter of 1 Kings; so the file’s own tag'),
  ('Genesis 22:9, 16:18','Genesis 22:9, 16–18','dash typed as colon: the blessing of Abraham, 22:16–18'),
  ('Verses 14:42','Verses 14–42','dash typed as colon: Solomon’s prayer, 2 Chronicles 6:14–42'),
  ('1 Chronicles 16–35','1 Chronicles 16:35','colon typed as dash'),
  ('Verses 12:19;','Verses 12–19;','dash typed as colon: 2 Chronicles 21:12–19'),
  ('Verses 15:21, 23','Verses 15–21, 23','dash typed as colon: Deuteronomy 32'),
  ('Verse II.','Verse 11.','eleven'),
  ('ask of God, the giveth','ask of God, that giveth','James 1:5'),
  ('his researchers were','his researches were','letter too many'),
  ('kings’s hand','king’s hand','letter too many'),
  ('for the judgement of','for the judgment of','her spelling everywhere else'),
  ('Jereboam','Jeroboam','name'),
  ('the world of the Lord.” 1 Kings 16:34','the word of the Lord.” 1 Kings 16:34','1 Kings 16:34'),
  ('a man, it he shall gain','a man, if he shall gain','Mark 8:36'),
  ('Holy, holy holy','Holy, holy, holy','comma lost'),
  ('weak, them am I strong','weak, then am I strong','2 Corinthians 12:10'),
  ('the Lord thy God. He it is','the Lord thy God, He it is','Deuteronomy 31:6'),
  ('fail thee, not forsake','fail thee, nor forsake','Deuteronomy 31:6'),
  ('Nebuchadnezzar-adan','Nebuzar-adan','Jeremiah 39:11'),
  ('afforded princess of','afforded princes of','letter too many'),
  ('the times and the reasons','the times and the seasons','Daniel 2:21'),
  ('at its height of bloodless hand','at its height a bloodless hand','the sentence does not read without it'),
  ('&gt;heaven','heaven','left over from the markup'),
  ('thou shall bruise','thou shalt bruise','Genesis 3:15'),
  ('Bestrong','Be strong','space lost'),
  ('48:9 ,11','48:9, 11','space misplaced'),
  ('words, ’A sign','words, ‘A sign','opening mark'),
  ('but his heart was not yet cleansed','\\jbut his heart was not yet cleansed','one paragraph broken in two'),
  ('saw their words, that','saw their works, that','Jonah 3:10'),
  ('Micaiah to son of','Micaiah the son of','1 Kings 22:8'),
  ('but I hate him” for he','but I hate him; for he','quotation mark for a semicolon; 1 Kings 22:8'),
  ('the high and the low,” “repented','the high and the low, “repented','mark too many'),
  ('in your houses.” Ye beat','in your houses.” “Ye beat','opening mark lost'),
  ('“God is with us.” Sanctify','“God is with us.” “Sanctify','opening mark lost'),
  ('out of his sheath” it shall','out of his sheath: it shall','quotation mark for a colon; Ezekiel 21:5'),
  ('made desolate.” The vine','made desolate.” “The vine','opening mark lost'),
  ('and Azariah. “Seeing','and Azariah.” Seeing','closing mark typed as an opening one'),
  ('error or fault found in him.','error or fault found in him.”','closing mark lost'),
  ('concerning the law of his God.','concerning the law of his God.”','closing mark lost'),
  ('that my hand may be restored me again, And the','that my hand may be restored me again. And the','1 Kings 13:6'),
  ('and become as it was before','and became as it was before','1 Kings 13:6'),
  ('In wisdom has Thou','In wisdom hast Thou','Psalm 104:24'),
  ('I Kings 3:28','1 Kings 3:28','letter for a figure'),
  ('(Proverbs 15:17)','(Proverbs 15:7)','the words stand in 15:7'),
  ('1 Kings 2:4, 5','1 Kings 11:4, 5','the words stand in chapter 11, and “Verse 7” after it is 11:7'),
  ('upon Thee.” Verses 3–21.','upon Thee.” Verses 3–12.','the prayer ends with verse 12 of 2 Chronicles 20'),
  ('through His prophets. Verses 22, 21.','through His prophets. Verse 12.','changed places with the next one: “one heart” is 2 Chronicles 30:12'),
  ('gracious and merciful. Verse 12.','gracious and merciful. Verses 22, 21.','changed places with the one before'),
  ('Jeremiah 11:12','Jeremiah 11:2','the words stand in 11:2'),
  ('Ecclesiastes 9:18, 10:5','Ecclesiastes 9:18; 10:5','another chapter'),
  ('Hebrews 11:6, 1 John','Hebrews 11:6; 1 John','another book'),
  ('Hosea 5:13, 7:11','Hosea 5:13; 7:11','another chapter'),
  ('Ezra 7:28, 8:16','Ezra 7:28; 8:16','another chapter'),
  ('which the great I am has given','which the great I AM has given','the name of God'),
  ('be obedient,” Exodus 24:3, 7.','be obedient.” Exodus 24:3, 7.','end of the sentence'),
  ('days of old. Isaiah 63:9.','days of old.” Isaiah 63:9.','closing mark lost'),
  ('(Ezekiel 26:7). Nebuchadnezzar','(Ezekiel 26:7), Nebuchadnezzar','full stop inside a sentence'),
  ('in his house:','in this house:','2 Chronicles 6:29'),
  ('Of his disciples','Of His disciples','the disciples of Jesus'),
  ('of it; he','of it, he','semicolon breaks the sentence'),
  ('to pinnacle','to a pinnacle','the word “a” is missing'),
  ('saying, May father','saying, My father','1 Kings 12:14'),
  ('with His advisers,','with his advisers,','“his” is Jeroboam, not God'),
  ('for the were','for they were','2 Chronicles 14:13'),
  ('vain aid the','vain did the','“did”'),
  ('find a asylum','find an asylum','a/an'),
  ('the Lord of Israel,','the Lord God of Israel,','1 Kings 17:14'),
  ('has promise great','has promised great','letter lost'),
  ('exhort will all','exhort with all','2 Timothy 4:2'),
  ('of nations. He','of nations He','full stop in the middle of the sentence'),
  ('Multitude have','Multitudes have','letter lost'),
  ('gods in clearly','gods is clearly','in/is'),
  ('our fathers” he','our fathers,” he','2 Chronicles 20:6'),
  ('upon thee.” For','upon Thee.” For','said to God'),
  ('to obey, Not','to obey. Not','comma in place of a full stop'),
  ('enterprise is which','enterprise in which','is/in'),
  ('“Wherefore has thou','“Wherefore hast thou','2 Kings 5:8'),
  ('a might tempest','a mighty tempest','Jonah 1:4'),
  ('he causeth it','he caused it','Jonah 3:7'),
  ('this may saying,”','this my saying,”','Jonah 4:2'),
  ('are battered away','are bartered away','battered/bartered'),
  ('Israel were not to reap','Israel were now to reap','“not” turns the sense round'),
  ('saying that','saving that','Amos 9:8'),
  ('least gain fall','least grain fall','Amos 9:9'),
  ('Lord of God','Lord God','2 Chronicles 30:6'),
  ('“Here ye','“Hear ye','Isaiah 6:9'),
  ('ye man of','ye men of','Isaiah 41:14'),
  ('taught transgressors’ the','taught transgressors the','stray apostrophe'),
  ('could be threatened','could the threatened','be/the'),
  ('was gain made','was again made','letter lost'),
  ('stood Judah','stood before Judah','the word “before” is missing'),
  ('exalt to principles','exalt the principles','to/the'),
  ('tell them. Thus','tell them, Thus','Jeremiah 15:2'),
  ('in self: it','in himself: it','Jeremiah 10:23'),
  ('coming unto universal','coming into universal','unto/into'),
  ('the people. “Thus','the people, “Thus','full stop before the words declared'),
  ('been instructed. “that','been instructed, “that','full stop in the middle of the sentence'),
  ('My people.” He','My people,” He','full stop before “He declared”'),
  ('to pleasures That','to pleasures, That','Isaiah 47:8'),
  ('miter be placed','miter placed','stray word “be”'),
  ('as it have been from','as it had been from','have/had'),
  ('world of power of','world of the power of','word “the” missing'),
  ('as treasures of','as treasurers of','treasures/treasurers'),
  ('the treasures into','the treasurers into','treasures/treasurers'),
  ('words of God of','words of the God of','Ezra 9:4'),
  ('by calculating principles','by inculcating principles','calculating/inculcating'),
  ('My Commandments, and','My commandments, and','Nehemiah 1:9'),
  ('shalt no lend','shalt not lend','Deuteronomy 23:19'),
  ('plain on Ono','plain of Ono','Nehemiah 6:2'),
  ('the answer. “There','the answer, “There','full stop before the quoted answer'),
  ('of God Though','of God. Though','full stop missing'),
  ('are at hear the servants','are at heart the servants','lost letter'),
  ('that in indolent','that is indolent','in/is'),
  ('burden God’s','burden of God’s','word “of” missing'),
  ('He guided them.”','He guide them.”','Isaiah 49:10'),
  ('the store-house, that','the storehouse, that','Malachi 3:10'),
  ('was a verily','was as verily','a/as'),
  ('of agates. And','of agates, And','Isaiah 54:12'),
  ('in proclaiming. “There','in proclaiming, “There','full stop before the quoted words'),
  ('no selfish aspirations for','no selfish aspiration for','scan 1917 p. 30'),
  ('all things thou canst desire','all the things thou canst desire','scan 1917 p. 34; Prov. 3:15'),
  ('Edom, and Moab, and','Edom, Moab, and','scan 1917 p. 56'),
  ('worship of the false gods. ','worship of false gods. ','scan 1917 p. 56'),
  ('inherited weakness, until','inherited weaknesses, until','scan 1917 p. 93'),
  ('all its horror, comes','all its horrors, comes','scan 1917 p. 124'),
  ('sight of the provision made','sight of the provisions made','scan 1917 p. 136'),
  ('nations before His are','nations before Him are','scan 1917 p. 184; Isa. 40:17'),
  ('cities of stores','cities of store','scan 1917 p. 192; 2 Chron. 17:12'),
  ('During the father’s reign','During his father’s reign','scan 1917 p. 209'),
  ('secret association and','secret associations and','scan 1917 p. 210'),
  ('Then he went in, and fell','Then she went in, and fell','scan 1917 p. 239; 2 Kings 4:37'),
  ('about: And Thy billows','about: All Thy billows','scan 1917 p. 268; Jonah 2:3'),
  ('setting up of two calves','setting up of the two calves','scan 1917 p. 282'),
  ('was marvellously helped','was marvelously helped','scan 1917 p. 303'),
  ('bowing down to the images','bowing down to images','scan 1917 p. 313'),
  ('be really ashamed','be greatly ashamed','scan 1917 p. 420; Jer. 20:11'),
  ('Thou bring me nothing','Thou bring me to nothing','scan 1917 p. 420; Jer. 10:24'),
  ('the full vigor of','the full rigor of','scan 1917 p. 443'),
  ('those who would choose to submit','those who should choose to submit','scan 1917 p. 457'),
  ('those who would have been the','those who should have been the','scan 1917 p. 461'),
  ('image in the plain of Dura, ','image on the plain of Dura, ','scan 1917 p. 505'),
  ('down and worshipped the','down and worshiped the','scan 1917 p. 506'),
  ('the worshipping multitude','the worshiping multitude','scan 1917 p. 506'),
  ('the beast of the field dwelt','the beasts of the field dwelt','scan 1917 p. 517; Dan. 4:21'),
  ('hand set from Him','hand sent from Him','scan 1917 p. 529; Dan. 5:24'),
  ('doom has been sealed, the king','doom had been sealed, the king','scan 1917 p. 531'),
  ('before Thee for our righteousness,','before Thee for our righteousnesses,','scan 1917 p. 556; Dan. 9:18'),
  ('with the speed.”','with speed.”','scan 1917 p. 579; Ezra 6:12'),
  ('Me with all your hearts, and','Me with all your heart, and','scan 1917 p. 627; Joel 2:12'),
  ('at the time sent to','at that time sent to','scan 1917 p. 648'),
  ('heaven worshippeth Thee','heaven worshipeth Thee','scan 1917 p. 666'),
  ('His approval and blessings.','His approval and blessing.','scan 1917 p. 673'),
  ('of Baalzebub, the','of Baal-zebub, the','scan 1917 p. 207'),
  ('for a man, “cunning','for a man “cunning','scan 1917 p. 63'),
  ('He said, “but the Son','He said; “but the Son','scan 1917 p. 73'),
  ('waters in the heavens. And He','waters in the heavens, And He','scan 1917 p. 97; Jer. 10:13'),
  ('cloud out of the sea like','cloud out of the sea, like','scan 1917 p. 156; 1 Kings 18:44'),
  ('side Syria: and','side Syria; and','scan 1917 p. 198; 2 Chron. 20:2'),
  ('be established: believe His','be established; believe His','scan 1917 p. 201; 2 Chron. 20:20'),
  ('face from you; if ye','face from you, if ye','scan 1917 p. 288; 2 Chron. 30:9'),
  ('mine enemy; when I fall','mine enemy: when I fall','scan 1917 p. 333; Micah 7:8'),
  ('of the living; I shall','of the living: I shall','scan 1917 p. 343; Isa. 38:11'),
  ('Lord’s wrath: but','Lord’s wrath; but','scan 1917 p. 390; Zeph. 1:18'),
  ('priests and officers, and the','priests and officers and the','scan 1917 p. 459'),
  ('Temple of the Babylonish','temple of the Babylonish','scan 1917 p. 479'),
  ('presumptuously but','presumptuously, but','scan 1917 p. 483'),
  ('to the poor: if','to the poor; if','scan 1917 p. 502; Dan. 4:27'),
  ('of security Belshazzar','of security, Belshazzar','scan 1917 p. 523'),
  ('declaring, that by','declaring that by','scan 1917 p. 588'),
  ('be opened as were','be opened, as were','scan 1917 p. 590'),
  ('the Bible and the Bible alone, should','the Bible, and the Bible alone, should','scan 1917 p. 626'),
  ('intercessor,” none','intercessor;” none','scan 1917 p. 692'),
  ('I beheld, and lo, a','I beheld, and, lo, a','scan 1917 p. 720; Rev. 7:9'),
  ('by thy name, thou','by thy name; thou','scan 1917 p. 723; Isa. 43:1'),
  ('descending from heaven with all','descending from heaven, with all','scan 1917 p. 728'),
  ('thou here, Elijah? I sent','thou here, Elijah?” I sent','scan 1917 p. 168: the quotation ends here, not after the next question'),
  ('When Naaman saw him running','“When Naaman saw him running','scan 1917 p. 251: the quotation opens here'),
  ('Before that terror-stricken throng','\p528 Before that terror-stricken throng','a paragraph of its own in all scans, p. 528'),
 ],
)
# Where the text of ccel.org, which follows a later standard printing, has other words than the early one: (ccel.org, early printing, page). The early printing wins, for every
# word shown here was printed in the United States before 1931. Read against SC: the printing of 1908 (that of 1898 agrees at each place); DA: 1898 and 1900; AA: 1911; PK: 1917.
# In: words, their order, figures, references. Not in: spelling, words written as one or with a hyphen, capitals, points; there the text stays as ccel.org has it.
# A reference that only the later printing gives is taken out. Kept against the early printing, as plain misprints of it that were put right later: DA 84 p. 803 “they give Him a piece”
# (gave), DA 23 p. 234 “Luke 21:31, 34, 39” (36), PK 54 p. 646 “Futhermore”.
EARLY=dict(
 SC=[
  ('My Father has so loved','My Father hath so loved','p. 14'),('attain, and cried out','attain, and he cried out','p. 19'),('Acts 2:37, 38. At','Acts 2:38. At','p. 23'),('which many may err','which many err','p. 26'),
  ('nearest to His throne','nearest His throne','p. 35'),('your own efforts, to','your own effort, to','p. 49'),('or trace all','or to trace all','p. 57'),('All we have and are','All that we have and are','p. 58'),
  ('our thoughts, our purposes, our','our thoughts, our','p. 61'),('obey the holy law','obey a holy law','p. 62'),('same good works—','same works—','p. 62'),('developed into the likeness','developed in the likeness','p. 68'),
  ('you believe that He for','you believed that He for','p. 69'),('dwell upon self','dwell on self','p. 70'),('Christ was to the disciples','Christ was to the first disciples','p. 75'),
  ('might be rich.” 2 Corinthians 8:9. And','might be rich.” And','p. 79'),('Bible and prayer','Bible and to prayer','p. 80'),('and bring us into communion','and to bring us into communion','p. 85'),
  ('trackless courses','trackless course','p. 85'),('song without fear','song without a fear','p. 85'),('purpose rarely seen','purpose that is rarely seen','p. 90'),('things we asked for','things we ask for','p. 96'),
  ('utterances of them','utterance of them','p. 100'),('not another soul upon the earth to share His watchcare, not another soul for','not another soul for','p. 100'),('friends; it should be','friends; and it should be','p. 102'),
  ('His dealings with us','His dealing with us','p. 106'),('enables the humblest','enables the humble','p. 107'),('with doubts; and','with doubt; and','p. 110'),
 ],
 DA=[
  ('convicteth [Revised Version] Me','convicteth Me','p. 467, a mark that leads to a note'),('with outward show; [margin]: neither','with outward show; neither','p. 506, the same'),('unto us Barabbas”!','unto us Barabbas!”','p. 733'),
  ('offering Thou wouldest','offering Thou wouldst','p. 23'),('and He will dwell','and He shall dwell','p. 26'),('the name of the Lord; and they','the name of Jehovah; and they','p. 28'),
  ('children of Israel in Egypt, when','children of Israel, when','p. 76'),('When He was with them again,','When He was alone with them,','p. 81'),('implied reproof,','implied a rebuke,','p. 81'),
  ('they seemed not to understand','they understood not','p. 81'),('had drunk the cup','had drank the cup','p. 144'),('ever before drunk,','ever before drank,','p. 148'),
  ('Give Me to drink; thou wouldest','Give Me to drink; thou wouldst','p. 184'),('bitter animosity sprang up','bitter animosity sprung up','p. 188'),('faith sprang up','faith sprung up','p. 190'),
  ('“He said unto them, Doubtless','“He said to them, Doubtless','p. 238'),('declared, “This day is','declared, “Today is','p. 241'),('Beside the throng','Besides the throng','p. 245'),
  ('for spiritism and','for Spiritualism and','p. 258'),('that we desired of','that we desire of','p. 266'),('whether is easier','whether is it easier','p. 269'),('and boughs of thick','and the boughs of thick','p. 290'),
  ('Saviour, but he went','Saviour as an honor and joy, but he went','p. 292'),('those last hours','those last precious hours','p. 292'),('discourage faith. When Thomas said to Jesus, “Lord','discourage faith: “Lord','p. 292'),
  ('the way?” the Saviour answered','the way?” Jesus answered','p. 292'),('From Philip came the response','Again the response','p. 292'),('“Are not ye of','“Are ye not of','p. 313'),
  ('that Thou shouldest enter','that Thou shouldst enter','p. 316'),('even the winds and','even the wind and','p. 335'),('unto the end, the same shall be saved.” Mark','unto the end, shall be saved.” Mark','p. 355'),
  ('for all who labor','for all labor','p. 363'),('“Make the men','“Bid the men','p. 370'),('he sank amid','he sunk amid','p. 381'),('hath given to us eternal','hath given unto us eternal','p. 388'),
  ('throughly purge','thoroughly purge','p. 392'),('hope sprang up','hope sprung up','p. 399'),('Mark 7:24–30','Mark 7:24–36','p. 399'),('“Be opened,”','“Be open,”','p. 404'),('they trode one','they trod one','p. 408'),
  ('gaze upon the scribes','gaze on the scribes','p. 427'),('of the world” (John 1:29);','of the world”;','p. 439'),('“Give me this water, that I thirst not.” John 4:15.','“Give me of this water, that I thirst not.”','p. 454'),
  ('him take the water','him take of the water','p. 454'),('stainless purity shrank','stainless purity shrunk','p. 461'),('lesson sank deep','lesson sunk deep','p. 488'),('wouldest forbear','wouldst forbear','p. 500'),
  ('that Thou shouldest be My','that Thou shouldst be My','p. 465'),('continue in My word,','continue in My words,','p. 466'),('seeing thou hast not','seeing that thou hast not','p. 468'),
  ('clay, and said unto him','clay, and He said unto him','p. 470'),('restore such an one','restore such a one','p. 504'),('if thou wouldest believe, thou shouldest see','if thou wouldst believe, thou shouldst see','p. 535'),
  ('has drunk most deeply','has drank most deeply','p. 549'),('to be guest','to be a guest','p. 554'),('The world is gone','The world has gone','p. 571'),('kingly valor, made a','kingly valor, make a','p. 572'),
  ('“thou, even thou,” who shouldest','“thou, even thou,” who shouldst','p. 588'),('things hence.” John 2:16.','things hence.”','p. 590'),('baptized of him.” Luke 7:30. They','baptized of him.” They','p. 595'),
  ('that sank them','that sunk them','p. 600'),('that spiritism puts','that Spiritualism puts','p. 631'),('sin offering, that He','sin offering, and He','p. 652'),('Christ’s work testified','Christ’s works testified','p. 664'),
  ('sleepest thou? couldest','sleepest thou? couldst','p. 689'),('the purposes of the priests','the purpose of the priests','p. 725'),('led Him away into','led Him into','p. 734'),
  ('“Thou couldest have','“Thou couldst have','p. 736'),('“Dost not thou fear','“Dost thou not fear','p. 749'),('land unto the ninth','land until the ninth','p. 753'),('the Son of God.” Matt. 27:54.','the Son of God.”','p. 770'),
  ('Me afterwards.”','Me afterward.”','p. 815'),('whither thou wouldest: but','whither thou wouldst: but','p. 815'),('whither thou wouldest not','whither thou wouldst not','p. 815'),
  ('Holy Spirit: teaching','Holy Ghost: teaching','p. 819'),('with you always, even','with you alway, even','p. 819'),('there ye may be also.” John 14:3. Well','there may ye be also.” John 14:3. Well','p. 832'),
  ('As they drew near to the city','As they draw near to the city','p. 833'),('wonderful words, “I ascend unto My','wonderful words, “I ascend to My','p. 835'),('and your God.” John 20:17.','and your God.”','p. 835'),
  ('for us He lives. “Wherefore He is able also to save them to the uttermost that come unto God by Him, seeing He ever liveth to make intercession for them.” Heb. 7:25.','for us He lives. “Wherefore He is able also to save them to the uttermost that come unto God by Him, seeing He ever liveth to make intercession for them.”','p. 835'),
 ],
 AA=[
  ('cannot be given with merit','cannot be given without merit','p. 566, three early copies'),
  ('based on the Epistle to the Thessalonians','based on the Epistles to the Thessalonians','p. 255, three scans of 1911'),('current of evil, He desires','current of evil. He desires','p. 574, two of three scans'),('entrance into the city? Stricken','entrance into the city! Stricken','p. 118, three scans'),
  ('called an house','called a house','p. 9'),('no power.”—Merle d’Aubigne, History of the Reformation, b. 13, ch. 5.','no power.”—D’Aubigne, History of the Reformation, book 13, chap. 5.','p. 68'),
  ('not safe from','not saved from','p. 81'),('Ethiopian represented','Ethiopian represents','p. 109'),('the chief priest. To','the chief priests. To','p. 117'),
  ('and persecute the believers','and prosecute the believers','p. 123'),('that thou shouldest know','that thou shouldst know','p. 126'),('and shouldest hear','and shouldst hear','p. 126'),
  ('Acts 22:13–16','Acts 22:14–16','p. 126'),('that thou shouldest be','that thou shouldst be','p. 173'),('system were established','system was established','p. 185'),
  ('strengthened the church,','strengthened the churches,','p. 202'),('vow (Numbers 6)','vow (see Numbers 6)','p. 406'),('that thou wouldest bring','that thou wouldst bring','p. 414'),
  ('Tacitus, History, ch. 5','Tacitus, History, chap. 5','p. 419'),('is an haven','is a haven','p. 441'),('an holy nation','a holy nation','p. 521'),('To Him be glory','To whom be glory','p. 528'),
  ('whither thou wouldest: but','whither thou wouldst: but','p. 537'),('whither thou wouldest not','whither thou wouldst not','p. 537'),('“On earth peace, good','“Peace on earth, good','p. 578'),
  ('church foretold','church was foretold','p. 582'),('The number 7 indicates','The number seven indicates','p. 585'),('the Lamb.” Revelation 14:4.','the Lamb.” Revelation 14:2–5.','p. 591'),
  ('an holy priesthood','a holy priesthood','p. 595'),('unto an holy temple','unto a holy temple','p. 596'),('for an habitation','for a habitation','p. 596'),('visions of the future glory','visions of future glory','p. 601'),
 ],
 PK=[
  ('“I said In the cutting off','“I said,—In the cutting off','p. 343'),('the high places and the sun [margin] images','the high places and the sun images','p. 110, a mark that leads to a note'),('Ben-hadad, king of Syria, had defeated','Benhadad, king of Syria, had defeated','p. 244'),
  ('is far from Me.” Matthew 15','is far from Me. But in vain they do worship Me.” Matthew 15','p. 50'),('speak of him as the one','speak of himself as the one','p. 68'),('grief were throughly','grief were thoroughly','p. 162'),
  ('had proved to be their','had proved their','p. 203'),('had met was indeed','had met were indeed','p. 208'),('of spiritistic mediums','of spiritualistic mediums','p. 210'),('son shall he set','son shall be set','p. 229'),
  ('to make away with','to make way with','p. 256'),('account of the downfall of Assyria, see','account of the humiliation and fall of the Assyrian realm, see','p. 271'),
  ('behalf of Israel—were to be','behalf of Israel—was to be','p. 313'),('Ezekiel 12:22–28','Ezekiel 12:21–28','p. 450'),('and fowls of the','and the fowls of the','p. 498'),('20:28; Daniel 2:21.','20:28.','p. 502'),
  ('shall throughly plead','shall thoroughly plead','p. 532'),('in chapters 7 to 12 of','in chapters seven to twelve of','p. 547'),('mercies and forgiveness,','mercies and forgivenesses,','p. 555'),
  ('such as was worn','such as were worn','p. 584'),('Nehemiah’s friends, were','Nehemiah’s friend, was','p. 656'),('the law were continued','the law was continued','p. 665'),
  ('with either the citizens','either with the citizens','p. 672'),('vision David, the anointed of God,','vision Samuel, the last of Israel’s judges,','p. 688'),
  ('the autumn of 457 B.C. See','the autumn of B.C. 457. See','p. 698'),('four beasts [“living creatures,” R.V.], and','four living creatures [R.V.], and','p. 721'),('no more come unto thee','no more come into thee','p. 724'),
 ],
)
# References printed in 1898 as no more than “R. V.” or “Margin.”, because the head of the chapter names the verses; ccel.org writes them out: (chapter, ccel.org, 1898). The page shows
# the note of 1898; the verses it stands for are kept
NOTES=dict(
 DA=[
  ('10','Matt. 3:11, R. V., margin.','R. V.'),('14','John 1:29–34, R. V., margin.','R. V.'),('18','John 3:33, R. V.','R. V.'),('19','John 4:34, R. V.','R. V.'),('21','John 5:18, R. V.','R. V.'),('21','John 5:24, R. V.','R. V.'),
  ('21','John 5:28, 29, R. V.','R. V.'),('21','John 5:39, R. V.','R. V.'),('22','Luke 7:23, R. V.','R. V.'),('22','Mark 6:25, R. V.','R. V.'),('24','Luke 4:23–27, R. V.','R. V.'),('25','Matt. 4:15, 16, R. V.','R. V.'),
  ('26','Mark 1:27, R. V.','R. V.'),('27','Matt. 8:3, R. V.','R. V.'),('27','Matt. 8:2, 3, R. V.','R. V.'),('27','Mark 2:7, R. V.','R. V.'),('31','Matt. 6:26, R. V.','R. V.'),('31','Matt. 6:34, R. V.','R. V.'),
  ('31','Matt. 7:24, 25, R. V.','R. V.'),('35','Mark 4:40, R. V.','R. V.'),('37','Matt. 10:17, 18, R. V.','R. V.'),('41','John 6:33, R. V.','R. V.'),('43','Matt. 15:22, R. V.','R. V.'),('44','Mark 7:31, R. V.','R. V.'),
  ('48','Mark 9:43–45, R. V.','R. V.'),('48','Matt. 18:7, R. V.','R. V.'),('50','John 7:16, 17, R. V.','R. V.'),('50','John 7:18, R. V.','R. V.'),('51','John 8:25, R. V.','R. V.'),('51','John 8:44, 45, R. V.','R. V.'),
  ('52','John 10:14, 15, R. V.','R. V.'),('52','John 10:16, R. V.','R. V.'),('53','Luke 10:1, R. V.','R. V.'),('54','Luke 10:30–32, R. V.','R. V.'),('54','Luke 10:36, R. V.','R. V.'),('86','Matt. 28:19, 20, R. V.','R. V.'),
  ('14','John 1:27, R. V., margin.','R. V., margin.'),('24','Luke 4:16, 17, R. V., margin.','R. V., margin.'),('24','Luke 4:20–22, R. V., margin.','R. V., margin.'),
  ('17','John 3:3, margin.','Margin.'),('69','Matt. 24:32, 33, margin.','Margin.'),('73','John 14:16–18, margin.','Margin.'),
 ])
# printed label -> (what it must mean,): the printed label is what the page shows. (None,) = no Bible reference
PLACES=dict(PK={'see chapter 30':(None,),'Verse 7 to 2:9':('Jonah 1:7–2:9',)})
# Bible chapters named in words inside a sentence
SPELLED=dict(
 DA={'sixty-first chapter of Isaiah':'Isaiah 61','Chapter fifty-three':'Isaiah 53','chapter fifty-nine':'Isaiah 59'},
 PK={'seventy-second psalm':'Psalm 72','thirty-first chapter of Exodus':'Exodus 31','seventh chapter of the book of Daniel':'Daniel 7','chapters seven to twelve':'Daniel 7–12'})
_dots=re.compile(r'\s*(\.(?:\s?\.){2,3})\s*')
def _ell(m):
    before=m.string[:m.start()][-1:]; after=m.string[m.end():m.end()+1]
    return ('....' if m[1].count('.')==4 and before not in ':;,' else '...' if before in '“‘([' else ' ...')+('' if after in '”’)' else ' ')
def typeset(t):
    """one way of writing dots for words left out (“word ... word”, “end.... Next”, as common.clean does) and dashes (no space on either side); references spaced alike (“R. V.”, “2, 3”, “4–6”)"""
    t=re.sub(r'\s*—\s*','—',_dots.sub(_ell,t)).strip()
    t=re.sub(r',”( ?\([^()]*\d\)),',r'”\1,',t)  # “word,” (Ps. 33:9), had: one comma, not two, when the reference is taken out
    t=re.sub(r'(?<=\d)-(?=\d)','–',t).replace('R.V.','R. V.'); t=re.sub(r'(?<=\d) (?=\.(?:\s|$))','',t)
    return re.sub(r'((?::|Verses )\d+(?:[,–] ?\d+)*,)(?=\d)',r'\1 ',t)
# --- books ------------------------------------------------------------------------------------------------------------------------------------------------------
EPISTLE={'romans':'Romans','galatians':'Galatians','thessalonians':'1 Thessalonians|2 Thessalonians','first corinthians':'1 Corinthians','second corinthians':'2 Corinthians','colossians philippians':'Colossians|Philippians','second timothy':'2 Timothy','first peter':'1 Peter','second peter':'2 Peter','john':'1 John|2 John|3 John','philemon':'Philemon'}
def whole(name): b=[n for n,_ in BOOKS].index(name); return [START[b][0],START[b][-1]+BOOKS[b][1][-1]-1]
def basis(h):
    """“This chapter is based on …” -> its verses; an epistle named without chapters stands for all its verses"""
    r,ctx,_=ranges(re.sub(r'\band the Epistle.*','',re.sub(r'(?i)^this chapter is based on ','',h)),None); r=list(r)
    for m in re.finditer(r'(?:the )?(First |Second )?Epistles? (?:to|of) (.*?)\.?$',h): r+=[whole(b) for b in EPISTLE[' '.join(((m[1] or '')+re.sub(r'\b(?:the|and)\b','',m[2])).lower().split())].split('|')]
    return r,ctx
def stream(s):
    """(kind, text or number): 'part' (a division begins), 'page', 'h' (heading), 'p', 'quote' (its lines, a page mark among them as a number)"""
    for m in re.finditer(r'<(?:div[12]) title="([^"]*)"|<pb n="(\d+)"|<(h[1-4]|p|blockquote)\b[^>]*>(.*?)</\3>',s,re.S):
        if m[1] is not None: yield 'part',m[1]
        elif m[2]: yield 'page',int(m[2])
        elif m[3]=='blockquote': yield 'quote',[int(x[1]) if x[1] else x[2] for x in re.finditer(r'<pb n="(\d+)"[^>]*/>|<p\b[^>]*>(.*?)</p>',m[4],re.S)]
        else: yield m[3][0],m[4]
def read(id):
    """the raw book: [no, title, [heading], [[page, text], …]] for every chapter and what was left out"""
    s=open(f'{SRC}/{id}/{BOOK_LIST[id][0]}.xml',encoding='utf8').read(); s=s[s.index('<ThML.body>'):s.index('title="Indexes"')]
    for a,b,why in SOURCE.get(id,()): assert s.count(a)==1,(id,a,s.count(a)); s=s.replace(a,b)
    page=first=0; chs=[]; cur=None; left=[]
    def turn(n):
        nonlocal page,first
        page=n; first=first or n
    def add(x):
        own=re.match(r'\s*<pb n="(\d+)"',x); start=int(own[1]) if own else page
        for y in re.finditer(r'<pb n="(\d+)"',x): turn(int(y[1]))
        return start,clean(x)
    for k,x in stream(s):
        if k=='part':
            m=re.match(r'\s*(?:Chapter (\d+)\.|(Introduction))',x); cur=[m[1] or '','',[],[]] if m else None
            if cur and not chs: page=first=0  # marks of the preface do not count for the book
            if cur: chs.append(cur)
        elif k=='page': turn(x)
        elif cur is None: left.append((k,clean(x) if isinstance(x,str) else ' '.join(clean(y) for y in x if isinstance(y,str))))
        elif k=='h':
            h=re.sub(r'^Chapter \d+\.?\s*(?:" /&gt;)?','',clean(re.sub(r'<br ?/>',' ',x.replace('&amp;gt;','&gt;'))).replace('>','&gt;'))
            if not h: continue
            if re.match(r'\[?This chapter',h): cur[2].append(h.strip('[]'))
            elif cur[1]: raise SystemExit(f'{id}: heading not understood: {h}')
            else: cur[1]=h
        elif k=='p':
            p=add(x)
            if p[1]: cur[3].append(list(p))
        else: # a block quotation is one paragraph; when a printed reference closes one and another follows, they are two
            now=None; ends=False
            for y in x:
                if isinstance(y,int): turn(y); continue
                st,t=add(y)
                if not t: continue
                if now is None or ends: now=[st,t]; cur[3].append(now)
                else: now[1]+=' '+t
                ends=bool(re.fullmatch(rf'(?:{LABEL.pattern})\.?',t,re.I))
    for c in chs:
        for p in c[3]: p[0]=p[0] or first-1  # the first page itself has no mark: it is the one before the first mark, wherever that stands
    return chs,left
def inward(t,c):
    """The early printings set a comma or semicolon before the closing quotation mark and the number of the note after it; the web edition has the reference in between: “… God” [John 1:1], who"""
    for m in re.finditer(r'([’”]+)([,;])',t):
        t=t[:m.start()]+m[2]+m[1]+t[m.end():]
        for x in c:
            if x[0]==m.end(1): x[0]+=1
    return t,c
def book(id):
    chs,left=read(id); out=[]; doubts=[]; used={}; mends=[*MENDS.get(id,()),*EARLY.get(id,())]; places=PLACES.get(id,{}); notes={(c,a):b for c,a,b in NOTES.get(id,())}
    def mend(t):
        for i,(a,b,_) in enumerate(mends):
            if a in t: used[i]=used.get(i,0)+t.count(a); t=t.replace(a,b)
        return t
    for no,title,heads,paras in chs:
        ctx=None; based=[]; ps=[]
        for h in map(mend,heads): r,ctx=basis(h); assert r and None not in r,(id,no,h,r); based.append([-1,0,h,r])
        for pg,t in paras:
            t=mend(t)
            if t.startswith('\\j'): ps[-1][1]+=' '+t[2:]; continue  # a paragraph the web edition broke in two
            t,*more=re.split(r'\s*\\p(\d+) ',t); ps.append([pg,typeset(t)])  # paragraphs the web edition ran together
            ps+=[[int(n),typeset(x)] for n,x in zip(more[::2],more[1::2])]
        done=[]
        for pg,t in ps:
            here={k:v for k,v in places.items() if k in t}
            for k in here: used[k]=used.get(k,0)+t.count(k)
            t,c,ctx,q=detach(t,ctx,here); t,c=inward(*tidy(t,c))
            for x in c:
                k=(no,x[2])
                if k in notes: used[k]=used.get(k,0)+1; x[2]=notes[k]
            doubts+=[(no,*x) for x in q]
            for a,b in SPELLED.get(id,{}).items():
                if a in t: used[a]=used.get(a,0)+1; r,_,_=parse(b); c=sorted(c+[[t.index(a),len(a),a,r]],key=lambda x:x[0])
            if not t: # a line that is only a reference belongs to the paragraph above
                done[-1]['c']+=[[len(done[-1]['t']),0,l,r] for _,_,l,r in c]; continue
            done.append(dict(pg=pg,t=t,c=based+c)); based=[]
        out.append(dict(no=no,title=title,paras=done))
    bad=[(m[0],used.get(i,0)) for i,m in enumerate(mends) if used.get(i,0)!=1]+[(k,used.get(k,0)) for k in [*places,*SPELLED.get(id,{}),*notes] if used.get(k,0)!=1]
    assert not bad,(id,'table lines that do not fit once',bad)
    n=[c['no'] for c in out if c['no']]; assert n==[str(i+1) for i in range(BOOK_LIST[id][2])],n
    return dict(id=id,**BOOK_LIST[id][1],chapters=out),doubts,left
# --- checks: python3 thml.py --check -------------------------------------------------------------------------------------------------------------------------------
_tok2=re.compile(r'[^\W\d_]+|\d+')
def tokens(s): return _tok2.findall(html.unescape(s))
# words a removed label may hold beside the names of Bible books and figures; anything else would be a word of hers
APPARATUS={'verse','verses','chapter','chapters','see','also','read','compare','margin','and','to','r','v','a'}
def whole_text(p):
    """the paragraph with the removed labels back in their places"""
    o='';at=0
    for pos,n,l,_ in p['c']:
        if pos>=0 and not n: o+=p['t'][at:pos]+' '+l+' '; at=pos
    return o+p['t'][at:]
def check(b):
    """what must hold for the data as written; prints what does not. The .txt of the same book is read on its own, without the parser above."""
    import difflib
    id=b['id']; bad=0; f=BOOK_LIST[id][0]
    def say(*x):
        nonlocal bad
        bad+=1; print('   CHECK',id,*x)
    # 1. every word and figure of the .txt is there, in its order, but for the mends of the table
    s=open(f'{SRC}/{id}/{f}.txt',encoding='utf8').read(); parts={}
    for x in re.split(r'\n\s*_{20,}\s*\n',s):
        m=re.match(r'\s*(?:Chapter\s+(\d+)\b|(The Vineyard of the Lord)\n)',x)
        if m: parts.setdefault(m[1] or '',x)
    old=[(tokens(x),tokens(re.sub(r'\\j|\\p\d+ ','',y))) for x,y,_ in [*MENDS.get(id,()),*EARLY.get(id,()),*((a,b,c) for c,a,b in NOTES.get(id,()))]]; mended=n=0
    for c in b['chapters']:
        A=tokens(parts.get(c['no'],'')); n+=len(A)
        B=(['Chapter',c['no']] if c['no'] else [])+tokens(c['title'])+[w for p in c['paras'] for pos,_,l,_ in p['c'] if pos<0 for w in tokens(l)]+[w for p in c['paras'] for w in tokens(whole_text(p))]
        for k,i,j,x,y in difflib.SequenceMatcher(None,A,B,autojunk=False).get_opcodes():
            if k=='equal': continue
            near=lambda L,u,v,w: L[max(0,u-max(9,len(w))):v+max(9,len(w))]; has=lambda u,w: any(u[z:z+len(w)]==w for z in range(len(u)-len(w)+1))
            if any(o!=w and has(near(A,i,j,o),o) and has(near(B,x,y,w),w) for o,w in old): mended+=1
            else: say('words',c['no'],'| .txt:',' '.join(A[max(0,i-4):j+4])[:300],'| here:',' '.join(B[max(0,x-4):y+4])[:300])
    # 2. what was taken out is reference and nothing else
    names={w for x in NAME for w in tokens(x)}|{'the'}
    lab=0
    for c in b['chapters']:
        for p in c['paras']:
            for pos,k,l,_ in p['c']:
                if pos>=0 and not k:
                    lab+=1; w=[x for x in tokens(l) if not x.isdigit() and x.lower() not in APPARATUS|names]
                    if w: say('label',c['no'],l,w)
    # 3. every verse named by the file’s own tags (osisRef) is cited in the same chapter, but for the tags known to be wrong
    x=open(f'{SRC}/{id}/{f}.xml',encoding='utf8').read(); x=x[x.index('<ThML.body>'):x.index('title="Indexes"')]; no=None; tags=0; cited={c['no']:{v for p in c['paras'] for q in p['c'] for v0,v1 in q[3] for v in range(v0,v1+1)} for c in b['chapters']}; odd=[]
    for m in re.finditer(r'<div[12] title="([^"]*)"|osisRef="([^"]*)"',x):
        if m[1] is not None: k=re.match(r'\s*(?:Chapter (\d+)\.|(Introduction))',m[1]); no=(k[1] or '') if k else None; continue
        if no is None: continue
        for o in m[2].split():
            tags+=1; r=osis(o)
            if r is None or not set(range(r[0],r[1]+1))<=cited[no]: odd.append((no,o.replace('Bible:','')))
    if len(odd)!=ODD_TAGS[id]: say('tags',len(odd),'differ, not',ODD_TAGS[id],odd)
    # 4. quotation marks: opened and closed in turn; a quotation may run on over paragraphs that open with a mark of their own, or over the stanzas of a poem
    for c in b['chapters']:
        for i,p in enumerate(c['paras']):
            t=re.sub(r'\[“[^“”]*”[^\[\]]*\]','',p['t']); d=0; nx=c['paras'][i+1]['t'] if i+1<len(c['paras']) else ''
            for j,ch in enumerate(t):
                if ch=='“':
                    if d and id!='PK' or j and t[j-1] not in ' —([‘' or t[j+1:j+2] in ' ”': say('open mark',c['no'],i,t[max(0,j-40):j+30])
                    d=1
                elif ch=='”':
                    if not d or t[j-1]==' ' or t[j+1:j+2] not in ('',*' —)].,;:?!’'): say('closing mark',c['no'],i,t[max(0,j-40):j+30])
                    d=0
            if d and not nx.startswith('“'): say('never closed',c['no'],i,t[-60:])
            # 5. nothing left over: signs, spaces, spelled-out markup, a sentence broken by a removed label
            t=p['t']
            for m in re.finditer(r'[^A-Za-zÀ-ÿ0-9 .,;:?!“”‘’()\[\]—–\-]|\s[.,;:?!](?!\.\.)|,,|;;|\(\s|\s\)|\(\)|\[\]|[a-z][.?!,;][A-Za-z]|(?<!\.)\.\.(?!\.)',t): say('sign',c['no'],i,repr(t[max(0,m.start()-40):m.end()+30]))
            if not re.search(r'[.?!:,;—”’)\]]$',t): say('end',c['no'],i,t[-60:])
    # 6. pages: the book opens where the print does; the marks rise one by one but for the plates, and no paragraph lies further on than that allows
    pg=[(c['no'],i,p['pg']) for c in b['chapters'] for i,p in enumerate(c['paras'])]; opens=next(v for no,_,v in pg if no=='1'); plates=PLATES.get(id,[])
    if opens!=FIRST_PAGE[id]: say('page','chapter 1 begins on',opens,'not',FIRST_PAGE[id])
    for no,i,v in pg:
        if v<1: say('page',no,i,'has none')
    y=x
    for o,w,_ in SOURCE.get(id,()): y=y.replace(o,w)
    marks=[int(m) for m in re.findall(r'<pb n="(\d+)"',y)]; marks=marks[next(i for i,m in enumerate(marks) if m>=pg[0][2]):]
    gaps=[(u,v) for u,v in zip(marks,marks[1:]) if not 1<=v-u<=2]
    if gaps!=plates: say('page marks',sorted(set(gaps)^set(plates)))
    for (_,_,u),(no,i,v) in zip(pg,pg[1:]):
        far=v-u-sum(q-o-1 for o,q in plates if u<=o and q<=v)
        if v<u or far>2+(i==0 and v%2): say('page',no,i,'jumps from',u,'to',v)  # a chapter that opens on a right-hand page may have a blank one before it
    # 7. chapter titles against the names the file gives its divisions
    div={m[1] or '':html.unescape(m[2]) for m in re.finditer(r'<div[12] title="\s*(?:Chapter (\d+)\.|Introduction[.:]?)\s*([^"]*)"',x)}; bare=lambda t: re.sub(r'\W','',t).lower()
    d=[(c['no'],c['title'],div.get(c['no'])) for c in b['chapters'] if bare(c['title'])!=bare(div.get(c['no'],'')) and (id,c['no']) not in TITLE_SLIPS]
    if d: say('titles',d)
    print(f'   {id}: {n} words and figures of the .txt found in order, {mended} places differ by a mend; {lab} labels hold nothing but references; {tags} tags, {len(odd)} known to be wrong; '+('all well' if not bad else f'{bad} to look at'))
    return bad
OSIS='Gen Exod Lev Num Deut Josh Judg Ruth 1Sam 2Sam 1Kgs 2Kgs 1Chr 2Chr Ezra Neh Esth Job Ps Prov Eccl Song Isa Jer Lam Ezek Dan Hos Joel Amos Obad Jonah Mic Nah Hab Zeph Hag Zech Mal Matt Mark Luke John Acts Rom 1Cor 2Cor Gal Eph Phil Col 1Thess 2Thess 1Tim 2Tim Titus Phlm Heb Jas 1Pet 2Pet 1John 2John 3John Jude Rev'.split()
def osis(o):
    """Bible:Isa.40.1-Isa.40.5 -> its verses, or None"""
    a=[y.split('.') for y in o.replace('Bible:','').split('-')]; p,q=a[0],a[-1]; k=OSIS.index(p[0]) if p[0] in OSIS else None
    if k is None or len(p)<2: return None
    return rng(k,int(p[1]),int(p[2]) if len(p)>2 else None,int(q[1]),int(q[2]) if len(q)>2 else None)
# tags of the file that name a wrong or impossible place, all looked at one by one: the number for each book. Among them SC 2, DA 7 and AA 1 for verses that
# only the later printing cites (EARLY)
ODD_TAGS=dict(SC=2,DA=12,AA=6,PK=21)
# the page on which chapter 1 begins (seen in the scans: SC 1908, DA 1898, AA 1911, PK 1917)
FIRST_PAGE=dict(SC=9,DA=19,AA=9,PK=25)
# (last page before, first page after): plates and title leaves that are counted but bear no text of the book; for each, the scans of 1898 and of PK (old plates) show no numbered page between
PLATES=dict(
 DA=[(38,43),(44,47),(52,55),(92,97),(126,129),(158,161),(168,171),(184,187),(225,231),(246,249),(302,305),(344,347),(371,377),(422,425),(442,447),(480,483),(490,493),(500,503),(512,515),(520,523),(530,533),(542,547),(560,563),(572,575),(584,587),(646,649),(656,659),(664,667),(680,685),(690,693),(700,703),(746,749),(764,769),(782,785),(790,793),(796,799),(812,815)],
 PK=[(42,45),(102,105),(144,147),(192,195),(246,249),(288,291),(316,319),(356,359),(402,405),(466,469),(494,497),(524,527),(560,563),(602,605),(662,665)])
# chapters whose division name is mistyped in the file; the printed heading is right
TITLE_SLIPS={('DA','2'),('DA','58'),('DA','87'),('PK','4'),('PK','7'),('PK','15')}
if __name__=='__main__':
    a=[x for x in sys.argv[1:] if x!='--check']; bad=0
    for id in a or BOOK_LIST:
        b,doubts,left=book(id); save(b)
        for x in doubts: print('   doubt',*x)
        if '--check' in sys.argv: bad+=check(b)+len(doubts)
    sys.exit(bad>0)
