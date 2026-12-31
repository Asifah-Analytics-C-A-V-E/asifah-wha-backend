"""
us_ripples.py -- Asifah Analytics -- WHA backend, for the US stability page
v1.1.0 -- 30 December 2026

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
               before, and the log names it. When the story names no place at
               all, a paper from a country with no large press in English
               (fax.al) means a story from its own country.

2. RIPPLES FROM ABROAD. An event abroad gets a line when it could change what
   the US decides about war, troops, allies, oil, trade or migration. LINKS
   says which countries, which kinds of event, and why. A US embassy, a US
   base, US troops or US citizens under attack count in any country. The rest
   stays out: a rally in Yemen, a cabinet reshuffle in Malawi.

3. THE SCORE. A line alone adds nothing. It adds POINTS_EACH, up to POINTS_CAP
   in all, only when two news outlets report a real effect on the US: US forces
   strike or are hit, Americans are hurt or told to leave, ties are cut, or US
   fuel prices move. Threats, plans and warnings are not effects. Social posts
   are not outlets. A country gets a line only when a news outlet reports the
   event: in the first live scans, the lines with posts alone were claims.

It reads stories that the page has already fetched. No news search, no store.
"""

import re

__version__ = '1.1.0'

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
              'NYC|Lafayette Square|National Mall|Times Square|Little Havana|Little Haiti|Columbia University|Harvard|Yale|Princeton|Stanford|UCLA|MIT|Washington,? D\\.?C\\.?|Capitol Hill|U\\.?S\\.? Capitol|Silicon Valley|Bay Area|Midwest|East Coast|West Coast|Gulf Coast')
# Case matters here, so that the word "us" is never read as the country.
_US_PLACE = re.compile(r'\b(?:%s|%s)\b' % (_STATES, _US_CITIES))
_US_NAME = re.compile(r'\bU\.S\.(?:A\.)?|\bUSA?\b|\bUnited States\b|\bAmerica(?!n)\b|\bnationwide\b')
_US_WHO = re.compile(r"\b(?:Americans?|Trump|White House|Pentagon|Congress|Capitol|GOP|Republicans?|Democrats?|FBI|DOJ|DHS|FEMA|"
                     r"CISA|SCOTUS|Medicaid|National Guard|Border Patrol|Supreme Court|Justice Department|State Department)\b|\bICE\b")

_US_POLITICS = re.compile(r"\b(?:Congress|Senate|House (?:Democrats?|Republicans?)|Democrats?|Republicans?|GOP|Supreme Court|lawmakers|federal judge)\b")

