"""
cuba_strike_meaning.py -- Asifah Analytics -- what a US strike on Cuba means, from the reporting
v1.2.0 -- 28 December 2026: the event is named once in full, then with a short name. One sentence joins the countries that did the same
v1.1.0 -- 28 December 2026: every sentence names the event or the place, so that it stands alone
v1.0.0 -- 28 December 2026

THE QUESTION
  Two or more outlets report a US strike on Cuba. What does it mean in Cuba, in the region and
  in the world? And what do the answers of Russia, China and Iran mean?

THE RULE
  * Words and acts stay apart. A condemnation is words. A promise of aid is words. A military move
    is an act, and only cuba_l4_acts.py can confirm one (two outlets).
  * Only headlines from after the strike count as a reaction. What a government said the week before
    is not an answer to the strike.
  * One outlet is named as one outlet. State media is what a government wants said. No report reads
    "unread, not calm".
  * Facts come first. A judgment starts with "We judge", so a reader can tell them apart.
  * The text follows the reporting. It has no date and no quote typed in.
  * Deaths and injuries are read from every news headline since the strike that names a US strike
    and Cuba. Two outlets are needed. Cuba's own state media are not counted. When nothing is
    found, the text says that no two outlets have reported deaths, not that nobody died.
  * EVERY SENTENCE IS CLEAR (the owner's ruling of Dec 28). A reaction says what it is (condemns,
    opposes, backs, promises aid, warns), and nothing speaks of scans or of our method. A part that a
    page can show on its own names the US strike. Inside a part, and after the strike is named,
    "the strike" is enough: a full name in each sentence reads like a form.
  * It fades. After three days the strike is no longer the opening story. After a week it is one
    sentence. When two outlets no longer report the strike, it is gone.

IT CHANGES NO LEVEL. It reads headlines that the scan already has. No fetch, no AI call.
"""

import re
from datetime import datetime, timedelta, timezone

import cuba_scenario_watch as watch
import us_lead_story
from evidence_gate import article_date

__version__ = '1.2.0'

FIRST_KEY = 'cuba:us_strike:first'       # when this strike was first reported
KEEP_SECONDS = 10 * 24 * 3600
LEAD_DAYS, FULL_DAYS = 3, 7

_AGAIN = re.compile(r"\b(?:second|third|fourth|another|fresh|renewed|again|new (?:air ?|missile |drone )?(?:strikes?|attacks?|wave)|more (?:air ?)?strikes|"
                    r"segundo|tercer|otro ataque|nuevos? (?:ataques?|bombardeos?)|de nuevo|otra vez|vuelve a (?:atacar|bombardear))\b")
# People killed or hurt. A headline counts when it names a US strike or attack and Cuba, in any
# wording: the reports of a death toll seldom repeat "the US strikes Cuba".
_US = (r"(?:\bu\. ?s\.(?!\w)|\bus\b|\busa\b|\bamerican\b|\bunited states\b|\bpentagon\b|\bwashington\b|\btrump\b|\bee\.? ?uu\b|\beeuu\b|\beua\b|"
       r"\bestados unidos\b|\bestadounidens\w+|\bnorteamerican\w+|сша|америк|美国|美军|美國|美軍)")
_CUBA = r"(?:\bcub(?:a|an|ans|ano|anos|ana|anas)\b|\bhavana\b|\bhabana\b|куб|гаван|古巴|哈瓦那)"
_HIT = (r"(?:\bstrikes?\b|\bstruck\b|\bair ?strikes?\b|\battack(?:s|ed)?\b|\bbomb(?:s|ed|ing|ings|ardment)?\b|\braids?\b|\bassault\b|\bmissiles?\b|"
        r"\bataques?\b|\bataca\w*\b|\bbombarde\w+\b|\bagresion\b|\bofensiva\b|\bmisiles\b|\bagressao\b|\bbombardei\w+\b|удар|атак|袭击|空袭|打击|轰炸)")
