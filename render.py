"""Construye HTML estático, sin backend ni llamadas desde el navegador a Claude."""
from html import escape
from pathlib import Path
from datetime import datetime
from urllib.parse import quote
import json

ROOT = Path(__file__).resolve().parent
PUBLIC = ROOT/'public'
DATA = ROOT/'data'
EMAIL = 'joaquindestefano@gmail.com'
NAMES = {'arg':'Argentina','intl':'Internacional'}


def e(x): return escape(str(x), quote=True)


def mail(subject): return 'mailto:'+EMAIL+'?subject='+quote(subject)


def layout(title, content, prefix='', description='Observatorio independiente de inteligencia mediática y agenda pública.'):
    return f'''<!doctype html>
<html lang="es-AR"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><meta name="description" content="{e(description[:160])}"><meta property="og:title" content="{e(title)}"><meta property="og:description" content="{e(description[:160])}"><meta name="theme-color" content="#20201e"><title>{e(title)}</title><link rel="icon" href="{prefix}assets/favicon.svg" type="image/svg+xml"><link rel="stylesheet" href="{prefix}assets/style.css"><script defer src="{prefix}assets/site.js"></script></head>
<body><a class="skip" href="#contenido">Ir al contenido</a><header class="wrap"><div class="topline"><span>OBSERVATORIO INDEPENDIENTE</span><span>BUENOS AIRES · ARGENTINA</span></div><a class="masthead" href="{prefix}index.html"><span class="brand"><span class="diamond">◈</span> Vértice Austral</span><span class="tagline">Inteligencia mediática · Geopolítica · Agenda pública</span></a><nav aria-label="Navegación"><a href="{prefix}index.html">Radar</a><a href="{prefix}archivo.html">Archivo</a><a href="{prefix}metodologia.html">Metodología</a><a href="{prefix}servicios.html">Servicios</a><a class="nav-contact" href="{mail('Consulta — Vértice Austral')}">Contacto ↗</a></nav></header><main id="contenido" class="wrap">{content}</main><footer class="wrap"><div><strong>◈ Vértice Austral</strong><p>Proyecto independiente dirigido por Joaquín Destéfano.</p></div><div><a href="{prefix}metodologia.html">Metodología y correcciones</a><br><a href="mailto:{EMAIL}">{EMAIL}</a></div></footer></body></html>'''


def write(name, html):
    path = PUBLIC/name
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix+'.tmp')
    tmp.write_text(html,encoding='utf-8')
    tmp.replace(path)


def read_reports():
    return sorted([json.loads(p.read_text(encoding='utf-8')) for p in DATA.glob('report-*.json')],key=lambda r:(r['fecha'],r['modo']),reverse=True)


def report_link(r, prefix=''): return f'{prefix}informes/{e(r["id"])}.html'


def date_display(s): return datetime.strptime(s,'%Y-%m-%d').strftime('%d/%m/%Y')


def card(r):
    a=r['analisis']; count=len(r['fuentes']); portals=len({s['portal'] for s in r['fuentes']})
    return f'''<article class="report {e(r['modo'])}" data-mode="{e(r['modo'])}" data-search="{e(' '.join(sorted({x['portal'] for x in r['fuentes']})))}"><div class="meta">{e(NAMES[r['modo']])} · {date_display(r['fecha'])}</div><div class="topic">{e(r['tema'])}</div><h3><a href="{report_link(r)}">{e(a['titulo'])}</a></h3><p>{e(a['sintesis'])}</p><div class="card-bottom"><span>{count} fuentes · {portals} medios</span><a href="{report_link(r)}">Leer análisis ↗</a></div></article>'''


def cta(prefix=''):
    return f'''<section class="cta"><div><div class="meta">VÉRTICE AUSTRAL / SITREP</div><h2>Inteligencia a medida de tu organización.</h2><p>Informes comparativos y seguimiento de agenda para equipos de asuntos públicos, comunicación y estrategia.</p></div><div class="cta-actions"><a class="button" href="{mail('Consulta sobre un informe SITREP')}">Solicitar información ↗</a><a href="{prefix}servicios.html">Conocer los servicios</a></div></section>'''


def refs(ids):
    return ' '.join(f'<a class="ref" href="#fuente-{e(i)}">{e(i)}</a>' for i in ids)