# name -> its people, its cities, its other names. Names that are also US places or
# common first names (Georgia, Jordan, Chad) are read only with "in" or by their cities.
_WORLD = {
    'Afghanistan': 'Afghan|Afghans|Kabul|Kandahar|Taliban', 'Albania': 'Albanian|Albanians|Tirana|Kavaj[e\u00eb]|Durr[e\u00eb]s|Vlor[e\u00eb]|Shkod[e\u00eb]r|Edi Rama', 'Algeria': 'Algerian|Algiers',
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
    'India': 'Indian (?:army|police|government|troops|capital|court)|New Delhi|Delhi|Mumbai|Kashmir|Kolkata|Modi|'
             'Bengaluru|Bangalore|Chennai|Hyderabad|Ahmedabad|Pune|Lucknow|Srinagar|Amritsar|Guwahati|Telangana|Andhra|Karnataka|Kerala|Tamil Nadu|Maharashtra|'
             'Gujarat|Rajasthan|Punjab|Haryana|Uttar Pradesh|Madhya Pradesh|Bihar|West Bengal|Odisha|Assam|Manipur|Jharkhand|Chhattisgarh|Uttarakhand|Himachal|Lok Sabha|BJP',
    'Indonesia': 'Indonesian|Jakarta', 'Iran': 'Iranian|Iranians|Tehran|IRGC|Khamenei|Qeshm', 'Iraq': 'Iraqi|Iraqis|Baghdad|Erbil|Basra|Mosul',
    'Ireland': 'Irish|Dublin', 'Israel': 'Israeli|Israelis|Tel Aviv|Jerusalem|Haifa|Netanyahu|Eisenkot|IDF|Knesset',
    'Italy': 'Italian|Rome|Milan', 'Ivory Coast': 'Ivorian|Abidjan', 'Jamaica': 'Jamaican', 'Japan': 'Japanese|Tokyo|Okinawa',
    'Jordan': 'Jordanian|Amman', 'Kazakhstan': 'Kazakh|Astana', 'Kenya': 'Kenyan|Nairobi', 'Kosovo': 'Kosovar|Pristina',
    'Kuwait': 'Kuwaiti', 'Kyrgyzstan': 'Kyrgyz|Bishkek', 'Laos': 'Laotian', 'Latvia': 'Latvian|Riga',
    'Lebanon': 'Lebanese|Beirut|Hezbollah|Hizballah|Hizbullah|Tripoli, Lebanon', 'Liberia': 'Liberian|Monrovia', 'Libya': 'Libyan|Benghazi|Tripoli',
    'Lithuania': 'Lithuanian|Vilnius', 'Madagascar': 'Malagasy|Antananarivo', 'Malawi': 'Malawian|Malawians|Lilongwe|Mutharika',
    'Malaysia': 'Malaysian|Malaysians|Kuala Lumpur|U(?:MNO|mno)|Anwar Ibrahim', 'Mali': 'Malian|Bamako', 'Mauritania': 'Mauritanian',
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
    'Yemen': 'Yemeni|Yemenis|Sanaa|Sana\u2019a|Sana\'a|Houthi|Houthis|Taiz|Hodeidah|Aden|Marib|Mocha|(?:al-|Al-)?Makha',
    'Zambia': 'Zambian|Lusaka', 'Zimbabwe': 'Zimbabwean|Harare',
    'Angola': 'Angolan|Luanda', 'the Bahamas': 'Bahamian|Nassau, Bahamas', 'Barbados': 'Barbadian', 'Belize': 'Belizean',
    'Bhutan': 'Bhutanese|Thimphu', 'Brunei': 'Bruneian', 'Cape Verde': 'Cape Verdean', 'the Comoros': 'Comorian',
    'East Timor': 'Timor-Leste|Timorese|Dili', 'Eswatini': 'Swaziland|Mbabane', 'Fiji': 'Fijian|Suva', 'the Gambia': 'Gambian|Banjul',
    'Lesotho': 'Basotho|Maseru', 'Luxembourg': 'Luxembourger', 'the Maldives': 'Maldivian', 'Malta': 'Maltese|Valletta',
    'Mauritius': 'Mauritian', 'Montenegro': 'Montenegrin|Podgorica', 'Namibia': 'Namibian|Windhoek',
    'North Macedonia': 'Skopje', 'Papua New Guinea': 'Port Moresby', 'the Solomon Islands': 'Honiara', 'Suriname': 'Surinamese|Paramaribo',
    'Tajikistan': 'Tajik|Dushanbe', 'Tonga': 'Tongan', 'Trinidad and Tobago': 'Trinidadian|Port of Spain',
    'Turkmenistan': 'Turkmen|Ashgabat', 'Vanuatu': 'Port Vila',
    'the Strait of Hormuz': 'Hormuz', 'the Red Sea': 'Bab al-Mandab|Bab el-Mandeb', 'the South China Sea': 'Scarborough Shoal',
}
_AMBIGUOUS = {'Chad', 'Jordan', 'Niger', 'Malta', 'Fiji', 'Georgia (country)'}      # a first name, a river, a US town, a fraternity, a US state
_PLACE_RX = {}
for _name, _more in _WORLD.items():
    _own = [] if _name in _AMBIGUOUS else [re.escape(re.sub(r'^the ', '', _name))]
    if _name in _AMBIGUOUS and '(' not in _name:
        _own = [r"(?:(?<=in )|(?<=to )|(?<=from )|(?<=near )|(?<=northern )|(?<=southern )|(?<=eastern )|(?<=western ))%s" % _name]
    _PLACE_RX[_name] = re.compile(r'\b(?:%s)\b' % '|'.join(_own + [_more]) if not _more.endswith('.') else _more)
# "New Mexico", "Mexico, Missouri" and "Lebanon, Tennessee" are in the US. So is Angola, the Louisiana prison.
_US_NAMESAKE = re.compile(r"\bNew Mexico\b|\bAngola (?:[Pp]rison\w*|[Ii]nmates?|[Pp]enitentiary|[Rr]odeo|[Ww]arden|[Gg]uards?|[Ll]ockup)\b|(?<=\bat )Angola\b|\b[A-Z][a-z]+(?: [A-Z][a-z]+)?, (?:%s|D\.C\.)\b|\b(?:Little|Fort|Mount) [A-Z][a-z]+\b" % _STATES)
_AT = re.compile(r"(?:^\W*\w+\s+on|\b(?:(?:air ?)?strikes?|attacks?|raids?|assaults?|bombings?|shelling|blockade|embargo|fire|barrage)\s+on|\b(?:missiles?|drones?|jets|warplanes?|rockets?)\s+over|\b(?:in|at|near|outside|across|off|inside|hits?|rocks?|strikes?|grips?))\s+(?:the |a |an |its |central |northern |southern |eastern |western |south |north |east |west |downtown |occupied )*$", re.I)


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
                            r"students?|nationals?|citizens?|Americans?|expats?|exiles?|war|conflict|firm|company|group|embassies|desk|envoy|policy|sanctions|bill|visas?|deal)\b", re.I)


def _placed(spots, text):
    """The places that a small word puts there: 'in Tel Aviv', 'hits Texas'."""
    return [s for s in spots if _AT.search(text[:s[0]]) and not _WHO_NOT_WHERE.match(text[s[1]:])]


_TOPICS = ('Gaza', 'Palestinian', 'Palestinians', 'Iran', 'Israel', 'Ukraine', 'Cuba', 'Venezuela', 'Lebanon')
# "Gaza protest", "pro-Palestinian rally", "Iran war protest": what it is about, not where.
_ABOUT = re.compile(r"\s+(?:war\s+)?(?:protests?|protesters|rally|rallies|demonstration|encampment|solidarity)\b", re.I)


