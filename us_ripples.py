"""
us_ripples.py -- Asifah Analytics -- WHA backend, for the US stability page
v1.0.0 -- 28 December 2026

WHERE DID IT HAPPEN, AND DOES IT COME BACK TO THE UNITED STATES?

The US stability page looks for phrases ("riots in", "cabinet reshuffle") and
never asked where. On Dec 28 2026 its only "Civil Unrest" was two reports of
riots in Tel Aviv. A reader takes that as unrest inside the United States.

1. INSIDE THE US. place_of() reads where the event is.
     'us'      it counts, as before. Who took part does not matter: a foreign
               hacker who hits a Texas hospital is a US event, and so is a rally
               in New York about another country.
     'abroad'  it does not count toward the US scores. A US embassy, a US base
               or a US citizen in another country is abroad.
     'unknown' no place, or two places and no way to tell. It counts, as
               before, and the log names it.

2. RIPPLES FROM ABROAD. An event abroad gets a line when it could change what
   the US decides about war, troops, allies, oil, trade or migration. LINKS
   says which countries, which kinds of event, and why. A US embassy, a US
   base, US troops or US citizens under attack count in any country. The rest
   stays out: a rally in Yemen, a cabinet reshuffle in Malawi.

3. THE SCORE. A line alone adds nothing. It adds POINTS_EACH, up to POINTS_CAP
   in all, only when two news outlets report a real effect on the US: US forces
   strike or are hit, Americans are hurt or told to leave, ties are cut, or US
   fuel prices move. Threats, plans and warnings are not effects. Social posts
   can put up a line, but they are not one of the two outlets.

It reads stories that the page has already fetched. No news search, no store.
"""

import re

__version__ = '1.0.0'

POINTS_EACH = 2
POINTS_CAP = 6
MAX_LINES = 5

# ── PLACES ──────────────────────────────────────────────────────────────────
_STATES = ('Alabama|Alaska|Arizona|Arkansas|California|Colorado|Connecticut|Delaware|Florida|Hawaii|Idaho|Illinois|'
           'Indiana|Iowa|Kansas|Kentucky|Louisiana|Maine|Maryland|Massachusetts|Michigan|Minnesota|Mississippi|'
           'Missouri|Montana|Nebraska|Nevada|New Hampshire|New Jersey|New Mexico|New York|North Carolina|North Dakota|'
           'Ohio|Oklahoma|Oregon|Pennsylvania|Rhode Island|South Carolina|South Dakota|Tennessee|Texas|Utah|Vermont|'
           'Virginia|Washington State|West Virginia|Wisconsin|Wyoming|Puerto Rico')
_US_CITIES = ('Los Angeles|Chicago|Houston|Phoenix|Philadelphia|San Antonio|San Diego|Dallas|Austin|San Francisco|Seattle|'
              'Denver|Boston|Detroit|Nashville|Memphis|Las Vegas|Baltimore|Milwaukee|Albuquerque|Tucson|Sacramento|'
              'Kansas City|Atlanta|Omaha|Miami|Oakland|Minneapolis|Tulsa|New Orleans|Cleveland|Tampa|Honolulu|Pittsburgh|'
              'Cincinnati|St\\. Louis|Orlando|Newark|Buffalo|Anchorage|Baton Rouge|Salt Lake City|Des Moines|Charlotte|'
              'Indianapolis|Brooklyn|Manhattan|Queens|Harlem|Long Island|Wichita|Uvalde|Portland|Charleston|Savannah|'
              'NYC|Columbia University|Harvard|Yale|Princeton|Stanford|UCLA|MIT|Washington,? D\\.?C\\.?|Capitol Hill|U\\.?S\\.? Capitol|Silicon Valley|Bay Area|Midwest|East Coast|West Coast|Gulf Coast')
# Case matters here, so that the word "us" is never read as the country.
_US_PLACE = re.compile(r'\b(?:%s|%s)\b' % (_STATES, _US_CITIES))
_US_NAME = re.compile(r'\bU\.S\.(?:A\.)?|\bUSA?\b|\bUnited States\b|\bAmerica(?!n)\b|\bnationwide\b')
_US_WHO = re.compile(r"\b(?:Americans?|Trump|White House|Pentagon|Congress|Capitol|GOP|Republicans?|Democrats?|FBI|DOJ|DHS|FEMA|"
                     r"CISA|SCOTUS|Medicaid|National Guard|Border Patrol|Supreme Court|Justice Department)\b|\bICE\b")

_US_POLITICS = re.compile(r"\b(?:Congress|Senate|House (?:Democrats?|Republicans?)|Democrats?|Republicans?|GOP|Supreme Court|lawmakers|federal judge)\b")

