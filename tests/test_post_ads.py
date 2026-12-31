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
# From the review, Dec 30 2026: the first version made these four empty. More of the same kind follow.
for post in ('Hospitals in Caracas operate with code RED after blackout', 'Police enter Code RED lockdown at Texas school, 5 shot',
             'Flight with code AVA204 crashes near Bogota', '#1 Iran bets on oil: Tehran raises output',
             'Code yellow in Lima: ER beds full', 'Enter code ORANGE: Dhaka air worst this year', 'Airspace: use code SQUAWK 7700 declared over Amman', 'Transponder code 7500 set, TK1853',
             'Zelensky: do not bet on Moscow', 'Beijing bets big on chips, #1 in lithium', 'Milei wins his bet today', 'Safe bet now: rates stay on hold', 'All bets off in Idlib',
             'Users with code LB961 lose signal in Tyre', 'Apply code NAVTEX 0412: zone closed off Haifa', 'Join now: live from Tahrir', '#1 threat is famine, UN says', 'QR code law passes in Spain',
             'Get a bonus? Teachers in Beirut got none', 'Roulette of power cuts in Aden', 'Deposit now frozen at Lebanese banks', 'Casino du Liban shut, #1 in Jounieh',
             'Discount on Russian crude widens to 30%', 'Kabul poker: Taliban, Tehran and Moscow play now for influence', 'ISIS claims 18+ hit in Homs @AFP'):
    check('news stays: ' + post, without_ads(post) == post)
    check('news stays under a report: ' + post, without_ads(NEWS + '\n' + post) == NEWS + '\n' + post)
# A post that would be empty but holds a word of news stays whole.
WAR_AD = '#ad Sirens app: alerts for rockets'
check('never empty with a word of news', without_ads(WAR_AD) == WAR_AD)
# The price of that: an advert with a word of news in it shows. A lost emergency would be worse.
for advert in ('Bet on the war at Polybet.io, no KYC', 'Discount code: SIREN'):
    check('shows, and that is accepted: ' + advert, without_ads(NEWS + '\n' + advert) == NEWS + '\n' + advert)
check('odd input', without_ads(None) is None and without_ads(5) == 5)

# 2b. Adverts, and reports that look like one.
REPORT = 'Drone hits oil depot in Novorossiysk #Russia'
for advert in ('\U0001F3B2 Stake.com - bet now with instant withdrawals', '\U0001F525 Join 1xbet.com and get free spins', 'Bet on the match at Polybet.io, no KYC',
               '\U0001F4B0 Claim your deposit bonus at LuckySlots.gg', 'Promo code: PATRIOT15', 'Sponsored: The best VPN for travel', 'Enter code OSINT for 10% off',
               '\U0001F3B0 BC.Game crypto casino, 18+ @bcgame', '\U0001F48E Roobet.com \u2014 play now and win big, 18+', 'Get a 150% bonus on your first bet at Thunderbet',
               'Join BetOnline today for free bets', '#sponsored Learn to trade crypto', 'Discount code: SPRING', "\u2660\uFE0F World's #1 crypto poker room: CoinPoker.com",
               '\U0001F381 No deposit bonus, top slots @spinbot', 'Apply promo code SUMMER at checkout'):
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

