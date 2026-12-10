"""Revalida gratis las respuestas ya pagadas (data/raw) y reconstruye el sitio. No hace consultas pagas.
Uso: python reprocess.py [AAAA-MM-DD]"""
import sys
import generate
sys.exit(generate.main(day=sys.argv[1] if len(sys.argv) > 1 else None, allow_api=False))
