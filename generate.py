"""Una ejecución diaria; un intento de API por región y fecha (Buenos Aires)."""
import json
import os
import sys
from datetime import datetime, timezone
from zoneinfo import ZoneInfo
from engine import MODEL, collect, candidate_pool, analyze, AnalysisError
from render import DATA, build


def save(path,obj):
    path.parent.mkdir(parents=True,exist_ok=True)
    tmp=path.with_suffix('.tmp')
    tmp.write_text(json.dumps(obj,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    tmp.replace(path)


def main():
    if os.getenv('VERTICE_ALLOW_API') != '1':
        print('Generación bloqueada: requiere autorización explícita.',file=sys.stderr)
        return 1
    if not os.getenv('ANTHROPIC_API_KEY'):
        print('Falta ANTHROPIC_API_KEY. No se harán consultas.',file=sys.stderr)
        return 1
    now=datetime.now(timezone.utc)
    day=now.astimezone(ZoneInfo('America/Argentina/Buenos_Aires')).date().isoformat()
    status_path=DATA/'status.json'
    status=json.loads(status_path.read_text()) if status_path.exists() else {}
    if status.get('fecha')!=day: status={'fecha':day,'modos':{}}
    errors=False
    for mode in ('arg','intl'):
        ident=f'{day}-{mode}-v21'
        path=DATA/f'report-{ident}.json'
        if path.exists():
            status['modos'][mode]={'estado':'publicado','intento_api':True}
            continue
        if status['modos'].get(mode,{}).get('intento_api'):
            print(f'{mode}: intento de API ya registrado hoy; no se repite.')
            if status['modos'][mode].get('estado') not in ('sin_muestra','publicado','borrador'): errors=True
            continue
        try:
            items, successful, feed_errors=collect(mode,now)
            for error in feed_errors: print('RSS:',error)
            candidates=candidate_pool(mode,items)
            if not candidates:
                status['modos'][mode]={'estado':'sin_muestra','intento_api':False}
                print(f'{mode}: muestra insuficiente; no se consume API.')
                continue
            status['modos'][mode]={'estado':'pendiente','intento_api':True}
            save(status_path,status)
            result,usage=analyze(mode,candidates)
            if result is None:
                status['modos'][mode]={'estado':'sin_muestra','intento_api':True}
                print(f'{mode}: no hay un acontecimiento común; no se publica. Tokens {usage}')
                continue
            topic=result.pop('acontecimiento')
            ids=set(result.pop('seleccion'))
            selected=[a for a in candidates if a['id'] in ids]
            from config import FEEDS
            report={'id':ident,'fecha':day,'modo':mode,'tema':topic,'acontecimiento':topic,'version_editorial':2,'generado':now.isoformat(),'modelo':MODEL,
                    'analisis':result,'fuentes':selected,
                    'sin_muestra':[p for p in FEEDS[mode] if p not in {a['portal'] for a in selected}], 'uso_tokens':usage}
            report['revision_editorial']={'aprobado':True,'tipo':'automatica','fecha':now.isoformat()}
            save(path,report)
            status['modos'][mode]={'estado':'publicado','intento_api':True}
            print(f'{mode}: publicado {ident}; tokens {usage}')
        except Exception as exc:
            attempted=status['modos'].get(mode,{}).get('intento_api',False)
            status['modos'][mode]={'estado':'error','intento_api':attempted}
            detail = str(exc) if isinstance(exc, AnalysisError) else ''
            if isinstance(getattr(exc, 'status_code', None), int):
                detail = f'HTTP {exc.status_code}'
            print(f'{mode}: {type(exc).__name__}: {detail}; se conserva el último informe.',file=sys.stderr, flush=True)
            errors=True
        finally: save(status_path,status)
    build()
    return int(errors)

if __name__=='__main__': sys.exit(main())