_MARCH = re.compile(r"\b(?:protest(?:s|ers|ing|ed)?|rall(?:y|ies|ied)|march(?:es|ed|ers)?|demonstrat\w+|vigils?|walk(?:s|ed)? out|walkouts?|picket\w*|gather(?:s|ed|ing)?|celebrat\w+)\b", re.I)
# "a march against Cuba strikes", "a vigil for Gaza": the topic. "against Israel's government": the place.
_TOPIC = re.compile(r"\b(?:against|over|about|after|for|amid|on|with|to end|oppos(?:e|es|ing)|protest(?:s|ing)?|demand(?:s|ing)?)\s+(?:an? |the |any |more |new |his |Trump(?:'s|\u2019s) |U\.?S\.? |war (?:on|with|in) )*$", re.I)
_ITS_RULERS = re.compile(r"(?:'s|\u2019s)?\s+(?:[\w-]+\s+){0,2}?(?:government|govt|president|regime|prime minister|cabinet|parliament)\b", re.I)


def _far(text):
    """The countries that can say where the event is."""
    march = _MARCH.search(text)
    return [s for s in countries_in(text) if not re.search(r'\b(?:pro|anti)-$', text[:s[0]], re.I)
            and not (march and _TOPIC.search(text[:s[0]]) and not _ITS_RULERS.match(text[s[1]:]) and not _MARCH.match(text[s[1]:].lstrip()))
            and not (text[s[0]:s[1]] in _TOPICS and _ABOUT.match(text[s[1]:]) and not _AT.search(text[:s[0]]))]


def _ours(rx, text, far):
    """A US body in the text. "Brazil's Supreme Court" and "the Mexican Senate" are not."""
    return any(not any(0 <= m.start() - s[1] <= 3 for s in far) for m in rx.finditer(text))


def _us_spots(text):
    spots = [(m.start(), m.end()) for m in _US_PLACE.finditer(text)]
    if not _GEORGIA_ABROAD.search(text):
        spots += [(m.start(), m.end()) for m in re.finditer(r'\bGeorgia\b', text)]
    # "in Washington" is the city. "Washington says" is the government.
    spots += [(m.start(), m.end()) for m in re.finditer(r"\bWashington\b(?!'s|\u2019s)", text)
              if re.search(r"\b(?:in|outside|near|across|around|through|downtown|to|on)\s+$", text[:m.start()])]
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
    if far and all(_WHO_NOT_WHERE.match(text[s[1]:]) for s in far) and not _TOUCHES_US.search(text) and (
            home or _ours(_US_WHO, text, far)):
        far = []                                # "Venezuelan migrants from Texas", "Chinese hackers hit the FBI"
    if far and home:
        a, b = _placed(far, text), _placed(home, text) or [s for s in home if s[0] == 0]
        if a and not b:
            return 'abroad'
        if b and not a:
            return 'us'
        if a and b:                             # "at a Chinese restaurant in Queens": the "in" says where
            says = [next((s[0] for s in spots if re.search(r'\b(?:in|outside|near)\s+(?:the |central |northern |southern |eastern |western |downtown )*$', text[:s[0]], re.I)), None)
                    for spots in (a, b)]
            if says != [None, None]:            # both do: the first one is where it happened
                return 'us' if says[0] is None or (says[1] is not None and says[1] < says[0]) else 'abroad'
        return 'unknown'
    if home:
        return 'us'
    names = list(_US_NAME.finditer(text))
    placed = _placed(far, text)
    if not placed and [m for m in names if re.search(r'\b(?:in|across|around|within|throughout|cyber ?attacks? on)\s+(?:the )?$', text[:m.start()], re.I)
                       and not re.match(r'\s+(?:\w+\s+)?' + _OURS, text[m.end():], re.I)]:
        return 'us'                             # "across the US", but not "in the US embassy"
    if not far:                                 # US forces or an embassy, and no place: it could be anywhere
        return 'us' if (names or _US_WHO.search(text)) and not _TOUCHES_US.search(text) else 'unknown'
    if _ours(_US_POLITICS, text, far):               # a US argument about another country
        return 'unknown'
    if _TOUCHES_US.search(text):                # US forces, embassies or strikes, and another country
        return 'abroad'
    if names or _ours(_US_WHO, text, far):
        return 'abroad' if placed and not _US_WHO.match(text) else 'unknown'
    return 'abroad'


