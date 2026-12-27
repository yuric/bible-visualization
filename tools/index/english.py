"""Build the word index for the Bible page (the format is described in README.md).
usage: python3 -I english.py                   (about 7 s; run base.py and align.py once before)
       python3 -I english.py FIXDIR OUTDIR     trial run: writes its data to OUTDIR

The curated decisions are the plain tables below. Corrections go in fixes/*.json (read in file-name order, applied after the
tables), so this file need not change. Keys of a fix file, all optional:
  "move":    {"form": "headword"}         put a spelling in another family; "" = uncounted. Headwords starting with a capital are names.
  "stop":    ["form"]   "unstop": ["form"]
  "rename":  {"old headword": "new"}      rename a whole family, or merge it into an existing one; "" = uncounted
  "p":       {"Headword": 0 or 1}         1 = name of a person, place or people
  "related": [["head","head",...]]        every word of the group points at the others    "unrelated": [["head","head"]]  removes a link
  "split":   [{"forms":"a b","to":"head (sense)","s":"H1 G2","re":"regex on 'left3 <form> right3'","not":"regex"}]
             s OR re must fit (with "both":1 s AND re), "not" and "nots":"H1" exclude; to "" = uncounted. A capital form fits that spelling only.
  "token":   [["Genesis 1:1","form",1,"headword"]]   one token: nth (1 = first) use of the form in the verse; "" = uncounted
  "drop":    [["Headword","H559"]]        false alignment: those tokens get no original word (255)
  "repoint": [["Headword","H6240","H6483"]]          those tokens belong to the second number instead
            a repoint counts only in verses that hold the second number (unless given as ["Headword","H1","H2","always"]); elsewhere the
            token gets no original word, and the report lists the verse. "H7626|H4294" = whichever of the two the verse holds
  "pair":    [["Genesis 1:1","form",1,"H559"]]       one token: the original word behind it; "" = none
  "lemma":   {"H3176":"yāḥal"}            transliteration to show for that lexicon key
Order: split, move/stop/unstop, rename, token, then p, related, drop/repoint, lemma. Headwords may be the draft's even if another file
renames them. When two files disagree the later file wins and the conflict is printed. Entries that match nothing, are malformed, or would
change the families the rules fix (love, Jesus, Adam, God, Lord) are printed and skipped. The list is also in cache/fixes_report.txt.
"""
import unicodedata,sys,re,json,gzip,pickle,collections,glob,os,subprocess
HERE=os.path.dirname(os.path.abspath(__file__)); OUT=os.path.normpath(HERE+'/../../data'); FIXDIR=HERE+'/fixes'
if len(sys.argv)==3: FIXDIR,OUT=map(os.path.abspath,sys.argv[1:])       # trial run: other fix folder, other output folder
NOTEDIR=HERE+'/cache'
sys.path.insert(0,HERE)
from guess import guess
from verses import verses

# ====================================================================== curated tables
# ---- handle these after the content-word disambiguation pass
STOP=set('''
a an the o oh ah aha ha
i me my mine myself we us our ours ourselves you your yours yourself yourselves he him his himself she her hers herself it its itself
they them their theirs themselves oneself who whom whose whoever whomever which whichever what whatever whatsoever
this that these those someone somebody something anyone anybody anything everyone everybody everything no none nobody nothing
all any some each every both either neither another other others such same own ones
of to in on at by for from with without within into onto unto upon up down out off over under above below beneath underneath beside besides
between among amid behind beyond before after against toward towards through throughout across along alongside around about near-by
during until till since except despite concerning regarding according per via plus than as like unlike opposite atop inside outside regardless
and or but nor if because so then though although while whereas whether unless lest yet however therefore thus hence moreover furthermore
nevertheless otherwise instead meanwhile also too additionally consequently accordingly conversely likewise inasmuch afterward afterwards rather
thereby therein thereof thereafter hereby hereafter whereby wherever whenever when where why how there here
am is are was were be been being do does did done doing have has had having will would shall should may might can could cannot must ought let lets
not never very quite just only even still ever already now indeed else away forth back aside somewhat somehow
elsewhere everywhere nowhere anywhere somewhere more most co non
'''.split())
# ---- "headword: forms" where spelling rules and the tagger are not enough
MERGE='''
love: love loved loves loving beloved lover lovers
god: god gods
lord: lord lords lording
born: born
better: better best
worse: worse worst
bend: bend bends bending bent
break: break breaks breaking broke broken
feed: feed feeds feeding fed
fee: fee fees
feel: feel feels feeling felt
flee: flee flees fleeing fled
mislead: mislead misleads misleading misled
drive: drive drives driving drove driven
drove: droves
speak: speak speaks speaking spoken spoke
spoke (of a wheel): spokes
strike: strike strikes striking struck stricken
swear: swear swears swearing swore sworn
tread: tread treads treading trod trodden
withdraw: withdraw withdrew withdrawn withdrawing withdraws
overtake: overtake overtakes overtook overtaken
overgrow: overgrow overgrown
breed: breed breeds breeding bred
shave: shave shaved shaves shaving shaven
undergo: undergo undergoing
slay: slay slays slew slain slaying slayed
burn: burn burns burned burning burnt
spring (leap up): sprang springing
heed: heed heeds heeded heeding
seed: seed seeds
weed: weed weeds
shed: shed sheds shedding
people: people peoples
person: person persons
thing: thing things
news: news
later: later
late: late latest
evening: evening evenings
clothes: clothes
clothing: clothing
clothe: clothe clothed
offering: offering offerings
offer: offer offers offered
beginning: beginning beginnings
blessing: blessing blessings
dwelling: dwelling dwellings
building: building buildings
meeting: meeting meetings
understanding: understanding
wedding: wedding weddings
belongings: belongings
belong: belong belongs belonged belonging
being (creature): beings
crooked: crooked
wicked: wicked
wick: wick wicks
earring: earring earrings
saint: saint saints
polish: polish polished
union: union
mina: mina minas
myrtle: myrtle myrtles
omer: omer omers
brook: brook brooks
fowler: fowler fowlers
naive: naive
riches: riches
rich: rich richer richest
goods: goods
good: good
ashes: ash ashes
loins: loin loins
bowels: bowel bowels
trousers: trouser trousers
daric: darics
gerah: gerahs
birthstool: birthstools
conjurer: conjurers
condemner: condemners
dispossessor: dispossessors
fatling: fatling fatlings
firepan: firepans
harlotry: harlotries
grumbler: grumblers
reveler: revelers
sheepherder: sheepherders
sheepshearer: sheepshearers
slingstone: slingstones
tentmaker: tentmakers
vinedresser: vinedressers
waterpot: waterpots
manservant: manservant menservants
metalsmith: metalsmiths
passerby: passerby passersby
phylactery: phylacteries
armlet: armlets
bypath: bypaths
stadia: stadia
mount: mount
mount (climb or set): mounted mounts mounting
mountings: mountings
far: far farther farthest
less: less least lesser
smooth: smooth smoother
sharp: sharp sharper
thin: thin thinner
soft: soft softer
untie: untie untied unties untying
lie: lie lies lying lain
lie (untruth): lied
lay: lay lays laid laying
left (direction): left-hand
fast (go without food): fast fasted fasting fasts
fast: faster
kind (sort): kind kinds
well (water): wells
well: well
welled: welled
bear: bear bears bearing bore borne
bore (drill): bored
bow (weapon): bows
bow: bow bowed bowing
tear (weeping): tears
tear: tear tore torn tearing
rise: rise rises rising rose risen arise-
saw (tool): saws sawed sawn
fell (cut down): felled
found (establish): founded founds founding
found: found-
host: host hosts
host (at a meal): hosted
cross: cross crossed crosses crossing
desert: desert deserts
desert (abandon): deserted deserting
last (endure): lasting lasted lasts
last: last
leaf: leaf leafs
leave: leave leaves left leaving
life: life lives
live: live lived living
rear (raise): reared
season (with salt): seasoned
swallow: swallow swallows swallowed swallowing
wage (war): waged waging wage
wages: wages
wave (sea): waves
wave: wave waved waving
arm (weapons): armed arming
board (a ship): boarded
close (shut): closed closing
close: close closer closest
contents: contents
content: content contented
crow: crow crowed crows
fine (penalty): fined fines
fine: fine finer finest
fleeting: fleeting
lap (drink): lapped
mine (dig): mined
post (position): posted posting
post: post posts
pound (weight): pounds
pound: pound pounded pounding
ring (sound): rang ringing
ring: ring rings ringed
row (a boat): rowed rowing
shoot (of a plant): shoots
shoot: shoot shot shooting
story (of a building): stories
till: tilled tilling
light (not heavy): lighter
light: light lights lit
lighten: lighten lightened
like (enjoy): liked
own (possess): owned owns
long (yearn): longed longing longs longings
long: long longer longest
low: low lower- lowest
lower: lower lowered lowering lowers
lowing: lowing
please: please pleased pleases pleasing
thought: thoughts
think: think thinks thinking thought
back (of the body): backs
will (purpose): willed
willing: willing
minister: minister ministers ministered ministering
manned: manned
footing: footing
stocks: stocks
furnishings: furnishings
fittings: fittings
settings: settings
soundings: soundings
holdings: holdings
sayings: sayings
aged: aged
age: age ages aging
mind: mind minds minded
heart: heart hearts hearted
neck: neck necks necked
hand: hand hands handed handing handers
temper: temper tempered
skin: skin skins skinned
edge: edge edges edged
color: color colors colored
side: side sides sided siding
foot: foot feet footed
hair: hair hairs haired
horn: horn horns horned
tongue: tongue tongues tongued
stain: stain stains stained
breathe: breathe breathes breathed breathing
hater: hater haters
prong: prong pronged
plate: plate plates plated plating
godlike: godlike
lead: lead leads led leading
smoke: smoke smoking
sit: sit sits sat sitting
sin: sin sins sinned sinning
anoint: anoint anoints anointed anointing
unite: unite unites united uniting
moon: moon moons
tabernacle: tabernacle tabernacles
haven: haven havens
tavern: tavern taverns
sweat: sweat
work: work works worked working
wrought: wrought
fly: fly flies flew flying flown
flow: flow flows flowed flowing
see: see sees saw seen seeing
find: find finds found finding
fall: fall falls fell fallen falling
grind: grind grinds grinding
ground: ground grounded
wind: wind winds
wound: wound wounds wounded wounding
year: year years
half: half halves
tenth: tenth tenths
fifth: fifth fifths
third: third thirds
fourth: fourth fourths
two: two
greater-: 
well-being: well-being
self-control: self-control self-controlled
cross-examine: cross-examines
fortune-teller: fortune-teller fortune-tellers
fortune-telling: fortune-telling
non-Greek: non-greeks
mother-of-pearl: mother-of-pearl
father-in-law: father-in-law fathers-in-law
mother-in-law: mother-in-law mothers-in-law
daughter-in-law: daughter-in-law daughters-in-law
son-in-law: son-in-law sons-in-law
brother-in-law: brother-in-law brothers-in-law
sister-in-law: sister-in-law
self-indulgence: self-indulgence
self-seeking: self-seeking
self-willed: self-willed
self-important: self-important
self-condemned: self-condemned
self-prescribed: self-prescribed
ill-gotten: ill-gotten
ill-tempered: ill-tempered
long-winded: long-winded
'''
# ---- spelled with a capital everywhere in this translation, but not the name of a person, place or people (p = 0)
CAP_NOT_NAME=set('''God Lord Sabbath Passover Scripture Selah Chronicles Hallelujah Jubilee Rabbi Rabboni Maskil Miktam Shiggaion Shigionoth Sheminith Gittith
Alamoth Leannoth Higgaion Urim Thummim Purim Pur Abyss Messiah Magi Nephilim Pentecost Alpha Omega Baptist Behemoth Leviathan Shibboleth Sibboleth Mene
Tekel Parsin Peres Corban Eloi Talitha Ephphatha Raca Abba Hosanna Paradise Praetorium Tartan Rabsaris Rabmag Rabshakeh Abib Ziv Nisan Adar Bul Ethanim
Chislev Tebeth Shebat Sivan Elul Pleiades Orion Judaism Zealot Nehushtan Zoheleth- Sakkuth- Nazirite'''.split())
# ---- always capitalised in the text, but ordinary words: shown in lower case
LOWER=set('''creator protector revealer repairer restorer emperor excellency imperial northeaster originator deity assassins freedmen treatise ingathering
unsandaled moons havens forum taverns dispersion tabernacles wadi hosanna- alas meanwhile resume muster bracing hitch tuck regaining uncontrolled memorandum
hangings beverages lowborn endow acquitting invest indifferent deploy polish forge wrought assuming unrolling dressing unwrap foreseeing eventually sirs
pretending outdo individuals conversely assuredly evidently sometimes'''.split())
# ---- capital forms that merge into one family although spelled differently
NAME_MERGE={'LORD':'Lord','Christs':'Christ','GOD':'God','Wadis':'wadi','JESUS':'Jesus'}
# ---- names that look like an ordinary word: capital form, Strong's numbers of the name, headword
NAME_VS_WORD=[('Lot','H3876 G3091 *','Lot'),('Mark','G3138','Mark'),('Ram','H7410','Ram'),('Sin','H5512','Sin (wilderness)'),('Put','H6316','Put'),
 ('On','H204 H203','On'),('So','H5471','So (king of Egypt)'),('Ephah','H5891','Ephah'),('Ephod','H641','Ephod'),('Cherub','H3743','Cherub (town)'),
 ('Iron','H3375','Iron (town)'),('Madmen','H4086','Madmen (town)')]