_AIR = r"(?:\bair ?strikes?\b|\bmissiles?\b|\bbomb(?:s|ing|ings|ardment)\b|\bbombardeos?\b|\bmisiles\b|\bdrone sites?\b|空袭|轰炸)"
_OTHER_EVENT = re.compile(
    r"\b(?:venezuela\w*|venezolan\w*|caracas|maduro|january|enero|janeiro|boats?|lanchas?|vessels?|hurricane|huracan|earthquake|terremoto|bay of pigs|playa giron|missile crisis|"
    r"crisis de los misiles|anniversar\w*|aniversario|years? ago|hace \w+ anos|19\d\d|20[01]\d|202[0-5])\b|"
    r"\b(?:in|on|against|en|contra|sobre|a) (?:the )?(?:iran|yemen|syria|siria|iraq|irak|nigeria|somalia|colombia|ecuador|mexico|haiti|lebanon|libano|gaza|caribbean|caribe|pacific|pacifico)\b|"
    r"\b32 (?:cuban\w*|officers|oficiales|muertos|militares|soldiers|dead|killed|combatientes)\b|委内瑞拉|венесуэл")
_DEATHS = re.compile(
    r"\b(?:kills?|killed|killing|dead|deadly|deaths?|dies?|died|fatalit(?:y|ies)|fatal|bodies|lives lost|loss of life|"
    r"muert[oa]s?|muertes|muere\w*|murio|murieron|mueren|matan?|mato|mataron|matando|fallecid[oa]s?|fallece\w*|fallecieron|victimas mortales|mortos?|mortes|morre\w*)\b|"
    r"погиб|убит|死亡|遇难|丧生")
_INJURED = re.compile(
    r"\b(?:injur(?:y|ies|ed|es|ing)|wound(?:s|ed|ing)?|casualt(?:y|ies)|(?:people|workers?|civilians?|one|two|three|several|\d+) hurt|herid[oa]s?|lesionad[oa]s?|bajas|victimas|feridos?|vitimas)\b|"
    r"ранен|пострадав|жертв|受伤|伤亡")
_FEW = r"(?:\s+(?!(?:before|after|as|when|until|while|but|antes|tras|cuando|mientras|pero|mas)\b)[\w'\u2019-]+){0,3}\s+"
_DEAD = r"(?:kill\w*|dead|deaths?|died?|dies|fatalit\w+|loss of life|muert\w+|murio|murieron|matan?|mato|mataron|fallecid\w+|fallecieron|victimas|mortos|mortes|matou|casualt\w+)"
_HURT = r"(?:injur\w+|wound\w*|hurt|casualt\w+|herid\w+|hiri\w+|lesionad\w+|victimas|bajas|feridos|vitimas)"
_NO = (r"(?:\b(?:no|not|nobody|none|zero|0|without|sin|ni|ningun\w*|nadie|cero|unclear|unknown|unconfirmed|nao|sem|nenhum\w*|ninguem|den(?:y|ies|ied)|niega\w*|descarta\w*)\b"
       r"|n['\u2019]t\b)")
# The "no" can also come after the word: "killed no one", "mato a cero personas", "Deaths: none".
_AFTER = r":?\s+(?:(?:a|exactly|absolutely|literally)\s+)?(?:no|nobody|none|zero|0|cero|nadie|ningun\w*|ninguem|nenhum\w*)\b"
_NO_DEATHS = re.compile(_NO + r"(?:" + _FEW + r"|\s+)" + _DEAD + r"\b|\b" + _DEAD + _AFTER + r"|нет погибших|без жертв|никто не погиб|无人死亡|无伤亡|未造成(?:人员)?(?:死亡|伤亡)")
_NO_INJURED = re.compile(_NO + r"(?:" + _FEW + r"|\s+)" + _HURT + r"\b|\b" + _HURT + _AFTER + r"|без жертв|без пострадавших|无人受伤|无伤亡|未造成人员伤亡")
# "Six dead in Cuba; Trump says the strike killed no one" holds a denial and a report. A number shows the report.
_COUNT = (r"\b(?:[1-9]\d*|one|two|three|four|five|six|seven|eight|nine|ten|dozens?|scores|several|un|una|dos|tres|cuatro|cinco|seis|siete|ocho|nueve|diez|docenas?|decenas?|varios|al menos|at least)\b"
          r"(?:\s+[\w'\u2019-]+){0,2}\s+%s\b|\b%s\s+(?:at least |al menos |a )?(?:[1-9]\d*|one|two|three|four|five|six|seven|eight|nine|ten|dozens|scores|several|dos|tres|cuatro|cinco|seis|siete|ocho|nueve|diez|varios)\b")