# name -> its people, its cities, its other names. Names that are also US places or
# common first names (Georgia, Jordan, Chad) are read only with "in" or by their cities.
_WORLD = {
    'Afghanistan': 'Afghan|Afghans|Kabul|Kandahar|Taliban', 'Albania': 'Albanian|Tirana', 'Algeria': 'Algerian|Algiers',
    'Argentina': 'Argentine|Argentinian|Buenos Aires', 'Armenia': 'Armenian|Yerevan', 'Australia': 'Australian|Sydney|Canberra',
    'Austria': 'Austrian|Vienna', 'Azerbaijan': 'Azerbaijani|Baku', 'Bahrain': 'Bahraini|Manama',
    'Bangladesh': 'Bangladeshi|Dhaka', 'Belarus': 'Belarusian|Minsk', 'Belgium': 'Belgian|Brussels', 'Benin': 'Beninese|Cotonou',
    'Bolivia': 'Bolivian|La Paz', 'Bosnia': 'Bosnian|Sarajevo', 'Botswana': 'Gaborone',
    'Brazil': 'Brazilian|Brasilia|Sao Paulo|S\u00e3o Paulo|Rio de Janeiro', 'Britain': 'British|UK|U\\.K\\.|United Kingdom|England|Scotland|London',
    'Bulgaria': 'Bulgarian|Sofia', 'Burkina Faso': 'Burkinabe|Ouagadougou', 'Burundi': 'Burundian|Bujumbura',
    'Cambodia': 'Cambodian|Phnom Penh', 'Cameroon': 'Cameroonian|Yaounde', 'Canada': 'Canadian|Canadians|Ottawa|Toronto|Quebec|Alberta|Montreal',
    'Chad': "Chadian|N'Djamena|N\u2019Djamena", 'Chile': 'Chilean|Santiago',
    'China': 'Chinese|Beijing|Shanghai|Hong Kong|Tibet|Xinjiang', 'Colombia': 'Colombian|Bogota|Bogot\u00e1|Medellin',
    'Congo': 'Congolese|Kinshasa|Goma|DRC|M23', 'Costa Rica': 'Costa Rican', 'Croatia': 'Croatian|Zagreb',
    'Cuba': 'Cuban|Cubans|Havana|Guantanamo', 'Cyprus': 'Cypriot|Nicosia', 'Czech Republic': 'Czech|Prague',
    'Denmark': 'Danish|Copenhagen', 'Greenland': 'Greenlandic|Nuuk', 'Djibouti': 'Djiboutian',
    'Dominican Republic': 'Santo Domingo', 'Ecuador': 'Ecuadorian|Quito|Guayaquil', 'Egypt': 'Egyptian|Cairo|Sinai|Suez',
    'El Salvador': 'Salvadoran|Bukele', 'Eritrea': 'Eritrean|Asmara', 'Estonia': 'Estonian|Tallinn', 'Ethiopia': 'Ethiopian|Addis Ababa|Tigray',
    'Finland': 'Finnish|Helsinki', 'France': 'French|Paris|Macron', 'Gabon': 'Gabonese', 'Georgia (country)': 'Tbilisi|Georgian Dream',
    'Germany': 'German|Berlin|Munich', 'Ghana': 'Ghanaian|Accra', 'Greece': 'Greek|Athens', 'Guatemala': 'Guatemalan',
    'Guinea': 'Guinean|Conakry', 'Guyana': 'Guyanese|Georgetown, Guyana', 'Haiti': 'Haitian|Haitians|Port-au-Prince',
    'Honduras': 'Honduran|Tegucigalpa', 'Hungary': 'Hungarian|Budapest', 'Iceland': 'Icelandic|Reykjavik',
    'India': 'Indian (?:army|police|government|troops|capital|court)|New Delhi|Delhi|Mumbai|Kashmir|Kolkata|Modi',
    'Indonesia': 'Indonesian|Jakarta', 'Iran': 'Iranian|Iranians|Tehran|IRGC|Khamenei|Qeshm', 'Iraq': 'Iraqi|Iraqis|Baghdad|Erbil|Basra|Mosul',
    'Ireland': 'Irish|Dublin', 'Israel': 'Israeli|Israelis|Tel Aviv|Jerusalem|Haifa|Netanyahu|Eisenkot|IDF|Knesset',
    'Italy': 'Italian|Rome|Milan', 'Ivory Coast': 'Ivorian|Abidjan', 'Jamaica': 'Jamaican', 'Japan': 'Japanese|Tokyo|Okinawa',
    'Jordan': 'Jordanian|Amman', 'Kazakhstan': 'Kazakh|Astana', 'Kenya': 'Kenyan|Nairobi', 'Kosovo': 'Kosovar|Pristina',
    'Kuwait': 'Kuwaiti', 'Kyrgyzstan': 'Kyrgyz|Bishkek', 'Laos': 'Laotian', 'Latvia': 'Latvian|Riga',
    'Lebanon': 'Lebanese|Beirut|Hezbollah|Hizballah|Hizbullah|Tripoli, Lebanon', 'Liberia': 'Liberian|Monrovia', 'Libya': 'Libyan|Benghazi|Tripoli',
    'Lithuania': 'Lithuanian|Vilnius', 'Madagascar': 'Malagasy|Antananarivo', 'Malawi': 'Malawian|Malawians|Lilongwe|Mutharika',
    'Malaysia': 'Malaysian|Kuala Lumpur', 'Mali': 'Malian|Bamako', 'Mauritania': 'Mauritanian',
    'Mexico': 'Mexican|Mexicans|Mexico City|Sinaloa|Tijuana|Juarez|Sheinbaum', 'Moldova': 'Moldovan|Chisinau', 'Mongolia': 'Mongolian',
    'Morocco': 'Moroccan|Rabat|Casablanca', 'Mozambique': 'Mozambican|Maputo', 'Myanmar': 'Burmese|Naypyidaw|Yangon|Burma',
    'Nepal': 'Nepali|Nepalese|Kathmandu', 'Netherlands': 'Dutch|Amsterdam|The Hague', 'New Zealand': 'Wellington, New Zealand|Auckland',
    'Nicaragua': 'Nicaraguan|Managua|Ortega', 'Niger': 'Nigerien|Niamey', 'Nigeria': 'Nigerian|Nigerians|Abuja|Lagos|Boko Haram',
    'North Korea': 'North Korean|Pyongyang|Kim Jong Un|DPRK', 'Norway': 'Norwegian|Oslo', 'Oman': 'Omani|Muscat|Khasab',
    'Pakistan': 'Pakistani|Islamabad|Karachi|Lahore|Balochistan|Peshawar',
    'the Palestinian territories': 'Gaza|West Bank|Palestinian|Palestinians|Hamas|Rafah|Ramallah', 'Panama': 'Panamanian|Panama Canal|Panama City',
    'Paraguay': 'Paraguayan|Asuncion', 'Peru': 'Peruvian|Lima', 'Philippines': 'Philippine|Filipino|Manila|Marcos',
    'Poland': 'Polish|Warsaw', 'Portugal': 'Portuguese|Lisbon', 'Qatar': 'Qatari|Doha|Al Udeid', 'Romania': 'Romanian|Bucharest',
    'Russia': 'Russian|Russians|Moscow|Kremlin|Putin|St\\. Petersburg, Russia', 'Rwanda': 'Rwandan|Kigali',
    'Saudi Arabia': 'Saudi|Saudis|Riyadh|Jeddah|Aramco', 'Senegal': 'Senegalese|Dakar', 'Serbia': 'Serbian|Belgrade', 'Sierra Leone': 'Freetown',
    'Singapore': 'Singaporean', 'Slovakia': 'Slovak|Bratislava', 'Slovenia': 'Slovenian', 'Somalia': 'Somali|Somalis|Mogadishu|Somaliland|al-Shabaab|Al-Shabaab',
    'South Africa': 'South African|Johannesburg|Pretoria|Cape Town|Durban', 'South Korea': 'South Korean|Seoul',
    'South Sudan': 'South Sudanese|Juba', 'Spain': 'Spanish (?:government|police|court)|Madrid|Barcelona', 'Sri Lanka': 'Sri Lankan|Colombo',
    'Sudan': 'Sudanese|Khartoum|Darfur|RSF', 'Sweden': 'Swedish|Stockholm', 'Switzerland': 'Swiss|Geneva|Zurich',
    'Syria': 'Syrian|Syrians|Damascus|Aleppo|Suwayda|Homs', 'Taiwan': 'Taiwanese|Taipei', 'Tanzania': 'Tanzanian|Dar es Salaam',
    'Thailand': 'Thai|Bangkok', 'Togo': 'Togolese', 'Tunisia': 'Tunisian|Tunis',
    'Turkey': 'T\u00fcrkiye|Turkish|Ankara|Istanbul|Erdogan|Erdo\u011fan', 'Uganda': 'Ugandan|Kampala',
    'Ukraine': 'Ukrainian|Ukrainians|Kyiv|Kiev|Kharkiv|Odesa|Donetsk|Zelensky|Zelenskyy|Crimea',
    'the United Arab Emirates': 'UAE|Emirati|Dubai|Abu Dhabi|Fujairah', 'Uruguay': 'Uruguayan|Montevideo', 'Uzbekistan': 'Uzbek|Tashkent',
    'Venezuela': 'Venezuelan|Venezuelans|Caracas|Maduro', 'Vietnam': 'Vietnamese|Hanoi',
    'Yemen': 'Yemeni|Yemenis|Sanaa|Sana\u2019a|Sana\'a|Houthi|Houthis|Taiz|Hodeidah|Aden',
    'Zambia': 'Zambian|Lusaka', 'Zimbabwe': 'Zimbabwean|Harare',
    'the Strait of Hormuz': 'Hormuz', 'the Red Sea': 'Bab al-Mandab|Bab el-Mandeb', 'the South China Sea': 'Scarborough Shoal',
}
_AMBIGUOUS = {'Chad', 'Jordan', 'Niger', 'Georgia (country)'}      # a first name, a river, a US state
_PLACE_RX = {}
for _name, _more in _WORLD.items():
    _own = [] if _name in _AMBIGUOUS else [re.escape(re.sub(r'^the ', '', _name))]
    if _name in ('Chad', 'Jordan', 'Niger'):
        _own = [r"(?:(?<=in )|(?<=to )|(?<=from )|(?<=near )|(?<=northern )|(?<=southern )|(?<=eastern )|(?<=western ))%s" % _name]
    _PLACE_RX[_name] = re.compile(r'\b(?:%s)\b' % '|'.join(_own + [_more]) if not _more.endswith('.') else _more)
