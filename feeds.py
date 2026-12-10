"""Tareas deterministas (sin IA): descarga RSS, normalización, fechas, deduplicación y preselección."""
import calendar
import re
import unicodedata
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
from html import unescape
from urllib.parse import urlsplit
from urllib.request import Request, urlopen

import config

UA = f'VerticeAustral/3.0 (+{config.SITE_URL}; {config.CONTACT})'


def plain(value):
    return ' '.join(unescape(re.sub(r'<[^>]*>', ' ', str(value or ''))).split())


def norm(value):
    return ''.join(c for c in unicodedata.normalize('NFKD', str(value).casefold()) if not unicodedata.combining(c))


def safe_url(value):
    try:
        u = urlsplit(value)
        return u.scheme in ('https', 'http') and bool(u.hostname) and not u.username and not u.password
    except (ValueError, TypeError):
        return False


def entry_date(entry):
    for field in ('published_parsed', 'updated_parsed'):
        stamp = entry.get(field)
        if stamp:
            return datetime.fromtimestamp(calendar.timegm(stamp), tz=timezone.utc)
    return None


def fetch_bytes(url):
    with urlopen(Request(url, headers={'User-Agent': UA}), timeout=15) as r:
        data = r.read(config.MAX_FEED_BYTES + 1)
    if len(data) > config.MAX_FEED_BYTES:
        raise ValueError('Feed demasiado grande')
    return data


def read_feed(portal, url, now):
    import feedparser
    parsed = feedparser.parse(fetch_bytes(url))
    if parsed.bozo and not parsed.entries:
        raise ValueError('Feed no interpretable')
    out = []
    for e in parsed.entries:
        date, title, link = entry_date(e), plain(e.get('title')), e.get('link', '')
        if not date or not now - timedelta(hours=config.WINDOW_HOURS) <= date <= now + timedelta(minutes=10):
            continue
        if title and safe_url(link):
            out.append({'portal': portal, 'titulo': title, 'resumen': plain(e.get('summary'))[:300],
                        'link': link, 'fecha': date.isoformat()})
    return out


def collect(mode, now):
    """Devuelve (artículos únicos, diagnóstico por feed)."""
    jobs = [(p, u) for p, urls in config.FEEDS[mode].items() for u in urls]

    def fetch(job):
        p, u = job
        try:
            items = read_feed(p, u, now)
            return {'portal': p, 'url': u, 'ok': True, 'n': len(items)}, items
        except Exception as ex:   # un feed caído no debe frenar a los demás
            code = getattr(ex, 'code', None)
            return {'portal': p, 'url': u, 'ok': False, 'error': f'{type(ex).__name__}' + (f' HTTP {code}' if code else '')}, []

    health, articles = [], []
    with ThreadPoolExecutor(max_workers=8) as pool:
        for h, items in pool.map(fetch, jobs):
            health.append(h)
            articles.extend(items)
    seen_t, seen_l, unique = set(), set(), []
    for a in sorted(articles, key=lambda a: a['fecha'], reverse=True):
        kt, kl = (a['portal'], norm(a['titulo'])), a['link'].split('?')[0].rstrip('/')
        if kt in seen_t or kl in seen_l:
            continue
        seen_t.add(kt); seen_l.add(kl)
        unique.append(a)
    return unique, health


def candidate_pool(mode, articles):
    """Lista corta y equilibrada por medio. Las palabras clave ordenan, no definen el hecho."""
    pats = [re.compile(r'(?<!\w)' + re.escape(norm(t)) + r'(?!\w)') for t in config.RANK_TERMS[mode]]

    def rank(a):
        t, s = norm(a['titulo']), norm(a['resumen'])
        return (3 * sum(bool(p.search(t)) for p in pats) + sum(bool(p.search(s)) for p in pats), a['fecha'])

    chosen, seen = [], set()
    for portal in config.FEEDS[mode]:
        rows = sorted((a for a in articles if a['portal'] == portal), key=rank, reverse=True)
        recent = sorted(rows, key=lambda a: a['fecha'], reverse=True)[:config.POOL_MOST_RECENT]
        for a in rows[:config.POOL_TOP_RANKED] + recent:
            k = (portal, norm(a['titulo']))
            if k not in seen:
                seen.add(k); chosen.append(a)
    if len({a['portal'] for a in chosen}) < 2:
        return []
    return [dict(a, id=f'F{i}') for i, a in enumerate(chosen, 1)]