def report_page(r):
    a=r['analisis']; media=''.join(f'''<article class="source-card"><h3>{e(m['portal'])}</h3><h4>Encuadre observado</h4><p>{e(m['encuadre'])}</p><h4>Tono y lenguaje</h4><p>{e(m['tono'])}</p><h4>Límites de la muestra</h4><p>{e(m['limites'])}</p><div>{refs(m['fuentes'])}</div></article>''' for m in a['medios'])
    scenarios=''.join(f'''<article class="source-card"><h3>{e(s['titulo'])}</h3><p>{e(s['descripcion'])}</p><h4>Indicador a observar</h4><p>{e(s['indicador'])}</p><div>{refs(s['fuentes'])}</div></article>''' for s in a['escenarios'])
    sources=''.join(f'''<li id="fuente-{e(s['id'])}"><span class="meta">{e(s['id'])} · {e(s['portal'])} · {e(s['fecha'][:16].replace('T',' '))} UTC</span><a href="{e(s['link'])}" target="_blank" rel="noopener noreferrer">{e(s['titulo'])} ↗</a></li>''' for s in r['fuentes'])
    html=f'''<div class="breadcrumb"><a href="../index.html">Radar</a> / <a href="../archivo.html">Archivo</a></div><article class="article"><div class="meta">RADAR {e(NAMES[r['modo']].upper())} · {date_display(r['fecha'])} · {e(r['tema'])}</div><h1>{e(a['titulo'])}</h1><p class="lede">{e(a['sintesis'])}</p><p class="disclaimer">Dirección editorial: Joaquín Destéfano · {len(r['fuentes'])} fuentes · Cobertura de las últimas 24 horas. <a href="../metodologia.html">Metodología.</a></p><h2 class="section-title">Comparación por medio</h2><div class="columns">{media}</div><h2 class="section-title">Convergencias y divergencias</h2><p>{e(a['convergencias'])}</p><h2 class="section-title">Escenarios de agenda</h2><p class="muted">Hipótesis cualitativas, no predicciones calibradas.</p><div class="columns">{scenarios}</div><h2 class="section-title">Limitaciones</h2><p>{e(a['limitaciones'])}</p><p class="muted">Medios configurados sin artículos seleccionados: {e(', '.join(r['sin_muestra']) or 'ninguno')}. Esto no demuestra ausencia de cobertura.</p><h2 class="section-title">Corpus fuente</h2><ol class="sources">{sources}</ol><p class="muted">Modelo: {e(r['modelo'])}. Generado: {e(r['generado'][:16].replace('T',' '))} UTC. <a href="../metodologia.html">Metodología y correcciones.</a></p></article>{cta('../')}'''
    write(f'informes/{r["id"]}.html',layout(a['titulo']+' | Vértice Austral',html,'../',a['sintesis']))