# A paper's own country, from the end of its site's name. Not read:
#   - countries with a large press in English (.uk, .ca, .au). It covers US news daily, often with no
#     place in the headline: "Government shutdown enters third week". Those stories stay counted.
#   - .us, and endings that companies anywhere buy as a brand (.io, .tv, .me).
_ENGLISH_PRESS = 'uk|ca|au|nz|ie|in|il|za|sg|hk|ph|my|pk|bd|lk|np|ke|gh|ng|ug|tz|zm|zw|na|bw|jm|tt|bb|bs|gy|mt|jp|kr|tw|cn|ru|qa|ae'
_BRANDS = 'us|io|ai|tv|me|co|ly|fm|to|cc|gg|sh|ws|la|st|am|is|gl|im|ms|vc|ag|sc|bz|mu|nu|pw|tk|ml|ga|cf|gq|eu|pr|gu|vi|as|mp'
_HOME = re.compile(r'https?://[^/:?#]+\.(?!(?:%s|%s)(?:[/:?#]|$))[a-z]{2}(?:[/:?#]|$)' % (_ENGLISH_PRESS, _BRANDS), re.I)
# Things that only the US has, or that foreign papers mostly report from the US.
_US_THING = re.compile(r"\b(?:government shutdown|no kings|(?:mass|school|mall|church) shooting|midterms?|ivy league|federal (?:workers?|agents?|judges?|court))\b", re.I)
_LINK_NAME = re.compile(r'https?://(?:[\w-]+\.)*?([\w-]+)\.(?:(?:com?|org|net|gov|gob|ac)\.)?[a-z]{2}(?:[/:?#]|$)', re.I)

def _paper_abroad(article, text):
    """A foreign paper, and a headline with no country, US place or US body in it: a local story.
    For a post, it is the paper that the post links to. Short links (reut.rs, youtu.be) are no paper."""
    if is_social(article):
        names = [_LINK_NAME.match(m.group(0)) for m in _HOME.finditer(text)]
        home = any(n and len(n.group(1)) > 5 for n in names)
    else:
        home = _HOME.match(str(article.get('link') or ''))
    return bool(home and not countries_in(text) and not _names_us(text))


def _names_us(text):
    return bool(_us_spots(text) or _US_NAME.search(text) or _US_WHO.search(text) or _US_POLITICS.search(text) or _US_THING.search(text))


# A flag is two letters of its own alphabet: the country's code.
_FLAG = re.compile('[\U0001F1E6-\U0001F1FF]{2}')
_US_FLAGS = {'US', 'UM', 'PR', 'GU', 'VI', 'AS', 'MP'}


def _flags_abroad(article, text):
    """A post with the flags of other countries, and no US flag, place, name or body in it."""
    flags = {''.join(chr(ord(c) - 0x1F1E6 + 65) for c in f) for f in _FLAG.findall(text)}
    return bool(is_social(article) and flags and not flags & _US_FLAGS and not _names_us(text))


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
    here = _read(text)
    if here == 'unknown' and _paper_abroad(article, '%s. %s' % (article.get('title') or '', article.get('description') or '')):
        return 'abroad'                         # "Rama comments on protests in Kavaje", from a paper in Albania
    if here == 'unknown' and _flags_abroad(article, text):
        return 'abroad'                         # "(flags of Russia and Ukraine) emergency power outages in kiev city"
    return here


# ── WORDS THAT ARE NO ATTACK ────────────────────────────────────────────────
# Taken out before the headline is read for force, so that a real strike beside them still counts.
_NO_FORCE = re.compile(
    r"\bstruck (?:down|out|up|off|(?:an? |the )?(?:[\w-]+ )?(?:deals?|accords?|agreements?|bargain|balance|chord|tone|gold|oil|note)\b"
    r"|by (?:an? |the )?(?:[\w-]+ ){0,2}(?:storms?|blizzard|lightning|quake|earthquake|floods?|flooding|hurricane|typhoon|cyclone|tornado|heat\w*|cold|snow|avalanche|landslide|"
    r"tragedy|crisis|outbreak|illness|virus|bus|car|train|truck|tram|vehicle|boat|grief))\b"
    r"|\bstrikes? (?:an? |the )?(?:[\w-]+ )?(?:deals?|accords?|agreements?|bargain|balance|chord|tone|(?:gold|oil)(?! (?:plants?|facilit\w+|fields?|sites?|terminals?|refiner\w+|tankers?|depots?|ports?|hubs?|infrastructure))|note|price|zone|rate)\b"
    r"|\b(?:storms?|blizzard|lightning|quakes?|earthquakes?|hurricane|typhoon|cyclone|tornado|disaster|tragedy|avalanche) (?:strikes?|struck|hits?)\b"
    r"|\b(?:workers?|unions?|union-led|nurses?|teachers?|doctors?|pilots?|drivers?|rail\w*|dock\w*|port|bus|transit|transport|airlines?|airport|metro|farmers?|miners?|crews?|staff|cleaners|"
    r"hunger|general|labou?r|national|nationwide|\d+-(?:day|hour)|wildcat|sympathy|pay|student)(?: go(?:es)? on| begin| end| call| stage| launch)? strikes?\b"
    r"|\b(?:on|go(?:es)? on|went on|end(?:s|ed)?|call(?:s|ed)? off|call(?:s|ed)? an?) strike\b(?! (?:on|against|in|targets?))"
    r"|\bstrikes? (?:over (?:pay|wages|pensions?|conditions|jobs)|action|vote|ballot|shuts?|grounds?|disrupts?|halts?|enters?|by (?:workers|union|nurses|teachers|pilots|drivers))\b"
    r"|\b(?:heart|panic|asthma|shark|bear|dog|crocodile|tiger|elephant|wolf|bee|cyber|knife|acid|verbal|personal|bird|animal) attacks?\b|\battack (?:ads?|lines?|dogs?|plan critics)\b"
    r"|\battacks? (?:on |the |his |her |its )*(?:press|media|critics?|rivals?|opponents?|policy|record|judges?|judiciary|character)\b"
    r"|\b(?:drone|laser) (?:light )?shows?\b|\binvasion of privacy\b|\btitle raid\b", re.I)
