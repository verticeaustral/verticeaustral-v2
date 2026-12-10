"""Configuración central de Vértice Austral. Todo lo que se puede querer cambiar está acá."""
import os

SITE_URL = os.getenv('VERTICE_SITE_URL', 'https://verticeaustral.pages.dev').rstrip('/')
CONTACT = 'joaquindestefano@gmail.com'

# --- Fuentes (se conservan las originales) -------------------------------------------------
RSS_FEEDS_ARG = {
    'Clarín': ['https://www.clarin.com/rss/lo-ultimo/', 'https://www.clarin.com/rss/politica/',
               'https://www.clarin.com/rss/economia/', 'https://www.clarin.com/rss/sociedad/'],
    'La Nación': ['https://www.lanacion.com.ar/arc/outboundfeeds/rss/'],
    'Infobae': ['https://www.infobae.com/arc/outboundfeeds/rss/'],
}
RSS_FEEDS_INTL = {
    'New York Times': ['https://rss.nytimes.com/services/xml/rss/nyt/HomePage.xml',
                       'https://rss.nytimes.com/services/xml/rss/nyt/World.xml',
                       'https://rss.nytimes.com/services/xml/rss/nyt/Politics.xml',
                       'https://rss.nytimes.com/services/xml/rss/nyt/Business.xml',
                       'https://rss.nytimes.com/services/xml/rss/nyt/Americas.xml'],
    'The Guardian': ['https://www.theguardian.com/world/rss', 'https://www.theguardian.com/politics/rss',
                     'https://www.theguardian.com/business/rss', 'https://www.theguardian.com/world/americas/rss'],
    'El País': ['https://feeds.elpais.com/mrss-s/pages/ep/site/elpais.com/portada',
                'https://feeds.elpais.com/mrss-s/pages/ep/site/elpais.com/section/internacional/portada',
                'https://feeds.elpais.com/mrss-s/pages/ep/site/elpais.com/section/america/portada'],
}
FEEDS = {'arg': RSS_FEEDS_ARG, 'intl': RSS_FEEDS_INTL}
NAMES = {'arg': 'Argentina', 'intl': 'Internacional'}

# Palabras que solo ayudan a ordenar candidatos (nunca definen el acontecimiento).
RANK_TERMS = {
    'arg': ['inflación', 'banco central', 'dólar', 'presupuesto', 'fmi', 'congreso', 'senado', 'diputados', 'reforma',
            'vaca muerta', 'ypf', 'energía', 'mercosur', 'cancillería', 'milei', 'gobierno', 'gabinete', 'corte suprema'],
    'intl': ['ucrania', 'ukraine', 'gaza', 'israel', 'iran', 'irán', 'china', 'taiwan', 'tariffs', 'aranceles', 'nato',
             'otan', 'trump', 'putin', 'venezuela', 'brasil', 'brazil', 'latin america', 'américa latina', 'russia', 'rusia'],
}

# --- Recopilación ---------------------------------------------------------------------------
WINDOW_HOURS = 24
MAX_FEED_BYTES = 2_000_000
POOL_TOP_RANKED = 12      # por medio
POOL_MOST_RECENT = 5      # por medio
SUMMARY_CHARS = 200       # extracto que se envía al modelo en la etapa 1 (y 300 guardados en la etapa 2)

# --- Modelos y tarifas (USD por millón de tokens, <=100K de prompt) -------------------------
# Verificado el 2026-12-10 en anthropic.com/claude-haiku-5-5 y en el PDF oficial de tarifas (vigente 2026-10-22).
PRICES = {
    'claude-haiku-5-5': (0.10, 0.50),
    'claude-sonnet-5-5': (2.00, 10.00),
}
PRICES_VERIFIED = '2026-12-10'
MODEL_SELECT = os.getenv('VERTICE_MODEL_SELECT', 'claude-haiku-5-5')   # etapa 1: elegir el hecho (barata)
MODEL_WRITE = os.getenv('VERTICE_MODEL_WRITE', 'claude-sonnet-5-5')    # etapa 2: redactar (calidad de prosa)
MAX_TOKENS_SELECT = 4000    # incluye el razonamiento interno del modelo; el gasto real es mucho menor
MAX_TOKENS_WRITE = 6000

# --- Límites de gasto -------------------------------------------------------------------------
BUDGET_TOTAL_USD = 10.00      # tope del proyecto incluyendo lo ya consumido
BUDGET_RESERVE_USD = 1.50     # colchón: se bloquea al llegar a TOTAL - RESERVA
MAX_CALLS_PER_RUN = 4         # 2 etapas x 2 informes
MAX_CALLS_PER_DAY = 8
MAX_INPUT_TOKENS_PER_CALL = 20_000   # tope de entrada (estimada); más allá se recorta el corpus o se bloquea

# --- Validación editorial ---------------------------------------------------------------------
WORDS_TARGET = 350        # objetivo editorial (no es causal de descarte)
WORDS_TRIM = 520          # por encima se compacta localmente (variables/limitaciones)
WORDS_ANOMALY = 1000      # por encima se considera salida anómala (crítico)
MAX_SOURCES = 4
MAX_PER_PORTAL = 2
KEEP_RAW_DAYS = 60
