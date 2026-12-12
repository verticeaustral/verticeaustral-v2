"""Datos simulados: RSS y respuestas con la forma y los vicios de un LLM real (extensas, con cifras inventadas, ids repetidos...)."""
import json
import re
from types import SimpleNamespace

try:
    import httpx
except ImportError:   # algunos espejos instalan el cliente HTTP con otro nombre
    import httpx2 as httpx
import anthropic

NOW = '2026-12-10T12:00:00+00:00'

ARG = {  # (portal, titular, extracto)
    'Clarín': [('El Gobierno envió al Congreso el proyecto de reforma tributaria', 'El Ejecutivo remitió el texto al Senado con cambios en Ganancias.'),
               ('Dólar hoy: cuánto cotiza el blue', 'El blue cerró estable.')],
    'La Nación': [('Reforma tributaria: el Gobierno mandó el proyecto al Senado', 'El texto propone cambios en Ganancias y plazos de implementación.'),
                  ('Jubilaciones de la ANSES: cuánto se cobra en diciembre', 'Los haberes suben 2,1%.')],
    'Infobae': [('Milei firmó el proyecto de reforma tributaria y lo envió al Congreso', 'La iniciativa llegó al Senado esta mañana.'),
                ('Clima en Buenos Aires: máxima de 31 grados', 'Jornada calurosa.')],
}
INTL = {
    'New York Times': [('Ukraine and Russia exchange prisoners in Istanbul talks', 'Both sides confirmed the swap after a day of negotiations.')],
    'The Guardian': [('Prisoner swap between Russia and Ukraine follows Istanbul talks', 'Officials said 200 detainees returned home.')],
    'El País': [('Rusia y Ucrania intercambian prisioneros tras las conversaciones de Estambul', 'El canje fue confirmado por ambas partes.')],
}


def rss(items):
    # Fechas RELATIVAS a la hora real: así las pruebas no dependen del día en que corren.
    from datetime import datetime, timedelta, timezone
    from email.utils import format_datetime
    now = datetime.now(timezone.utc)
    rows = ''.join(f'<item><title>{t}</title><link>https://ex.com/{abs(hash(t)) % 10**8}</link><description>{d}</description>'
                   f'<pubDate>{format_datetime(now - timedelta(hours=2 + i % 2))}</pubDate></item>' for i, (t, d) in enumerate(items))
    return f'<?xml version="1.0"?><rss version="2.0"><channel><title>x</title>{rows}</channel></rss>'.encode()


def feed_bytes(table):
    """Devuelve una función url->bytes para reemplazar feeds.fetch_bytes."""
    import config
    by_url = {}
    for mode, data in (('arg', ARG), ('intl', INTL)):
        for portal, urls in config.FEEDS[mode].items():
            for u in urls:
                by_url[u] = rss(data.get(portal, [])) if u == urls[0] else rss([])
    def fn(url):
        if url in table.get('fail', set()):
            raise OSError('caído')
        return by_url[url]
    return fn


def msg(text, stop='end_turn', tin=3000, tout=500):
    return SimpleNamespace(content=[SimpleNamespace(type='text', text=text)], stop_reason=stop,
                           usage=SimpleNamespace(input_tokens=tin, output_tokens=tout))


def http_error(status):
    req = httpx.Request('POST', 'https://api.anthropic.com/v1/messages')
    cls = anthropic.InternalServerError if status >= 500 else anthropic.RateLimitError
    return cls('boom', response=httpx.Response(status, request=req), body=None)


def ids_for(prompt, *needles):
    """Busca en el prompt los ids de los titulares que contengan cada fragmento."""
    out = []
    for n in needles:
        m = re.search(r'(F\d+) \|[^\n]*' + re.escape(n), prompt)
        assert m, f'no encontré {n}'
        out.append(m.group(1))
    return out


GOOD_WRITE = dict(
    coherente=True, titulo='La reforma tributaria llega al Senado con la política fiscal como telón de fondo',
    bajada='El Ejecutivo remitió su proyecto al Congreso y los tres medios lo cuentan desde ángulos distintos.',
    reconstruccion='El Gobierno envió al Senado un proyecto de reforma tributaria que modifica Ganancias y fija plazos de implementación. '
                   'Los tres medios coinciden en el hecho central: el texto fue firmado por el Presidente y remitido al Congreso esta mañana.',
    encuadres=['Clarín pone el acento en el envío al Congreso y en los cambios sobre Ganancias.',
               'La Nación subraya el contenido del texto y los plazos de implementación.',
               'Infobae destaca la firma presidencial como acto político.'],
    lectura_estrategica='El envío abre una negociación donde el Ejecutivo necesita votos que no controla. Hipótesis: el calendario de implementación funcionará como moneda de cambio con los gobernadores, '
                        'cuya capacidad de bloqueo depende de la coparticipación. La señal a seguir es la composición de la comisión que reciba el texto.',
    variables=['Composición de la comisión de Presupuesto', 'Posición de los gobernadores sobre coparticipación', 'Cambios al calendario de implementación'],
    limites='Solo se analizaron titulares y extractos RSS.')


def write_response(prompt, sel_ids, **over):
    d = dict(GOOD_WRITE)
    d.update(over)
    encs = d.pop('encuadres')
    d['medios'] = over.get('medios') or [{'id': i, 'encuadre': encs[k % len(encs)]} for k, i in enumerate(sel_ids)]
    return json.dumps(d, ensure_ascii=False)