# Crime and accidents are not war.
_CRIME = re.compile(r"\b(?:knife|knives|stabb\w+|gunman|shooter|car[- ]ramming|arson|robbery|suspect|teen(?:ager)?|school|nightclub|mall|Christmas market)\b", re.I)


def _plain(head):
    return ' '.join(_NO_FORCE.sub(' ', head).split())


# ── RIPPLES ─────────────────────────────────────────────────────────────────
_KINDS = {
    'government': re.compile(r"\bcoup\b|no[- ]confidence|\bmartial law\b|\bsnap election|anti-?government|\bgovernment (?:falls|collapses?|toppled)|"
                             r"\b(?:riots?|rioters|protest(?:s|ers)?|rally|clashes)\b.{0,80}\b(?:government|govt|president|prime minister|Netanyahu)\b|"
                             r"\b(?:government|president|prime minister|Netanyahu)\b.{0,80}\b(?:riots?|rioters|protest(?:s|ers)?|clashes)\b|"
                             r"\bpro-Netanyahu\b.{0,80}\b(?:riots?|rally|protest)", re.I),
    'war': re.compile(r"\b(?:air ?)?strikes?\b|\bstruck\b|\battack(?:s|ed)?\b|\binva(?:des?|ded|sion)\b|\bbombard|"
                      r"\b(?:missiles?|drones?|rockets?|jets|warplanes)\b.{0,50}\b(?:hits?|struck|fired?|fires|launch(?:es|ed)?|kill(?:s|ed)?|down(?:s|ed)|shot down|barrage|targets?|intercept\w*|injur\w+|wound\w*|crash\w*|explod\w+|violat\w+|bomb(?:s|ed)?|land(?:s|ed)?)\b|"
                      r"\b(?:fires?|fired|launch(?:es|ed)?|downs?|downed|shoots? down|shot down|intercepts?|intercepted|barrage of)\b.{0,40}\b(?:missiles?|drones?|rockets?)\b|\bceasefire (?:ends|collapses?|breaks)|"
                      r"\bat war\b|\bblockade\b", re.I),
    'nuclear': re.compile(r"\bnuclear (?:test|weapon|warhead|strike)|\bICBM\b|\bballistic missile", re.I),
    'sea': re.compile(r"\b(?:tankers?|ships?|vessels?|shipping|canal|strait)\b.{0,60}\b(?:attack|hit|hits|seize|seized|mines?|closed?|closes|halts?|fire|exploded?|blocked)|"
                      r"\b(?:attack|hits?|seizes?|closes?|blocks?|halts?)\b.{0,60}\b(?:tankers?|ships?|vessels?|shipping|canal|strait)\b", re.I),
    'oil': re.compile(r"\b(?:oil|crude|gas)\b.{0,50}\b(?:cut|cuts|halt|halts|embargo|output|exports?|soar|jumps?|surges?)\b|\bOPEC\b", re.I),
    'trade': re.compile(r"\btariffs?\b|\bexport (?:ban|limits?|controls?|curbs?)|\brare earths?\b|\btrade war\b", re.I),
    'migration': re.compile(r"\bmigrants?\b|\bborder (?:closed|closes|closure|crossings?)|\bcaravan|\brefugees?\b|\bexodus\b|\bmass migration\b", re.I),
}
# An ally's line needs an attack by another state, or heavy weapons. A crime there is not a ripple.
_ALLIES = {'South Korea', 'Japan', 'Philippines', 'Poland', 'Lithuania', 'Latvia', 'Estonia', 'Romania'}
_HEAVY = re.compile(r"\b(?:missiles?|drones?|rockets?|air ?strikes?|warplanes?|warships?|invasion|invades?|blockade|troops)\b", re.I)
# "Israeli airstrikes on Beirut", "a Saudi airstrike in Yemen": this country attacks. Its reason speaks of an attack on it.
_HOSTS = _ALLIES | {'Israel', 'Saudi Arabia', 'Kuwait', 'Bahrain', 'Qatar', 'the United Arab Emirates', 'Jordan', 'Iraq'}
_ATTACKS = re.compile(r"(?:'s|\u2019s)?\s+(?:[\w-]+\s+)?(?:(?:air ?)?strikes?|airstrikes?|air ?force|shelling|bombardment|bombing|raids?|warplanes?|jets|drones?|missiles?|fire|army|forces|military|troops|navy)\b", re.I)
_BLOW = re.compile(r"(?:'s|\u2019s)?\s+(?:[\w-]+\s+)?(?:(?:air ?)?strikes?|shelling|bombardment|bombing|raids?|missiles?|drones?|rockets?)\b", re.I)
# "Saudi forces shoot down drones", "Japanese troops hurt": this country is the one under attack.
_DEFENDS = re.compile(r"\b(?:shoots? down|shot down|downs|downed|intercept\w*|repels?|defends?|under attack|(?:troops|forces|soldiers|army) (?:hurt|killed|wounded|hit|injured|attacked))\b", re.I)
# "attack on Cuba", "strikes hit Beirut": the target, wherever the speaker is.
_TARGET = re.compile(r"\b(?:(?:air ?)?strikes?|attacks?|raids?|assault|invasion|war)\s+(?:on|against|of)\s+(?:the |central |northern |southern |eastern |western |south |north )*$", re.I)
# "Iraqi army strikes ISIS", "Israeli settlers attack a village": this country acts, and is not under attack.
_DOES = re.compile(r"(?:'s|\u2019s)?\s+(?:army|forces|military|troops|navy|air ?force|settlers?|police|jets|warplanes?)\s+(?:strikes?|struck|attack(?:s|ed)?|hits?|bomb(?:s|ed)?|raid(?:s|ed)?|storm(?:s|ed)?|kill(?:s|ed)?)\b", re.I)
# One headline can tell of two events: "Protests in Beirut intensify and Israeli strikes kill 3 in Gaza".
_CLAUSE = re.compile(r"[;:|]\s|\s[\u2013\u2014-]\s|,\s(?:and|as|while|after|but)\s|\s(?:and|while)\s(?=(?:the\s)?[A-Z])")
# Old attacks told as background are no event: "drones that were used to attack US forces".
_BACKGROUND = re.compile(r"\bused to (?:attack|strike|hit|target|kill)\b", re.I)
# China practises an attack on Taiwan. Drills elsewhere are routine.
_TAIWAN_DRILL = re.compile(r"\b(?:live[- ]fire|encircl\w+|war ?games|blockade (?:drills?|exercises?)|(?:military|naval|air|large[- ]scale|major|huge|new|surprise|joint) (?:drills?|exercises?)|drills? (?:around|near|off|encircl\w+))\b", re.I)
REASONS_AS_OF = '2026-12-28'        # the page prints it; read the reasons again when a war or a government changes
# Which events in which country could change a US decision, and why. Plain words: a page prints them.
_WAR_ALLY = '%s is a US ally. An attack on it could bring in US forces.'
_BASE = 'US forces are based in %s. An attack there can hit Americans.'
LINKS = {
    'Israel': {'government': 'The US and Israel act together on Iran. A new government in Israel could change US decisions on the war with Iran.',
               'war': 'Israel is a close US ally. A wider war there could bring in US forces.'},
    'Iran': {'war': 'New attacks between the US and Iran can pull US forces deeper into a war.',
             'government': 'A change of power in Iran could change US decisions on the war.',
             'sea': 'The Strait of Hormuz is a main route for the world\u2019s oil. Trouble there can raise fuel prices in the US.',
             'nuclear': 'Iran\u2019s nuclear work is a main reason for the US conflict with Iran.'},
    'the Strait of Hormuz': {k: 'The strait is a main route for the world\u2019s oil. Trouble there can raise fuel prices in the US.' for k in ('sea', 'war', 'oil')},
    'the Red Sea': {k: 'Attacks here make trade ships take a longer route. That raises costs for US buyers.' for k in ('sea', 'war')},
    'Yemen': {'sea': 'Houthi attacks on ships raise trade costs, and the US Navy has fought to stop them.'},
    'Lebanon': {'war': 'Fighting between Israel and Hizballah can widen the war with Iran. The US mediates the talks between Israel and Lebanon.',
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
    'Honduras': {'migration': 'More people who leave Honduras for the US can change US border decisions.'},
    'Guatemala': {'migration': 'More people who leave Guatemala for the US can change US border decisions.'},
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
    r"\b%s\s+(?:warships?|warplanes?|jets|bombers?|drones?|missiles?|forces|troops|marines?)\s+(?:strikes?|struck|hits?|bomb(?:s|ed)?|attack(?:s|ed)?|raid(?:s|ed)?|sink|sank|seized?|kill(?:s|ed)?)\b" % _USA,
    r"\b%s\s.{0,60}\bmilitary strikes on\b" % _USA,
    r"\b(?:hit|hits|struck|strikes?|attack(?:s|ed)?|kill(?:s|ed)?|wound(?:s|ed)?)\b.{0,40}\b%s\s+(?:[\w-]+\s+){0,2}?%s" % (_USA, _OURS),
    r"\b%s\s+(?:[\w-]+\s+){0,2}?%s.{0,50}\b(?:attacked|hit|hurt|killed|wounded|injured|shelter|evacuat\w+|closes|closed)\b" % (_USA, _OURS),
    r"\b(?:kills?|killed|wounds?|wounded|injures?|injured|kidnaps?|kidnapped|abducts?|abducted|shoots?|shot|detains?|detained|hurts?)\s+(?:(?!and\b)[\w-]+\s+){0,3}?(?:(?-i:Americans?)\b|%s\s+(?:citizens?|nationals?|tourists?|missionar\w+|students?|aid workers?)\b)" % _USA,
    r"\bAmericans?\b.{0,40}\b(?:killed|wounded|kidnapped|detained|evacuated?|shelter)\b",
    r"\b(?:severs?|severed|cuts?|breaks?|broke|ends?)\b.{0,30}\b(?:ties|relations)\b.{0,30}\b%s" % _US,
    r"\b(?:expels?|expelled|orders?)\b.{0,20}\b%s\s+diplomats\b" % _USA,
    r"\b%s\s+(?:gas|gasoline|fuel) prices\b.{0,30}\b(?:jump|rise|rose|soar|climb|surge|spike)" % _USA,
]), re.I)
# Talk about what may come is not an effect.
_NOT_YET = re.compile(r"\b(?:may|might|could|would|if|unless|threatens?|(?<!long-)threatened|threats?|warns? (?:of|against|that)|warned (?:of|against)|against (?:military|a |any |more )|"
                      r"plans? to|planned|planning|considers?|weighs|ready to|prepares?|urges?|calls? for|no more|rules? out|vows?|den(?:y|ies|ied|ial)|refutes?|disputes?|dismiss(?:es|ed)?|false(?:ly)?|unconfirmed|unproven|rumou?rs?|alleged|calls? off|called off|cancel\w*|averted|(?:Americans?|citizens?|detainees?|hostages?|prisoners?)\b.{0,60}\b(?:released|freed)|(?:releases?|released|frees|freed)\b.{0,40}\b(?:Americans?|detainees?|hostages?|prisoners?)|anniversary|years? ago|review|report says|exercise|drill)\b", re.I)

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


