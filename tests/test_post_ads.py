"""python3 tests/test_post_ads.py -- no advert and no list of links in a headline.
No network, no store."""
import datetime as dt
import os
import sys
import types

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..'))
from post_ads import without_ads

bad = []


def check(name, ok):
    if not ok:
        bad.append(name)


AD = '\U0001F4A7 Rainbet.com the #1 Non-KYC Crypto Casino & Sportsbook\n@rainbetcom +18'
NEWS = '\u26A1 A man dies after a shooting at a Sikh temple in California that police now say was not motivated by anti-religious bias.'

# 1. The advert goes, the report stays. The first one is live from Dec 30 2026.
for post, want in (
        (NEWS + '\n\n' + AD, NEWS),
        (NEWS + ' ' + AD.replace('\n', ' '), NEWS),
        ('\u26A1\uFE0FProtests in Tel Aviv\n\n' + AD, '\u26A1\uFE0FProtests in Tel Aviv'),
        (AD + '\n\n' + NEWS, NEWS),
        ('Sirens in Haifa\n' + AD + '\n\nMore to follow', 'Sirens in Haifa\n\nMore to follow'),
        ('Power is back in Havana\nUse code WAR20 for 20% off our VPN', 'Power is back in Havana'),
        ('Explosions in Kharkiv\n#ad Best crypto wallet of 2026', 'Explosions in Kharkiv'),
        ('Tanks near Pokrovsk\n\U0001F3B0 Get a 200% bonus at BetKing casino today', 'Tanks near Pokrovsk'),
        ('\u05D0\u05D6\u05E2\u05E7\u05D5\u05EA\n' + AD, '\u05D0\u05D6\u05E2\u05E7\u05D5\u05EA'),
        (AD, ''), ('\U0001F6A8\n' + AD, '')):
    check('advert: ' + post[:50], without_ads(post) == want)

# 2. No advert: not one letter changes.
for post in (
        NEWS, 'Fire at the port of Beirut https://www.reuters.com/world/x #Lebanon #Beirut',
        '#Syria Clashes in Suwayda  \n\n\nFollow @OSINTdefender for more ',
        'Police raid online casino in Manila, 40 arrested', 'Explosion at casino in Macau kills three @BNONews',
        'Regulator fines bet365.com over adverts to under 18s', 'Trump Casino sale: court rules for bondholders #AtlanticCity',
        'Iran bets on talks with Oman', 'All bets are off as ceasefire fails, says @BarakRavid',
        'The #1 oil exporter cuts output', 'Join us at 18:00 for the live address of the President',
        'US-sponsored resolution fails at the UN', 'State-sponsored hackers hit a Texas hospital',
        'Missile code: RS-28 test in Plesetsk', 'Casualties: 18+ killed in strike on Marib, @WarMonitors',
        'Subscribe to our channel: https://t.me/ClashReport', 'Dutch bank pays a bonus tax', '', '\U0001F6A8\U0001F6A8',
        'Israeli police: 100 arrested in Tel Aviv.\nSource: haaretz.com', 'Bookmakers cut odds on an early election in Britain'):
    check('kept: ' + post[:50], without_ads(post) == post)
check('odd input', without_ads(None) is None and without_ads(5) == 5)

# 2b. Written after the rule. 16 adverts and 24 reports; 37 of the 40 were right on the first run, and the rule was corrected for the other three.
REPORT = 'Drone hits oil depot in Novorossiysk #Russia'
for advert in ('\U0001F3B2 Stake.com - bet now with instant withdrawals', '\U0001F525 Join 1xbet.com and get free spins', 'Bet on the war at Polybet.io, no KYC',
               '\U0001F4B0 Claim your deposit bonus at LuckySlots.gg', 'Promo code: PATRIOT15', 'Sponsored: The best VPN for travel', 'Enter code OSINT for 10% off',
               '\U0001F3B0 BC.Game crypto casino, 18+ @bcgame', '\U0001F48E Roobet.com \u2014 play now and win big, 18+', 'Get a 150% bonus on your first bet at Thunderbet',
               'Join BetOnline today for free bets', '#sponsored Learn to trade crypto', 'Discount code: SIREN', "\u2660\uFE0F World's #1 crypto poker room: CoinPoker.com",
               '\U0001F381 No deposit bonus, top slots @spinbot', 'Apply promo code STORM at checkout'):
    check('advert: ' + advert, without_ads(REPORT + '\n\n' + advert) == REPORT)
