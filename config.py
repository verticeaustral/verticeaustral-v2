RSS_FEEDS_ARG = {'Clarín': ['https://www.clarin.com/rss/lo-ultimo/',
            'https://www.clarin.com/rss/politica/',
            'https://www.clarin.com/rss/economia/',
            'https://www.clarin.com/rss/sociedad/'],
 'La Nación': ['https://www.lanacion.com.ar/arc/outboundfeeds/rss/'],
 'Infobae': ['https://www.infobae.com/feeds/rss/politica/',
             'https://www.infobae.com/feeds/rss/economia/',
             'https://www.infobae.com/feeds/rss/america/']}

RSS_FEEDS_INTL = {'New York Times': ['https://rss.nytimes.com/services/xml/rss/nyt/HomePage.xml',
                    'https://rss.nytimes.com/services/xml/rss/nyt/World.xml',
                    'https://rss.nytimes.com/services/xml/rss/nyt/Politics.xml',
                    'https://rss.nytimes.com/services/xml/rss/nyt/Business.xml',
                    'https://rss.nytimes.com/services/xml/rss/nyt/Americas.xml'],
 'The Guardian': ['https://www.theguardian.com/world/rss',
                  'https://www.theguardian.com/politics/rss',
                  'https://www.theguardian.com/business/rss',
                  'https://www.theguardian.com/world/americas/rss'],
 'El País': ['https://feeds.elpais.com/mrss-s/pages/ep/site/elpais.com/portada',
             'https://feeds.elpais.com/mrss-s/pages/ep/site/elpais.com/section/internacional/portada',
             'https://feeds.elpais.com/mrss-s/pages/ep/site/elpais.com/section/america/portada']}

FEEDS = {"arg": RSS_FEEDS_ARG, "intl": RSS_FEEDS_INTL}
TOPICS = {
 "arg": {
  "Política económica": ["inflación", "inflacion", "banco central", "tipo de cambio", "dólar", "dolar", "presupuesto", "fmi"],
  "Congreso y reformas": ["congreso", "senado", "diputados", "reforma laboral", "reforma tributaria", "ley de"],
  "Energía e inversiones": ["vaca muerta", "petróleo", "petroleo", "ypf", "gas natural", "litio", "energía"],
  "Relaciones exteriores": ["mercosur", "cancillería", "cancilleria", "acuerdo comercial", "embajador", "política exterior"],
  "Gobierno y agenda pública": ["milei", "casa rosada", "gobierno nacional", "gabinete"]
 },
 "intl": {
  "Guerra en Ucrania": ["ucrania", "ukraine", "kyiv", "kiev", "zelensky", "zelenski"],
  "Oriente Medio": ["gaza", "israel", "iran", "irán", "lebanon", "líbano", "middle east", "oriente medio"],
  "Estados Unidos y China": ["china", "beijing", "pekin", "pekín", "taiwan", "taiwán", "xi jinping"],
  "Comercio internacional": ["tariffs", "aranceles", "trade war", "guerra comercial", "trade deal", "acuerdo comercial"],
  "Europa y seguridad": ["nato", "otan", "european union", "unión europea", "european defence", "defensa europea"],
  "América Latina": ["latin america", "américa latina", "venezuela", "argentina", "brazil", "brasil", "mexico", "méxico"]
 }
}
