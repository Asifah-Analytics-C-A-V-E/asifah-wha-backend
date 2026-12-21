"""
wha_discipline.py -- Asifah Analytics -- WHA backend SHARED MODULE
v1.0.0 -- 6 December 2026

THE NEW PLUMBING, WESTERN HEMISPHERE EDITION. The Africa trackers got these
rules in the coastal frame (Dec 2026). Here they serve two kinds of tracker:

  * the shared engine (wha_rhetoric_engine 1.1.0: Argentina, Paraguay,
    Mexico, Canada) calls them inside every scan;
  * the bespoke trackers (Chile, Peru, Cuba, Venezuela) call split_voice()
    right after their fetch and attach() just before they cache.

THE RULES
  1. VOICE-OF   A FOREIGN state's media (Russia, China, Iran) is LISTED,
                weight 0, never scored, never an outlet. It tells you what
                Moscow, Beijing or Tehran WANT said about the country.
                A country's OWN state media (Granma, Cubadebate, teleSUR) is
                not touched: on the Cuba and Venezuela pages the government's
                own voice IS the rhetoric being tracked.
  2. HISTORY    A story naming a past year (2024 or earlier) cannot push a
                warning trigger to L3+: an AMIA anniversary is not an attack.
  3. RIPPLES    Every actor carries a dated chain: what a move means for the
                country, the region, the hemisphere and the world, plus the
                questions to ask next. Chains are reference notes; they never
                set a level. A chain is LIT when its actor reads high (L3+).
  4. UNASKED    Every page names its standing unasked question -- the one a
                smart reader should be asking -- always tied to why the
                country matters beyond its borders.

Nothing here calls Claude, Redis or the network. Pure functions.

COPYRIGHT (c) 2025-2026 Asifah Analytics. All rights reserved.
"""

import re

__version__ = '1.0.0'

# ── 1. VOICE-OF ─────────────────────────────────────────────────────────
# Matched against the outlet name AND the article URL (lower-case substrings).
FOREIGN_STATE_MEDIA = [
    # Russia
    (('rt en español', 'rt en espanol', 'actualidad rt', 'actualidad.rt.com', 'rt.com', 'sputnik',
      'sputniknews', 'tass', 'ria novosti', 'ria.ru'), 'voice_of_russia'),
    # China
    (('xinhua', 'xinhuanet', 'news.cn', 'cgtn', 'global times', 'globaltimes', 'people\'s daily',
      'peopledaily', 'people.cn', 'china daily', 'chinadaily', 'cri.cn', 'china radio international'),
     'voice_of_china'),
    # Iran
    (('hispantv', 'hispan tv', 'presstv', 'press tv', 'irna', 'tasnim', 'mehr news', 'mehrnews', 'fars news',
      'farsnews'), 'voice_of_iran'),
    # Dec 21 2026: Google News feeds in Russian and Chinese name the outlet in its own
    # script and carry its domain ("РИА Новости (ria.ru)"). Native names + domains here.
    (('риа новости', 'тасс', 'rt на русском', 'russian.rt.com', 'russiatoday', 'sputnikglobe', 'вести.ru', 'vesti.ru',
      'smotrim.ru', 'россия 24', 'первый канал', '1tv.ru', 'tvzvezda', 'телеканал звезда', 'rg.ru',
      'российская газета'), 'voice_of_russia'),
    (('新华', '人民网', '人民日报', 'people.com.cn', '环球时报', '环球网', 'huanqiu', '央视', 'cctv',
      '中国新闻网', 'chinanews', '中国日报', '光明网', 'gmw.cn'), 'voice_of_china'),
]
VOICE_LABELS = {'voice_of_russia': 'voice of Moscow', 'voice_of_china': 'voice of Beijing',
                'voice_of_iran': 'voice of Tehran'}
VOICE_NOTE = ('Foreign state media (Russia, China, Iran) writing about this country. Listed so you can see what '
              'those governments want said -- never scored, never counted as an outlet. The country\'s own '
              'state media is not in this list.')

_BOUNDARY = re.compile(r'[a-z0-9а-яё]')   # Cyrillic letters are word characters too (Dec 21 2026)


