"""
us_casualties.py -- Asifah Analytics -- WHA backend, for the US stability page
v1.1.0 -- 30 December 2026

DID ANYONE GET HURT?

The page counts a story as a "Mass casualty" event when it holds a phrase such
as "active shooter" or "shooting at". On Dec 28 2026 it counted "Mauston police
respond to false active shooter report at Festival Foods". Nobody was hurt.

people_hurt() says yes only when the story reports people killed or hurt.
  - A false report, a hoax, a swatting call or "no gunman found" is no event.
  - A memorial or an anniversary of an old shooting is no new event.
  - A drill, a threat or a foiled plot is no event, unless people were hurt.
  - One headline can hold both: "Gunman kills five at mall, earlier threat was
    hoax" counts, because each part of the headline is read on its own.
A story that names nobody hurt waits for one that does. The log lists it.
"""
import re

# The report itself was wrong. Whatever that part of the headline says did not happen.
_FALSE = re.compile(
    r"\bhoax\w*|\bswatt(?:ing|ed)\b|\bprank\w*|\bbogus\b|\bunfounded\b|\bunsubstantiated\b|\bdebunk\w*|\bmisreport\w*|\bmisinformation\b|\bfalse alarms?\b"
    r"|\bfalse(?:ly)? (?:\w+[ -]){0,3}?(?:reports?|reported|calls?|claims?|threats?|rumou?rs?|information|tips?|alerts?|alarms?|warnings?|911|shooters?|shootings?)\b"
    r"|\bfake (?:\w+[ -]){0,3}?(?:reports?|calls?|threats?|alerts?|shooters?|shootings?|911)\b"
    r"|\b(?:was|were|is|are|be|been|proves?|proved|deemed|declared|determined|turns? out|turned out)(?: to be)?(?: a| all)? (?:false|fake|untrue|not (?:credible|real|true)|a mistake|an error)\b"
    r"|\b(?:no|not an?|never an?) (?:active |credible |actual |real )?(?:shooter|shooting|gunman|shots)\b(?! (?:arrested|caught|identified|named|motive))"
    r"|\bno (?:credible |actual |real )?(?:threat|evidence|sign|danger)\b(?: \w+){0,3} (?:found|of (?:an? |any )?(?:active |mass )?(?:shooter|shooting|gunman|attack))\b|\bno threat found\b"
    r"|\b(?:found|find|finds) no (?:\w+ )?(?:shooter|gunman|threat|victims?|evidence|shooting|weapons?)\b"
    r"|\b(?:mistaken|mistook|confused) (?:for|as)\b|\b(?:fireworks|balloons?|backfir\w+|loud noises?|popping) (?:not|sparks?|sparked|causes?|caused|triggers?|triggered|prompts?|prompted|mistaken)\b", re.I)
# Nothing happened yet, or it was practice.
_NOT_REAL = re.compile(r"\b(?:drills?|exercises?|training|simulat\w+|mock|rehears\w+|preparedness|threat(?:s|en|ens|ened|ening)?|plot(?:s|ted|ting)?|foil\w*|thwart\w*|averted|"
                       r"prevent(?:s|ed|ion)?|planned|planning|stopped before|scares?|lockdown drill|how to|movie|film|novel|series|episode|video ?game)\b", re.I)
_NOBODY = re.compile(r"\b(?:no|zero|without)(?: (?:one|reported|serious|other|known|immediate|confirmed))* (?:injur\w+|casualt\w+|deaths?|fatalit\w+|victims?|(?:was |were |is |are |been )?(?:hurt|injured|killed|wounded|shot))\b"
                     r"|\bno ?(?:body|one|[- ]one)(?: else)? (?:(?:was|were|is|has been|got|seriously) )*(?:hurt|injured|killed|wounded|shot|hit|died)\b"
                     r"|\b(?:not|never) (?:hurt|injured|killed|wounded)\b|\bunhurt\b|\buninjured\b|\bunharmed\b", re.I)