_DEAD_COUNT, _HURT_COUNT = re.compile(_COUNT % (_DEAD, _DEAD)), re.compile(_COUNT % (_HURT, _HURT))
# Not a report of harm: a fear, a plan, or a figure of speech.
_NOT_HARM = re.compile(
    r"\b(?:could|would|may|might|will|can|if|fears?|feared|risks?|podria\w*|puede\w*|teme\w*|(?<!pero )(?<!mas )si|what we know|how many|(?:kill|hurt|injure|wound)\w* (?:anyone|anybody)|any (?:deaths?|casualties|injuries)|cuantos|lo que se sabe|warns?|advierte\w*|threat\w*|amenaz\w*)\b|"
    r"\bdead (?:of|end|wrong|in the water|on arrival)\b|"
    r"\bkill\w* (?:off )?(?:the |any |all )?(?:talks|hopes?|deals?|chances?|peace|momentum|dialogue|diplomacy|plans?|drones?|programme|program)\b|"
    r"\b(?:mata|mato) (?:el |la |las |los )?(?:dialogo|esperanza\w*|negociacion\w*|paz)\b|\bdeadly (?:drones?|weapons?|serious)\b")
SOCIAL = ('facebook', 'x', 'twitter', 'instagram', 'youtube', 'tiktok', 'reddit', 'telegram', 'bluesky')
HAVANA_MEDIA = watch.HAVANA_MEDIA


def harm(items):
    """Who reports people killed or hurt by the strike. items: [(outlet, folded headline)], from after the strike.
    {'dead': outlets, 'hurt': outlets, 'none': outlets that say nobody died}."""
    out = {'dead': set(), 'hurt': set(), 'none': set()}
    for o, t in items:
        if not re.search(_CUBA, t) or not re.search(_HIT, t) or not (re.search(_US, t) or re.search(_AIR, t)) or _OTHER_EVENT.search(t):
            continue
        no_dead, no_hurt, maybe = _NO_DEATHS.search(t), _NO_INJURED.search(t), _NOT_HARM.search(t)
        if no_dead and not re.search(r"\b(?:unclear|unknown|unconfirmed)\b", no_dead.group(0)):
            out['none'].add(o)
        if not maybe and (_DEAD_COUNT.search(_NO_DEATHS.sub(' ; ', t)) if no_dead else _DEATHS.search(t)):
            out['dead'].add(o)
        if not maybe and (_HURT_COUNT.search(_NO_INJURED.sub(' ; ', t)) if no_hurt else _INJURED.search(t)):
            out['hurt'].add(o)
    return out


def harm_words(h, what='US strike'):
    """What to say about people killed or hurt. When nothing is found, it never says that nobody died."""
    event = what.split(' ', 1)[-1]                       # 'strike', once 'US strike' stands before it
    hurt = 'two or more outlets report injured people' if _two(h['hurt']) else 'one outlet reports injured people' if h['hurt'] else ''
    if _two(h['dead']):
        say = 'Two or more outlets report deaths %sfrom the %s.' % ('and injuries ' if _two(h['hurt']) else '', what)
        if _two(h['none']):
            say += ' Other outlets say that the %s killed nobody.' % event
        hurt = '' if _two(h['hurt']) else hurt
    elif h['dead']:
        say = 'One outlet reports deaths from the %s, and no second outlet confirms them yet.' % what
    else:
        say = 'No two outlets have reported deaths from the %s so far.' % what
        if hurt:
            return '%s, but %s.' % (say[:-1], hurt.replace(' outlets report', ' report'))
    return say + (' %s%s.' % (hurt[0].upper(), hurt[1:]) if hurt else '')


