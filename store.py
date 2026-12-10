"""Persistencia en archivos JSON dentro del repositorio (GitHub es la base de datos)."""
import json
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent
DATA = ROOT / 'data'


def read_json(path, default=None):
    try:
        return json.loads(Path(path).read_text(encoding='utf-8'))
    except FileNotFoundError:
        return default


def write_json(path, obj):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix('.tmp')
    tmp.write_text(json.dumps(obj, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    tmp.replace(path)


def report_path(ident): return DATA / 'reports' / f'{ident}.json'
def raw_path(day, mode, stage): return DATA / 'raw' / f'{day}-{mode}-{stage}.json'


def load_reports():
    """Informes válidos (formato 3) y panoramas heredados (formato 1), más nuevos primero."""
    out = []
    for p in (DATA / 'reports').glob('*.json'):
        r = read_json(p)
        if r:
            out.append(r)
    for p in (DATA / 'legacy').glob('*.json'):
        r = read_json(p)
        if r:
            r['legacy'] = True
            out.append(r)
    return sorted(out, key=lambda r: (r['fecha'], r.get('generado', ''), r['modo']), reverse=True)


def prune_raw(today, keep_days):
    limit = (datetime.fromisoformat(today) - timedelta(days=keep_days)).date().isoformat()
    for p in (DATA / 'raw').glob('*.json'):
        if p.name[:10] < limit:
            p.unlink()


def now_utc(): return datetime.now(timezone.utc)