_HURT = re.compile(r"\b(?:kill(?:s|ed|ing|ings)?|dead|deadly|die[sd]?|death(?:s| toll)?|fatal(?:ly|ity|ities)?|slain|murder(?:s|ed)?|massacre\w*|injur(?:es|ed|ies|y|ing)|hurt|wound(?:s|ed|ing)?|"
                   r"hospitali[sz]ed|critical condition|bodies|casualties|victims?|gunned down|shoots|shot(?! (?:at|put|list|clock|glass))|struck by (?:gunfire|bullets?))\b", re.I)
# These words say that people were hit, but they also name drills, laws and threats.
_NAMED = re.compile(r"\bmass (?:shooting|casualty|killing|stabbing)s?\b", re.I)
# "Caller claimed that three were shot, police say it was a hoax": a claim that another part takes back.
_CLAIM = re.compile(r"\b(?:callers?|claim(?:s|ed|ing)?|reports? of|rumou?rs? of|alleg\w+|texts?)\b", re.I)
_PART = re.compile(r"[;:|!?\n]\s*|\.\s+(?=[A-Z\"'\u201c])|,\s+|\s[\u2013\u2014-]\s|\s(?:after|but|as|while|though|although|then|and|before|days|hours)\s", re.I)
# An old event. Only the words that name it go: "Five years after the Las Vegas shooting", "shooting that
# killed 26", "mass shooting memorial". What follows may be new: "... a new attack kills 7".
_EVENT = r"(?:shootings?|massacres?|killings?|murders?|stabbings?|bombings?|attacks?|rampage)\b"
_TOLL = (r"(?: victims?'?)?(?: (?:that|which|where))?(?: (?:killed|left|claimed|took|wounded|injured)(?: the lives of)?(?: (?:at least|more than|nearly|about|some))? [\w-]+"
         r"(?: (?:people|students|children|teachers|worshippers|others|lives|dead|wounded|injured|and|\d+)\b)*)?")
# The words between must not tell of something new: "Two years after release, man kills three in shooting".
_NAME = r"(?:(?!\b(?:kills|shoots|leaves|injures|wounds|dies|gunman|gunmen|new|another)\b)[^,;:.!?|])*?"
_AGO = r"(?:an?|\d+|one|two|three|four|five|six|seven|eight|nine|ten|\w+teen|twenty|\w+ty) (?:years?|decades?) (?:after|since)|(?:years|decades?) after"
_OLD = re.compile(r"\b(?:%s|anniversary of|(?:memorial|monument) (?:for|to|honou?ring))\b%s\b%s%s"
                  r"|\b(?:%s)\b%s(?=[,;:.!?|])"
                  r"|\b(?:mass |school |church )?(?:shootings?|massacre|killings?|stabbings?|bombing|attack) (?:victims?'? )?(?:memorials?|monuments?|anniversary|museum)\b"
                  % (_AGO, _NAME, _EVENT, _TOLL, _AGO, _NAME), re.I)
# "Ten years after Pulse, Orlando remembers 49 killed": read only when the story speaks of an old event.
_RECALL = re.compile(r"\b(?:remember|honou?r|commemorat|mourn|recall|grieve)\w*\b[^,;:.!?|]*?(?=\s(?:as|when|while|but|after)\s|[,;:.!?|]|$)", re.I)


def _hurt_in(text):
    """(people were hurt, a part of the text calls the report false or not real)"""
    text, old = _OLD.subn(' ', str(text or ''))
    if old:
        text = _RECALL.sub(' ', text)
    parts = [p for p in _PART.split(text) if p]
    taken_back = any(_FALSE.search(p) for p in parts)
    hurt, off = False, old > 0
    for part in parts:
        if _FALSE.search(part) or (taken_back and _CLAIM.search(part)):
            off = True
            continue
        rest = _NOBODY.sub(' ', part)
        plain = _NAMED.sub(' ', rest)
        if _HURT.search(plain):
            hurt = True
        elif _NOT_REAL.search(part):
            off = True
        elif _NAMED.search(rest):
            hurt = True
    return hurt, off


def people_hurt(article):
    """True when the story reports people killed or hurt. The headline decides first."""
    hurt, off = _hurt_in(article.get('title'))
    if hurt:
        return True
    if off:                                     # the headline says that it was false, a drill or a threat
        return False
    return _hurt_in(article.get('description'))[0]