# "New Mexico", "Mexico, Missouri" and "Lebanon, Tennessee" are in the US.
_US_NAMESAKE = re.compile(r"\bNew Mexico\b|\b[A-Z][a-z]+(?: [A-Z][a-z]+)?, (?:%s|D\.C\.)\b|\b(?:Little|Fort|Mount) [A-Z][a-z]+\b" % _STATES)
_AT = re.compile(r"\b(?:in|at|near|on|outside|across|off|inside|hits?|rocks?|strikes?|grips?)\s+(?:the |a |an |its |central |northern |southern |eastern |western |downtown |occupied )*$", re.I)


def text_of(article):
    title = str(article.get('title') or '')
    return title if len(title) >= 60 else (title + '. ' + str(article.get('description') or '')).strip('. ')


def countries_in(text):
    """[(where in the text, country)], in the order of the text."""
    masked = _US_NAMESAKE.sub(lambda m: '#' * len(m.group(0)), text)
    found = []
    for name, rx in _PLACE_RX.items():
        for m in rx.finditer(masked):
            found.append((m.start(), m.end(), name))
    return sorted(found)


_GEORGIA_ABROAD = re.compile(r'\b(?:Tbilisi|Georgian|Abkhazia|Ossetia|Saakashvili|Russian?|EU)\b')
# "at the Israeli embassy", "Chinese hackers": who, not where.
_WHO_NOT_WHERE = re.compile(r"(?:'s|\u2019s)?\s+(?:embassy|consulate|mission|ambassador|diplomats?|officials?|hackers?|immigrants?|migrants?|refugees?|"
                            r"students?|nationals?|citizens?|war|conflict|firm|company|group|embassies)\b", re.I)