for line in ('Hackers steal $40M from crypto casino Stake.com', 'Betting on early elections is up, says Haaretz', 'Slots for aid trucks at Kerem Shalom cut to 50',
             'Code of conduct talks start in Manila', 'Lebanese army: 18+ rockets fired from Tyre @LBCI', 'Casino du Liban workers protest unpaid bonus', 'Photo: @AFP',
             'Full text: https://ici.radio-canada.ca/x', 'Sources: IDF, @N12News #Gaza', 'Join the live stream at 9 PM: youtube.com/x', 'Gambling minister resigns in Ireland',
             'He used code RED during the raid', 'Macau casino shares fall as China slows', 'Betting site Polymarket sees 70% odds of a US strike',
             'Navalny ally wins bet with Kremlin aide', 'Hotel-casino in Havana reopens after blackout @cubadebate', 'No.1 suspect named in Damascus bombing',
             '#1 priority is the hostages, says Eisenkot', 'Crypto exchange Garantex sanctioned', 'Free entry to the Louvre ends',
             'Fans hurt at slot machine hall blast in Quito', 'World Bank code 18 rule changes', 'Channel: @ClashReport | Source: Reuters',
             'Roulette at the front: how Wagner recruited gamblers'):
    check('kept: ' + line, without_ads(line) == line and without_ads(REPORT + '\n' + line) == REPORT + '\n' + line)

# 3. A newsletter's list of links is no headline.
import us_ripples as R
for title, want in (
        ('Top Links 1330 China building its dominance in rare earths. Pricey London.', True), ('Links for December 30: tariffs, oil, chips', True),
        ('Weekend reads', True), ('Links: 12/30/2026', True), ("What we're reading: Iran, oil and the Fed", True), ('Weekly Round-up: the war in Sudan', True),
        ('Court links three deaths to one gunman', False), ('Police links 3 shootings in Ohio', False), ('China links trade deal to Taiwan', False),
        ('Reading, Pennsylvania, protest turns violent', False), ('Trump reads letter from Xi', False), ('Links between Iran and Hizballah grow', False),
        ('Top general warns of war with China', False)):
    check('link list: ' + title, R.is_link_list({'title': title}) == want)


def story(title, site):
    return {'title': title, 'link': 'https://%s/x' % site, 'source': 'GDELT/' + site}


LIST = story('Top Links 1330 China building its dominance in rare earths. Pricey London.', 'adamtooze.substack.com')
REAL = story('China halts rare earth exports to US defense firms', 'reuters.com')
check('a list alone makes no line', R.ripples([LIST]) == [])
lines = R.ripples([LIST, REAL])
check('the report is the headline', len(lines) == 1 and lines[0]['headline'] == REAL['title'])
check('the outlets still count', lines and lines[0]['outlets'] == 2)

# A post is not picked over a news outlet's headline, though it claims an effect.
IRAN = story('Iran threatens to close the Strait of Hormuz to US ships', 'reuters.com')
POST = {'title': 'US forces strike Iran missile base near Tehran', 'link': 'https://t.me/x/1', 'source': 'Telegram @x', 'source_type': 'telegram'}
lines = [r for r in R.ripples([POST, IRAN]) if r['place'] == 'Iran']
check('outlet before post', len(lines) == 1 and not lines[0]['post'])

# 4. The fetch: the advert is cut before the title is made, and a post with nothing else is skipped.
for name in ('telethon', 'telethon.errors', 'telethon.tl', 'telethon.tl.functions', 'telethon.tl.functions.messages'):
    sys.modules.setdefault(name, types.ModuleType(name))
sys.modules['telethon'].TelegramClient = object
sys.modules['telethon.errors'].FloodWaitError = type('FloodWaitError', (Exception,), {})
sys.modules['telethon.tl.functions.messages'].GetHistoryRequest = object
import telegram_signals_wha as T
now = dt.datetime.now(dt.timezone.utc).isoformat()
made = [dict(body=b, url='https://t.me/WarMonitors/%d' % i, published=now, channel='WarMonitors', views=1, forwards=0, via='web_preview')
        for i, b in enumerate((NEWS + '\n\n' + AD, AD, 'Fire in Havana #Cuba'))]
T.PUBLIC_READER_AVAILABLE, T.fetch_public_channels, T._login_available = True, lambda *a, **k: made, lambda: False
got = T.fetch_telegram_signals_us(hours_back=24)
check('fetch: two posts, no advert', sorted({g['title'] for g in got}) == sorted([NEWS, 'Fire in Havana #Cuba']))
check('fetch: none in the text either', got and all('ainbet' not in g['title'] + g['description'] + g['body'] for g in got))

print('FAILED: %s' % bad if bad else 'ok')
sys.exit(1 if bad else 0)
