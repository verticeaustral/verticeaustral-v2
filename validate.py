"""Validación en dos niveles. Críticos: se rechaza. Corregibles: se reparan localmente y se registran."""
import re

import config
from feeds import norm


class Critical(ValueError):
    """Error crítico: fuentes inexistentes, referencias inválidas, falta de diversidad, datos inventados, campos esenciales vacíos."""
    def __init__(self, code, msg):
        super().__init__(f'[{code}] {msg}')
        self.code = code


class NotComparable(Exception):
    """El modelo (en cualquiera de las dos etapas) concluyó que no hay un mismo hecho cubierto por dos medios. No es un error."""


def words(text): return len(str(text).split())


# ---------------- etapa 1: selección ----------------
def validate_selection(obj, pool):
    """Devuelve (acontecimiento, artículos elegidos, reparaciones) o lanza NotComparable / Critical."""
    fixes = []
    if type(obj.get('comparable')) is not bool:
        raise Critical('campo_faltante', 'comparable no es booleano')
    if not obj['comparable']:
        raise NotComparable('La etapa de selección no encontró un hecho común')
    event = obj.get('acontecimiento')
    if not isinstance(event, str) or not event.strip():
        raise Critical('campo_faltante', 'acontecimiento vacío con comparable=true')
    event = ' '.join(event.split())
    if len(event) > 240:                       # antes esto descartaba el informe entero
        event = event[:240].rsplit(' ', 1)[0].rstrip(' ,;:') + '…'
        fixes.append('acontecimiento truncado a 240 caracteres')
    ids = obj.get('ids')
    if not isinstance(ids, list) or any(not isinstance(i, str) for i in ids):
        raise Critical('referencia_invalida', 'ids no es una lista de textos')
    valid = {a['id']: a for a in pool}
    unknown = [i for i in ids if i not in valid]
    if unknown:
        raise Critical('fuente_inexistente', f'ids fuera del corpus: {unknown}')
    ids = list(dict.fromkeys(ids))             # duplicados
    if len(ids) != len(obj['ids']):
        fixes.append('ids duplicados eliminados')
    # exceso de artículos por medio o en total: se recorta, conservando diversidad
    per, first, rest = {}, [], []
    for i in ids:
        p = valid[i]['portal']
        per[p] = per.get(p, 0) + 1
        if per[p] == 1:
            first.append(i)
        elif per[p] <= config.MAX_PER_PORTAL:
            rest.append(i)
    kept = (first + rest)[:config.MAX_SOURCES]
    if len(kept) != len(ids):
        fixes.append(f'selección recortada de {len(ids)} a {len(kept)} artículos')
    kept = [i for i in ids if i in kept]
    selected = [valid[i] for i in kept]
    if len({a['portal'] for a in selected}) < 2:
        raise Critical('diversidad', 'se requieren al menos dos medios distintos')
    return event, selected, fixes


# ---------------- etapa 2: informe ----------------
URL_RE = re.compile(r'(https?://\S+|www\.\S+)', re.I)
NUM_RE = re.compile(r'\d[\d.,]*\d|\d')
QUOTE_RE = re.compile(r'[«“"]([^»”"]{4,})[»”"]')
SENT_RE = re.compile(r'(?<=[.!?…])\s+')


def _support_text(selected): return norm(' '.join(a['titulo'] + ' ' + a.get('resumen', '') for a in selected))


def _num_key(n): return re.sub(r'[.,]', '', n)


def clean_text(text, selected, fixes, label):
    """Elimina enlaces y quita las oraciones con cifras o citas que no surgen del material."""
    text = ' '.join(str(text).split())
    if URL_RE.search(text):
        text = ' '.join(URL_RE.sub('', text).split())
        fixes.append(f'{label}: enlace generado por el modelo eliminado')
    support = _support_text(selected)
    support_nums = {_num_key(n) for n in NUM_RE.findall(support)}
    kept = []
    for s in SENT_RE.split(text):
        bad_num = [n for n in NUM_RE.findall(s) if len(_num_key(n)) >= 2 and _num_key(n) not in support_nums]
        bad_quote = [q for q in QUOTE_RE.findall(s) if norm(q) not in support]
        if bad_num or bad_quote:
            fixes.append(f'{label}: oración eliminada por {"cifra" if bad_num else "cita"} sin respaldo en el material')
            continue
        kept.append(s)
    return ' '.join(kept).strip()


def total_words(a):
    return (words(a['titulo']) + words(a['bajada']) + words(a['reconstruccion']) + words(a['lectura_estrategica'])
            + words(a['limites']) + sum(words(m['encuadre']) for m in a['medios']) + sum(words(v) for v in a['variables']))


def validate_report(obj, selected):
    """Devuelve (analisis normalizado, avisos, reparaciones). Lanza NotComparable o Critical."""
    fixes, warns = [], []
    if type(obj.get('coherente')) is not bool:
        raise Critical('campo_faltante', 'coherente no es booleano')
    if not obj['coherente']:
        raise NotComparable('El redactor determinó que los artículos no describen el mismo hecho')
    out = {}
    for k in ('titulo', 'bajada', 'reconstruccion', 'lectura_estrategica'):
        v = obj.get(k)
        if not isinstance(v, str) or not v.strip():
            raise Critical('campo_faltante', f'campo esencial vacío: {k}')
        out[k] = clean_text(v, selected, fixes, k)
        if not out[k]:
            raise Critical('datos_inventados', f'{k} quedó vacío tras quitar contenido sin respaldo')
    lim = obj.get('limites')
    out['limites'] = clean_text(lim, selected, fixes, 'limites') if isinstance(lim, str) else ''
    if not out['limites']:
        out['limites'] = 'Análisis limitado a titulares y extractos de los feeds RSS.'
        warns.append('límites ausentes: se usó el texto estándar')

    valid = {a['id']: a for a in selected}
    seen, medios = set(), []
    for m in obj.get('medios') if isinstance(obj.get('medios'), list) else []:
        i = m.get('id') if isinstance(m, dict) else None
        if i not in valid:
            fixes.append(f'entrada de medios con id ajeno a la selección descartada ({i})')
            continue
        if i in seen:
            fixes.append(f'encuadre duplicado para {i} descartado')
            continue
        enc = clean_text(m.get('encuadre', ''), selected, fixes, f'encuadre {i}')
        if enc:
            seen.add(i); medios.append({'id': i, 'encuadre': enc})
    if len({valid[m['id']]['portal'] for m in medios}) < 2:
        raise Critical('diversidad', 'el informe no describe el encuadre de al menos dos medios distintos')
    for a in selected:
        if a['id'] not in seen:
            warns.append(f'sin encuadre para {a["id"]} ({a["portal"]})')
    out['medios'] = medios

    vars_ = [clean_text(v, selected, fixes, 'variable') for v in obj.get('variables', []) if isinstance(v, str)]
    out['variables'] = [v for v in vars_ if v][:4]
    if not out['variables']:
        warns.append('sin variables a monitorear')

    n = total_words(out)
    if n > config.WORDS_TRIM:                  # compactación local, sin nueva consulta
        out['variables'] = out['variables'][:2]
        fixes.append(f'extensión {n} palabras: variables reducidas a 2')
        n = total_words(out)
    if n > config.WORDS_ANOMALY:
        raise Critical('salida_anomala', f'extensión de {n} palabras, fuera de todo rango razonable')
    if n > config.WORDS_TARGET:
        warns.append(f'extensión {n} palabras (objetivo {config.WORDS_TARGET}); se publica igual')
    out['palabras'] = n
    return out, warns, fixes