def _placed(spots, text):
    """The places that a small word puts there: 'in Tel Aviv', 'hits Texas'."""
    return [s for s in spots if _AT.search(text[:s[0]]) and not _WHO_NOT_WHERE.match(text[s[1]:])]


_TOPICS = ('Gaza', 'Palestinian', 'Palestinians', 'Iran', 'Israel', 'Ukraine', 'Cuba', 'Venezuela', 'Lebanon')
# "Gaza protest", "pro-Palestinian rally", "Iran war protest": what it is about, not where.
_ABOUT = re.compile(r"\s+(?:war\s+)?(?:protests?|protesters|rally|rallies|demonstration|encampment|solidarity)\b", re.I)


def _far(text):
    """The countries that can say where the event is."""
    return [s for s in countries_in(text) if not re.search(r'\b(?:pro|anti)-$', text[:s[0]], re.I)
            and not (text[s[0]:s[1]] in _TOPICS and _ABOUT.match(text[s[1]:]) and not _AT.search(text[:s[0]]))]


def _ours(rx, text, far):
    """A US body in the text. "Brazil's Supreme Court" and "the Mexican Senate" are not."""
    return any(not any(0 <= m.start() - s[1] <= 3 for s in far) for m in rx.finditer(text))


def _us_spots(text):
    spots = [(m.start(), m.end()) for m in _US_PLACE.finditer(text)]
    if not _GEORGIA_ABROAD.search(text):
        spots += [(m.start(), m.end()) for m in re.finditer(r'\bGeorgia\b', text)]
    spots += [(m.start(), m.end()) for m in _US_NAMESAKE.finditer(text) if not re.match(r'(?:Little|Fort|Mount) ', m.group(0))]
    return sorted(set(spots))


