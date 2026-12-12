"""Genera el sitio estático (HTML + sitemap + robots). Sin backend ni llamadas a la API desde el navegador."""
import json
from datetime import datetime
from html import escape
from pathlib import Path
from urllib.parse import quote

import config
import store

ROOT = Path(__file__).resolve().parent
PUBLIC = ROOT / 'public'
DATA = store.DATA
NAMES = config.NAMES
EMAIL = config.CONTACT


def e(x): return escape(str(x), quote=True)
def mail(subject): return 'mailto:' + EMAIL + '?subject=' + quote(subject)
def date_display(s): return datetime.strptime(s, '%Y-%m-%d').strftime('%d/%m/%Y')
def is_event(r): return not r.get('legacy')


def page_url(path):
    route = '' if path == 'index.html' else path.removesuffix('.html')
    return f'{config.SITE_URL}/{route}'


def layout(title, content, prefix='', description='Observatorio independiente de inteligencia mediática y agenda pública.',
           path='index.html', kind='website', jsonld=None):
    url = page_url(path)
    verification = ''
    if path == 'index.html':
        verification = '<meta name="google-site-verification" content="VnD5B7ooQACDedr4dNR4iAdRyaJcFRAEhxHCvAS8blU">'
    ld = ''
    if jsonld:
        safe = json.dumps(jsonld, ensure_ascii=False).replace('<', '\\u003c')
        ld = f'<script type="application/ld+json">{safe}</script>'
    return f'''<!doctype html>
<html lang="es-AR"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>{e(title)}</title><meta name="description" content="{e(description)}"><link rel="canonical" href="{e(url)}"><meta property="og:type" content="{kind}"><meta property="og:site_name" content="Vértice Austral"><meta property="og:locale" content="es_AR"><meta property="og:title" content="{e(title)}"><meta property="og:description" content="{e(description)}"><meta property="og:url" content="{e(url)}"><meta name="twitter:card" content="summary"><meta name="theme-color" content="#20201e"><link rel="icon" href="{prefix}assets/favicon.svg" type="image/svg+xml"><link rel="stylesheet" href="{prefix}assets/style.css"><link rel="stylesheet" href="{prefix}assets/editorial-21.css"><script defer src="{prefix}assets/site.js"></script>{verification}{ld}</head>
<body><a class="skip" href="#contenido">Ir al contenido</a><header class="wrap"><div class="topline"><span>OBSERVATORIO INDEPENDIENTE</span><span>BUENOS AIRES · ARGENTINA</span></div><a class="masthead" href="{prefix}index.html"><span class="brand"><span class="diamond">◈</span> Vértice Austral</span><span class="tagline">Comparación de coberturas periodísticas</span></a><nav aria-label="Navegación"><a href="{prefix}index.html">Portada</a><a href="{prefix}index.html#arg">Argentina</a><a href="{prefix}index.html#intl">Internacional</a><a href="{prefix}archivo.html">Archivo</a><a href="{prefix}metodologia.html">Metodología</a><a href="{prefix}servicios.html">Servicios</a><a class="nav-contact" href="{mail('Consulta — Vértice Austral')}">Contacto ↗</a></nav></header><main id="contenido" class="wrap">{content}</main><footer class="wrap"><div><strong>◈ Vértice Austral</strong><p>Proyecto independiente dirigido por Joaquín Destéfano.</p></div><div><a href="{prefix}metodologia.html">Metodología y correcciones</a><br><a href="mailto:{EMAIL}">{EMAIL}</a></div></footer></body></html>'''


def write(name, text):
    p = PUBLIC / name
    p.parent.mkdir(parents=True, exist_ok=True)
    tmp = p.with_suffix(p.suffix + '.tmp')
    tmp.write_text(text, encoding='utf-8')
    tmp.replace(p)


def link(r, prefix=''): return f'{prefix}informes/{e(r["id"])}.html'


def headline(r): return r['analisis']['titulo']
def lede(r): return r['analisis'].get('bajada') or r['analisis'].get('sintesis', '')