# A newsletter's list of links ("Top Links 1330 China building its dominance ... Pricey London") names many
# subjects. It is no headline for one of them.
_LINK_LIST = re.compile(r"^\W*(?:(?:top|best|daily|weekly|weekend|morning|evening|today's|this week's|monday|tuesday|wednesday|thursday|friday|saturday|sunday|\w+day's)\s+)?(?:links|link ?list|linkfest|reading list|must[- ]reads|reads)\b"
                        r"(?:\s*(?:[:#\u2013\u2014|-]|\d|for\b|of the (?:day|week)\b|$))|^\W*(?:what (?:we're|we\u2019re|i'm|i\u2019m) reading|(?:daily|weekly|morning|evening) (?:round-?up|digest)\b)", re.I)


# "On today's Lawfare Daily two experts discuss China": an outlet presents its own show. Nothing happened.
# Narrow on purpose: a report that is lost is worse than a notice that shows. It needs the name of a show or
# the word podcast or episode, AND a word of talk, or a label ("New podcast:"). A title with an act or a
# statement in it always stays a report.
_TALK = r"\b(?:discuss(?:es)?|talks? (?:about|to|with)|we (?:ask|talk|look|discuss|explain)|explains?|explained|unpacks?|joins? (?:us|me))\b"
_SHOW = re.compile(r"^\W*(?:[Oo]n|[Ii]n) (?:today's|tonight's|this week's|the (?:latest|newest)|our (?:latest|newest)|a new) (?:(?:[A-Z][\w'-]* ){1,3}(?:Daily|Podcast|Show|Live|Hour)|(?:[\w'-]+ )?(?:podcast|episode))\b.*?" + _TALK +
                   r"|^\W*(?:(?:[Nn]ew |NEW )?(?:[Pp]odcast|PODCAST|[Ee]pisode|EPISODE)\s*[:|]|(?:[Ll]isten|LISTEN)(?: now| NOW)?\s*:.*(?:\bexplained\b|\b(?:podcast|episode)\b))"
                   r"|\bjoins (?:us|me) to (?:discuss|talk about|explain)\b", re.S)