# What each answer means, by how far it goes. 1 to 3: words and diplomacy. 4: aid. 5: a warning of a military answer.
JUDGE = {
    'russia': {3: 'We judge that Moscow objects, but does not show that it will defend Cuba. Ships, troops or weapons on the way would show that.',
               4: 'We judge that Moscow wants Cuba to hold out, and wants no fight with the US.',
               5: 'We judge that Moscow tries to make a second US strike cost more. A warning can still stop at words.'},
    'china': {3: 'We judge that Beijing defends a principle, that no country may attack another, and does not offer to protect Cuba.',
              4: 'We judge that Beijing helps Cuba to keep going, and stays out of the fight.',
              5: 'We judge that this is more than Beijing usually says about a country so far from China. Read the reports first.'},
    'iran': {3: 'We judge that Tehran uses the strike to support its own case against Washington. Words do not show that it can help Cuba.',
             4: 'We judge that Tehran wants to show that it stands with Cuba. A delivery, not a promise, would show it.',
             5: 'We judge that Tehran links Cuba to its own fight with the US. Watch the Gulf as well as Cuba.'},
}
# What each one does: for one name, for several, and both again as the second half of a sentence that has
# named the event already. %s is the event: "strike" or "US strike".
SAID = {1: ('voices concern about the %s', 'voice concern about the %s', 'voices concern', 'voice concern'),
        2: ('speaks against the %s', 'speak against the %s', 'speaks against it', 'speak against it'),
        3: ('takes a diplomatic step over the %s, such as a UN meeting or an offer to mediate',
            'take diplomatic steps over the %s, such as a UN meeting or an offer to mediate',
            'takes a diplomatic step, such as a UN meeting or an offer to mediate', 'take diplomatic steps, such as a UN meeting or an offer to mediate'),
        4: ('promises Cuba aid, oil or credit after the %s', 'promise Cuba aid, oil or credit after the %s',
            'promises Cuba aid, oil or credit', 'promise Cuba aid, oil or credit'),
        5: ('warns of a military answer to the %s', 'warn of a military answer to the %s', 'warns of a military answer', 'warn of a military answer')}
# The second step covers three acts. The headlines say which one it is.
_ACTS = ((re.compile(r"condemn|denounc|condena|repudi|denuncia|осуди|осужда|谴责"), ('condemns the %s', 'condemn the %s', 'condemns it', 'condemn it')),
         (re.compile(r"reject|oppos|rechaz|se opone|rejeita|\b(?:contra|against) (?:the |any |la |el |una |a |o )?(?:us |u\.s\. |american )?(?:military )?(?:strikes?|attacks?|invasion|intervention|ataque|intervencion|invasao)|unacceptable|inaceptable|недопустим|неприемлем|反对"),
          ('opposes the %s', 'oppose the %s', 'opposes it', 'oppose it')),
         (re.compile(r"solidarity|support|\bbacks?\b|sovereignty|solidaridad|apoyo|respald|soberania|solidariedade|поддерж|солидарн|суверенитет|支持|主权"),
          ('backs Cuba after the %s', 'back Cuba after the %s', 'backs Cuba', 'back Cuba')))
_NOT_SAID = re.compile(r"\b(?:not|n['\u2019]t|refus\w+|declin\w+|stops? short|fails? to|without|no (?=conden|rechaz|repudi)|sin|se niega|evita\w*|nao)\b|не осу")
ADJ = {'russia': 'Russian', 'china': 'Chinese', 'iran': 'Iranian'}
ACTOR = {'russia': 'russia_cuba_axis', 'china': 'china_cuba_axis', 'iran': 'iran_cuba_axis'}