def _hit(hay, needle):
    """Substring match that will not let 'rt' match 'report' or 'tass' match 'tassel'."""
    i = hay.find(needle)
    while i >= 0:
        before = hay[i - 1] if i > 0 else ' '
        after_i = i + len(needle)
        after = hay[after_i] if after_i < len(hay) else ' '
        if not _BOUNDARY.match(before) and not _BOUNDARY.match(after):
            return True
        i = hay.find(needle, i + 1)
    return False


def voice_of(article):
    """'voice_of_russia' / 'voice_of_china' / 'voice_of_iran', or None."""
    src = article.get('source')
    name = src.get('name') if isinstance(src, dict) else src
    hay = ' %s | %s | %s ' % (str(article.get('outlet') or '').lower(), str(name or '').lower(),
                              str(article.get('url') or '').lower())
    for needles, tag in FOREIGN_STATE_MEDIA:
        if any(_hit(hay, n) for n in needles):
            return tag
    return None


def split_voice(articles):
    """(scoring_pool, voice_items). Never raises; on any error returns the pool unchanged."""
    try:
        pool, items = [], []
        for a in articles or []:
            v = voice_of(a)
            if v:
                src = a.get('source')
                items.append({'title': str(a.get('title') or '')[:200], 'url': a.get('url') or a.get('link') or '',
                              'source': (src.get('name') if isinstance(src, dict) else src) or a.get('outlet') or '',
                              'published': a.get('published') or a.get('publishedAt') or '',
                              'voice': v, 'voice_label': VOICE_LABELS[v]})
            else:
                pool.append(a)
        return pool, items[:10]
    except Exception:
        return list(articles or []), []


def voice_lane(items):
    return {'label': 'Voice of Moscow, Beijing and Tehran (listed, never scored)', 'items': list(items or [])[:10],
            'note': VOICE_NOTE}


# ── 2. HISTORY ──────────────────────────────────────────────────────────
_HISTORICAL_YEAR = re.compile(r'(?<!\d)(?:20(?:0[0-9]|1[0-9]|2[0-4])|19[5-9][0-9])(?!\d)')


def historical(text):
    """True when a story names a past year (2024 or earlier)."""
    return bool(_HISTORICAL_YEAR.search(text or ''))


# ── 3. RIPPLES ──────────────────────────────────────────────────────────
RIPPLE_LABELS = {'country': 'The country', 'region': 'The region', 'continent': 'The hemisphere',
                 'globe': 'The world'}
_NAMED = {'low': 0, 'normal': 1, 'elevated': 2, 'high': 3, 'surge': 4}


def level_int(actor):
    """An actor's level as an int, whatever shape the tracker uses."""
    if not isinstance(actor, dict):
        return 0
    for k in ('escalation_level', 'level'):
        v = actor.get(k)
        if isinstance(v, (int, float)):
            return int(v)
        if isinstance(v, str) and v.lower() in _NAMED:
            return _NAMED[v.lower()]
    return 0


def lit_ripples(ripples, actors, lit_level=3):
    out = []
    for aid, rp in (ripples or {}).items():
        a = (actors or {}).get(aid) or {}
        lv = level_int(a)
        if lv >= lit_level:
            out.append(dict(rp, actor=aid, name=a.get('name') or a.get('display_name') or aid.replace('_', ' '),
                            platform_level=lv))
    out.sort(key=lambda r: -r['platform_level'])
    return out


# ── 4. ATTACH (bespoke trackers) ────────────────────────────────────────
def attach(result, ripples=None, actors=None, unasked_question=None, voice_items=None, ripples_as_of=''):
    """Add the new-plumbing fields to a finished payload. Never raises."""
    try:
        if ripples:
            result['ripple_map'] = ripples
            result['ripples_lit'] = lit_ripples(ripples, actors or {})
            result['ripples_as_of'] = ripples_as_of
            result['ripple_labels'] = RIPPLE_LABELS
        if unasked_question:
            result['unasked_question'] = unasked_question
        if voice_items is not None:
            result['voice_of_lane'] = voice_lane(voice_items)
        result['wha_discipline'] = __version__
    except Exception as e:                       # pragma: no cover
        print('[wha_discipline] attach failed: %s' % str(e)[:120])
    return result
