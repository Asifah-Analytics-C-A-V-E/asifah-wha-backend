"""
post_ads.py -- Asifah Analytics -- the same file on every server that reads Telegram
v1.0.0 -- 30 December 2026

TAKE THE ADVERT OUT OF A TELEGRAM POST

Some channels put a paid advert under each report. On Dec 30 2026 the US
stability page printed "A man dies after a shooting at a Sikh temple in
California ... Rainbet.com the #1 Non-KYC Crypto Casino & Sportsbook".

without_ads() cuts the advert and keeps the report. A post with no advert
comes back exactly as it was, so no count or score reads other words.
  - An advert needs two things: a word of betting, AND a sales line (a bonus,
    "#1", "+18" beside a handle, the web address of a betting site). A promo
    code or a line marked "#ad" is enough alone.
  - News about betting stays: "Police raid online casino in Manila".
  - Links to a source, hashtags and "follow @channel" lines stay.
A post that holds nothing but an advert comes back empty: the caller skips it.
"""
import re

__version__ = '1.0.0'

_BETTING = re.compile(r"\b(?:casinos?|sportsbooks?|betting|bets?|bookmakers?|bookies|slots|roulette|blackjack|jackpots?|gambl\w+|wager\w*|\w*(?:bet|casino|slots|poker)\w*\.(?:com|net|io|gg|org|co|bet|app|fun|vip))\b", re.I)
_SITE = r"\b[\w-]*(?:bet|casino|slots|poker)[\w-]*\.(?:com|net|io|gg|org|co|bet|app|fun|vip)\b"
_SELLS = re.compile(_SITE + r"|#\s?1\b|\bnon[- ]?kyc\b|\bno[- ]kyc\b|\b(?:(?:deposit|welcome|sign[- ]?up|crypto|no[- ]deposit|\d+\s?%) bonus(?:es)?|bonus(?:es)? (?:at|code|up to|today|now)|(?:claim|get) (?:your|a|the) (?:[\w%]+ )?bonus)\b|\bfree (?:spins?|bets?)\b|\b(?:play|bet|join|deposit|register|sign up) (?:now|today|here)\b|\binstant (?:withdrawals?|payouts?)\b"
                    r"|(?:\+\s?(?:18|21)|\b(?:18|21)\s?\+).*@\w+|@\w+.*(?:\+\s?(?:18|21)\b|\b(?:18|21)\s?\+)", re.I)
_ALONE = re.compile(r"^\W*(?:#ad\b|#sponsored\b|sponsored(?: post)?\s*[:|]|advertisement\b|paid (?:ad|promotion|partnership)\b)"
                    r"|\b(?:use|with|enter|apply) (?:my |our |the )?(?:promo |discount |coupon |referral )?code:? (?-i:[A-Z][A-Z0-9]{2,})\b|\b(?:promo|discount|referral|coupon) (?:code|link)\s*[:=]", re.I)
# A report about betting, not an advert for it.
_NEWS = re.compile(r"\b(?:police|arrest\w*|raid\w*|court|judge|trial|fined?|sued?|lawsuit|regulat\w+|bans?|banned|illegal|launder\w*|kill\w*|dead|dies|died|injur\w+|explosion|fire|attack\w*|strikes?|struck|shooting|hacked|hackers|sanction\w*|"
                   r"minister|government|parliament|authorit\w+|investigat\w+|prosecut\w+|charged|seiz\w+|smuggl\w+|protest\w*|workers?|unions?|unpaid|resign\w*|licen[cs]e\w*|tax(?:es)?|owners?|market share)\b", re.I)
_EMOJI = '\U0001F000-\U0001FAFF\u2600-\u27BF\u2B00-\u2BFF\u2300-\u23FF'
# One part: up to a line end, up to the end of a sentence, or up to the next emoji after a space.
_PART = re.compile(r"[^\n]+?(?:(?<=[.!?\u2026\u061F])(?=\s)|(?=\s[%s])|(?=\n)|$)" % _EMOJI)
# What an advert leaves behind it: a handle, a link, an age mark. No words.
_TAIL = re.compile(r"^(?:\s|[%s\uFE0F\u200D]|[|\-\u2013\u2014\u2022.:,()]|@\w+|https?://\S+|(?:www\.)?[\w-]+\.(?:com|net|io|gg|bet)\S*|\+\s?\d\d|\d\d\s?\+)*$" % _EMOJI)


def _is_ad(part):
    if _ALONE.search(part):
        return True
    return bool(_BETTING.search(part) and _SELLS.search(part) and not _NEWS.search(part))


def without_ads(text):
    """The post with no advert in it. '' when it was nothing but an advert."""
    if not isinstance(text, str) or not text:
        return text
    keep, cut, after = [], False, False
    pos = 0
    for m in _PART.finditer(text):
        part = m.group(0)
        if _is_ad(part) or (after and _TAIL.match(part)):
            keep.append(text[pos:m.start()])
            cut = after = True
        else:
            keep.append(text[pos:m.end()])
            after = after and not part.strip()
        pos = m.end()
    if not cut:
        return text                             # not one letter of it changes
    left = re.sub(r"[ \t]+\n", "\n", ''.join(keep + [text[pos:]]))
    left = re.sub(r"\n{3,}", "\n\n", left).strip()
    return '' if _TAIL.match(left) else left
