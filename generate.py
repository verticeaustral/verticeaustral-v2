"""Orquestador diario. Cada informe (arg / intl) es independiente: si uno falla, el otro se publica igual.
Regla de oro: toda respuesta paga se guarda cruda en data/raw ANTES de validarla, y nunca se paga dos veces la misma etapa."""
import json
import os
import sys
from zoneinfo import ZoneInfo

import budget
import config
import feeds
import llm
import render
import validate
from store import DATA, now_utc, prune_raw, raw_path, read_json, report_path, write_json


def _log(*a): print(*a, flush=True)


def _slim(a, with_summary=False):
    d = {k: a[k] for k in ('id', 'portal', 'titulo', 'link', 'fecha')}
    if with_summary:
        d['resumen'] = a.get('resumen', '')[:200]
    return d


def _paid_stage(stage, mode, day, guard, client, model, system, user, schema, max_tokens, corpus):
    """Devuelve la respuesta cruda: la guardada si existe (gratis) o una consulta nueva (paga, con guardas)."""
    p = raw_path(day, mode, stage)
    saved = read_json(p)
    if saved and saved.get('stop_reason') == 'end_turn':      # una respuesta cortada no sirve: se vuelve a pedir
        _log(f'{mode}/{stage}: se reutiliza la respuesta guardada; sin costo.')
        return saved
    if client is None:
        raise budget.BudgetBlocked('Consultas pagas no autorizadas en esta ejecución.')
    guard.check(model, system + user, max_tokens)
    raw = llm.call(client, model, system, user, schema, max_tokens)
    c = guard.record(model, mode, stage, raw['uso']['entrada'], raw['uso']['salida'])
    raw.update({'dia': day, 'modo': mode, 'etapa': stage, 'costo_usd': round(c, 6), 'corpus': corpus})
    write_json(p, raw)    # primero guardar, después validar
    _log(f"{mode}/{stage}: {model} stop={raw['stop_reason']} in={raw['uso']['entrada']} out={raw['uso']['salida']} USD {c:.5f}")
    return raw


def run_mode(mode, day, now, guard, client, report_cache=None):
    """Devuelve un dict de estado. Nunca lanza: los errores se registran para el diagnóstico."""
    ident = f'{day}-{mode}'
    if report_path(ident).exists():
        return {'estado': 'publicado', 'detalle': 'ya existía'}
    state = {'estado': 'error'}
    try:
        # ---- etapa 1: selección del hecho ----
        saved1 = read_json(raw_path(day, mode, 'seleccion'))
        if saved1:
            pool, health = saved1['corpus'], []
        else:
            if client is None:
                return {'estado': 'bloqueado', 'detalle': 'sin autorización para consultas pagas'}
            articles, health = feeds.collect(mode, now)
            pool = feeds.candidate_pool(mode, articles)
            state['feeds'] = health
            if not pool:
                return {'estado': 'sin_muestra', 'detalle': 'material insuficiente: menos de dos medios con artículos', 'feeds': health}
        raw1 = _paid_stage('seleccion', mode, day, guard, client, config.MODEL_SELECT, llm.SELECT_SYSTEM,
                           llm.select_prompt(mode, pool), llm.select_schema([a['id'] for a in pool]),
                           config.MAX_TOKENS_SELECT, [_slim(a) | {'resumen': ''} for a in pool])
        state['feeds'] = state.get('feeds') or health
        event, selected, fixes1 = validate.validate_selection(llm.parse(raw1), pool)
        # ---- etapa 2: redacción ----
        saved2 = read_json(raw_path(day, mode, 'informe'))
        full = {a['id']: a for a in pool}
        sel_full = saved2['corpus'] if saved2 else [full[a['id']] for a in selected]
        raw2 = _paid_stage('informe', mode, day, guard, client, config.MODEL_WRITE, llm.system_write(),
                           llm.write_prompt(event, sel_full), llm.write_schema([a['id'] for a in sel_full]),
                           config.MAX_TOKENS_WRITE, [_slim(a, True) for a in sel_full])
        analysis, warns, fixes2 = validate.validate_report(llm.parse(raw2), sel_full)
        report = {'id': ident, 'fecha': day, 'modo': mode, 'version_editorial': 3, 'acontecimiento': event,
                  'generado': now.isoformat(), 'modelos': {'seleccion': raw1['modelo'], 'informe': raw2['modelo']},
                  'analisis': analysis, 'fuentes': [_slim(a) for a in sel_full], 'avisos': warns, 'reparaciones': fixes1 + fixes2,
                  'uso': {'usd': round(raw1.get('costo_usd', 0) + raw2.get('costo_usd', 0), 6),
                          'tokens': {k: raw1['uso'][k] + raw2['uso'][k] for k in ('entrada', 'salida')}}}
        write_json(report_path(ident), report)
        _log(f'{mode}: PUBLICADO {ident}; palabras={analysis["palabras"]}; avisos={warns}; reparaciones={fixes1 + fixes2}')
        return {'estado': 'publicado', 'feeds': state.get('feeds', [])}
    except validate.NotComparable as ex:
        _log(f'{mode}: sin comparación válida hoy ({ex}).')
        return {'estado': 'sin_muestra', 'detalle': str(ex), 'feeds': state.get('feeds', [])}
    except budget.BudgetBlocked as ex:
        _log(f'{mode}: BLOQUEADO por control de gasto: {ex}')
        return {'estado': 'bloqueado', 'detalle': str(ex)}
    except (validate.Critical, llm.OutputError) as ex:
        _log(f'{mode}: ERROR de validación: {ex} (respuesta guardada en data/raw; reprocesable gratis)')
        return {'estado': 'error', 'detalle': str(ex), 'feeds': state.get('feeds', [])}
    except Exception as ex:   # API caída, red, etc.
        code = getattr(ex, 'status_code', None)
        _log(f'{mode}: ERROR {type(ex).__name__}' + (f' HTTP {code}' if code else ''))
        return {'estado': 'error', 'detalle': f'{type(ex).__name__}' + (f' HTTP {code}' if code else ''), 'feeds': state.get('feeds', [])}


def main(day=None, allow_api=None):
    now = now_utc()
    day = day or now.astimezone(ZoneInfo('America/Argentina/Buenos_Aires')).date().isoformat()
    if allow_api is None:
        allow_api = os.getenv('VERTICE_ALLOW_API') == '1' and bool(os.getenv('ANTHROPIC_API_KEY'))
    client = llm.make_client() if allow_api else None
    if not allow_api:
        _log('Consultas pagas desactivadas: solo se reprocesan respuestas guardadas y se reconstruye el sitio.')
    guard = budget.Guard(day)
    _log(f'Presupuesto: gastado USD {budget.spent(guard.b):.4f} · disponible hasta la reserva USD {budget.remaining(guard.b):.4f}')
    status = {'fecha': day, 'ejecutado': now.isoformat(), 'modos': {}}
    for mode in config.NAMES:
        status['modos'][mode] = run_mode(mode, day, now, guard, client)
        write_json(DATA / 'status.json', status)
    prune_raw(day, config.KEEP_RAW_DAYS)
    render.build(today=day)
    return 1 if any(m['estado'] == 'error' for m in status['modos'].values()) else 0


if __name__ == '__main__':
    arg = sys.argv[1] if len(sys.argv) > 1 else None
    sys.exit(main(day=arg))
