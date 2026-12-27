"""
direct_feeds_list.py -- Asifah Analytics, Western Hemisphere backend
v1.0.0 -- 27 December 2026

The free public feeds that direct_feeds.py reads when Google News refuses a search.

Each feed was opened on Dec 27 2026 and checked: it is the outlet's own address, it
had stories of the last few days, and the stories had links and dates. Left out:
sites that refuse automated reading, and sites that refuse this server (HTTP 403).

FEEDS
  name    the outlet's own name, as it is counted
  aka     other names for the same outlet, so that it never counts twice
  region  True: the outlet covers many countries, so its headline must name this one
  lang    the feed's language

COUNTRIES
  feeds   read in this order
  words   a story counts only when one of these is in it. Whole words; a * ends an open word.
  local   more words, for the country's own outlets only: names that mean something else abroad
  without phrases to look past, such as "South Sudan" for Sudan
"""

BACKEND = 'wha'

FEEDS = {
    'haitilibre': {'name': 'Haiti Libre', 'url': 'https://www.haitilibre.com/rss-flash-en.xml', 'lang': 'en',
        'aka': ('haitilibre.com', 'HaitiLibre', 'HaitiLibre.com', 'icihaiti.com', 'iciHaiti')},
    'nouvelliste': {'name': 'Le Nouvelliste', 'url': 'https://lenouvelliste.com/rss', 'lang': 'fr',
        'aka': ('lenouvelliste.com',)},
    'eltiempo': {'name': 'El Tiempo', 'url': 'https://www.eltiempo.com/rss/colombia.xml', 'lang': 'es',
        'aka': ('eltiempo.com', 'ELTIEMPO.COM', 'EL TIEMPO')},
    'colreports': {'name': 'Colombia Reports', 'url': 'https://colombiareports.com/feed/', 'lang': 'en',
        'aka': ('colombiareports.com', 'Colombia News | Colombia Reports')},
    'mercopress': {'name': 'MercoPress', 'url': 'https://en.mercopress.com/rss', 'lang': 'en', 'region': True,
        'aka': ('mercopress.com', 'en.mercopress.com')},
    'opinionbo': {'name': 'Opinión Bolivia', 'url': 'https://www.opinion.com.bo/rss', 'lang': 'es',
        'aka': ('opinion.com.bo', 'Opinión', 'Opinión Diario de circulación nacional')},
    'proceso': {'name': 'Proceso Digital', 'url': 'https://proceso.hn/feed/', 'lang': 'es',
        'aka': ('proceso.hn', 'Proceso Hn')},
    'tunota': {'name': 'TuNota', 'url': 'https://www.tunota.com/rss/honduras-hoy.xml', 'lang': 'es',
        'aka': ('tunota.com', 'Tunota.com')},
    'lapagina': {'name': 'Diario La Página', 'url': 'https://www.lapagina.com.sv/feed/', 'lang': 'es',
        'aka': ('lapagina.com.sv', 'La Página', 'Diario Digital La Página')},
    'colatino': {'name': 'Diario Co Latino', 'url': 'https://www.diariocolatino.com/feed/', 'lang': 'es',
        'aka': ('diariocolatino.com',)},
    'metropoles': {'name': 'Metrópoles', 'url': 'https://www.metropoles.com/feed', 'lang': 'pt',
        'aka': ('metropoles.com',)},
    'cartacapital': {'name': 'CartaCapital', 'url': 'https://www.cartacapital.com.br/feed/', 'lang': 'pt',
        'aka': ('cartacapital.com.br', 'Carta Capital')},
    'globalnews': {'name': 'Global News', 'url': 'https://globalnews.ca/politics/feed/', 'lang': 'en',
        'aka': ('globalnews.ca', 'Globalnews.ca')},
}

COUNTRIES = {
    'haiti': {
        'feeds': ['haitilibre', 'nouvelliste'],
        'words': ['haiti*', 'haïti*', 'port-au-prince', 'cap-haïtien', 'artibonite', 'pnh', 'gonaïves', 'viv ansanm',
                  'gang suppression force']},
    'colombia': {
        'feeds': ['eltiempo', 'colreports', 'mercopress'],
        'words': ['colombia*', 'bogotá', 'bogota', 'eln', 'farc', 'cauca', 'catatumbo', 'arauca', 'medellín', 'nariño',
                  'buenaventura', 'espriella', 'disidencias', 'clan del golfo'],
        'local': ['cali']},
    'bolivia': {
        'feeds': ['opinionbo', 'mercopress'],
        'words': ['bolivia*', 'evo morales', 'chapare', 'cochabamba', 'rodrigo paz', 'ypfb'],
        'local': ['la paz', 'santa cruz', 'el alto', 'arce', 'evo', 'cob', 'litio', 'presidente paz']},
    'honduras': {
        'feeds': ['proceso', 'tunota'],
        'words': ['honduras', 'hondure*', 'tegucigalpa', 'asfura', 'copeco', 'choluteca', 'comayagua', 'san pedro sula', 'la ceiba',
                  'islas del cisne']},
    'el_salvador': {
        'feeds': ['lapagina', 'colatino'],
        'words': ['salvador*', 'bukele', 'cecot', 'el salvador', 'nuevas ideas']},
    'brazil': {
        'feeds': ['metropoles', 'cartacapital', 'mercopress'],
        'words': ['brazil*', 'brasil*', 'brasília', 'lula', 'bolsonaro', 'stf', 'planalto', 'itamaraty', 'pcc', 'comando vermelho',
                  'amazônia', 'supremo tribunal federal', 'forças armadas']},
    'canada': {
        'feeds': ['globalnews'],
        'words': ['canada*', 'canadian*', 'ottawa', 'carney', 'alberta', 'quebec', 'québec', 'poilievre', 'ontario']},
    'panama': {
        'feeds': ['mercopress'],
        'words': ['panama*', 'panamen*', 'panamá', 'mulino', 'gatun']},
}