def card(r):
    n, p = len(r['fuentes']), len({s['portal'] for s in r['fuentes']})
    kind = 'Panorama temático · edición anterior' if r.get('legacy') else 'Acontecimiento comparado'
    return (f'<article class="report {e(r["modo"])}" data-mode="{e(r["modo"])}" data-search="{e(" ".join(sorted({x["portal"] for x in r["fuentes"]}))) }">'
            f'<div class="meta">{e(NAMES[r["modo"]])} · {date_display(r["fecha"])}</div><div class="topic">{kind}</div>'
            f'<h3><a href="{link(r)}">{e(headline(r))}</a></h3><p>{e(lede(r))}</p>'
            f'<div class="card-bottom"><span>{n} fuentes · {p} medios</span><a href="{link(r)}">Leer análisis completo ↗</a></div></article>')


def anatomy(r):
    """Titulares, medios, fechas y enlaces salen SIEMPRE de los datos de origen, nunca del modelo."""
    by_id = {s['id']: s for s in r['fuentes']}
    angles = {}
    for m in r['analisis']['medios']:
        if 'id' in m:
            angles.setdefault(by_id[m['id']]['portal'], []).append(m['encuadre'])
        else:                                   # formato heredado
            angles.setdefault(m['portal'], []).append(m['encuadre'])
    cols, order = [], []
    for s in r['fuentes']:
        if s['portal'] not in order:
            order.append(s['portal'])
    for portal in order:
        arts = [s for s in r['fuentes'] if s['portal'] == portal]
        more = ''.join(f'<li><a href="{e(x["link"])}" target="_blank" rel="noopener noreferrer">{e(x["titulo"])} ↗</a></li>' for x in arts[1:])
        extra = f'<details><summary>Más titulares ({len(arts) - 1})</summary><ul>{more}</ul></details>' if more else ''
        angle = ' '.join(angles.get(portal, [])) or 'Sin encuadre descripto para este medio en la muestra.'
        cols.append(f'<article class="anatomy-medium"><h3>{e(portal)}</h3><div class="anatomy-label">Titular original</div>'
                    f'<p class="anatomy-headline"><a href="{e(arts[0]["link"])}" target="_blank" rel="noopener noreferrer">{e(arts[0]["titulo"])} ↗</a></p>'
                    f'<div class="anatomy-label">Qué destaca este medio</div><p class="anatomy-angle">{e(angle)}</p>{extra}</article>')
    return f'<div class="anatomy-grid" data-count="{len(cols)}">{"".join(cols)}</div>'


def sources_list(r):
    return ''.join(f'<li id="fuente-{e(s["id"])}"><span class="meta">{e(s["portal"])} · {e(s["fecha"][:16].replace("T", " "))} UTC</span>'
                   f'<a href="{e(s["link"])}" target="_blank" rel="noopener noreferrer">{e(s["titulo"])} ↗</a></li>' for s in r['fuentes'])


def cta(prefix=''):
    return (f'<section class="cta"><div><div class="meta">VÉRTICE AUSTRAL / INFORMES A MEDIDA</div><h2>Informes personalizados para tu organización.</h2>'
            f'<p>Informes comparativos y seguimiento de agenda para equipos de asuntos públicos, comunicación y estrategia.</p></div>'
            f'<div class="cta-actions"><a class="button" href="{mail("Consulta sobre un informe SITREP")}">Solicitar información ↗</a><a href="{prefix}servicios.html">Conocer los servicios</a></div></section>')