# ---- one spelling, two meanings. First rule that fits a token wins; everything else follows the form table.
# s = Strong's numbers, re / not = pattern on 'left3 <form> right3' (matched in the case of the text)
SPLIT=[
 dict(forms='well',to='',re=r'\b[Aa]s <well>'),
 dict(forms='order',to='',re=r'\b[Ii]n <order> (to|that|not|for)\b'),
 dict(forms='one',to='',nots='H259 H2298 G1520 G3391'),
 dict(forms='left',to='left (direction)',s='H8040 H8041 H8042 G2176 G710'),
 dict(forms='left',to='left (direction)',re=r'(right (or|and|nor) (to |on )?(the )?|to the |(on|at|in) (the|his|her|your|my|its|His|Your) |the right and the )<left>( |$)|<left> (hand|side|palm|arm|foot|thumb|cheek)|left-hand'),
 dict(forms='right',to='right (direction)',s='H3225 H3227 H3231 H3233 G1188 H541'),
 dict(forms='right',to='right (direction)',re=r'<right> (hands?|side|arm|foot|eye|ear|earlobe|thumb|cheek|thigh|shoulder)\b|(to|on|at) the <right>( or| and| so| if| of|$)|the <right> (or|and) (to |the )?left|on the <right>'),
 dict(forms='bear bears',to='bear (animal)',s='H1677 H1678 G715 H5906'),
 dict(forms='lead',to='lead (metal)',s='H5777'),
 dict(forms='well',to='well (water)',s='H875 H953 H877 G5421 H4726'),
 dict(forms='well',to='well (water)',re=r'(another|the|Jacob’s|the entrance of the) <well>( and they| of the| was there| It was|$)|to the <well>|[Tt]he <Well>'),
 dict(forms='fast',to='fast',s='H2388 H1692 G2902 H1695 H539 H270 G2043 G2722 H7043'),
 dict(forms='kind',to='kind',s='H2603 G5543 H1755 H2623 H2617 G2573 G5541 G2261 G18 H1576 H7965'),
 dict(forms='kind',to='kind',re=r'speaking <kind>|<kind> (words|to the|man|word|deeds|enough|and submissive)|<kind> to (one|everyone|him|her|you|them)',nt=r'of <kind>'),
 dict(forms='lie lies lying',to='lie (untruth)',s='H8267 H3576 G5574 G5579 H3584 H7723 H3577 H3585 H8266 G893 H1696 H1697 H561 G2980 G846'),
 dict(forms='lay',to='lie',s='H7901 H7257 H693 H3318 H7290 H5307 H3427 H5704 H6174 H4191 H3331 H3581 H7258 H6808 H1818 H7665 H5922 H2470 G2749 G906 G770 G2621 G455',nt=r'(will|not|to|shall|and|I|may) <lay> (waste|siege|hands?|hold|claim|the|My|a)\b'),
 dict(forms='lay',to='lie',re=r'(territory|inheritance|Midian) <lay> (within|below)|<lay> down (when|to|with|or)'),
 dict(forms='bow',to='bow (of a ship)',s='G4408'),
 dict(forms='bow bows',to='bow',re=r'<bows> down'),
 dict(forms='bow',to='bow (weapon)',s='H7198 H7189 H1869 H3499 H3027 H4340 G5115'),
 dict(forms='tears',to='tear',s='H2963 H2040 H5422 H5255 G4977'),
 dict(forms='tear',to='tear (weeping)',re=r'every <tear>'),
 dict(forms='rose',to='rose (flower)',s='H2261'),
 dict(forms='saw',to='saw (tool)',s='H4883'),
 dict(forms='winds',to='wind (turn)',s='H5437'),
 dict(forms='host',to='host (at a meal)',s='G2564 G4160'),
 dict(forms='cross',to='cross (of Christ)',s='G4716 G4362 G846'),
 dict(forms='desert deserts',to='desert (abandon)',s='H6327 H5800'),
 dict(forms='last',to='last (endure)',re=r'(will|would|shall|may|can|cannot|to|not) <last>',nt=r'first to <last>'),
 dict(forms='leaves',to='leaf',s='H5929 G5444 H6074 H5287 G4261'),
 dict(forms='lives',to='life',re=r'(save|saved|spare|preserve|made|their|our|your|Your|own|undisciplined|quiet|godly|the|all your|all our|all their) <lives>',nt=r'(surely as|by) the <lives>'),
 dict(forms='lives',to='live',nots='H5315 G5590'),
 dict(forms='grave',to='grave (serious)',s='H7235'),
 dict(forms='ground',to='grind',s='H1638 H1854 H2912 H7833 H1851'),
 dict(forms='hail',to='hail (greeting)',s='G5463'),
 dict(forms='lean',to='lean (thin)',s='H7330 H3584'),
 dict(forms='mortar',to='mortar (bowl)',s='H4085 H4388'),
 dict(forms='palm palms',to='palm (of the hand)',s='H3709'),
 dict(forms='pen',to='pen (for writing)',s='H5842 G2762 G2563'),
 dict(forms='pitch',to='pitch (tar)',s='H2203 H3724'),
 dict(forms='plot plots',to='plot (of land)',s='H2513 H2506 G5564 H5567 H5194'),
 dict(forms='plot',to='plot (of land)',re=r'<plot> of (ground|land)'),
 dict(forms='rash',to='rash (on the skin)',s='H4556 H5597 H1618 H933'),
 dict(forms='refuse',to='refuse (rubbish)',s='H5478 H3973 G4067'),
 dict(forms='season',to='season (with salt)',s='H4414 G741'),
 dict(forms='sound',to='sound (healthy)',s='G5198 H8454 G4993 H2134'),
 dict(forms='sound',to='sound (healthy)',re=r'<sound> (doctrine|judgment|wisdom|minds?|instruction|teaching|guidance|discretion|insight|asleep|and I)|safe and <sound>|<sound> answer|is not <sound>'),
 dict(forms='stern',to='stern (of a ship)',s='G4403'),
 dict(forms='stick sticks',to='stick (cling)',s='H1692 H748'),
 dict(forms='swallow',to='swallow (bird)',s='H1866 H5483 H5693'),
 dict(forms='spring',to='spring (season)',s='H8666 H4456 H3138 H8622 H7241 G3797'),
 dict(forms='spring',to='spring (season)',re=r'<spring> crop'),
 dict(forms='spring springs',to='spring (leap up)',re=r'<springs?> (up|forth)\b|(will|shall|may|not|others) <spring> from|<springs> from'),
 dict(forms='spring',to='spring (leap up)',s='H6779 H3318 H5927 G2186 H3588'),
 dict(forms='temple temples',to='temple (of the head)',s='H7541 H6285'),
 dict(forms='utter',to='utter (complete)',s='H887 H5006 H5890 H3605 H653 H1961 H1322 H7589 H7022 H2764 G3650'),
 dict(forms='wage',to='wages',s='H6468'),
 dict(forms='wages',to='wage (war)',s='G4170'),
 dict(forms='wave',to='wave (sea)',s='H2487 G2830'),
 dict(forms='arms',to='arm (weapons)',s='H2296 H6817'),
 dict(forms='board',to='board (a ship)',re=r'on <board>'),
 dict(forms='bank',to='bank (for money)',s='G5132'),
 dict(forms='chest chests',to='chest (of the body)',s='H3820 H2306 H996 G3149 H5458 G4738'),
 dict(forms='close',to='close (shut)',s='H7896 H5462 H6113 H332 H8173 H3680 H5956',nt=r'pay <close>'),
 dict(forms='ears',to='ear (of grain)',s='H7641'),
 dict(forms='fine',to='fine (penalty)',s='H6064'),
 dict(forms='fleet',to='fleet (swift)',s='H7031'),
 dict(forms='hide hides',to='hide (skin)',s='H5785'),
 dict(forms='flies fly',to='fly (insect)',s='H6157 H2070'),
 dict(forms='lap',to='lap (drink)',s='H3952'),
 dict(forms='log',to='log (measure)',s='H3849'),
 dict(forms='mine',to='mine (dig)',s='H4161'),
 dict(forms='mount',to='mount (climb or set)',s='H5927 H5437 H4390 H1961 H5921 H4394 H5414 H7760 H5375'),
 dict(forms='nail nails',to='nail (of the finger)',s='H6856 H2953'),
 dict(forms='post posts',to='post (position)',s='H4931 H6485 H4725 H5975 H2388 H5977 H5656 H4929'),
 dict(forms='posts',to='post (position)',re=r'who <posts> security'),
 dict(forms='close',to='close (shut)',re=r'to a <close>'),
 dict(forms='pounds',to='pound',s='H2729 H5503 H2342 H1993'),
 dict(forms='race',to='race (people)',s='H4464'),
 dict(forms='ring rings',to='ring (sound)',s='H7442 H6750 G1837 G191 H1949'),
 dict(forms='row',to='row (a boat)',s='H1980 G1643'),
 dict(forms='scale scales',to='scale (of a fish)',s='H7193 H4043 H259 G3013'),
 dict(forms='scale scales',to='scale (climb)',s='H1801 H5927 H6805'),
 dict(forms='shoot',to='shoot (of a plant)',s='H2415 H3126 H3242 H3947 G65'),
 dict(forms='story',to='story (of a building)',s='H8481 G5152'),
 dict(forms='till',to='till',s='H5647'),
 dict(forms='train',to='train (of a robe)',s='H7757'),
 dict(forms='meal',to='meal (flour)',s='H7058'),
 dict(forms='light',to='light (not heavy)',s='G1645 H7043'),
 dict(forms='like',to='like (enjoy)',s='H2654 G1014 G2309'),
 dict(forms='own',to='own (possess)',re=r'(everything|all) (that )?(you|they) <own>|for you <own> the right'),
 dict(forms='still',to='still (quiet)',s='H8252 H1826 H2790 H2013 H1827 H7503 G5392 G2476 H7623 H5975 H7674'),
 dict(forms='just',to='just (right)',s='G1342 H4941 H6662 H6664 H6663 G1738 H3477'),
 dict(forms='back',to='back (of the body)',s='H1458 H1465 H1354 H1460 H6203 H1355 H2415 H268',re=r'(his|My|my|your|Your|its|the) <back>',both=1),
 dict(forms='back',to='back (of the body)',re=r'(out|turns|turned|and) (his|its) <back> (and he fell|on|in|had)'),
 dict(forms='will',to='will (testament)',s='G1242'),
 dict(forms='will',to='will (purpose)',s='G2307 G2308 G1013 G1635 G427 G1595 G2133 H7470'),
 dict(forms='will',to='will (purpose)',s='H7522 H5315 H6310 H7307 H2654 G2596',re=r'(the|do His|do Your|His|My|LORD’s) <will>',both=1),
 dict(forms='might',to='might (strength)',s='H1369 H5797 H3581 H8632 G2904 G2479 H2389 H5807'),
 dict(forms='might',to='might (strength)',re=r'(men of|Not by) <might>'),
 dict(forms='being',to='being (creature)',re=r'(living|inmost|inner|Divine|human|whole|my) <being>',nt=r'<being> (built|done|led)'),
 dict(forms='long',to='long (yearn)',s='G1971 G1937 H8373 H2442 H7602 H5375 G1973 H3700 H4310 H183'),
 dict(forms='please',to='please (request)',re=r'insisted <[Pp]lease>|now <please> look'),
 dict(forms='please',to='please',s='H7522 G700 G2100 H3190 H2896 H2654 G2101 H2974 H3474 H7521 H5869 H2656 H7797 G2309 G699 G1519 G441 H3427 H185'),
 dict(forms='please',to='please (request)'),
 dict(forms='thought',to='thought',s='H7879 H4284 G3540'),
 dict(forms='sow',to='sow (pig)',s='G5300'),
 dict(forms='rest',to='rest (remainder)',s='H3499 H3498 H7605 H7611 H7606 G3062'),
 dict(forms='rest',to='rest (remainder)',re=r'\b[Tt]he <rest>( |$)',nots='H5117 H4496 H7677 G2663 G372 G425 H5183 H4494 H7673 H7901'),
]
# ---- headwords that are the same word group by derivation (added to the automatic links)
RELATED='''
sin sinner sinful sinfully sinless
faith faithful faithfully faithfulness faithless faithlessness unfaithful unfaithfulness
king kingdom kingship
love lovely loveless unloved unloving peace-loving
grace gracious graciously graceful
mercy merciful merciless
hope hopeless
holy holiness unholy
spirit spiritual spiritually unspiritual spiritist
peace peaceful peaceable peaceably peacemaker peacetime
joy joyful joyfully joyous enjoy enjoyment enjoyable overjoyed
heart heartless brokenhearted wholehearted wholeheartedly fainthearted tenderhearted simplehearted
blood bloodshed bloodguilt bloodthirsty lifeblood bloodstain bloodshot
light enlighten lightning daylight sunlight firelight twilight
water waterless watery floodwater headwater waterfall waterpot
righteous righteousness righteously unrighteous unrighteousness
bear birth born bearer childbearing
born birth firstborn newborn stillborn unborn native-born birthright birthday
die death dead deadly deathly undying
live life alive lifetime living lifeless lifelessness lifeblood
choose choice
speak speech speechless
think thought thoughtlessly
know knowledge unknown foreknowledge acknowledge unknowingly knowledgeable
give gift giver lawgiver
strong strength strengthen strongly stronghold
prophet prophecy prophesy prophetess
believe belief believer unbelief unbelieving unbeliever disbelief disbelieve
priest priesthood priestly
wise wisdom wisely unwise
save savior salvation safe safety safely safekeeping
redeem redeemer redemption
judge judgment
just (right) justice justify justly justification unjust unjustly injustice
true truth truly truthful truthfully truthfulness untrue
worship worshiper
pray prayer
create creator creation creature creativity
obey obedience obedient disobey disobedience disobedient
forgive forgiveness unforgiving
bless blessing blessedness
offer offering
begin beginning
build building builder rebuild
dwell dwelling dweller
meet meeting
understand understanding misunderstand
serve servant service servitude manservant maidservant
slave slavery enslave
sell sale
long length lengthen lengthy lengthwise
wide width widen widely
deep depth deeply
high height heighten highly
angry anger
hate hatred hater hateful
free freedom freely freedman freewill
marry marriage remarry intermarry unmarried
pure purity purify purification purifier impure impurity
clean cleanness cleanse unclean uncleanness
circumcise circumcision uncircumcised uncircumcision
shepherd shepherdess sheep sheepfold sheepskin
God god godly godliness ungodly ungodliness godless goddess
god godly godliness goddess godless
Lord lord
Christ Christian antichrist
baptize baptism Baptist
crucify cross (of Christ)
apostle apostleship archangel-
disciple discipleship discipline
evangelist-
prostitute prostitution
adultery adulterer adulteress adulterous
idol idolater idolatry idolatrous
murder murderer murderous
sorcery sorcerer sorceress
divination diviner
sacrifice sacrificial
anoint anointed-
heaven heavenly
earth earthly earthen earthquake
brother brotherly brotherhood
father fatherless forefather grandfather father-in-law
mother mother-in-law grandmother
daughter granddaughter daughter-in-law
son sonship grandson son-in-law
child childhood childish childbirth childbearing childless grandchild
man mankind
kin kinsman kindred
house household housetop storehouse
will (purpose) willing willingly willful willfully unwilling freewill
might (strength) mighty mightily almighty-
kind kindness kindly
good goodness goods goodwill
better good
bad badly
worse bad
steal thief-
rule ruler
reign-
circumstance-
glory glorious glorify
power powerful powerfully powerless empower overpower
hear hearer overhear
sick sickness sickly
heal healer health healthy unhealthy
weak weakness weaken
poor poorly poverty
rich riches richly enrich richness
humble humility humbly humiliate humiliation
proud pride proudly
wicked wickedness wickedly
evil evildoer
foolish fool foolishness foolishly folly
beloved-
save-
resurrection-
lamb-
steward stewardship
shine sunshine
thirst thirsty
hunger hungry
cloth clothe clothes clothing
end endless endlessly
fear fearful fearfully fearsome fearlessly
Israel Israelite
Jew Jewish Judaism Jewess
Judah Judea Judean
Levi Levite Levitical
Benjamin Benjamite
Egypt Egyptian
Philistia Philistine
Samaria Samaritan
Galilee Galilean
Nazareth Nazarene
Greek Grecian Greece non-Greek
Rome Roman
Ephesus Ephesian
Corinth Corinthians
Thessalonica Thessalonians
Philippi Philippians
Babylon Babylonians
Chaldea Chaldean
Assyria Assyrian
Persia Persian
Macedonia Macedonian
Athens Athenians
Crete Cretans
Cyprus Cypriot
Cyrene Cyrenians
Alexandria Alexandrian
Laodicea Laodiceans
Herod Herodians Herodias
Hebrew Hebraic
Aram Aramean Aramaic
Areopagus Areopagite
Damascus Damascenes
Bethlehem Bethlehemite
Ethiopia Ethiopian
Libya Libyans
Syria Syrian Syrophoenician
Arabia Arab Arabian
Cush Cushite
Gilead Gileadite
Moab Moabite Moabitess
Ammon Ammonite Ammonitess
Rebekah Rebecca
Esh-baal Ish-bosheth
Sabbath-
scribe-
write writer writing-
sing singer song
teach teacher
preach preacher
lead (metal)-
'''
# ---- automatic links that are wrong (pairs of headwords)
NOT_RELATED=[l.split() for l in ('''number numb|corn corner|mast master|bit bitter|let letter|lad ladder|but butter|off offer|tow tower|show shower|man manner|ban banner|bar barren
sum summer|win winter|ham hammer|port porter|ration rational|inn inner|mist mister|arm army|count county|part party|store story|pit pity|tin tiny|lad lady|wear weary|read ready
ear earth|ear early|list listen|cap capital|met metal|leg legal|ten tenant|vent invent|tent intent|sect section|leg legion|port portion|state station|stat station|pass passion|miss mission|not notion
broth brother|moth mother|flow flower|pill pillar|min minor|cell cellar|wit witness|per perish|fin finish|pole polish|cap capable|main remain|ward reward|deem redeem|side reside|store restore|treat retreat
quest request|cover recover|serve reserve|form inform|port import|age image|part impart|ease disease|play display|course discourse|charge discharge|list enlist|sign resign|solve resolve
band bandage|pal pale|late later|stead steady|fat fatal|fat father|rot rotten|over overly|hard harden-|broad broaden-|lord lordly-|just justly-|pet petal|mans mansion|rear rearing|poss possess
back backer|cent center|temp temper|coll collar|pen penal|pen penny|post posterity|pot potent|fir fiery|bush bushy|cart carter|grate gratify|mat matter|plat platter|scat scatter|spat spatter
press impress|pose impose|sent resent|spect respect|spite respite|cord record|bound rebound|fine refine|prove reprove-|proof reproof-|call recall-|fine define|fine confine|pose dispose|miss dismiss
heave heaven|leave leaven|rave raven|leap leaper|reap reaper-|mole molten|bow bowel|tow towel|sap sapling|yearn yearning-|sever several|sever severe|gall gallery|nurse nursery|bond bondage-|corn cornet|pare parent
kin king|sin sing|win wing|be being|see seed|wan want|for fort|fort forty|six sixty-|sever severity|spin spindle|bat bathe|lath lather|tab table|cab cable|fab fable|st stable|un unity|rag rage|gar garment
mine miner|mine minor|mine minister|grave engrave|grave graven|content discontented-|tend tender|tend tendon|butt butter|plan plane|plan plant|star start|bar bark|dress address|quit quite|spar spare|bit bite|lent lentil|rust rustle|purse pursue
lie liar|bed bedeck|till tiller-|ore oral|for foreign|tract distract|tress distress|trust entrust-|gage engage|camp encamp-|tire entire|treat entreat|vision envision-|sure ensure-|dear endear|danger endanger-|title entitle
well wells|wells wellspring|here heresy|hair hairy-|fold unfold|told untold|less lesson|less unless|like unlike|ties untie|do undo|do done|till until|on union|ion ionic|rob robe|robe robber|barb barber|cens censer|purpose repurpose|move remove|mount amount|pain painter|paint pain'''+'''
apple apply|buckle buckler|burn burnish|bell belly|canal cane|capable cape|cape caper|char charity|compass compassion|content contention|content contentious|fact faction|final fine|fine finish|flat flatter|flour flourish
forge forgive|form former|fur fury|fur furious|grate grateful|home homer|import importance|import important|incur incurable|lame lament|metal mete|mill million|mission mist|note notion|outdo outdoor|part party|partly party
passion past|past pastor|pine pinion|pitch pitcher|pond ponder|port portent|prop proper|quart quarter|raft rafter|ramp rampant|ramp rampart|rave ravish|raven ravenous|revel revelation|remiss remission|sand sandal|salvation salve
save savor|several severe|several severity|sickle sickly|singe singer|stag stagger|stall stallion|state stately|stud study|tall tally|trait traitor|utter utterly|verse version|wave waver|wick wicked|well welled|custom customer
kindle kindly|kindle kindness|born stubborn|stub stubborn|city scarcity|scar scarcity|lion rebellion|part partridge|partridge ridge|king planking|plan planking|port portray|rain restrain|rest restrain|rest restore|pleasure sure|plea pleasure
thresh threshold|robe wardrobe|ward wardrobe|host hostage|chief mischief|impale pale|intact tact|insect sect|mistress tress|install stall|intend tend|dissolve solve|dispatch patch|distribute tribute|peal repeal|pair repair|pose repose
port report|resort sort|revile vile|reverse verse|member remember|miss remiss|mission remission|mark remark|immediate mediate|lease release|late relate|restrain strain|restrict strict|resource source|prove reprove|proof reproof
commend recommend|cord discord|close disclose|entrance trance|firm infirm|different indifferent|habit inhabit|call callous|dictate dictation|wood wormwood|liar lie|live liver|lie lily|name namely|pain painter|bank banker|convict conviction
position disposition|disposition position|point repoint|array disarray|play player-|ear ears|carry miscarry|distill till|count country|entry country|appoint disappoint|appointment disappointment|bond bondage-''').replace('\n','|').split('|') if not l.endswith('-')]
NOTES={'Adam':'Not counted: Adam, a town by the Jordan (Joshua 3:16).',
 'Jesus':'Not counted: Bar-Jesus, a sorcerer on Cyprus (Acts 13:6), and Jesus called Justus, a co-worker of Paul (Colossians 4:11).',
 'John':'Counts every John, among them John the Baptist, the apostle John and John Mark.',
 'Mary':'Counts every Mary, among them the mother of Jesus, Mary Magdalene and Mary of Bethany.',
 'James':'Counts every James, among them the son of Zebedee and the brother of Jesus.',
 'Judas':'Counts every Judas, among them Judas Iscariot.',
 'Joseph':'Counts every Joseph, among them the son of Jacob and the husband of Mary.',
 'Simon':'Counts every Simon, among them Simon Peter and Simon the Zealot.',
 'Saul':'Counts King Saul and Saul of Tarsus, also called Paul.',
 'Herod':'Counts every ruler called Herod, among them Herod the Great and Herod Antipas.',
 'Zechariah':'Counts every Zechariah, among them the prophet and the father of John the Baptist.',
 'Judah':'Counts the man, and the tribe and kingdom named after him.',
 'Israel':'Counts the man, first called Jacob, and the people and kingdom named after him.',
 'Benjamin':'Counts the man, and the tribe named after him.',
 'one':'Counted where the Hebrew or Greek has the number one, not in phrases such as “no one” or “the one who”.'}