def _sentence(text, start, end):
    left = max([text.rfind(c, 0, start) for c in '.\n!?'] + [-1]) + 1
    rights = [i for i in (text.find(c, end) for c in '\n!?') if i >= 0]
    stop = re.search(r'\.\s', text[end:])
    if stop:
        rights.append(end + stop.start())
    return left, min(rights) if rights else len(text)


def _read(text):
    """'us', 'abroad' or 'unknown' for one piece of text."""
    far, home = _far(text), _us_spots(text)
    if far and home:
        a, b = _placed(far, text), _placed(home, text) or [s for s in home if s[0] == 0]
        if a and not b:
            return 'abroad'
        if b and not a:
            return 'us'
        return 'unknown'
    if home:
        return 'us'
    names = list(_US_NAME.finditer(text))
    if not far:                                 # US forces or an embassy, and no place: it could be anywhere
        return 'us' if (names or _US_WHO.search(text)) and not _TOUCHES_US.search(text) else 'unknown'
    placed = _placed(far, text)
    if _ours(_US_POLITICS, text, far):               # a US argument about another country
        return 'unknown'
    if _TOUCHES_US.search(text):                # US forces, embassies or strikes, and another country
        return 'abroad'
    if not placed and [m for m in names if re.search(r'\b(?:in|across|within|throughout|(?:cyber)?attacks? on)\s+(?:the )?$', text[:m.start()])]:
        return 'us'
    if names or _ours(_US_WHO, text, far):
        return 'abroad' if placed and not _US_WHO.match(text) else 'unknown'
    return 'abroad'


def place_of(article, phrase=None):
    """Where the event is: 'us', 'abroad' or 'unknown'.

    phrase: the words that made the page count the story. The sentence that holds them is
    read first; the whole text is read only when that sentence names no place."""
    text = str(article.get('title') or '')
    if phrase and phrase.lower() not in text.lower():
        text = str(article.get('description') or '') or text
    if phrase:
        i = text.lower().find(phrase.lower())
        if i >= 0:
            a, b = _sentence(text, i, i + len(phrase))
            here = _read(text[a:b])
            if here != 'unknown' or countries_in(text[a:b]) or _us_spots(text[a:b]):
                return here
    return _read(text)