_ACT = re.compile(r"\b(?:hits?|strikes?|struck|kill\w*|fir(?:e|es|ed|ing)|attack\w*|bomb\w*|raid\w*|shell(?:s|ed|ing)|shoot\w*|shot|sinks?|sank|seiz\w+|invad\w+|launch\w*|down(?:s|ed)|explo\w+|blasts?|clash\w*|dead|die[sd]?|deaths?|wound\w*|injur\w+|"
                  r"arrest\w*|bans?|banned|blocks?|blocked|impos\w+|halts?|halted|cuts?|closes?|closed|deploy\w*|sends?|sent|moves?|cross(?:es|ed)|resign\w*|sign(?:s|ed)|agree[sd]?|reject\w*|"
                  r"says?|said|warn\w*|threaten\w*|vow\w*|order(?:s|ed)|announce\w*|declare\w*|demand\w*|confirm\w*|report(?:s|ed)|breaking|urgent)\b", re.I)


def is_link_list(article):
    """True for a text that is no report: a list of links on many subjects, or an outlet that presents its own show."""
    title = str(article.get('title') or '').replace('\u2019', "'")
    return bool(_LINK_LIST.search(title) or (_SHOW.search(title) and not _ACT.search(title)))


def _event(article):
    """(country, kind, touches the US, real effect) or None."""
    whole = headline_of(article)
    head = _plain(whole)
    if not head or place_of({'title': whole}) == 'us':
        return None
    spots = countries_in(head)
    if not spots:
        return None
    touched = bool(_TOUCHES_US.search(head) or re.search(r'\bAmericans?\b', head))
    effect = bool(_EFFECT.search(head)) and not _NOT_YET.search(head)
    # Where it happened, then the country that is named first. Not every country in the text.
    if _BACKGROUND.search(head):
        return None
    placed = [s[2] for s in _placed(spots, head) if not _BLOW.match(head[s[1]:])]    # not "in a Saudi airstrike"
    attacks = set() if _DEFENDS.search(head) else {s[2] for s in spots if _ATTACKS.match(head[s[1]:])} - set(placed)
    order = placed + [spots[0][2]]
    if spots[0][2] in attacks:                  # "Israeli jets bomb Tyre, Lebanon"
        order += [s[2] for s in spots]
    targets = [s[2] for s in spots if _TARGET.search(head[:s[0]])]
    does = {s[2] for s in spots if _DOES.match(head[s[1]:])}
    order = targets + order
    parts = []
    side = re.search(r"\sas\s(?=(?:the\s)?[A-Z])", head)       # "... as strikes kill nine in Syria" has a place of its own
    if side and not _placed(countries_in(head[side.end():]), head[side.end():]):
        side = None
    for c in _CLAUSE.split(head[:side.start()] + ' | ' + head[side.end():] if side else head):
        if parts and len(parts[-1].split()) < 3:        # "Kuwait and Bahrain close airspace", "Iran: strikes hit Tehran"
            parts[-1] += ' and ' + c
        else:
            parts.append(c)
    several = len({s[2] for s in spots}) > 1
    if {'China', 'Taiwan'} <= {s[2] for s in spots} and _TAIWAN_DRILL.search(head) and not re.search(r'\b(?:ends?|ended|halts?|concludes?|cancels?|over)\b', head, re.I):
        return 'Taiwan', 'war', LINKS['Taiwan']['war'], touched, effect
    for name in dict.fromkeys(order):
        mine = [c for c in parts if any(s[2] == name for s in countries_in(c))] if several else [head]
        for kind, why in LINKS.get(name, {}).items():
            if kind != 'government' and name in _HOSTS and name in attacks and len({s[2] for s in spots}) > 1:
                continue
            if kind == 'war' and ((targets and name not in targets) or (name in does and name in _HOSTS)):
                continue
            if name == 'Russia' and kind == 'nuclear' and not re.search(r'\bnuclear\b', head, re.I):
                continue                        # a ballistic missile used in Ukraine is no nuclear news
            if any(_KINDS[kind].search(c) for c in mine) and (kind != 'war' or not _CRIME.search(head)) and (
                    kind != 'war' or name not in _ALLIES or _HEAVY.search(head) or len({s[2] for s in spots}) > 1):
                return name, kind, why, touched, effect
    if (touched and (_KINDS['war'].search(head) or effect)) or effect:
        return order[0], 'americans', _US_TOUCHED_WHY, True, effect
    return None