def _join(names):
    names = list(names)
    return names[0] if len(names) == 1 else ', '.join(names[:-1]) + ' and ' + names[-1]


def _two(outlets):
    return len(set(outlets)) >= 2


def strike_date(strikes, stored, now):
    """The day this strike was first reported. strikes: [(date, outlet, folded headline)].
    A later strike starts the clock again when two outlets of the last two days report a new one."""
    rows = sorted((d, o) for d, o, _ in strikes)
    # The first report that a second outlet joins within a day. One early misread headline sets no date.
    first = next((d for d, o in rows if any(o2 != o and timedelta(0) <= d2 - d <= timedelta(days=1) for d2, o2 in rows)), rows[0][0] if rows else now)
    try:
        saved = datetime.fromisoformat(str(stored)) if stored else None
    except ValueError:
        saved = None
    if saved and saved.tzinfo and saved <= now:
        again = [(d, o) for d, o, t in strikes if _AGAIN.search(t) and now - d <= timedelta(days=2) and d - saved > timedelta(hours=12)]
        first = min(d for d, _ in again) if _two(o for _, o in again) else saved
    return first


def said_words(read):
    """The words for one partner (a row of SAID or _ACTS) from the confirmed step and the headlines behind it."""
    lvl = int(read.get('stance_level') or 0)
    if lvl == 2:
        titles = [watch._fold(i.get('title')) for i in read.get('items') or [] if i.get('rung') == 2]
        titles = [t for t in titles if not _NOT_SAID.search(t)]
        n = [(sum(bool(rx.search(t)) for t in titles), -k) for k, (rx, _) in enumerate(_ACTS)]
        if n and max(n)[0]:
            return _ACTS[-max(n)[1]][1]
    return SAID[lvl]


def together(reads, what):
    """'Brazil, Russia, China and Iran condemn the strike, and Mexico opposes it.'
    A warning of a military answer comes first, then the reaction that most countries share."""
    groups = {}
    for x in reads:
        groups.setdefault(said_words(x), []).append(x['name'])
    rows = sorted(groups.items(), key=lambda g: (g[0] is not SAID[5], -len(g[1])))
    out = []
    for i in range(0, len(rows), 2):                     # two reactions in a sentence, not more
        words, names = rows[i]
        one = '%s %s' % (_join(names), (words[1] if len(names) > 1 else words[0]) % what)
        if i + 1 < len(rows):
            words, names = rows[i + 1]
            two = '%s %s' % (_join(names), words[3] if len(names) > 1 else words[2])
            one += ', and ' + two if ', such as' not in one else '. %s %s' % (_join(names), (words[1] if len(names) > 1 else words[0]) % what)
        out.append(one + '.')
    return ' '.join(out)


def partner_line(pid, name, read, event, what='US strike'):
    """One partner's answer: {'said', 'did', 'means', 'line', 'level'}."""
    lvl, status = int(read.get('stance_level') or 0), read.get('status')
    acted = bool(event and event.get('level', 0) >= 3 and event.get('grade') == 'corroborated')
    move = '%s military move in Cuba' % ADJ[pid]
    did = 'Two or more outlets report %s %s.' % ('an' if move[0] == 'I' else 'a', move) if acted else \
        'One outlet reports %s %s. No second outlet confirms it.' % ('an' if move[0] == 'I' else 'a', move) if event else \
        'No %s is confirmed.' % move
    if not lvl or status in (None, 'not_seen', 'rumour'):
        said, means = 'Asifah has found no %s reaction to the %s so far. That does not show that %s is calm about it.' % (
            ADJ[pid], what, {'russia': 'Moscow', 'china': 'Beijing', 'iran': 'Tehran'}[pid]), ''
    else:
        who = {'reported_once': ', on one outlet only', 'state_media_only': ', in its own state media only'}.get(status, '')
        said = '%s %s%s.' % (name, said_words(read)[0] % what, who)
        means = JUDGE[pid][max(3, lvl)] if status == 'confirmed' else ''
    if acted:
        means = 'We judge that this is no longer a crisis between two countries. US and %s forces now stand close to each other near Florida.' % ADJ[pid]
    return {'id': pid, 'name': name, 'level': lvl, 'status': status or 'not_seen', 'acted': acted, 'said': said, 'did': did, 'means': means,
            'line': ' '.join(x for x in (said, did, means) if x)}