# ---- headwords shown with a label, because another word differs from them only by its capital
SHOWN={'god':'god (other gods)','lord':'lord (master)'}
# ---- single tokens: verse, form as in the text, nth use in the verse, headword ('' = uncounted)
TOKEN=[('Ecclesiastes 12:5','spring',1,'spring (leap up)'),
 ('Joshua 3:16','Adam',1,'Adam (town)'),('Colossians 4:11','Jesus',1,'Jesus (Justus)'),
 ]
# ---- curated original words
PHILIA='G5368 G5360 G5361 G5366 G866 G5365 G5383 G5377 G5358 G5362 G5363 G5364 G5369 G5381 G5382 G5387 G5388'
CURATED={'love':[('agape','agapē','Greek','The main New Testament word for love. It includes “beloved”.','G25 G26 G27'),
  ('ahav','ʾāhaḇ','Hebrew','The everyday word for love, between people and with God.','H157 H160 H158 H159'),
  ('hesed','ḥeseḏ','Hebrew','Loyal, covenant love. This translation writes “loving devotion”.','H2617'),
  ('dod','dōwḏ','Hebrew','A beloved, or love between lovers.','H1730'),
  ('philia','philia','Greek','Affection and friendship, and compounds such as brotherly love.',PHILIA)],
 'Jesus':[('iesous','Iēsous','Greek','The name itself, written in the Greek text.','G2424')],
 'Adam':[('adam','ʾādām','Hebrew','In Hebrew this is also the ordinary word for a human being.','H120 H121'),('adamG','Adam','Greek','The same name, written in Greek.','G76')]}