def report_page(r):
    a = r['analisis']
    if r.get('legacy'):
        body = (f'<p class="muted">Panorama temático de la primera etapa del radar: reúne noticias de un tema, no necesariamente del mismo acontecimiento.</p>'
                f'<h2 class="section-title">Síntesis</h2><p>{e(a["sintesis"])}</p>'
                + ''.join(f'<article class="source-card"><h3>{e(m["portal"])}</h3><p>{e(m["encuadre"])}</p><p>{e(m["tono"])}</p></article>' for m in a['medios'])
                + f'<h2 class="section-title">Lectura</h2><p>{e(a["convergencias"])}</p><h2 class="section-title">Limitaciones</h2><p>{e(a["limitaciones"])}</p>')
        ev = e(r['tema'])
    else:
        variables = ('<h2 class="section-title">Variables a monitorear</h2><ul class="vars">' + ''.join(f'<li>{e(v)}</li>' for v in a['variables']) + '</ul>') if a['variables'] else ''
        body = (f'<h2 class="section-title">Reconstrucción del acontecimiento</h2><p>{e(a["reconstruccion"])}</p>'
                f'<h2 class="section-title">Anatomía de una noticia</h2>{anatomy(r)}'
                f'<h2 class="section-title">Lectura estratégica</h2><p>{e(a["lectura_estrategica"])}</p>{variables}'
                f'<h2 class="section-title">Límites</h2><p>{e(a["limites"])}</p>')
        ev = e(r['acontecimiento'])
    html = (f'<div class="breadcrumb"><a href="../index.html">Radar</a> / <a href="../archivo.html">Archivo</a></div><article class="article">'
            f'<div class="meta">RADAR {e(NAMES[r["modo"]].upper())} · {date_display(r["fecha"])}</div><h1>{e(headline(r))}</h1><p class="lede">{e(lede(r))}</p>'
            f'<p class="disclaimer">Dirección editorial: Joaquín Destéfano · {len(r["fuentes"])} fuentes · Acontecimiento: {ev}. <a href="../metodologia.html">Metodología.</a></p>'
            f'{body}<h2 class="section-title">Fuentes originales</h2><ol class="sources">{sources_list(r)}</ol>'
            f'<p class="muted">Titulares, medios, fechas y enlaces provienen de los feeds originales. Análisis generado con ayuda de un modelo de lenguaje y publicado tras controles automáticos. '
            f'Generado: {e(r.get("generado", r["fecha"])[:16].replace("T", " "))} UTC.</p></article>{cta("../")}')
    path = f'informes/{r["id"]}.html'
    ld = {'@context': 'https://schema.org', '@type': 'Article', 'headline': headline(r), 'description': lede(r),
          'datePublished': r['fecha'], 'inLanguage': 'es-AR', 'author': {'@type': 'Person', 'name': 'Joaquín Destéfano'},
          'publisher': {'@type': 'Organization', 'name': 'Vértice Austral', '@id': page_url('index.html') + '#organizacion'},
          'mainEntityOfPage': page_url(path)}
    write(path, layout(headline(r) + ' | Vértice Austral', html, '../', lede(r), path, 'article', ld))


def edition(r, mode, today):
    name = NAMES[mode]
    if not r:
        return f'<section class="edition" id="{mode}"><div class="section-head"><h2>{name}</h2></div><p class="edition-empty">Todavía no hay una comparación publicada para esta edición.</p></section>'
    old = f'<p class="muted">Último informe válido, del {date_display(r["fecha"])}. Hoy no hubo material suficiente para una comparación rigurosa.</p>' if r['fecha'] != today else ''
    return (f'<section class="edition" id="{mode}"><div class="section-head"><div><div class="meta accent">ANATOMÍA DE UNA NOTICIA</div><h2>{name}</h2></div>'
            f'<span class="meta">{date_display(r["fecha"])} · {len({x["portal"] for x in r["fuentes"]})} medios</span></div>{old}'
            f'<h3 class="event-title">{e(headline(r))}</h3><p class="lede">{e(lede(r))}</p>{anatomy(r)}'
            f'<div class="anatomy-reading"><div><div class="meta accent">Lectura de Vértice Austral</div><p>{e(r["analisis"]["lectura_estrategica"])}</p></div>'
            f'<a class="button" href="{link(r)}">Leer el análisis completo →</a></div></section>')