# 2c. Written after the second rule: 33 reports and 10 adverts, all right on the first run.
for line in ("Code black at Karachi's Jinnah hospital",
             'Code BLUE called for Pope Leo, Vatican says nothing',
             'Enter code 911 trending in Uvalde',
             'Flight MH370: search resumes with code name Ocean',
             'AA2401 code share partner grounds jets',
             'Uses code word "avocado" to warn of raids, cartel phone shows',
             'Bet the farm: Kyiv throws reserves at Kupiansk',
             'Trump bets today on Xi call',
             'You bet, says Vance on Greenland',
             "Don't bet against the peso",
             '#1 on the wanted list caught in Culiacan',
             '#1: Aleppo. #2: Homs. #3: Hama',
             'Play now, pay later: how Gulf cash buys Lagos',
             'Free spin from Moscow on the Kharkiv story',
             'Welcome bonus for recruits doubled in Samara',
             'Jackpot for smugglers at the Rafah crossing',
             'Casino towers dark in Macau',
             'Bookies see Labour out by May',
             'Register today to vote in Georgia runoff',
             'Sign up now: civil defense drill in Taipei',
             "Join today's vigil in Beirut at 7",
             'Tehran says no KYC rules for grain barter',
             'Poker face: Erdogan silent on S-400s',
             '18+ dead in Goma @RFI',
             'Children under 18 + women freed, @ICRC',
             'Promo codes used to pay mules, Europol finds',
             '50% off target: bread quota missed in Cairo',
             'Advertisement pulled in Delhi after outcry',
             'Paid partnership probe opens on influencer in Dubai',
             'Sponsored militias enter Kidal',
             'Code red',
             'CODE RED',
             'RED CODE in Dimona'):
    check('kept: ' + line, without_ads(line) == line and without_ads(REPORT + '\n' + line) == REPORT + '\n' + line)
for advert in ('\U0001f381 Welcome bonus up to $500 at SpinPalace casino',
               'Rollbit crypto casino, bet now',
               '\U0001f525 1win.com: free bets, instant payouts',
               'Online slots, 200% bonus, play now',
               '\U0001f4a5 Use code TELEGRAM for 30% off your first order',
               '#ad Learn languages in 10 minutes a day',
               'Paid promotion: earn with our trading bot',
               '\U0001f3b0 #1 online casino, 21+ @luckyspin',
               'Best sportsbook, no KYC @edgebet',
               'Coupon code SAVE10 at checkout'):
    check('advert: ' + advert, without_ads(REPORT + '\n\n' + advert) == REPORT)
check('a source link after the advert stays', without_ads(NEWS + '\n' + AD + '\nhttps://www.reuters.com/x') == NEWS + '\n\nhttps://www.reuters.com/x' or without_ads(NEWS + '\n' + AD + '\nhttps://www.reuters.com/x') == NEWS + '\nhttps://www.reuters.com/x')

# 2d. The words of the rule are English, so a report in another language stays, also beside an advert.
LINE = 'Rainbet.com the #1 Non-KYC Crypto Casino & Sportsbook'
for report in ('انفجار في بيروت', 'Атака на Харьков', 'אזעקות בחיפה',
               '朝鲜发射导弹', '미사일 발사', 'Explosión en La Habana', 'Wybuch w Łodzi', 'İstanbul patlama'):
    check('other language, one line: ' + report, without_ads(report + ' ' + LINE) == report + ' ' + LINE)
    check('other language, own line: ' + report, without_ads(report + '\n' + LINE) == report)
    check('other language, no advert: ' + report, without_ads(report + ' 1xbet.com #1') == report + ' 1xbet.com #1')

# 2e. The same typed with no accents, as many posts are. With an advert on the same line, the whole post stays.
ES = 'Ataque armado deja 5 muertos en Caracas. Apuesta ahora en 1xbet.com bono 200%'
check('Spanish advert after a report', without_ads(ES) == ES)
for report in ('Ataque armado deja 5 muertos en Caracas', 'Explosion en La Habana', 'Terremoto sacude Caracas', 'Apagon total Cuba', 'Maduro renuncia', 'Balacera Culiacan, 3 heridos',
               'Derrumbe mina Chile, 12 atrapados', 'Marines desembarcan Venezuela', 'Bukele anuncia toque queda', 'Huelga general paraliza Buenos Aires', 'Tiroteio deixa mortos no Rio',
               'Gangues atacam porto Santos', 'Explosao atinge refinaria Manaus', 'Exercito cerca Brasilia', 'Seismo a Port-au-Prince', 'Ledakan di Jakarta', 'Wybuch na lotnisku', 'Patlama Ankara'):
    for ad in (LINE, '1xbet.com #1 casino, bet now', 'Get a 200% bonus at BetKing casino today'):
        check('no accents, one line: ' + report, without_ads(report + ' ' + ad) == report + ' ' + ad)
        check('no accents, own sentence: ' + report, without_ads(report + '. ' + ad) == report + '.')
        check('no accents, own line: ' + report, without_ads(report + '\n' + ad) == report)