# ====================================================================== build
TOK=re.compile(r'[A-Za-z]+(?:[’\-][A-Za-z]+)*')
strip=lambda w:w[:-2] if w.endswith('’s') else w
title=lambda s:s[0].upper()+s[1:].lower()

# The source table often puts a whole phrase on one row and '. . .' on the rows after it (1 Chronicles 24:15: 'to Happizzez' on H6240,
# '. . .' on the name H6483). 'names': a name whose row is not its own moves to such a row right after it, when that row's number is one
# this name has elsewhere, or its transliteration spells the name. 'all': ordinary words too (about 1,077 tokens, not all right). '': off.
PHRASE_ROW='names'
def skel(x):
    x=''.join(c for c in unicodedata.normalize('NFD',x.lower().replace('·','')).replace('š','s') if 'a'<=c<='z')
    for a,b in(('ch','k'),('ph','p'),('th','t'),('sh','s'),('ck','k'),('tz','s'),('c','k'),('q','k'),('z','s'),('x','ks'),('f','p'),('v','b')): x=x.replace(a,b)
    return re.sub(r'(.)\1+',r'\1',re.sub(r'[aeiouhyw]','',x))
def alike(name,tr): a,b=skel(name),skel(tr); return len(a)>1 and len(b)>1 and (a.startswith(b) or b.endswith(a))
def phrase_rows(T,rows,rv):
    """token number -> better row"""
    use=collections.defaultdict(collections.Counter); own=collections.defaultdict(set); out={}
    for v,ti,b,h,k in T:
        if h and k>=0 and rows[k][0]:
            use[rows[k][0]][h]+=1
            if 'proper' in rows[k][3]: own[h].add(rows[k][0])
    dom={s_:c.most_common(1)[0][0] for s_,c in use.items()}
    for x,(v,ti,b,h,k) in enumerate(T):
        if not h or k<0 or h in PROT: continue
        s_=rows[k][0]; name=pflag(h,{})
        if not name and PHRASE_ROW!='all' or name and s_ in own[h] or dom.get(s_)==h or name and 'proper' in rows[k][3]: continue
        n=k+1
        while n<len(rows) and rv[n]==v and rows[n][4]=='. . .' and n<=k+6:
            q=rows[n][0]
            if q!=s_ and (name and q in own[h] or dom.get(q)==h or name and 'proper' in rows[n][3] and alike(b,rows[n][1])): out[x]=n; break
            n+=1
    return out