# ── RIPPLES ─────────────────────────────────────────────────────────────────
_KINDS = {
    'government': re.compile(r"\bcoup\b|no[- ]confidence|\bmartial law\b|\bsnap election|anti-?government|\bgovernment (?:falls|collapses?|toppled)|"
                             r"\b(?:riots?|rioters|protest(?:s|ers)?|rally|clashes)\b.{0,80}\b(?:government|govt|president|prime minister|Netanyahu)\b|"
                             r"\b(?:government|president|prime minister|Netanyahu)\b.{0,80}\b(?:riots?|rioters|protest(?:s|ers)?|clashes)\b|"
                             r"\bpro-Netanyahu\b.{0,80}\b(?:riots?|rally|protest)", re.I),
    'war': re.compile(r"\b(?:air ?)?strikes?\b|\bstruck\b|\battack(?:s|ed)?\b|\bmissiles?\b|\binva(?:des?|sion)\b|\bbombard|\bdrones?\b|\bceasefire (?:ends|collapses?|breaks)|"
                      r"\bat war\b|\bblockade\b", re.I),
    'nuclear': re.compile(r"\bnuclear (?:test|weapon|warhead|strike)|\bICBM\b|\bballistic missile", re.I),
    'sea': re.compile(r"\b(?:tankers?|ships?|vessels?|shipping|canal|strait)\b.{0,60}\b(?:attack|hit|hits|seize|seized|mines?|closed?|closes|halts?|fire|exploded?|blocked)|"
                      r"\b(?:attack|hits?|seizes?|closes?|blocks?|halts?)\b.{0,60}\b(?:tankers?|ships?|vessels?|shipping|canal|strait)\b", re.I),
    'oil': re.compile(r"\b(?:oil|crude|gas)\b.{0,50}\b(?:cut|cuts|halt|halts|embargo|output|exports?|soar|jumps?|surges?)\b|\bOPEC\b", re.I),
    'trade': re.compile(r"\btariffs?\b|\bexport (?:ban|limits?|controls?|curbs?)|\brare earths?\b|\btrade war\b", re.I),
    'migration': re.compile(r"\bmigrants?\b|\bborder (?:closed|closes|closure|crossings?)|\bcaravan|\brefugees?\b|\bexodus\b|\bmass migration\b", re.I),
}
REASONS_AS_OF = '2026-12-28'        # the page prints it; read the reasons again when a war or a government changes
# Which events in which country could change a US decision, and why. Plain words: a page prints them.
_WAR_ALLY = '%s is a US ally. An attack on it could bring in US forces.'
_BASE = 'US forces are based in %s. An attack there can hit Americans.'
LINKS = {
    'Israel': {'government': 'The US and Israel act together on Iran. A new government in Israel could change US decisions on the war with Iran.',
               'war': 'Israel is a close US ally. A wider war there could bring in US forces.'},
    'Iran': {'war': 'The US and Iran still attack each other. Each attack can pull the US deeper into the war.',
             'government': 'A change of power in Iran could change US decisions on the war.',
             'sea': 'The Strait of Hormuz is a main route for the world\u2019s oil. Trouble there can raise fuel prices in the US.',
             'nuclear': 'Iran\u2019s nuclear work is a main reason for the US conflict with Iran.'},
    'the Strait of Hormuz': {k: 'The strait is a main route for the world\u2019s oil. Trouble there can raise fuel prices in the US.' for k in ('sea', 'war', 'oil')},
    'the Red Sea': {k: 'Attacks here make trade ships take a longer route. That raises costs for US buyers.' for k in ('sea', 'war')},
    'Yemen': {'sea': 'Houthi attacks on ships raise trade costs, and the US Navy has fought to stop them.'},
    'Lebanon': {'war': 'Fighting between Israel and Hizballah can widen the war with Iran, and the US leads the talks to stop it.',
                'government': 'The US supports Lebanon\u2019s army. A fall of the government could stop the talks with Israel.'},
    'Iraq': {'war': 'Fighting in Iraq can bring in US forces.', 'oil': 'Iraq is a large oil producer. A cut there can raise fuel prices in the US.'},
    'Kuwait': {'war': _BASE % 'Kuwait', 'oil': 'Kuwait is a large oil producer. A cut there can raise fuel prices in the US.'},
    'Bahrain': {'war': _BASE % 'Bahrain'}, 'Qatar': {'war': _BASE % 'Qatar'}, 'the United Arab Emirates': {'war': _BASE % 'the UAE'},
    'Saudi Arabia': {k: 'Saudi Arabia is one of the largest oil exporters. An attack or a cut there can raise fuel prices in the US.' for k in ('war', 'oil', 'sea')},
    'Cuba': {'war': 'Cuba is 90 miles from Florida. Fighting there can bring in more US forces and make people flee to the US.',
             'government': 'Cuba is 90 miles from Florida. A fall of the government could make people flee to the US.',
             'migration': 'Cuba is 90 miles from Florida. People who flee often go to the US.'},
    'Venezuela': {k: 'Trouble in Venezuela can change US decisions on oil and on migration.' for k in ('government', 'war', 'oil', 'migration')},
    'Haiti': {k: 'A worse crisis in Haiti can make people flee to the US and bring calls for US help.' for k in ('government', 'migration')},
    'Mexico': {k: 'Mexico is one of the largest US trade partners and shares the southern border.' for k in ('government', 'war', 'trade', 'migration')},
    'Canada': {k: 'Canada is one of the largest US trade partners and shares the northern border.' for k in ('government', 'trade')},
    'Panama': {k: 'Many US goods pass the Panama Canal. A stop there delays US trade.' for k in ('sea', 'government')},
    'China': {'trade': 'China makes many goods and minerals that US factories need.',
              'war': 'A clash with China could bring in US forces and stop trade that the US depends on.'},
    'Taiwan': {k: 'A clash over Taiwan could bring in US forces and cut the supply of computer chips.' for k in ('war', 'sea')},
    'North Korea': {k: 'US forces are based in South Korea and Japan, in range of North Korea.' for k in ('war', 'nuclear')},
    'South Korea': {'war': _WAR_ALLY % 'South Korea', 'government': 'US forces are based in South Korea. A change of power could change that alliance.'},
    'Japan': {'war': _WAR_ALLY % 'Japan'}, 'Philippines': {'war': _WAR_ALLY % 'The Philippines', 'sea': _WAR_ALLY % 'The Philippines'},
    'Poland': {'war': _WAR_ALLY % 'Poland'}, 'Lithuania': {'war': _WAR_ALLY % 'Lithuania'}, 'Latvia': {'war': _WAR_ALLY % 'Latvia'},
    'Estonia': {'war': _WAR_ALLY % 'Estonia'}, 'Romania': {'war': _WAR_ALLY % 'Romania'},
    'Russia': {'nuclear': 'Russia and the US hold most of the world\u2019s nuclear weapons.',
               'government': 'A change of power in Russia could change US decisions on Ukraine.'},
}
_US_TOUCHED_WHY = 'Americans or US forces are in this event. That can change what the US does next.'