def live_iran(state, now=None):
    """What the Iran tracker says now ("No US-Iran ceasefire holds..."), or '' when it is over three days old.
    So a typed reason never disagrees with the live state (us_iran_state.py, Middle East server)."""
    from datetime import datetime, timedelta, timezone
    try:
        read_at = datetime.fromisoformat(str(state['ts']).replace('Z', '+00:00'))
        said = str(state.get('headline') or '').strip()
        fresh = (now or datetime.now(timezone.utc)) - read_at <= timedelta(days=3)
        return said if fresh and state.get('state') not in (None, '', 'unread') else ''
    except Exception:
        return ''


def _why(why, place, iran_says, iran_holds):
    if iran_holds:                              # a ceasefire: no typed "war with Iran"
        why = why.replace('the war with Iran', 'Iran')
    return '%s %s' % (iran_says, why) if place == 'Iran' and iran_says else why


def ripples(articles, iran_state=None):
    """The lines for the page, strongest first. One line for each country."""
    iran_says = live_iran(iran_state or {})
    iran_holds = bool(iran_says) and (iran_state or {}).get('state') == 'ceasefire'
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
        line['stories'].append((not is_link_list(a), not is_social(a), effect, not _NOT_YET.search(headline_of(a)), kind, a))
    out = []
    for line in lines.values():
        if not line['outlets']:                 # posts alone make no line: they carry claims and slogans
            continue
        kind = max(line['kinds'], key=lambda k: line['kinds'][k])
        best = max(line['stories'], key=lambda s: (s[0], s[1], s[2], s[3], s[4] == kind))   # the first of the best
        if not best[0]:                         # a newsletter's list of links is all there is
            continue
        a = best[5]
        real = len(line['effect']) >= 2
        out.append({
            'place': line['place'], 'kind': best[4],
            'why': _why(line['whys'][best[4]], line['place'], iran_says, iran_holds),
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