PROT={'love','Jesus','Adam'}; FIXED=PROT|{'God','Lord','god','lord'}
class Fixes:
    """everything in fixes/, checked entry by entry; nothing in here may stop the build"""
    KEYS='move stop unstop rename p related unrelated split token drop repoint pair lemma'.split()
    def __init__(F):
        F.log=collections.defaultdict(dict); F.form=[]; F.rename={}; F.p={}; F.rel={}; F.split=[]; F.token=[]; F.pair={}; F.tokpair=[]; F.always=set(); F.lemma={}; F.files=0; F.n=collections.Counter()
        for fn in sorted(glob.glob(FIXDIR+'/*.json')):
            f=os.path.basename(fn); F.files+=1
            try: d=json.load(open(fn,encoding='utf8')); assert isinstance(d,dict),'not an object'
            except Exception as e: F.say('unreadable file, skipped',f'{f}: {e}'); continue
            for k,v in d.items():
                if k not in F.KEYS: F.say('unknown key, skipped',f'{f}: {k}'); continue
                if not isinstance(v,dict if k in('move','rename','p','lemma') else list): F.say('malformed, skipped',f'{f}: {k}'); continue
                for e in (v.items() if isinstance(v,dict) else v):
                    try: F.add(k,e,f); F.n[k]+=1
                    except Exception as x: F.say('malformed, skipped',f'{f}: {k} {json.dumps(e,ensure_ascii=False)} ({type(x).__name__} {x})')
    def say(F,kind,text):
        F.log[kind][text]=1
    def put(F,D,name,key,val,f,show=lambda v:repr(v)):
        """later file wins; two files that disagree are reported"""
        if key in D and D[key][0]!=val: F.say('CONFLICT, later file wins',f'{name}: {D[key][1]} says {show(D[key][0])}, {f} says {show(val)}')
        D[key]=(val,f)
    def add(F,k,e,f):
        def word(x):
            assert x is None or isinstance(x,str),'not a string'
            return (x or '').strip()
        def need(x): x=word(x); assert x,'empty'; return x
        quote=lambda x:strip(need(x).replace("'",'’'))
        if k=='move': F.form.append((quote(e[0]),('move',word(e[1])) if word(e[1]) else ('stop',''),f))
        elif k in('stop','unstop'): F.form.append((quote(e),(k,''),f))
        elif k=='rename':
            a,b=need(e[0]),word(e[1])
            if a in FIXED or b in FIXED: F.say('would change a family the rules fix, skipped',f'{f}: rename {a} > {b}')
            elif a!=b: F.put(F.rename,f'rename {a}',a,b,f)
        elif k=='p': assert e[1] in(0,1),'must be 0 or 1'; F.put(F.p,f'p {e[0]}',need(e[0]),int(e[1]),f)
        elif k in('related','unrelated'):
            g=[need(x) for x in e]; assert len(g)>1 and isinstance(e,list),'needs a list of two or more words'
            for a in range(len(g)):
                for b in range(a):
                    if g[a]!=g[b]: F.put(F.rel,f'related {g[b]} / {g[a]}',frozenset((g[a],g[b])),k=='related',f,lambda v:'related' if v else 'unrelated')
        elif k=='split':
            lst=lambda x:x.split() if isinstance(x,str) else [need(y) for y in x]
            bad=set(e)-{'forms','to','s','re','not','nt','nots','both','note','why'}; assert not bad,f'unknown {bad}'
            nt=e.get('not') or e.get('nt')
            r=dict(forms=lst(e['forms']),to=word(e['to']),s=set(lst(e['s'])) if e.get('s') else None,nots=set(lst(e['nots'])) if e.get('nots') else None,re=re.compile(e['re']) if e.get('re') else None,nt=re.compile(nt) if nt else None,both=e.get('both'),file=f,n=len(F.split))
            assert r['forms'],'no forms'; F.split.append(r)
        elif k=='token': v,w,n,h=e; F.token.append((need(v),quote(w),int(n),word(h),f))
        elif k=='pair': v,w,n,s_=e; assert not s_ or re.fullmatch(r'[HG][0-9]+[a-z]?',s_),'not a lexicon number'; F.tokpair.append((need(v),quote(w),int(n),s_,f))
        elif k in('drop','repoint'):
            if k=='repoint' and len(e)==4: assert e[3]=='always'; F.always.add((e[0],e[1])); e=e[:3]
            assert len(e)==(2 if k=='drop' else 3),'wrong length'
            h,s_,t_=need(e[0]),need(e[1]),need(e[2]) if k=='repoint' else ''
            assert not t_ or re.fullmatch(r'[HG][0-9]+[a-z]?([|][HG][0-9]+[a-z]?)*',t_),'not a lexicon number'
            if h in PROT: F.say('would change a family the rules fix, skipped',f'{f}: {k} {h} {s_} {t_}')
            else: F.put(F.pair,f'{h} {s_}',(h,s_),t_,f,lambda v:f'repoint to {v}' if v else 'drop')
        elif k=='lemma': F.put(F.lemma,f'lemma {e[0]}',need(e[0]),need(e[1]),f)
    def show(F):
        out=[f'fixes: {F.files} files, entries read: '+(', '.join(f'{k} {n}' for k,n in F.n.items()) or 'none')]
        for kind,L in sorted(F.log.items()): out+=[f'== {kind}: {len(L)}']+['   '+x for x in L]
        open(NOTEDIR+'/fixes_report.txt','w',encoding='utf8').write('\n'.join(out)+'\n'); print('\n'.join(out))

def bracketed(b,phrase):
    """True when this English word stands only inside [ ] in the table's phrase: the translators supplied it"""
    if '[' not in phrase: return False
    word=re.compile(r'(?<![A-Za-z])'+re.escape(b)+r'(?![A-Za-z])')
    return bool(word.search(phrase)) and not word.search(re.sub(r'\[[^\]]*\]?',' ',phrase))

def fits(r,st_,c):
    """does a split rule fit this token; c() gives its context"""
    if r['nots'] and st_ in r['nots']: return False
    hs=r['s'] is not None and st_ in r['s']; hr=r['re'] is not None and bool(r['re'].search(c()))
    ok=(hs and hr) if r['both'] else (hs or hr or (r['s'] is None and r['re'] is None))
    return ok and not (r['nt'] is not None and r['nt'].search(c()))