# Only the country's name is read with its capitals ("us" is a word too).
_US = r"(?-i:U\.S\.|US\b|United States\b|American\b|Washington\b|Trump\b|Pentagon\b)"
_USA = r"(?-i:U\.S\.|US\b|American\b)"
_OURS = (r"(?:embassy|consulate|base|troops|forces|soldiers?|sailors?|marines?|warship|destroyer|diplomats?|citizens?|"
         r"contractors?|Patriot)\b")
_STRIKE = r"(?:air ?strikes?|strikes?|attacks?|raids?)\b"
# The US in the event itself: its forces, its embassies, its strikes.
_TOUCHES_US = re.compile(r"\b%s\s+(?:[\w-]+\s+){0,2}?(?:%s|%s|drones?\b)"
                         r"|\b%s.{0,40}\b(?:%s|struck\b|bomb(?:s|ed)\b|attacked\b|raided\b)" % (_USA, _OURS, _STRIKE, _US, _STRIKE), re.I)
# A real effect: it happened. Each part names the US and an act.
_EFFECT = re.compile('|'.join([
    r"\b%s\s+(?:[\w-]+\s+){0,2}?%s\s+(?:\w+\s+)?(?:on|hits?|kills?|killed|in|at)\b" % (_USA, _STRIKE),
    r"\b%s(?:'s|\u2019s)?\s+(?:[\w-]+\s+){0,3}?(?:struck|bombed|bombs|strikes|attacks|attacked|raids|raided|invades|invaded)\b" % _US,
    r"\b%s\s+(?:launch(?:es|ed)?|orders?|ordered|carries out|carried out|defends?)\b.{0,60}\b(?:strikes?|attack|airstrikes?|raid)\b" % _US,
    r"\bTrump(?:'s|\u2019s) \w+ strikes?\b",
    r"\b%s\s.{0,60}\bmilitary strikes on\b" % _USA,
    r"\b(?:hit|hits|struck|strikes?|attack(?:s|ed)?|kill(?:s|ed)?|wound(?:s|ed)?)\b.{0,40}\b%s\s+(?:[\w-]+\s+){0,2}?%s" % (_USA, _OURS),
    r"\b%s\s+(?:[\w-]+\s+){0,2}?%s.{0,50}\b(?:attacked|hit|killed|wounded|injured|shelter|evacuat\w+|closes|closed)\b" % (_USA, _OURS),
    r"\bAmericans?\b.{0,40}\b(?:killed|wounded|kidnapped|detained|evacuated?|shelter)\b",
    r"\b(?:severs?|severed|cuts?|breaks?|broke|ends?)\b.{0,30}\b(?:ties|relations)\b.{0,30}\b%s" % _US,
    r"\b(?:expels?|expelled|orders?)\b.{0,20}\b%s\s+diplomats\b" % _USA,
    r"\b%s\s+(?:gas|gasoline|fuel) prices\b.{0,30}\b(?:jump|rise|rose|soar|climb|surge|spike)" % _USA,
]), re.I)
# Talk about what may come is not an effect.
_NOT_YET = re.compile(r"\b(?:may|might|could|would|if|unless|threatens?|(?<!long-)threatened|threats?|warns? (?:of|against|that)|warned (?:of|against)|against (?:military|a |any |more )|"
                      r"plans? to|planned|planning|considers?|weighs|ready to|prepares?|urges?|calls? for|no more|rules? out|vows?|anniversary|years? ago|review|report says|exercise|drill)\b", re.I)

_SOCIAL = re.compile(r'^(?:telegram|bluesky|reddit|social)\b', re.I)


def _source(article):
    s = article.get('source')
    return str((s.get('name') if isinstance(s, dict) else s) or '')


def is_social(article):
    return bool(_SOCIAL.match(_source(article))) or str(article.get('source_type') or '') in ('telegram', 'bluesky', 'reddit')