# 3. A newsletter's list of links is no headline.
import us_ripples as R
for title, want in (
        ('Top Links 1330 China building its dominance in rare earths. Pricey London.', True), ('Links for December 30: tariffs, oil, chips', True),
        ('Weekend reads', True), ('Links: 12/30/2026', True), ("What we're reading: Iran, oil and the Fed", True), ('Weekly Round-up: the war in Sudan', True),
        ('Court links three deaths to one gunman', False), ('Police links 3 shootings in Ohio', False), ('China links trade deal to Taiwan', False),
        ('Reading, Pennsylvania, protest turns violent', False), ('Trump reads letter from Xi', False), ('Links between Iran and Hizballah grow', False),
        ('Top general warns of war with China', False)):
    check('link list: ' + title, R.is_link_list({'title': title}) == want)


# An outlet that presents its own show is no headline either. The first is live from Dec 31 2026.
for title, want in (
        ("On today's Lawfare Daily Peter Harrel and Ryan Fedasiuk discuss the strategic dynamics of U.S.-China AI competition, export controls and more.", True),
        ('In this week\u2019s episode we ask what China wants from Taiwan', True), ('New podcast: Iran, oil and the Fed', True), ('Listen now: the war in Cuba, explained', True),
        ('A former US envoy joins us to talk about Iran', True),
        ("On today's vote, Senate rejects China tariff bill", False), ('In a new strike, Israel hits Beirut', False), ('Canada joins US strikes on Houthis', False),
        ('US joins Israel in strikes on Iran', False), ("In today's strikes on Iran, 12 people die, Red Crescent says", False), ("On the latest day of war, Iran fires missiles at US base", False),
        ('Daily protests grow in Tel Aviv', False), ('Iran TV show host arrested', False), ('Sweden joined the alliance in 2024', False),
        ("On today's Senate floor, a daily fight over China tariffs", False),
        # From the review: the first version took these for shows. More of the same kind follow.
        ('US joins the show of force near Taiwan', False), ('Trump: NATO joined us against Iran', False), ('In the latest strike US kills Houthi leader, Fox News Live reports', False),
        ('In a new report, Wall Street Journal Daily says Iran hit US base', False), ('In a new escalation, Russia hits Kyiv Hour before talks', False),
        ('In the latest episode of the trade war, China bans rare earths', False), ('In a new episode of violence, clashes spread in Port-au-Prince', False),
        ('In a new podcast, Trump says he will ban Chinese cars', False), ('On today\u2019s call, Trump and Xi discuss Taiwan', False), ('In the latest round, US and Iran discuss a ceasefire', False),
        ('Listen: Xi warns US over Taiwan', False), ('Podcast: Iran fires missiles at US base', False), ('Israel joins us in this war, Rubio tells Fox', False),
        ('In a new China Daily editorial, Beijing threatens export curbs', False), ('In the latest China Daily, Xi sets out plan for Taiwan', False),
        ("Hosts of Iran's top show join strike", False), ('Watch live: US jets over Caracas', False), ('Tune in: Congress votes on Cuba war', False),
        ('On tonight\u2019s NewsHour we discuss Cuba', False),
        ('On this week\u2019s Foreign Policy Live we talk about Iran', True),
        ('In our latest episode, Jane Doe explains the oil market', True), ("In today's Global News Podcast we look at China and Taiwan", True)):
    check('own show: ' + title[:60], R.is_link_list({'title': title}) == want)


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
