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
<html lang="es-AR"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><meta name="description" content="{e(description[:160])}"><meta property="og:title" content="{e(title)}"><meta property="og:description" content="{e(description[:160])}"><meta name="theme-color" content="#20201e"><title>{e(title)}</title><link rel="icon" href="{prefix}assets/favicon.svg" type="image/svg+xml"><link rel="stylesheet" href="{prefix}assets/style.css"><link rel="stylesheet" href="{prefix}assets/editorial-21.css"><script defer src="{prefix}assets/site.js"></script></head>
<body><a class="skip" href="#contenido">Ir al contenido</a><header class="wrap"><div class="topline"><span>OBSERVATORIO INDEPENDIENTE</span><span>BUENOS AIRES · ARGENTINA</span></div><a class="masthead" href="{prefix}index.html"><span class="brand"><span class="diamond">◈</span> Vértice Austral</span><span class="tagline">Comparación de coberturas periodísticas</span></a><nav aria-label="Navegación"><a href="{prefix}index.html">Portada</a><a href="{prefix}index.html#arg">Argentina</a><a href="{prefix}index.html#intl">Internacional</a><a href="{prefix}archivo.html">Archivo</a><a href="{prefix}metodologia.html">Metodología</a><a href="{prefix}servicios.html">Servicios</a><a class="nav-contact" href="{mail('Consulta — Vértice Austral')}">Contacto ↗</a></nav></header><main id="contenido" class="wrap">{content}</main><footer class="wrap"><div><strong>◈ Vértice Austral</strong><p>Proyecto independiente dirigido por Joaquín Destéfano.</p></div><div><a href="{prefix}metodologia.html">Metodología y correcciones</a><br><a href="mailto:{EMAIL}">{EMAIL}</a></div></footer></body></html>'''


def write(name, html):
    path = PUBLIC/name
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix+'.tmp')
    tmp.write_text(html,encoding='utf-8')
    tmp.replace(path)


def read_reports():
    return sorted([json.loads(p.read_text(encoding='utf-8')) for p in DATA.glob('report-*.json')],key=lambda r:(r['fecha'],r.get('generado',''),r.get('version_editorial',1),r['modo']),reverse=True)


def report_link(r, prefix=''): return f'{prefix}informes/{e(r["id"])}.html'


def date_display(s): return datetime.strptime(s,'%Y-%m-%d').strftime('%d/%m/%Y')


def card(r):
    a=r['analisis']; count=len(r['fuentes']); portals=len({s['portal'] for s in r['fuentes']})
    return f'''<article class="report {e(r['modo'])}" data-mode="{e(r['modo'])}" data-search="{e(' '.join(sorted({x['portal'] for x in r['fuentes']})))}"><div class="meta">{e(NAMES[r['modo']])} · {date_display(r['fecha'])}</div><div class="topic">{'Acontecimiento comparado' if is_event(r) else 'Panorama temático · edición anterior'}</div><h3><a href="{report_link(r)}">{e(a['titulo'])}</a></h3><p>{e(a['sintesis'])}</p><div class="card-bottom"><span>{count} fuentes · {portals} medios</span><a href="{report_link(r)}">Leer análisis completo ↗</a></div></article>'''


def cta(prefix=''):
    return f'''<section class="cta"><div><div class="meta">VÉRTICE AUSTRAL / INFORMES A MEDIDA</div><h2>Informes personalizados para tu organización.</h2><p>Informes comparativos y seguimiento de agenda para equipos de asuntos públicos, comunicación y estrategia.</p></div><div class="cta-actions"><a class="button" href="{mail('Consulta sobre un informe SITREP')}">Solicitar información ↗</a><a href="{prefix}servicios.html">Conocer los servicios</a></div></section>'''


def refs(ids):
    return ' '.join(f'<a class="ref" href="#fuente-{e(i)}">{e(i)}</a>' for i in ids)


def is_event(r):
    return r.get('version_editorial')==2 and bool(r.get('acontecimiento'))


def anatomy(r, prefix=''):
    """Original headlines are linked verbatim; analysis is clearly distinguished."""
    a=r['analisis']; sources={s['id']:s for s in r['fuentes']}
    columns=[]
    for m in a['medios']:
        articles=[sources[i] for i in m['fuentes'] if i in sources and sources[i]['portal']==m['portal']]
        if not articles: continue
        lead=articles[0]
        more=''.join(f'<li><a href="{e(x["link"])}" target="_blank" rel="noopener noreferrer">{e(x["titulo"])} ↗</a></li>' for x in articles[1:])
        extra=f'<details><summary>Más titulares ({len(articles)-1})</summary><ul>{more}</ul></details>' if more else ''
        columns.append(f'<article class="anatomy-medium"><h3>{e(m["portal"])}</h3><div class="anatomy-label">Titular original</div><p class="anatomy-headline"><a href="{e(lead["link"])}" target="_blank" rel="noopener noreferrer">{e(lead["titulo"])} ↗</a></p><div class="anatomy-label">Qué destaca este medio</div><p class="anatomy-angle">{e(m["encuadre"])}</p>{extra}</article>')
    return f'<div class="anatomy-grid" data-count="{len(columns)}">{"".join(columns)}</div>'


def edition(r, mode):
    name=NAMES[mode]
    if not r:
        return f'<section class="edition" id="{mode}"><div class="section-head"><h2>{name}</h2></div><p class="edition-empty">Todavía no hay una comparación de un mismo acontecimiento publicada en esta edición. Consultá los <a href="archivo.html">panoramas anteriores</a>.</p></section>'
    return f'<section class="edition" id="{mode}"><div class="section-head"><div><div class="meta accent">ANATOMÍA DE UNA NOTICIA</div><h2>{name}</h2></div><span class="meta">{date_display(r["fecha"])} · {len(set(x["portal"] for x in r["fuentes"]))} medios</span></div><h3 class="event-title">{e(r["acontecimiento"])}</h3>{anatomy(r)}<div class="anatomy-reading"><div><div class="meta accent">Lectura de Vértice Austral</div><p>{e(r["analisis"]["convergencias"])}</p></div><a class="button" href="{report_link(r)}">Leer el análisis completo →</a></div></section>'


def report_page(r):
    a=r['analisis']; event_section=('<h2 class="section-title">Anatomía de una noticia</h2>'+anatomy(r,'../')) if is_event(r) else '<p class="muted">Panorama temático de la primera etapa del radar: reúne noticias de un tema, no necesariamente del mismo acontecimiento.</p>'; media=''.join(f'''<article class="source-card"><h3>{e(m['portal'])}</h3><h4>Encuadre observado</h4><p>{e(m['encuadre'])}</p><h4>Tono y lenguaje</h4><p>{e(m['tono'])}</p><h4>Límites de la muestra</h4><p>{e(m['limites'])}</p><div>{refs(m['fuentes'])}</div></article>''' for m in a['medios'])
    scenarios=''.join(f'''<article class="source-card"><h3>{e(s['titulo'])}</h3><p>{e(s['descripcion'])}</p><h4>Indicador a observar</h4><p>{e(s['indicador'])}</p><div>{refs(s['fuentes'])}</div></article>''' for s in a['escenarios'])
    sources=''.join(f'''<li id="fuente-{e(s['id'])}"><span class="meta">{e(s['id'])} · {e(s['portal'])} · {e(s['fecha'][:16].replace('T',' '))} UTC</span><a href="{e(s['link'])}" target="_blank" rel="noopener noreferrer">{e(s['titulo'])} ↗</a></li>''' for s in r['fuentes'])
    html=f'''<div class="breadcrumb"><a href="../index.html">Radar</a> / <a href="../archivo.html">Archivo</a></div><article class="article"><div class="meta">RADAR {e(NAMES[r['modo']].upper())} · {date_display(r['fecha'])} · {e(r['tema'])}</div><h1>{e(a['titulo'])}</h1><p class="lede">{e(a['sintesis'])}</p><p class="disclaimer">Dirección editorial: Joaquín Destéfano · {len(r['fuentes'])} fuentes · Ventana de 24 horas previa a la extracción. <a href="../metodologia.html">Metodología.</a></p>{event_section}<h2 class="section-title">Cómo cuenta la noticia cada medio</h2><div class="columns">{media}</div><h2 class="section-title">Convergencias y divergencias</h2><p>{e(a['convergencias'])}</p><h2 class="section-title">Escenarios de agenda</h2><p class="muted">Hipótesis cualitativas, no predicciones calibradas.</p><div class="columns">{scenarios}</div><h2 class="section-title">Limitaciones</h2><p>{e(a['limitaciones'])}</p><p class="muted">Medios configurados sin artículos seleccionados: {e(', '.join(r['sin_muestra']) or 'ninguno')}. Esto no demuestra ausencia de cobertura.</p><h2 class="section-title">Corpus fuente</h2><ol class="sources">{sources}</ol><p class="muted">Modelo: {e(r['modelo'])}. Generado: {e(r['generado'][:16].replace('T',' '))} UTC. <a href="../metodologia.html">Metodología y correcciones.</a></p></article>{cta('../')}'''
    write(f'informes/{r["id"]}.html',layout(a['titulo']+' | Vértice Austral',html,'../',a['sintesis']))


EDITORIAL_CSS = '/* Vértice Austral 2.1: comparación visible en portada. */\n.hero-21{display:block;text-align:center;padding:28px 0 22px;border-bottom:1px solid var(--ink)}\n.hero-21 h1{font-size:clamp(36px,5vw,59px);line-height:1.02;margin:9px auto 12px;max-width:920px}\n.hero-21 .lede{margin:0 auto 12px;max-width:760px;font-size:clamp(18px,2vw,21px)}\n.hero-21 .button{font-size:13px}.radar-top{display:flex;justify-content:space-between;align-items:baseline;gap:12px;padding:12px 0;font:12px/1.5 var(--sans)}.radar-top .status{margin:0}\n.edition,.demo-edition,.legacy-edition{margin:12px 0 34px}.edition .section-head{padding:12px 0 8px;border-top:3px double var(--ink)}.edition .section-head h2{font-size:31px;margin:3px 0}.edition .section-head>.meta{text-align:right}.event-title{font-size:clamp(26px,3.5vw,43px);line-height:1.08;margin:10px 0 19px;font-weight:600;letter-spacing:-.025em}\n.anatomy-grid{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));border-block:1px solid var(--ink);gap:0}.anatomy-grid[data-count="2"]{grid-template-columns:repeat(2,minmax(0,1fr))}.anatomy-medium{padding:19px 23px;min-width:0}.anatomy-medium:first-child{padding-left:0}.anatomy-medium:last-child{padding-right:0}.anatomy-medium+.anatomy-medium{border-left:1px solid var(--rule)}.anatomy-medium h3{font:700 15px/1.3 var(--sans);margin:0 0 15px}.anatomy-label{font:600 10px/1.4 var(--sans);letter-spacing:.06em;text-transform:uppercase;color:var(--muted);margin-bottom:7px}.anatomy-headline{font-size:clamp(20px,2vw,25px);line-height:1.15;font-weight:600;overflow-wrap:anywhere;margin-bottom:19px}.anatomy-headline a{color:var(--ink);text-decoration:none}.anatomy-headline a:hover{text-decoration:underline;color:var(--accent)}.anatomy-angle{font-size:18px;line-height:1.43;margin-bottom:0}.anatomy-medium details{font-size:14px;margin-top:12px}.anatomy-medium summary{cursor:pointer;font:12px/1.5 var(--sans);color:var(--accent)}.anatomy-medium li{margin-bottom:8px}.anatomy-reading{display:grid;grid-template-columns:1fr auto;align-items:start;gap:28px;padding:17px 0;border-bottom:1px solid var(--rule)}.anatomy-reading p{margin:5px 0 0;font-size:20px;line-height:1.45}.anatomy-reading .button{margin:0}.edition-empty{font-size:18px;margin:10px 0 0;padding-bottom:15px;border-bottom:1px solid var(--rule)}.demo-edition{border-top:3px double var(--ink);padding-top:14px}.demo-edition h2{margin:7px 0 12px}.demo-edition .muted,.legacy-edition .muted{margin-top:12px}.legacy-edition .section-head{border-top:1px solid var(--ink);padding-top:16px}.legacy-edition .section-head h2{font-size:29px}\n@media(max-width:720px){.hero-21{padding:22px 0 18px}.hero-21 h1{font-size:clamp(32px,8vw,46px)}.anatomy-grid,.anatomy-grid[data-count="2"]{grid-template-columns:1fr}.anatomy-medium,.anatomy-medium:first-child,.anatomy-medium:last-child{padding:16px 0}.anatomy-medium+.anatomy-medium{border-left:0;border-top:1px solid var(--rule)}.anatomy-reading{grid-template-columns:1fr;gap:12px}.anatomy-reading .button{justify-self:start}.radar-top{align-items:start}.edition .section-head h2{font-size:28px}}\n'

def build():
    write("assets/editorial-21.css", EDITORIAL_CSS)
    reports=read_reports()
    for r in reports: report_page(r)
    status_file=DATA/'status.json'
    status=json.loads(status_file.read_text()) if status_file.exists() else {}
    latest=[next((r for r in reports if r['modo']==mode and is_event(r)),None) for mode in NAMES]
    status_text='Última comprobación: '+date_display(status['fecha'])+'.' if status.get('fecha') else 'Actualización diaria.'
    for mode in NAMES:
        if status.get('modos',{}).get(mode,{}).get('estado') in ('error','sin_muestra','pendiente'):
            status_text+=f' {NAMES[mode]}: sin nuevo informe en la última comprobación.'
    old=[r for r in reports if not is_event(r)][:2]
    legacy_section=('<section class="legacy-edition"><div class="section-head"><div><div class="meta">DEL ARCHIVO</div><h2>Panoramas temáticos anteriores</h2></div><a href="archivo.html">Ver archivo →</a></div><p class="muted">Estos informes reúnen noticias de un tema general; no son comparaciones de un mismo hecho.</p><div class="columns">'+''.join(card(r) for r in old)+'</div></section>') if old else ''
    demo=''
    if not any(latest):
        demo='''<section class="demo-edition"><div class="meta accent">Ejemplo ilustrativo · titulares ficticios</div><h2>Así se lee una comparación</h2><p class="event-title">Se anuncia una reforma laboral</p><div class="anatomy-grid" data-count="3"><article class="anatomy-medium"><h3>Medio A</h3><div class="anatomy-label">Titular de ejemplo</div><p class="anatomy-headline">El Gobierno negocia la reforma laboral con el Congreso</p><div class="anatomy-label">Qué destaca</div><p class="anatomy-angle">La negociación política.</p></article><article class="anatomy-medium"><h3>Medio B</h3><div class="anatomy-label">Titular de ejemplo</div><p class="anatomy-headline">Qué cambios esperan las empresas de la reforma laboral</p><div class="anatomy-label">Qué destaca</div><p class="anatomy-angle">El impacto empresarial.</p></article><article class="anatomy-medium"><h3>Medio C</h3><div class="anatomy-label">Titular de ejemplo</div><p class="anatomy-headline">Cómo afectaría la reforma laboral a los trabajadores</p><div class="anatomy-label">Qué destaca</div><p class="anatomy-angle">Las consecuencias para los trabajadores.</p></article></div><p class="muted">Demostración del formato, no una noticia ni una cobertura real.</p></section>'''
    home=f'''<section class="hero hero-21"><div class="meta accent">Una lectura comparada de la actualidad</div><h1>Una misma noticia.<br>Distintas formas de contarla.</h1><p class="lede">Descubrí cómo los principales medios argentinos e internacionales cuentan los mismos acontecimientos: qué destacan, qué lenguaje usan y en qué difieren.</p><a class="button" href="#radar">Comparar las coberturas →</a></section><section id="radar" aria-label="Comparaciones de cobertura"><div class="radar-top"><p class="status">{e(status_text)}</p><a href="archivo.html">Ver archivo →</a></div>{demo}{''.join(edition(r,mode) for r,mode in zip(latest,NAMES))}</section>{legacy_section}{cta()}<section class="about"><div><div class="meta">TRANSPARENCIA EDITORIAL</div><h2>Un observatorio independiente.</h2></div><p>Vértice Austral es un observatorio independiente bajo la dirección editorial de Joaquín Destéfano. Utilizamos herramientas de análisis para comparar titulares y extractos de noticias. <a href="metodologia.html">Conocé nuestra metodología.</a></p></section>'''
    write('index.html',layout('Vértice Austral | Inteligencia mediática',home))
    archive=f'''<div class="page-intro"><div class="meta">RADAR / HISTÓRICO</div><h1>Archivo de análisis</h1><p class="lede">Consultá los informes publicados por fecha, tema o región.</p></div><div class="filters"><label>Buscar <input id="search" type="search" placeholder="Tema, medio o palabra clave"></label><label>Región <select id="region"><option value="all">Todas</option><option value="arg">Argentina</option><option value="intl">Internacional</option></select></label></div><p id="result-count" class="muted" aria-live="polite">{len(reports)} informes publicados</p><div id="archive" class="columns">{''.join(card(r) for r in reports)}</div><p id="empty" {'hidden' if reports else ''}>Todavía no hay informes publicados.</p>'''
    write('archivo.html',layout('Archivo | Vértice Austral',archive))
    methodology='''<div class="page-intro"><div class="meta">TRANSPARENCIA</div><h1>Metodología</h1><p class="lede">Un radar de encuadres, no una puntuación ideológica.</p></div><div class="prose"><h2>Fuentes y selección</h2><p>Radar Argentina: Clarín, La Nación e Infobae. Radar Internacional: The New York Times, The Guardian y El País. Se consultan los feeds RSS configurados y se seleccionan artículos fechados en las últimas 24 horas, con un máximo de tres por medio en los nuevos informes. Desde la versión 2.1, el sistema preselecciona titulares recientes y relevantes y un modelo identifica un acontecimiento concreto cubierto por al menos dos medios. Se seleccionan de uno a tres artículos por medio. Si no encuentra una coincidencia suficiente, no publica un nuevo informe.</p><h2>Marco de análisis</h2><p>El análisis se inspira en el framing de Robert M. Entman (1993), <em>Framing: Toward Clarification of a Fractured Paradigm</em>, y en la teoría de agenda-setting de McCombs y Shaw (1972). Un modelo de lenguaje compara titulares y extractos de hasta 300 caracteres para describir énfasis, lenguaje y diferencias narrativas; cada sección por medio referencia fuentes del corpus.</p><h2>Qué no mide</h2><p>No evalúa el artículo completo, no verifica todos los hechos, no atribuye intenciones a los editores ni mide sesgo con una escala calibrada. La ausencia de información en la muestra no acredita una omisión editorial. Los informes de la primera etapa pueden agrupar acontecimientos distintos y están identificados como panoramas temáticos. La coincidencia de acontecimiento en los informes nuevos se evalúa automáticamente y puede contener errores. Los escenarios son hipótesis cualitativas, no probabilidades estadísticas.</p><h2>Actualización y control</h2><p>La generación automática está prevista una vez al día, sujeta a la disponibilidad de los feeds y de la API. Se publican como máximo dos informes nuevos por día. El sistema verifica la estructura, la diversidad de medios y la existencia de las referencias; la coincidencia semántica del acontecimiento no cuenta con una verificación independiente automática. La dirección editorial está a cargo de Joaquín Destéfano. Los informes del radar se publican automáticamente; este procedimiento no implica una revisión individual previa de cada texto. Se conserva la fecha original de cada publicación.</p><h2>Correcciones y privacidad</h2><p>Si identificás un error, enviá el enlace y la explicación a <a href="mailto:joaquindestefano@gmail.com">joaquindestefano@gmail.com</a>. La página no requiere una cuenta ni solicita datos personales para leer los informes. Las consultas comerciales se realizan por correo voluntariamente. El proveedor de alojamiento puede procesar registros técnicos de acceso. Las fuentes tipográficas se solicitan a Google Fonts; el navegador puede compartir datos técnicos de conexión con ese servicio.</p></div>'''
    write('metodologia.html',layout('Metodología | Vértice Austral',methodology))
    services=f'''<div class="page-intro"><div class="meta">VÉRTICE AUSTRAL / INFORMES A MEDIDA</div><h1>Informes de inteligencia estratégica.</h1><p class="lede">Una propuesta para consultoras, equipos de asuntos públicos y organizaciones que necesitan interpretar la agenda mediática.</p></div><div class="columns"><article class="source-card"><div class="meta">01 / INFORME PUNTUAL</div><h2>Informe de situación (SITREP)</h2><p>Informe temático de situación: comparación de fuentes, antecedentes, escenarios e implicancias para tu organización. Alcance y precio a convenir.</p><a class="button" href="{mail('Solicitud de cotización SITREP')}">Solicitar cotización ↗</a></article><article class="source-card"><div class="meta">02 / SEGUIMIENTO</div><h2>Monitoreo personalizado</h2><p>Propuesta de seguimiento periódico de una agenda, sector o región. Definimos juntos las fuentes, frecuencia y entregables.</p><a class="button" href="{mail('Consulta sobre monitoreo personalizado')}">Conversar sobre el servicio ↗</a></article></div><section class="about"><div><div class="meta">CONTACTO</div><h2>Joaquín Destéfano</h2></div><p>Director de Vértice Austral. Proyecto independiente, sin representación de ninguna institución pública o diplomática.<br><a href="mailto:{EMAIL}">{EMAIL}</a><br><a href="https://www.linkedin.com/in/jrdestefano/" rel="noopener noreferrer" target="_blank">LinkedIn ↗</a></p></section>'''
    write('servicios.html',layout('Servicios | Vértice Austral',services))
    write('404.html',layout('Página no encontrada | Vértice Austral','<div class="page-intro"><h1>Página no encontrada</h1><p>El recurso no está disponible.</p><a class="button" href="/index.html">Volver al radar</a></div>','/'))

if __name__=='__main__': build()