def main():
    FX=Fixes(); stop=STOP
    P=pickle.load(open(HERE+'/cache/align.pkl','rb')); rows,A,rv=P['rows'],P['A'],P['rv']
    # ---- wrong numbers in the source table, corrected once for all three languages (written by the Hebrew and Greek build)
    cf=HERE+'/corrections.json'; nfix=0
    if os.path.exists(cf):
        for v_,ln,old,new in json.load(open(cf,encoding='utf8')):
            k=P['line'][ln]; assert rows[k][0]==old,(v_,ln,old,new,rows[k]); rows[k]=(new,)+rows[k][1:]; nfix+=1
    print('source numbers corrected:',nfix)
    V,ref,names=verses(); OT=23145
    vix={f'{names[b]} {c}:{v}':i for i,(b,c,v) in enumerate(ref)}
    # ---- tagger votes per lower-cased form
    lem=collections.defaultdict(collections.Counter); tg=collections.defaultdict(dict)
    for i,ln in enumerate(gzip.open(HERE+'/lemmas.gz','rt',encoding='utf8')):
        for x in ln.split(): p,l=x.split(':',1); tg[i][int(p)]=l.replace('_',' ')
    # ---- which capital forms are always capitalised
    st=collections.defaultdict(lambda:[0,0,0,0]) # n, caps, caps away from a sentence start, N-proper
    for i,L in enumerate(A):
        t=V[i]
        for w,s,k in L:
            b=strip(w); x=st[b.lower()]; x[0]+=1
            if b[0].isupper():
                x[1]+=1; pre=t[:s].rstrip(' ')
                if pre and (pre[-1].isalnum() or pre[-1] in ',;’'): x[2]+=1
                if k>=0 and 'proper' in rows[k][3]: x[3]+=1
            if s in tg[i]: lem[b.lower()][tg[i][s].lower()]+=1
    lower_names={n for n,*_ in NAME_VS_WORD}
    surf=collections.Counter(strip(w) for L in A for w,_,_ in L)
    def is_cap(l):
        n,c,f,pr=st[l]
        return c==n and (f>0 or pr>0) and l not in LOWER and l not in stop and '’' not in l
    CAPPED={}                     # lower form -> canonical capital spelling
    best={}
    for s_,n in surf.items():
        if s_[0].isupper(): 
            l=s_.lower()
            if s_.isupper() and len(s_)>1 and any(k.lower()==l and not k.isupper() for k in (title(l),) if k in surf): continue
            if n>best.get(l,('',0))[1]: best[l]=(title(s_) if s_.isupper() and len(s_)>1 else s_,n)
    CAPITAL_ALWAYS={x.lower() for x in CAP_NOT_NAME}
    for l in st:
        if (is_cap(l) or l in CAPITAL_ALWAYS and st[l][1]) and l in best and not l.startswith(('god-','ill-')):
            if '-' in l and not (st[l][3] or best[l][0].split('-')[0][0].isupper()): continue
            CAPPED[l]=best[l][0]
    for l in ('god','lord'): CAPPED.pop(l,None)
    for l in 'hallelujah selah'.split(): CAPPED[l]=l.capitalize()
    # ---- base table for ordinary forms
    MOVE={}; heads_fixed=set()
    for ln in MERGE.strip().split('\n'):
        h,f=ln.split(':'); h=h.strip()
        if h.endswith('-'): continue
        heads_fixed.add(h)
        for x in f.split():
            if not x.endswith('-'): MOVE[x]=h
    whole={x for x in MOVE if '-' in x}
    vocab={l for l in st if l not in CAPPED and '’' not in l and '-' not in l}
    parts=collections.Counter(p for l,x in st.items() if '-' in l and l not in CAPPED and l not in whole for p in l.split('-'))
    vocab|=set(parts)
    memo={}
    def base(l,depth=0):
        if l in MOVE: return MOVE[l]
        if l in memo: return memo[l]
        b,_=guess(l,vocab,lem.get(l,collections.Counter()))
        b=b.lower()
        if b!=l and depth<4 and b in vocab|set(MOVE): b=base(b,depth+1)
        if b in stop and b!=l: b=l
        memo[l]=b; return b
    # ---- names: plural and singular of a people share a family
    nameset=set(CAPPED.values())
    PL=re.compile(r'(ite|ian|an|en|ene|ee|ew|ek|ile|ede|ot|Arab|Baal|Asherah|Ashtoreth|Christ|Sabbath|Scripture|Nazirite|Cretan|Jew)$')
    def namehead(c):
        if c in NAME_MERGE: return NAME_MERGE[c]
        if c.endswith('s') and c[:-1] in nameset and PL.search(c[:-1]): return c[:-1]
        if c=='Sabbaths': return 'Sabbath'
        return c
    # ---- tokens
    def ctx(L,j,b): return ' '.join(x[0] for x in L[max(0,j-3):j])+f' <{b}> '+' '.join(x[0] for x in L[j+1:j+4])
    R=collections.defaultdict(list); FR=collections.defaultdict(list)
    for r in SPLIT:
        o=dict(s=set(r['s'].split()) if 's' in r else None,nots=set(r['nots'].split()) if 'nots' in r else None,re=re.compile(r['re']) if 're' in r else None,nt=re.compile(r['nt']) if 'nt' in r else None,both=r.get('both'),to=r['to'])
        for f in r['forms'].split(): R[f].append(o)
    for r in FX.split:
        for f in r['forms']: FR[f].append(r)
    NV={n:(set(s_.split()),h) for n,s_,h in NAME_VS_WORD}
    # ---- move / stop / unstop from fixes/, keyed by lower-case form; a capital key only where the spelling is both a name and a word
    EX={}; anyform={strip(p_).lower() for w in surf for p_ in [w]+w.split('-')}
    for key_,val,f in FX.form:
        l=key_.lower(); say=f'{f}: {val[0]} {key_}'+(f' > {val[1]}' if val[1] else '')
        if key_ in('God','GOD','LORD','Lord'): FX.say('would change a family the rules fix, skipped',say); continue
        if l not in anyform: FX.say('matches nothing in the text, skipped',say); continue
        if val[0]=='stop' and '-' in l: FX.say('a hyphenated form cannot be uncounted as a whole, skipped',say); continue
        name=key_!=l and l not in CAPPED and val[1][:1].isupper()
        k_=(key_ if name else l); FX.put(EX,f'form {key_}',k_,val,f,lambda v:v[0]+(f' > {v[1]}' if v[1] else ''))
    whole|={k_ for k_ in EX if '-' in k_}
    hits=collections.defaultdict(lambda:[0,0])            # fix -> tokens touched, tokens changed
    def family(b,l,st_,L,j,fx=True,hit=None):
        """headword of one token, or None"""
        if b in('LORD','Lord'): return 'Lord'
        if b in('God','GOD'): return 'God'
        c=lambda:ctx(L,j,b)
        if fx and FR:
            m=[r for r in (FR.get(b,[]) if b!=l else [])+FR.get(l,[]) if fits(r,st_,c)]
            if m:
                last=max(r['file'] for r in m); w=min((r for r in m if r['file']==last),key=lambda r:r['n'])
                for r in m:
                    hits['split',r['n']][0]+=1
                    if r['file']!=last and r['to']!=w['to']: FX.say('CONFLICT, later file wins',f"split {l}: {r['file']} says {r['to']!r}, {last} says {w['to']!r}")
                hit.append(('split',w['n'])); return w['to'] or None
        nk=b if fx and b!=l and b in EX else None
        if b in NV and (st_ in NV[b][0] or '*' in NV[b][0]):
            if nk: hit.append(('form',nk)); return EX[nk][0][1]
            return NV[b][1]
        k_=nk if nk and b not in NV else l if fx and l in EX else None
        e=EX[k_][0] if k_ else None
        if l in CAPPED and not e: return namehead(CAPPED[l]) or None
        if l not in CAPPED:
            for r in R.get(l,()):
                if fits(r,st_,c): return r['to'] or None
        if e:
            hit.append(('form',k_))
            if e[0]=='stop': return None
            if e[0]=='move': return e[1]
            return namehead(CAPPED[l]) if l in CAPPED else base(l)
        if l in stop or '’' in l: return None
        return base(l) or None
    ren={a:b for a,(b,_) in FX.rename.items()}
    T=[]; heads0=set(); isren=collections.Counter()      # verse, tokenIndex, surface form, family headword or None, row
    HY='a hyphenated form cannot be uncounted as a whole, skipped'; KEEP='would change a family the rules fix, skipped'
    for i,L in enumerate(A):
        ti=0
        for j,(w,s,k) in enumerate(L):
            sk=strip(w); l=sk.lower()
            if '-' in w and not (l in CAPPED or l in whole): items=[(strip(p_),1) for p_ in w.split('-')]
            else: items=[(sk,0)]
            for b,part in items:
                st_=rows[k][0] if k>=0 else ''; lb=b.lower(); hit=[]
                if part and lb=='left': h='left (direction)'
                elif part and lb in('well','one','will'): h=base(lb) if lb=='well' else None
                else: h=family(b,lb,st_,L,j,True,hit)
                h0=h
                if hit:
                    h0=family(b,lb,st_,L,j,False); q=hits[hit[0]]; q[0]+=hit[0][0]=='form'
                    if h!=h0 and (h in PROT or h0 in PROT): FX.say(KEEP,f'{describe(FX,EX,hit[0])} ({b.lower()} is in {h0 or "no family"})'); h=h0; q[1]+=1
                    elif h is None and '-' in b: FX.say(HY,describe(FX,EX,hit[0])); h=h0 or base(lb)
                    q[1]+=h!=h0
                heads0.add(h0)
                if h in ren:
                    isren[h]+=1
                    if ren[h] or '-' not in b: h=ren[h] or None
                    else: FX.say(HY,f'{FX.rename[h][1]}: rename {h}')
                T.append([i,ti,b,h,k]); ti+=1
    for k_ in EX:
        q=hits.get(('form',k_),[0,0]); d_=describe(FX,EX,('form',k_))
        if not q[0]: FX.say('no effect, built-in split or name rules take every use (use split or token)',d_)
        elif not q[1]: FX.say('changes nothing, already so',d_)
    for r in FX.split:
        if not hits.get(('split',r['n']),[0])[0]: FX.say('matches nothing in the text, skipped',describe(FX,EX,('split',r['n'])))
    for a,(b,f) in FX.rename.items():
        if not isren[a]: FX.say('matches nothing in the text, skipped',f'{f}: rename {a} > {b}')
        if b in ren: FX.say('note: renamed to a headword that is itself renamed (not chained)',f'{f}: rename {a} > {b}, {FX.rename[b][1]}: rename {b} > {ren[b]}')
    # ---- single tokens
    byv=collections.defaultdict(list)
    for t in T: byv[t[0]].append(t)
    low={}
    for v_,i in vix.items():
        v_=v_.lower(); low[v_]=i
        if v_.startswith('psalm'): n_=v_.split(' ')[1]; low['psalm '+n_]=low['psalms '+n_]=i
    seen={}
    for v_,w,n,h,f in [(*x,'') for x in TOKEN]+FX.token:
        d_=f'{f}: token {v_} {w} {n} > {h}'; i=low.get(' '.join(v_.split()).lower())
        L=byv[i] if i is not None else []; c=[t for t in L if t[2]==w] or [t for t in L if t[2].lower()==w.lower()]
        if not 0<n<=len(c): FX.say('matches nothing in the text, skipped',d_+(' (no such verse)' if i is None else f' (form occurs {len(c)} times)')); continue
        t=c[n-1]; h=ren.get(h,h)
        if f:
            if h in FIXED or t[3] in FIXED: FX.say(KEEP,d_+f' (now in {t[3]})'); continue
            if not h and '-' in t[2]: FX.say(HY,d_); continue
            FX.put(seen,f'token {v_} {w} {n}',(i,t[1]),h,f)
            if t[3]==(h or None): FX.say('changes nothing, already so',d_)
        t[3]=h or None
    ONE={}
    for v_,w,n,s_,f in FX.tokpair:
        i=low.get(' '.join(v_.split()).lower()); L=byv[i] if i is not None else []; c=[t for t in L if t[2]==w] or [t for t in L if t[2].lower()==w.lower()]
        if not 0<n<=len(c): FX.say('matches nothing in the text, skipped',f'{f}: pair {v_} {w} {n} {s_}')
        else: ONE[i,c[n-1][1]]=s_
    new=collections.Counter(t[3] for t in T if t[3] and t[3] not in heads0 and t[3] not in {x[3] for x in TOKEN})
    for h,n in new.items(): FX.say('note: new headword made by a fix',f'{h} ({n} uses)')
    # ---- form table: per spelling choose the reading that leaves the fewest exceptions
    byfam=collections.Counter(h for *_,h,_ in T if h)
    use=collections.defaultdict(collections.Counter)
    for i,ti,b,h,k in T: use[b][h]+=1
    forms={}
    isname=lambda h:h[0].isupper()
    lows=collections.defaultdict(collections.Counter); caps=collections.defaultdict(collections.Counter)
    for b,c in use.items():
        for h,n in c.items():
            if h and isname(h): caps[b][h]+=n
            else: lows[b.lower()][h]+=n
    for l,c in lows.items():
        # ordinary reading of this spelling (lower case + sentence starts)
        h=c.most_common(1)[0][0]
        if h: forms[l]=h
    for b,c in sorted(caps.items(),key=lambda x:x[0].isupper()):
        h,n=c.most_common(1)[0]
        rest=sum(use[b].values())-n
        if b.isupper() and len(b)>1 and b not in('LORD','GOD'):
            if forms.get(title(b))==h or forms.get(b.lower())==h: continue
        if n<=rest: continue                      # mostly the ordinary word: name goes to `over`
        if b.lower()!=b and forms.get(b.lower()) is None and b!=title(b) and forms.get(title(b))==h: continue
        forms[b]=h
    for b,c in use.items():                       # a hyphenated form must be found as a whole, or the page would split it
        if '-' in b and not (forms.get(b) or forms.get(b.lower()) or forms.get(title(b))): forms[b]=c.most_common(1)[0][0]
    def lookup(raw):
        s=strip(raw); return forms.get(s) or forms.get(s.lower()) or forms.get(title(s))
    # ---- family list
    def newsort(): return sorted(byfam,key=lambda h:(-byfam[h],h))
    order=newsort(); fidx={h:n for n,h in enumerate(order)}
    ff=collections.defaultdict(collections.Counter); fo=collections.defaultdict(collections.Counter)
    over=[]; occ=[]; vs=collections.defaultdict(set)
    fkey={}
    def key(b):
        for x in (b,b.lower(),title(b)):
            if x in forms: return x
    better=phrase_rows(T,rows,rv) if PHRASE_ROW else {}; before=collections.Counter(); moved=collections.Counter()
    for x,(i,ti,b,h,k) in enumerate(T):
        d0=lookup(b)
        if h and k>=0: before[h,rows[k][0]]+=1
        if x in better: moved[h,rows[k][0],rows[better[x]][0]]+=1; k=better[x]
        if d0!=h: over+= [i,ti,fidx[h] if h else -1]
        if h:
            if d0==h: ff[h][key(b)]+=1
            else: fo[h][b if isname(h) else b.lower()]+=1
            occ.append((i,ti,b,h,k)); vs[h].add(i)
    unused=set(forms)-{x for c in ff.values() for x in c}; 
    for x in unused: ff[forms[x]][x]+=0
    # ---- original words
    cur={h:{s_:key_ for key_,_,_,_,ss in L for s_ in ss.split()} for h,L in CURATED.items()}
    final=lambda h:h if h in byfam else ren.get(h,h)      # a draft headword that another file renamed
    PAIR={}
    known={r[0] for r in rows}
    for (h,s_),(t_,f) in FX.pair.items():
        if t_ and not set(t_.split('|'))&known: FX.say('matches nothing, skipped',f'{f}: repoint {h} {s_} {t_} ({t_} is not in the tables)')
        else: PAIR[final(h),s_]=[t_,f,h,0]
    always={(final(h),s_) for h,s_ in FX.always}
    inv=collections.defaultdict(set)
    for n_,r_ in enumerate(rows): inv[rv[n_]].add(r_[0])
    member=collections.defaultdict(collections.Counter)      # the dictionary words inside each curated group
    supplied=collections.Counter(); misfit=collections.defaultdict(set)
    def word(i,ti,b,h,k):
        """lexicon key behind one token, or ''"""
        s_=rows[k][0] if k>=0 else ''
        if h in cur:
            q=cur[h].get(s_,'')
            if q: member[q][s_]+=1
            return q
        if (i,ti) in ONE: return ONE[i,ti]
        if s_ and bracketed(b,rows[k][4]): supplied[h]+=1; return ''
        if (h,s_) in PAIR:
            q=PAIR[h,s_]; q[3]+=1
            fit=[x for x in q[0].split('|') if x in inv[i]]
            if q[0] and not fit and (h,s_) not in always: misfit[h,s_,q[0]].add((i,b)); return ''
            return fit[0] if fit else q[0]
        return s_
    W=[word(*x) for x in occ]
    g=collections.defaultdict(collections.Counter)
    for x,w_ in zip(occ,W): g[x[3]][w_]+=1
    print('supplied by the translators, no original word:',sum(supplied.values()),supplied.most_common(12))
    rname=[f'{names[b]} {c}:{v}' for b,c,v in ref]
    for (h,s_,t_),L in sorted(misfit.items()): FX.say('second number not in the verse, left without an original word',f'{h} {s_} {t_}: '+', '.join(f'{rname[i]} {b}' for i,b in sorted(L)))
    for (h,s_),(t_,f,h1,n) in PAIR.items():
        if not n and before[h,s_]: FX.say('changes nothing, already so (the phrase-row rule moved these tokens)',f'{f}: {"repoint" if t_ else "drop"} {h1} {s_} {t_}')
        elif not n: FX.say('matches nothing, skipped',f'{f}: {"repoint" if t_ else "drop"} {h1} {s_} {t_} '+('(no such headword)' if h not in byfam else '(no such pairing)'))
    G={}
    for h in order:
        L=[(k_,n) for k_,n in sorted(g[h].items(),key=lambda x:(-x[1],x[0])) if k_][:254]
        if h in CURATED: L=[(k_,n) for k_,n in L]
        G[h]=L
    gi={h:{k_:n for n,(k_,_) in enumerate(L)} for h,L in G.items()}
    orig=bytearray()
    for x,w_ in zip(occ,W): orig.append(gi[x[3]].get(w_,255))
    # ---- transliterations
    need={k_ for L in G.values() for k_,_ in L if k_[0] in 'HG' and k_[1:2].isdigit()}
    tr=collections.defaultdict(collections.Counter); lang=collections.defaultdict(collections.Counter)
    for s_,t_,la,pa,_ in rows:
        if s_ in need and t_: tr[s_][(t_,pa)]+=1; lang[s_][la]+=1
    def rank(s_,pa):
        if s_[0]=='H':
            if '|' in pa: return 9
            if re.match(r'(N-(ms|fs|mp|cs)$|N-proper|Adj-ms$|V-Qal-Perf-3ms$)',pa): return {'N-ms':0,'N-fs':0,'N-cs':0,'Adj-ms':0,'V-Qal-Perf-3ms':0}.get(pa,1)
            if pa.endswith('Perf-3ms') and 'Conj' not in pa: return 2
            if pa.startswith(('N-','Adj-')) and not pa.endswith('c'): return 3
            return 4
        for n,rx in enumerate((r'(N-N[MFN]S|Adj-NMS)$',r'V-PIA-1S$',r'V-PI(M|P|M/P)-1S$',r'V-PIA-3S$')):
            if re.match(rx,pa): return n
        return 5
    lex={}
    propn={s_ for s_,_,_,pa,_ in rows if 'proper' in pa}
    gname=collections.Counter(); gtot=collections.Counter()
    for i,ti,b,h,k in occ:
        if k>=0: gtot[rows[k][0]]+=1; gname[rows[k][0]]+=isname(h) and h not in('God','Lord')
    for s_ in sorted(need,key=lambda x:(x[0],int(re.sub(r'\D','',x)),x)):
        c=tr[s_]
        if not c: lex[s_]=['',('Greek' if s_[0]=='G' else 'Hebrew')]; continue
        bestk=min(c.items(),key=lambda x:(rank(s_,x[0][1]),-x[1],x[0][0]))[0][0]
        # same rank, several spellings: the most frequent
        rk=min(rank(s_,pa) for (_,pa) in c); cc=collections.Counter()
        for (t_,pa),n in c.items():
            if rank(s_,pa)==rk: cc[t_]+=n
        t_=cc.most_common(1)[0][0].replace('·','').strip('-').strip().replace('’','ʾ').replace('‘','ʿ')
        nm=s_ in propn if s_[0]=='H' else gname[s_]*2>gtot[s_]
        if nm:
            m=re.search(r'[^\W\d_ʾʿ]',t_); t_=t_[:m.start()]+t_[m.start()].upper()+t_[m.start()+1:] if m else t_
        else: t_=t_.lower()
        lex[s_]=[t_,lang[s_].most_common(1)[0][0]]
    for h,L in CURATED.items():
        for key_,t_,la,desc,_ in L: lex[key_]=[t_,la,desc]
    curkeys={x[0] for L in CURATED.values() for x in L}
    for k_,(v,f) in FX.lemma.items():
        if k_ in curkeys: FX.say(KEEP,f'{f}: lemma {k_}')
        elif k_ not in lex: FX.say('matches nothing, skipped',f'{f}: lemma {k_} {v} (no family uses that key)')
        else: lex[k_][0]=v
    for key_,c in member.items():
        lex[key_].append([[s_,FX.lemma[s_][0] if s_ in FX.lemma else s_,n] for s_,n in sorted(c.items(),key=lambda x:(-x[1],x[0]))])
    for k_,v in lex.items():
        if not v[0]: FX.say('note: no transliteration in the tables',k_)
    for h,(v,f) in FX.p.items():
        if final(h) not in byfam: FX.say('matches nothing, skipped',f'{f}: p {h} (no such headword)')
    pfix={final(h):v for h,(v,f) in FX.p.items()}
    # ---- related families
    apart=collections.defaultdict(list)                  # words written alike that are counted on a page of their own
    for h in order:
        l=SHOWN.get(h,h)
        if ' (' in l: apart[l.split(' (')[0].lower()].append(l)
    rel=related(order,byfam,fidx,FX,final)
    fam=[]
    for h in order:
        o=dict(h=h,f=[x for x,_ in sorted(ff[h].items(),key=lambda x:(-x[1],x[0]))],p=pflag(h,pfix),g=[[k_,n] for k_,n in G[h]])
        if rel.get(h): o['r']=[fidx[x] for x in rel[h]]
        if h in NOTES: o['note']=NOTES[h]
        elif h not in SHOWN and h.lower() in apart: o['note']='Not counted here: '+', '.join(apart[h.lower()])+'.'
        extra=[x for x,_ in fo[h].most_common() if x not in o['f']]
        if extra: o['fo']=extra
        fam.append(o)
    check(fam,lex,over,orig,V,ref,OT,order,vs,occ,fidx)
    ot=collections.Counter(); nt=collections.Counter(); bk=collections.defaultdict(set)
    for i,ti,b,h,k in occ:
        (ot if i<OT else nt)[h]+=1; bk[h].add(ref[i][0])
    os.makedirs(OUT,exist_ok=True)
    J=lambda o:json.dumps(o,ensure_ascii=False,separators=(',',':')).encode()
    for o in fam: o['h']=SHOWN.get(o['h'],o['h'])
    import grammar
    index, aligned = grammar.bible(dict(fam=list(fam),lex=lex,over=over),orig,V,STOP)
    open(OUT+'/words.gz','wb').write(gzip.compress(J(index),9,mtime=0))
    open(OUT+'/orig.gz','wb').write(gzip.compress(aligned,9,mtime=0))
    print('All English words:',len(aligned),'uses in',len(index['fam']),'families')
    pickle.dump(dict(T=T,order=order,byfam=byfam,ff={k:dict(v) for k,v in ff.items()},fo={k:dict(v) for k,v in fo.items()},rel=rel,stop=stop,fam=fam,links=LINKS,better=better,moved=dict(moved)),open(NOTEDIR+'/last.pkl','wb'),protocol=4)
    report(T,order,byfam,over,fam,lex,stop,rows,occ,use,orig)
    print('phrase-row rule:',len(better),'tokens moved to the name\'s own number, in',len({h for h,*_ in moved}),'families; most frequent:',', '.join(f'{h} {a}>{b} {n}' for (h,a,b),n in moved.most_common(12)))
    FX.show()

