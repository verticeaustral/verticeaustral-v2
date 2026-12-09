"""Publicación local de un borrador después de revisión humana explícita."""
import argparse,json,re
from datetime import datetime,timezone
from engine import validate_event,safe_url
from generate import save
from render import DATA,build

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('id'); p.add_argument('--revisado',action='store_true',required=True)
    args=p.parse_args()
    if not re.fullmatch(r'\d{4}-\d{2}-\d{2}-(arg|intl)-v21',args.id): p.error('ID inválido')
    r=json.loads((DATA/'drafts'/f'report-{args.id}.json').read_text())
    if r['id']!=args.id or any(not safe_url(a['link']) for a in r['fuentes']): p.error('Fuentes o ID inválidos')
    validate_event(dict(comparable=True,acontecimiento=r['acontecimiento'],seleccion=[a['id'] for a in r['fuentes']],analisis=r['analisis']),r['fuentes'])
    r['revision_editorial']={'aprobado':True,'fecha':datetime.now(timezone.utc).isoformat()}
    save(DATA/f'report-{args.id}.json',r); build()
if __name__=='__main__': main()