def outlet_of(article):
    """One name for each paper: the site of the link ('nytimes'), else the account."""
    link = str(article.get('link') or '')
    if is_social(article):
        return re.sub(r'^(?:telegram|bluesky|reddit)\W*', '', _source(article), flags=re.I).lower() or 'social'
    m = re.match(r'https?://(?:[\w-]+\.)*?([\w-]+)\.(?:com?\.\w\w|org\.\w\w|\w{2,})(?:[/:?]|$)', link)
    if m and 'google' not in m.group(1):
        return m.group(1).lower()
    return re.sub(r'^\w+/', '', _source(article)).lower() or 'unknown'


_LABEL = {'nytimes': 'The New York Times', 'thehill': 'The Hill', 'axios': 'Axios', 'washingtonpost': 'The Washington Post',
          'bbc': 'BBC', 'npr': 'NPR', 'cnn': 'CNN', 'theguardian': 'The Guardian', 'go': 'ABC News', 'abcnews': 'ABC News',
          'propublica': 'ProPublica', 'theatlantic': 'The Atlantic', 'cbsnews': 'CBS News', 'nbcnews': 'NBC News',
          'foxnews': 'Fox News', 'reuters': 'Reuters', 'apnews': 'AP', 'aljazeera': 'Al Jazeera', 'politico': 'Politico',
          'haaretz': 'Haaretz', 'timesofisrael': 'The Times of Israel', 'washingtonexaminer': 'Washington Examiner'}


def label_of(article):
    """The name that the page prints: 'The Hill', 'opb.org', 'Telegram @WarMonitors'."""
    if is_social(article):
        return _source(article)
    site = re.match(r'https?://(?:www\.)?([^/:?]+)', str(article.get('link') or ''))
    return _LABEL.get(outlet_of(article)) or (site.group(1) if site else _source(article))


def headline_of(article):
    """The headline alone. A post's first line; no emoji and no adverts under it."""
    for line in str(article.get('title') or '').split('\n'):
        line = re.sub(r'[\U0001F000-\U0001FAFF\u2600-\u27BF\uFE0F\u200D]+', '', line).strip(' \t:|-')
        if len(line) >= 20:
            return line[:220]
    return ''


def _event(article):
    """(country, kind, touches the US, real effect) or None."""
    head = headline_of(article)
    if not head or place_of({'title': head}) == 'us':
        return None
    spots = countries_in(head)
    if not spots:
        return None
    touched = bool(_TOUCHES_US.search(head) or re.search(r'\bAmericans?\b', head))
    effect = bool(_EFFECT.search(head)) and not _NOT_YET.search(head)
    # Where it happened, then the country that is named first. Not every country in the text.
    order = [s[2] for s in _placed(spots, head)] + [spots[0][2]]
    for name in dict.fromkeys(order):
        for kind, why in LINKS.get(name, {}).items():
            if _KINDS[kind].search(head):
                return name, kind, why, touched, effect
    if (touched and (_KINDS['war'].search(head) or effect)) or effect:
        return order[0], 'americans', _US_TOUCHED_WHY, True, effect
    return None


def ripples(articles):
    """The lines for the page, strongest first. One line for each country."""
    lines = {}
    for a in articles:
        try:
            ev = _event(a)
        except Exception:
            continue
        if not ev:
            continue
        name, kind, why, touched, effect = ev
        line = lines.setdefault(name, {'place': name, 'kinds': {}, 'outlets': set(), 'posts': set(), 'effect': set(), 'stories': []})
        line['kinds'][kind] = line['kinds'].get(kind, 0) + 1
        line.setdefault('whys', {})[kind] = why
        line['posts' if is_social(a) else 'outlets'].add(outlet_of(a))
        if effect and not is_social(a):
            line['effect'].add(outlet_of(a))
        line['stories'].append((effect, not is_social(a), kind, a))
    out = []
    for line in lines.values():
        kind = max(line['kinds'], key=lambda k: line['kinds'][k])
        best = max(line['stories'], key=lambda s: (s[0], s[1], s[2] == kind))   # the first of the best
        a = best[3]
        real = len(line['effect']) >= 2
        out.append({
            'place': line['place'], 'kind': best[2], 'why': line['whys'][best[2]],
            'headline': headline_of(a), 'link': str(a.get('link') or ''),
            'outlet': label_of(a), 'post': is_social(a),
            'outlets': len(line['outlets']), 'effect_outlets': len(line['effect']),
            'effect': real, 'stories': len(line['stories']),
        })
    out.sort(key=lambda r: (not r['effect'], -r['outlets'], -r['effect_outlets'], -r['stories']))
    return out[:MAX_LINES]


def points(lines):
    """What the lines add to the US score."""
    return min(POINTS_CAP, POINTS_EACH * sum(1 for r in lines if r['effect']))