def describe(FX,EX,k):
    if k[0]=='form': (v,h),f=EX[k[1]]; return f'{f}: {v} {k[1]}'+(f' > {h}' if h else '')
    r=FX.split[k[1]]; return f"{r['file']}: split {' '.join(r['forms'])} > {r['to']}"+(f" s={' '.join(sorted(r['s']))}" if r['s'] else '')+(f" re={r['re'].pattern}" if r['re'] else '')

def pflag(h,pfix):
    if h in pfix: return pfix[h]
    if not h[0].isupper() or h=='non-Greek': return 0
    return 0 if h in CAP_NOT_NAME else 1

SUF=[('iness',['y']),('ness',['','e']),('fully',['','ful']),('ful',['','y>i']),('less',['']),('lessly',['','less']),('ship',['']),('hood',['']),('dom',['','e']),('ment',['','e']),
 ('ily',['y']),('ly',['','e','y','le']),('ation',['e','','ate','ize']),('ition',['e','']),('ion',['','e','ate']),('sion',['d','de','t']),('ption',['be','ve']),
 ('ier',['y']),('er',['','e','=']),('or',['','e','=']),('ity',['','e']),('ous',['','e','y']),('ious',['','y','e']),('ish',['','e']),('ive',['','e']),
 ('able',['','e']),('ible',['','e']),('ance',['','e']),('ence',['','e']),('ant',['','e']),('ent',['','e']),('y',['','e','=']),('en',['','e','=']),('ern',['']),('ward',['']),('fold',['']),('ite',['']),
 ('ification',['ify']),('al',['','e']),('ing',['','e','=']),('ing',['ings']),('ed',['','e'])]