METODOLOGIA = '''<div class="page-intro"><div class="meta">TRANSPARENCIA</div><h1>Metodología</h1><p class="lede">Un radar de encuadres, no una puntuación ideológica.</p></div><div class="prose"><h2>Fuentes y selección</h2><p>Radar Argentina: Clarín, La Nación e Infobae. Radar Internacional: The New York Times, The Guardian y El País. Cada mañana se leen los feeds RSS, se descartan duplicados y se arma una lista corta de titulares de las últimas 24 horas. Un modelo de lenguaje elige un acontecimiento concreto que al menos dos medios cubran realmente; un segundo paso verifica que los artículos describan el mismo hecho antes de redactar. Si no existe una coincidencia suficiente, no se publica un informe nuevo y se conserva el último válido, con su fecha.</p><h2>Qué es automático y qué no</h2><p>Titulares, medios, fechas y enlaces se toman de los datos originales y no los redacta el modelo. El sistema verifica por código la existencia de las fuentes, la diversidad de medios, la estructura y que las cifras o citas del texto surjan del material; las oraciones sin respaldo se eliminan. La coincidencia semántica del acontecimiento no tiene una verificación independiente de una persona. Los informes se publican sin revisión humana individual previa.</p><h2>Marco de análisis</h2><p>Combina el análisis de encuadres (Entman, 1993) con categorías de razonamiento geopolítico y estratégico: actores, intereses, capacidades, restricciones y cursos de acción. Solo se usan titulares y extractos: no se evalúa el artículo completo, no se atribuyen intenciones a los editores y la ausencia en la muestra no prueba una omisión. Las hipótesis y los escenarios se presentan como tales.</p><h2>Correcciones y privacidad</h2><p>Si identificás un error, escribí a <a href="mailto:joaquindestefano@gmail.com">joaquindestefano@gmail.com</a> con el enlace y la explicación. La página no requiere cuenta ni solicita datos personales. Las fuentes tipográficas se solicitan a Google Fonts.</p></div>'''