def build():
    reports=read_reports()
    for r in reports: report_page(r)
    status_file=DATA/'status.json'
    status=json.loads(status_file.read_text()) if status_file.exists() else {}
    latest=[]
    for mode in NAMES:
        selected=next((r for r in reports if r['modo']==mode),None)
        latest.append(card(selected) if selected else f'<article class="report {mode}"><div class="meta">RADAR {NAMES[mode].upper()}</div><h3>En preparación</h3><p>Todavía no hay un análisis publicado para este radar. Los informes aparecerán cuando haya una muestra comparable de fuentes.</p></article>')
    if reports:
        status_text='Último informe publicado: '+date_display(reports[0]['fecha'])+'.'
    else:
        status_text='Edición inicial · Aún no hay informes publicados.'
    if status.get('fecha'):
        status_text+=' Última comprobación: '+date_display(status['fecha'])+'.'
    for mode in NAMES:
        if status.get('modos',{}).get(mode,{}).get('estado') in ('error','sin_muestra','pendiente'):
            status_text+=f' Radar {NAMES[mode]}: sin nuevo informe en la última comprobación.'
    home=f'''<section class="hero"><div class="hero-main"><div class="meta accent">OBSERVATORIO GEOPOLÍTICO / EDICIÓN DIGITAL</div><h1>La información detrás de la información.</h1><p class="lede">Comparamos cómo distintos medios construyen la agenda pública. Encuadres, énfasis y escenarios para entender la coyuntura argentina e internacional.</p><a class="button" href="#radar">Explorar el radar ↓</a></div><aside class="hero-aside"><div class="meta">EL PROYECTO</div><h2>Una mirada comparativa sobre la actualidad.</h2><p>Seis medios de referencia. Análisis de titulares y extractos RSS con inteligencia artificial. Fuentes enlazadas y limitaciones explícitas.</p><a href="metodologia.html">Cómo funciona el radar ↗</a></aside></section><section id="radar"><div class="section-head"><div><div class="meta">EDICIÓN / RADAR</div><h2>Últimos análisis</h2></div><a href="archivo.html">Ver archivo ↗</a></div><p class="muted status">{e(status_text)}</p><div class="columns latest">{''.join(latest)}</div></section>{cta()}<section class="about"><div><div class="meta">TRANSPARENCIA EDITORIAL</div><h2>Un observatorio independiente.</h2></div><p>Vértice Austral es un observatorio independiente bajo la dirección editorial de Joaquín Destéfano. El radar utiliza inteligencia artificial como herramienta de análisis. Sus resultados no son una medición objetiva del sesgo ni sustituyen la lectura de las fuentes originales.</p></section>'''
    write('index.html',layout('Vértice Austral | Inteligencia mediática',home))
    archive=f'''<div class="page-intro"><div class="meta">RADAR / HISTÓRICO</div><h1>Archivo de análisis</h1><p class="lede">Consultá los informes publicados por fecha, tema o región.</p></div><div class="filters"><label>Buscar <input id="search" type="search" placeholder="Tema, medio o palabra clave"></label><label>Región <select id="region"><option value="all">Todas</option><option value="arg">Argentina</option><option value="intl">Internacional</option></select></label></div><p id="result-count" class="muted" aria-live="polite">{len(reports)} informes publicados</p><div id="archive" class="columns">{''.join(card(r) for r in reports)}</div><p id="empty" {'hidden' if reports else ''}>Todavía no hay informes publicados.</p>'''
    write('archivo.html',layout('Archivo | Vértice Austral',archive))
    methodology='''<div class="page-intro"><div class="meta">TRANSPARENCIA</div><h1>Metodología</h1><p class="lede">Un radar de encuadres, no una puntuación ideológica.</p></div><div class="prose"><h2>Fuentes y selección</h2><p>Radar Argentina: Clarín, La Nación e Infobae. Radar Internacional: The New York Times, The Guardian y El País. Se consultan los feeds RSS configurados y se seleccionan artículos fechados en las últimas 24 horas, con un máximo de cinco por medio. El sistema busca temas mediante términos en español e inglés y exige al menos dos medios y tres artículos para publicar.</p><h2>Marco de análisis</h2><p>El análisis se inspira en el framing de Robert M. Entman (1993), <em>Framing: Toward Clarification of a Fractured Paradigm</em>, y en la teoría de agenda-setting de McCombs y Shaw (1972). Un modelo de lenguaje compara titulares y extractos de hasta 300 caracteres para describir énfasis, lenguaje y diferencias narrativas; cada sección por medio referencia fuentes del corpus.</p><h2>Qué no mide</h2><p>No evalúa el artículo completo, no verifica todos los hechos, no atribuye intenciones a los editores ni mide sesgo con una escala calibrada. La ausencia de información en la muestra no acredita una omisión editorial. Los temas seleccionados pueden agrupar acontecimientos distintos. Los escenarios son hipótesis cualitativas, no probabilidades estadísticas.</p><h2>Actualización y control</h2><p>La generación automática está prevista una vez al día, sujeta a la disponibilidad de los feeds y de la API. Se publican como máximo dos informes nuevos por día. El sistema verifica la estructura y la existencia de las referencias, no su veracidad semántica. La dirección editorial está a cargo de Joaquín Destéfano. Los informes del radar se publican automáticamente; este procedimiento no implica una revisión individual previa de cada texto. Se conserva la fecha original de cada publicación.</p><h2>Correcciones y privacidad</h2><p>Si identificás un error, enviá el enlace y la explicación a <a href="mailto:joaquindestefano@gmail.com">joaquindestefano@gmail.com</a>. La página no requiere una cuenta ni solicita datos personales para leer los informes. Las consultas comerciales se realizan por correo voluntariamente. El proveedor de alojamiento puede procesar registros técnicos de acceso. Las fuentes tipográficas se solicitan a Google Fonts; el navegador puede compartir datos técnicos de conexión con ese servicio.</p></div>'''
    write('metodologia.html',layout('Metodología | Vértice Austral',methodology))
    services=f'''<div class="page-intro"><div class="meta">VÉRTICE AUSTRAL / SITREP</div><h1>Inteligencia estratégica a medida.</h1><p class="lede">Una propuesta para consultoras, equipos de asuntos públicos y organizaciones que necesitan interpretar la agenda mediática.</p></div><div class="columns"><article class="source-card"><div class="meta">01 / INFORME PUNTUAL</div><h2>SITREP</h2><p>Informe temático de situación: comparación de fuentes, antecedentes, escenarios e implicancias para tu organización. Alcance y precio a convenir.</p><a class="button" href="{mail('Solicitud de cotización SITREP')}">Solicitar cotización ↗</a></article><article class="source-card"><div class="meta">02 / SEGUIMIENTO</div><h2>Monitoreo personalizado</h2><p>Propuesta de seguimiento periódico de una agenda, sector o región. Definimos juntos las fuentes, frecuencia y entregables.</p><a class="button" href="{mail('Consulta sobre monitoreo personalizado')}">Conversar sobre el servicio ↗</a></article></div><section class="about"><div><div class="meta">CONTACTO</div><h2>Joaquín Destéfano</h2></div><p>Director de Vértice Austral. Proyecto independiente, sin representación de ninguna institución pública o diplomática.<br><a href="mailto:{EMAIL}">{EMAIL}</a><br><a href="https://www.linkedin.com/in/jrdestefano/" rel="noopener noreferrer" target="_blank">LinkedIn ↗</a></p></section>'''
    write('servicios.html',layout('Servicios | Vértice Austral',services))
    write('404.html',layout('Página no encontrada | Vértice Austral','<div class="page-intro"><h1>Página no encontrada</h1><p>El recurso no está disponible.</p><a class="button" href="/index.html">Volver al radar</a></div>','/'))

if __name__=='__main__': build()