PRE=['un','in','im','ir','dis','mis','re','en','fore','over']
HALF_NO=set('able less ship fully ward ally wise some king'.split())
SHORT_OK=set('sin war fur mud run rob god sew sow dye ice sun wax joy use sad dry icy shy fit law awe eat own oil cut dig bad mad rot fog dim'.split())
def related(order,byfam,fidx,FX,final):
    heads=set(order); adj=collections.defaultdict(dict)
    no={frozenset(x) for x in NOT_RELATED}
    for q,(on,f) in FX.rel.items():
        q=sorted(q); x=[final(h) for h in q]
        for h,h1 in zip(x,q):
            if h not in heads: FX.say('matches nothing, skipped',f'{f}: {"related" if on else "unrelated"} {" / ".join(q)} (no headword {h1})')
        (no.discard if on else no.add)(frozenset(x))
    ordn={h for h in heads if h[0].islower() and '(' not in h and '-' not in h}
    def link(a,b,w):
        a,b=final(a),final(b)
        if a!=b and a in heads and b in heads and frozenset((a,b)) not in no: adj[a][b]=max(adj[a].get(b,0),w); adj[b][a]=max(adj[b].get(a,0),w)
    for h in ordn:
        for suf,reps in SUF:
            if not h.endswith(suf): continue
            s=h[:-len(suf)]
            if len(s)<3 and suf in('ion','ation','ition','al','ive','ant','ent'): continue
            for r in reps:
                if r=='=': c=s[:-1] if len(s)>2 and s[-1]==s[-2] else ''
                elif r=='y>i': c=s[:-1]+'y' if s.endswith('i') else ''
                else: c=s+r
                if suf=='ly' and r=='le' and s[-1:] not in tuple('bpt'): continue
                if c in ordn and (len(c)>=4 or c in SHORT_OK) and not (suf=='y' and r=='e' and len(c)<5): link(h,c,2)
        for pre in PRE:
            c=h[len(pre):]
            if h.startswith(pre) and len(c)>=4 and c in ordn: link(h,c,1)
        if len(h)>=7:                                    # solid compounds: both halves are words of the text
            for x in range(4,len(h)-2):
                a,b=h[:x],h[x:]
                if b in HALF_NO: continue
                if a in ordn and b in ordn and len(b)>=3 and frozenset((a,b)) not in no and h not in('together',): link(h,a,.5); link(h,b,.5) if len(b)>=4 else None
    names=[h for h in heads if h[0].isupper() and '(' not in h]; ns=set(names)
    for h in names:                                      # Moab / Moabite, Persia / Persian
        s=h[:-1] if h.endswith('s') and h.endswith(('ites','ians','eans','ans')) else h
        for suf,reps in(('ite',['','i','ah','a','e','o','on','eh','h']),('n',['']),('ian',['','ia']),('itess',['','i'])):
            if suf=='n' and not s.endswith(('ian','ean')): continue
            if s.endswith(suf) and len(s)>len(suf)+2:
                for r in reps:
                    if s[:-len(suf)]+r in ns and s[:-len(suf)]+r!=h: link(h,s[:-len(suf)]+r,2); break
    for ln in [l.split() for l in re.sub(r' (\([^)]*\))',lambda m:'_'+m[1].replace(' ','_'),RELATED).strip().split('\n')]:
        g=[x.replace('_',' ') if '(' in x else x for x in ln if not x.endswith('-')]
        for a in g:
            for b in g: link(a,b,3 if a==g[0] or b==g[0] else 2.5)
    for q,(on,f) in FX.rel.items():
        if on: link(*sorted(q),3.5)
    LINKS.extend((h,a,w) for h in heads for a,w in adj[h].items() if h<a)
    out={}
    for h in heads:
        d1=dict(adj[h])
        for a,w in list(adj[h].items()):               # one more step through strong links
            if w==2:
                for b,w2 in adj[a].items():
                    if b!=h and b not in d1 and w2==2 and frozenset((h,b)) not in no: d1[b]=min(w,w2)/4
        if d1: out[h]=sorted(d1,key=lambda x:(-round(d1[x]*4),-byfam[x],x))[:8]
    return out

CHECK={}; LINKS=[]
def check(fam,lex,over,orig,V,ref,OT,order,vs,occ,fidx):
    """replay the page's lookup from the published structures alone, then check it against the rules"""
    assert len(V)==31102
    forms={}
    for n,f in enumerate(fam):
        for x in f['f']: assert x not in forms,('form in two families',x,fam[forms[x]]['h'],f['h']); forms[x]=n
    ov={(over[x],over[x+1]):over[x+2] for x in range(0,len(over),3)}; assert len(ov)*3==len(over)
    def lk(raw):
        s=strip(raw)
        for x in (s,s.lower(),title(s)):
            if x in forms: return forms[x]
        return -1
    cnt=[collections.Counter() for _ in fam]; vv=[set() for _ in fam]; b_=[set() for _ in fam]; o_=[0]*len(fam); p=0; ntok=0; used=0
    for i,t in enumerate(V):
        ti=0
        for m in TOK.finditer(t):
            w=m.group(); parts=[w] if '-' not in w or lk(w)>=0 else w.split('-')
            for q in parts:
                k=(i,ti); ti+=1; ntok+=1
                f=ov[k] if k in ov else lk(q); used+=k in ov
                if f>=0: cnt[f][orig[p]]+=1; p+=1; vv[f].add(i); b_[f].add(ref[i][0]); o_[f]+=i<OT
    assert p==len(orig),('orig length',p,len(orig)); assert used==len(ov),('unused over entries',len(ov)-used)
    for n,f in enumerate(fam):
        assert [c for _,c in f['g']]==[cnt[n][x] for x in range(len(f['g']))],(f['h'],'g counts')
        assert sum(c for _,c in f['g'])+cnt[n][255]==sum(cnt[n].values()),f['h']; assert len(f['g'])<255
        for k_,_ in f['g']: assert k_ in lex,k_
        assert all(0<=x<len(fam) and x!=n for x in f.get('r',[])) and len(f.get('r',[]))<=8
        assert n==0 or sum(cnt[n].values())<=sum(cnt[n-1].values()),('order',f['h'])
    ix={f['h']:n for n,f in enumerate(fam)}; assert len(ix)==len(fam)
    def stat(h):
        n=ix[h]; t=sum(cnt[n].values()); return dict(total=t,verses=len(vv[n]),books=len(b_[n]),ot=o_[n],nt=t-o_[n],g={k_:c for k_,c in fam[n]['g']},none=cnt[n][255])
    L,Je,Ad=stat('love'),stat('Jesus'),stat('Adam')
    print('love ',L);print('Jesus',Je);print('Adam ',Ad)
    assert (L['total'],L['verses'],L['books'],L['ot'],L['nt'])==(855,749,61,488,367) and L['g']==dict(agape=316,ahav=234,hesed=192,philia=38,dod=37) and L['none']==38
    assert (Je['total'],Je['verses'],Je['books'],Je['ot'])==(1428,1380,26,0) and set(Je['g'])=={'iesous'}
    assert (Ad['total'],Ad['verses'],Ad['books'],Ad['ot'],Ad['nt'])==(22,20,9,13,9) and Ad['g']==dict(adam=13,adamG=9)
    assert sum(sum(c.values()) for c in cnt)==len(orig)
    CHECK.update(tokens=ntok)
    print('assertions: all hold | verses',len(V),'| tokens',ntok,'| content tokens',len(orig),'| over entries',len(ov))

def report(T,order,byfam,over,fam,lex,stop,rows,occ,use,orig):
    nof=sum(len(f['f']) for f in fam); tot=len(occ); al=sum(1 for *_,k in occ if k>=0 and rows[k][0]); shown=sum(x!=255 for x in orig)
    st_=sum(1 for *_,h,k in T if not h)
    print('families',len(fam),'forms',nof,'content',tot,'uncounted',st_,'with original word',al,f'{al/tot*100:.2f}%','| shown on the page',shown,'|','lex',len(lex),'max g',max(len(f['g']) for f in fam),'names',sum(f['p'] for f in fam))
    print('translit missing',[k for k,v in lex.items() if not v[0]][:20])
    for f in sorted(os.listdir(OUT)): print(f'  {f} {os.path.getsize(OUT+"/"+f):,}')
if __name__=='__main__': main()