def build(today=None):
    reports = store.load_reports()
    status = store.read_json(DATA / 'status.json', {}) or {}
    today = today or status.get('fecha') or datetime.now().date().isoformat()
    for r in reports:
        report_page(r)
    latest = [next((r for r in reports if r['modo'] == m and is_event(r)), None) for m in NAMES]
    note = 'Actualización diaria a las 8:17 (Buenos Aires).'
    home = (f'<section class="hero hero-21"><div class="meta accent">Una lectura comparada de la actualidad</div><h1>Una misma noticia.<br>Distintas formas de contarla.</h1>'
            f'<p class="lede">Descubrí cómo los principales medios argentinos e internacionales cuentan los mismos acontecimientos: qué destacan, qué lenguaje usan y en qué difieren.</p><a class="button" href="#radar">Ver informes →</a></section>'
            f'<section id="radar" aria-label="Comparaciones de cobertura"><div class="radar-top"><p class="status">{e(note)}</p><a href="archivo.html">Ver archivo →</a></div>'
            f'{"".join(edition(r, m, today) for r, m in zip(latest, NAMES))}</section>{cta()}'
            f'<section class="about"><div><div class="meta">TRANSPARENCIA EDITORIAL</div><h2>Un observatorio independiente.</h2></div><p>Vértice Austral es un observatorio independiente bajo la dirección editorial de Joaquín Destéfano. Utilizamos herramientas de análisis para comparar titulares y extractos de noticias. <a href="metodologia.html">Conocé nuestra metodología.</a></p></section>')
    root = page_url('index.html')
    organization = {'@type': 'Organization', '@id': root + '#organizacion', 'name': 'Vértice Austral', 'url': root}
    home_schema = {'@context': 'https://schema.org', '@graph': [
        organization,
        {'@type': 'WebSite', '@id': root + '#sitio', 'name': 'Vértice Austral', 'url': root,
         'inLanguage': 'es-AR', 'publisher': {'@id': organization['@id']}},
    ]}
    write('index.html', layout('Vértice Austral | Análisis comparado de medios', home,
                              description='Observatorio independiente de Buenos Aires. Comparamos a diario cómo los medios argentinos e internacionales cubren una misma noticia.',
                              jsonld=home_schema))
    archive = (f'<div class="page-intro"><div class="meta">RADAR / HISTÓRICO</div><h1>Archivo de análisis</h1><p class="lede">Consultá los informes publicados por fecha, tema o región.</p></div>'
               f'<div class="filters"><label>Buscar <input id="search" type="search" placeholder="Tema, medio o palabra clave"></label><label>Región <select id="region"><option value="all">Todas</option><option value="arg">Argentina</option><option value="intl">Internacional</option></select></label></div>'
               f'<p id="result-count" class="muted" aria-live="polite">{len(reports)} informes publicados</p><div id="archive" class="columns">{"".join(card(r) for r in reports)}</div><p id="empty" {"hidden" if reports else ""}>Todavía no hay informes publicados.</p>')
    write('archivo.html', layout('Archivo | Vértice Austral', archive, '', 'Archivo histórico de comparaciones de cobertura periodística de Vértice Austral.', 'archivo.html'))
    write('metodologia.html', layout('Metodología | Vértice Austral', METODOLOGIA, '', 'Cómo se seleccionan, comparan y validan las coberturas periodísticas en Vértice Austral.', 'metodologia.html'))
    svc = (f'<div class="page-intro"><div class="meta">VÉRTICE AUSTRAL / INFORMES A MEDIDA</div><h1>Informes de inteligencia estratégica.</h1><p class="lede">Una propuesta para consultoras, equipos de asuntos públicos y organizaciones que necesitan interpretar la agenda mediática.</p></div>'
           f'<div class="columns"><article class="source-card"><div class="meta">01 / INFORME PUNTUAL</div><h2>Informe de situación (SITREP)</h2><p>Informe temático de situación: comparación de fuentes, antecedentes, escenarios e implicancias. Alcance y precio a convenir.</p><a class="button" href="{mail("Solicitud de cotización SITREP")}">Solicitar cotización ↗</a></article>'
           f'<article class="source-card"><div class="meta">02 / SEGUIMIENTO</div><h2>Monitoreo personalizado</h2><p>Seguimiento periódico de una agenda, sector o región, con fuentes, frecuencia y entregables a definir.</p><a class="button" href="{mail("Consulta sobre monitoreo personalizado")}">Conversar sobre el servicio ↗</a></article></div>'
           f'<section class="about"><div><div class="meta">CONTACTO</div><h2>Joaquín Destéfano</h2></div><p>Director de Vértice Austral. Proyecto independiente, sin representación de ninguna institución pública o diplomática.<br><a href="mailto:{EMAIL}">{EMAIL}</a><br><a href="https://www.linkedin.com/in/jrdestefano/" rel="noopener noreferrer" target="_blank">LinkedIn ↗</a></p></section>')
    write('servicios.html', layout('Servicios | Vértice Austral', svc, '', 'Informes de situación y monitoreo personalizado de agenda mediática.', 'servicios.html'))
    write('404.html', layout('Página no encontrada | Vértice Austral', '<div class="page-intro"><h1>Página no encontrada</h1><p>El recurso no está disponible.</p><a class="button" href="/index.html">Volver al radar</a></div>', '/', path='404.html'))
    urls = [(root, today), (page_url('archivo.html'), reports[0]['fecha'] if reports else None),
            (page_url('metodologia.html'), None), (page_url('servicios.html'), None)]
    urls += [(page_url(f'informes/{r["id"]}.html'), r['fecha']) for r in reports]
    entries = []
    for url, modified in urls:
        lastmod = f'<lastmod>{modified}</lastmod>' if modified else ''
        entries.append(f'<url><loc>{e(url)}</loc>{lastmod}</url>\n')
    write('sitemap.xml', '<?xml version="1.0" encoding="UTF-8"?>\n'
          '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
          + ''.join(entries) + '</urlset>\n')
    write('robots.txt', f'User-agent: *\nAllow: /\nSitemap: {config.SITE_URL}/sitemap.xml\n')


if __name__ == '__main__':
    build()