def build(forces, pool, events, strikes, stored=None, now=None, headline=None):
    """The meaning of a confirmed US strike or landing, or None. pool: the scan's items, state media
    included. strikes: this week's strike headlines, as (date, outlet, folded headline).
    headline: gives the folded headline of an item, without the outlet's name."""
    if (forces or {}).get('level') != 4:
        return None
    now = now or datetime.now(timezone.utc)
    events = events or {}
    first = strike_date(strikes, stored, now)
    age = (now - first).days
    after = [a for a in pool or [] if (article_date(a) or datetime.min.replace(tzinfo=timezone.utc)) >= first - timedelta(hours=1)]
    read = watch._partner_read(after)
    alert = {s['id']: s['status'] for s in watch._grade_signals([a for a in after if not watch._is_voice(a)], watch.CUBA_ALERT)}
    landed = 'landed' in (forces.get('say') or '')
    what = 'US landing in Cuba' if landed else 'US strike on Cuba'
    day = us_lead_story.day(first)

    partners = [partner_line(p, read[p]['name'], read[p], events.get(p), what.replace(' on Cuba', '').replace(' in Cuba', '')) for p in ('russia', 'china', 'iran')]
    acted = [p for p in partners if p['acted']]
    spoke = [p for p in partners if p['status'] == 'confirmed']
    warned = [p for p in spoke if p['level'] >= 5]

    # In Cuba
    news = [(watch.outlet_of(a), (headline or (lambda x: watch._fold(x.get('title'))))(a)) for a in after
            if not watch._is_voice(a) and str(a.get('feed_type') or '').lower() not in watch.SOCIAL_FEED_TYPES]
    hurt = harm([(o, t) for o, t in news if o not in SOCIAL and not HAVANA_MEDIA.search(o)])
    event, short = ('US landing', 'landing') if landed else ('US strike', 'strike')
    toll = harm_words(hurt, event)
    local = 'In Cuba, ' + toll[0].lower() + toll[1:]
    if alert.get('war_footing') == 'confirmed':
        local += ' The government in Havana speaks of a state of war.'
    elif alert.get('mobilisation') == 'confirmed':
        local += ' The government in Havana calls up reserves or militias.'
    elif alert.get('combat_readiness') == 'confirmed':
        local += ' The government in Havana says that its forces are on higher alert.'
    local += ' The %s adds danger to a crisis of power cuts and shortages.' % short
    # In the region
    against = [read[p] for p in ('mexico', 'brazil') if read[p]['status'] == 'confirmed' and read[p]['stance_level'] >= 2]
    meets = read['regional_un']['status'] == 'confirmed' and read['regional_un']['stance_level'] == 3
    flee = 'many people leave Cuba by sea' if (events.get('disaster') or {}).get('kind') == 'departure' and events['disaster'].get('level') == 4 else ''

    def region_words(name):
        say = [together(against, name)] if against else []
        if meets:
            say.append('Regional or UN bodies offer to mediate or call a meeting%s.' % ('' if say else ' over the %s' % name))
        say.append('Two or more outlets report that %s.' % flee if flee else
                   'No mass departure from Cuba by sea is confirmed. If one starts, Florida, Mexico and the Caribbean receive people first.')
        first = say[0] if against else say[0][0].lower() + say[0][1:]
        return ' '.join(['In the region, ' + first] + say[1:])

    # In the world
    moved = '%s made a military move in Cuba' % _join(p['name'] for p in acted) if acted else ''

    def world_words(name):
        if acted:
            return 'In the world, %s. That is an act, not words.' % moved
        if spoke:
            return 'In the world, %s These are words: no military move in Cuba by Russia, China or Iran is confirmed.' % together([read[p['id']] for p in spoke], name)
        return 'In the world, no reaction from Russia, China or Iran to the %s is confirmed yet.' % name

    region, world = region_words(event), world_words(event)       # each can stand on a page of its own
    # For the regional text, which has named the strike: one sentence for each thing that followed it.
    voices = against + ([] if acted else [read[p['id']] for p in spoke])
    effects = [toll] + ([moved + '.'] if acted else []) + ([together(voices, short)] if voices else [])
    if flee:
        effects.append('Two or more outlets report that %s.' % flee)
    if meets:
        effects.append('Regional or UN bodies offer to mediate or call a meeting.')
    if not (acted or spoke or flee):
        effects.append('No reaction from Russia, China or Iran is confirmed yet.')

    if acted:
        judge = 'We judge that the crisis has grown past Washington and Havana.'
    elif warned:
        judge = 'We judge that the risk is higher than after a condemnation alone, because %s warns of a military answer.' % _join(p['name'] for p in warned)
    elif spoke:
        judge = 'We judge that this is still a crisis between Washington and Havana, with strong words from outside and no outside force.'
    else:
        judge = 'We judge that it is too early to say how far Russia, China or Iran will go.'
    judge += (' The crisis gets worse if the US strikes again, if Russia or Iran sends forces or weapons, or if many people leave by sea. '
              'It gets calmer if talks start and no second strike comes.')

    if age < LEAD_DAYS:
        title = '%s, %s: %s' % (what, day, 'an outside power makes a military move' if acted else
                                'an outside power warns of a military answer' if warned else
                                'outside powers use words, not forces' if spoke else 'no reaction from Russia, China or Iran is confirmed yet')
    else:
        title = '%s, %s: %s' % (what, day, 'an outside power made a military move' if acted else 'no outside power has sent forces')
    return {
        'version': __version__, 'first_reported': first.isoformat(), 'age_days': age,
        'phase': 'lead' if age < LEAD_DAYS else 'week' if age <= FULL_DAYS else 'past',
        'title': title, 'local': local, 'region': region, 'world': world, 'judgment': judge,
        'partners': partners, 'harm': {k: sorted(v)[:8] for k, v in hurt.items()},
        'ripple': '%s %s %s' % (local, region_words(short), world_words(short)),   # one paragraph: the strike is named at its start
        'effects': effects,             # this week's news about the strike, one thing in each. The regional page shows these
        'short': 'The %s was first reported on %s.' % (what, day),
        'watch': ['A second US strike, or US troops on land', 'Russian or Iranian ships, troops or weapons on the way to Cuba',
                  'Boats that leave Cuba in large numbers', 'Talks between Washington and Havana, or an offer to mediate'],
        'note': 'Facts are from headlines on two or more outlets. A sentence that starts with "We judge" is our reading, not a report.',
    }


def into_so_what(so_what, m):
    """The page's "So What" card, with the strike first while it is new. Returns a new dict."""
    if not m or not isinstance(so_what, dict):
        return so_what
    out = dict(so_what)
    old = so_what.get('situation') or ''
    if m['phase'] == 'past':
        out['situation'] = (old + ' ' + m['short'] + ' ' + m['world']).strip()
        return out
    out['scenario'] = m['title']
    out['situation'] = m['ripple'] if m['phase'] == 'lead' else (m['ripple'] + ' ' + old).strip()
    out['indicators'] = [{'icon': {'russia': '\U0001F1F7\U0001F1FA', 'china': '\U0001F1E8\U0001F1F3', 'iran': '\U0001F1EE\U0001F1F7'}[p['id']], 'text': p['line']}
                         for p in m['partners']] + list(so_what.get('indicators') or [])
    out['assessment'] = m['judgment']
    out['watch_list'] = (m['watch'] + [w for w in so_what.get('watch_list') or [] if 'power' in w])[:5]
    out['confidence_note'] = (m['note'] + ' ' + (so_what.get('confidence_note') or '')).strip()
    return out
