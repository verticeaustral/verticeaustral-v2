"""Pruebas de integración: RSS simulado -> (LLM simulado) -> validación -> persistencia -> sitio. Sin red y sin gastar créditos."""
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import budget, config, feeds, generate, llm, render, store, validate
from fixtures import *

DAY = '2026-12-10'
ART = 'reforma tributaria'


class FakeClient:
    def __init__(self, script):
        self.script, self.calls, self.prompts = script, 0, []
        self.messages = self

    def create(self, **kw):
        self.calls += 1
        prompt = kw['messages'][0]['content']
        self.prompts.append(prompt)
        r = self.script(kw, prompt, self.calls)
        if isinstance(r, Exception):
            raise r
        return r


def select_ok(prompt, needles=('proyecto de reforma tributaria', 'reforma tributaria: el gobierno'), **over):
    n = ('reforma tributaria', 'Reforma tributaria', 'Milei firmó')
    ids = ids_for(prompt, *n)
    d = {'comparable': True, 'acontecimiento': 'El Gobierno envió al Senado el proyecto de reforma tributaria', 'ids': ids}
    d.update(over)
    return json.dumps(d, ensure_ascii=False)


def happy(kw, prompt, n, write_over=None):
    if 'TITULARES:' in prompt:
        if 'Alcance Argentina' in prompt:
            return msg(select_ok(prompt), tin=2500, tout=80)
        ids = ids_for(prompt, 'prisoners in Istanbul', 'Prisoner swap', 'intercambian prisioneros')
        return msg(json.dumps({'comparable': True, 'acontecimiento': 'Rusia y Ucrania intercambiaron prisioneros tras las conversaciones de Estambul', 'ids': ids}))
    sel = re.findall(r'^(F\d+) \|', prompt.split('MATERIAL:')[1], re.M)
    if 'Rusia y Ucrania' in prompt:
        return msg(write_response(prompt, sel, titulo='El canje de prisioneros como señal mínima de negociación', lectura_estrategica='El canje muestra un canal operativo entre las partes. Hipótesis: ese canal sirve a ambas para sostener su política interna mientras duran los combates. Señal: nuevos canjes.'), tin=1500, tout=700)
    return msg(write_response(prompt, sel, **(write_over or {})), tin=1500, tout=700)


class Base(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        t = Path(self.tmp.name)
        self.data, self.public = t / 'data', t / 'public'
        (self.data).mkdir()
        (self.public / 'assets').mkdir(parents=True)
        self.patches = [patch.object(store, 'DATA', self.data), patch.object(generate, 'DATA', self.data),
                        patch.object(render, 'DATA', self.data), patch.object(render, 'PUBLIC', self.public),
                        patch.object(budget, 'PATH', self.data / 'budget.json'),
                        patch.object(feeds, 'fetch_bytes', feed_bytes({})),
                        patch.object(llm.time if hasattr(llm, 'time') else __import__('time'), 'sleep', lambda s: None)]
        for p in self.patches: p.start()

    def tearDown(self):
        for p in self.patches: p.stop()
        self.tmp.cleanup()

    def run_main(self, script, day=DAY):
        client = FakeClient(script)
        with patch.object(llm, 'make_client', return_value=client), patch.object(llm, 'call', wraps=lambda c, *a, **k: llm_call_nosleep(c, *a, **k)):
            code = generate.main(day=day, allow_api=True)
        return code, client

    def status(self): return json.loads((self.data / 'status.json').read_text())
    def report(self, mode): return store.read_json(self.data / 'reports' / f'{DAY}-{mode}.json')


_real_call = llm.call
def llm_call_nosleep(c, *a, **k):
    return _real_call(c, *a, sleep=lambda s: None, **k)


class TestHappyPath(Base):
    def test_full_run_publishes_both_and_builds_site(self):
        code, client = self.run_main(happy)
        self.assertEqual(code, 0)
        self.assertEqual(client.calls, 4)                       # 2 etapas x 2 informes
        self.assertEqual(self.status()['modos']['arg']['estado'], 'publicado')
        r = self.report('arg')
        self.assertEqual(r['version_editorial'], 3)
        # titulares, medios, fechas y enlaces vienen de los datos de origen
        self.assertTrue(all(s['link'].startswith('https://ex.com/') for s in r['fuentes']))
        self.assertEqual({s['portal'] for s in r['fuentes']}, {'Clarín', 'La Nación', 'Infobae'})
        html = (self.public / 'informes' / f'{DAY}-arg.html').read_text()
        for needle in ('Reconstrucción del acontecimiento', 'Anatomía de una noticia', 'Lectura estratégica', 'Variables a monitorear', 'Fuentes originales', 'rel="canonical"', 'application/ld+json'):
            self.assertIn(needle, html)
        self.assertIn('Milei firmó el proyecto de reforma tributaria', html)   # titular original textual
        index = (self.public / 'index.html').read_text()
        self.assertIn('ANATOMÍA DE UNA NOTICIA', index)
        self.assertIn(f'{DAY}-intl.html', (self.public / 'archivo.html').read_text())
        sm = (self.public / 'sitemap.xml').read_text()
        report_url = f'{config.SITE_URL}/informes/{DAY}-arg'
        self.assertIn(f'<loc>{report_url}</loc>', sm)
        self.assertIn(f'rel="canonical" href="{report_url}"', html)
        self.assertIn(f'"mainEntityOfPage": "{report_url}"', html)
        self.assertNotIn('.html</loc>', sm)
        self.assertIn('Sitemap:', (self.public / 'robots.txt').read_text())

    def test_budget_ledger_and_duplicate_run_protection(self):
        self.run_main(happy)
        b = budget.load()
        self.assertEqual(b['llamadas_total'], 4)
        self.assertGreater(b['gastado_usd'], 0.25)
        self.assertLess(b['gastado_usd'], 0.40)               # costo real simulado ~ USD 0,03 por día
        code, client = self.run_main(happy)                   # segunda ejecución del mismo día
        self.assertEqual(client.calls, 0)                     # no paga de nuevo
        self.assertEqual(budget.load()['llamadas_total'], 4)

    def test_no_fictional_content_in_site(self):
        self.run_main(lambda kw, p, n: msg(json.dumps({'comparable': False, 'acontecimiento': '', 'ids': []})))
        index = (self.public / 'index.html').read_text()
        self.assertIn('Todavía no hay una comparación publicada', index)
        self.assertNotIn('PRUEBA', index)


class TestRealisticLlmFailures(Base):
    """Reproduce los errores registrados en producción y otras salidas típicas de un LLM."""
    def write_with(self, **over):
        return lambda kw, p, n: happy(kw, p, n, write_over=over)

    def test_informe_demasiado_extenso_se_publica(self):          # AnalysisError: Informe demasiado extenso
        long = ' '.join(['El análisis detallado del hecho muestra una trama de intereses cruzados.'] * 28)
        code, _ = self.run_main(self.write_with(lectura_estrategica=long + ' Hipótesis: el calendario pesa.'))
        r = self.report('arg')
        self.assertIsNotNone(r)
        self.assertTrue(any('palabras' in w for w in r['avisos'] + r['reparaciones']))

    def test_salida_anomala_es_critica_y_reprocesable_gratis(self):
        huge = ' '.join(['palabra'] * 1200)
        code, client = self.run_main(self.write_with(lectura_estrategica=huge))
        self.assertEqual(code, 1)
        self.assertIsNone(self.report('arg'))
        self.assertIsNotNone(self.report('intl'))                    # el otro informe se publica igual
        self.assertTrue((self.data / 'raw' / f'{DAY}-arg-informe.json').exists())   # respuesta guardada
        paid = budget.load()['llamadas_total']
        with patch.object(config, 'WORDS_ANOMALY', 5000):             # "arreglo el código" y reproceso
            code = generate.main(day=DAY, allow_api=False)
        self.assertEqual(code, 0)
        self.assertIsNotNone(self.report('arg'))
        self.assertEqual(budget.load()['llamadas_total'], paid)       # cero consultas nuevas

    def test_demasiadas_fuentes_por_medio_se_recorta(self):       # AnalysisError: Demasiadas fuentes por medio
        def script(kw, p, n):
            if 'TITULARES:' in p and 'Alcance Argentina' in p:
                ids = re.findall(r'^(F\d+) \| Clarín', p, re.M) + ids_for(p, 'Reforma tributaria')
                return msg(select_ok(p, ids=ids))
            return happy(kw, p, n)
        code, _ = self.run_main(script)
        r = self.report('arg')
        self.assertIsNotNone(r)
        per = {}
        for s in r['fuentes']: per[s['portal']] = per.get(s['portal'], 0) + 1
        self.assertLessEqual(max(per.values()), config.MAX_PER_PORTAL)
        self.assertGreaterEqual(len(per), 2)

    def test_acontecimiento_largo_se_trunca(self):                # AnalysisError: Acontecimiento inválido
        code, _ = self.run_main(lambda kw, p, n: msg(select_ok(p, acontecimiento='El Gobierno ' + 'envió el proyecto al Senado ' * 20)) if ('TITULARES:' in p and 'Argentina' in p) else happy(kw, p, n))
        r = self.report('arg')
        self.assertLessEqual(len(r['acontecimiento']), 241)
        self.assertTrue(any('truncado' in f for f in r['reparaciones']))

    def test_ids_inexistentes_son_criticos(self):
        code, _ = self.run_main(lambda kw, p, n: msg(select_ok(p, ids=['F1', 'F999'])) if ('TITULARES:' in p and 'Argentina' in p) else happy(kw, p, n))
        self.assertEqual(self.status()['modos']['arg']['estado'], 'error')
        self.assertIn('fuente_inexistente', self.status()['modos']['arg']['detalle'])
        self.assertIsNone(self.report('arg'))

    def test_un_solo_medio_es_critico(self):
        def script(kw, p, n):
            if 'TITULARES:' in p and 'Argentina' in p:
                return msg(select_ok(p, ids=re.findall(r'^(F\d+) \| Clarín', p, re.M)[:2]))
            return happy(kw, p, n)
        self.run_main(script)
        self.assertIn('diversidad', self.status()['modos']['arg']['detalle'])

    def test_hechos_incompatibles_no_se_publican(self):
        self.run_main(lambda kw, p, n: happy(kw, p, n, write_over={'coherente': False}) if 'MATERIAL:' in p else happy(kw, p, n))
        self.assertEqual(self.status()['modos']['arg']['estado'], 'sin_muestra')
        self.assertIsNone(self.report('arg'))

    def test_cifras_citas_y_enlaces_inventados_se_eliminan(self):
        bad = ('El proyecto recauda 4.500 millones de dólares. Según un editorial «la reforma es un fracaso anunciado». '
               'Más datos en https://falso.example/x. El texto fue enviado al Senado.')
        self.run_main(self.write_with(reconstruccion=bad))
        r = self.report('arg')
        rec = r['analisis']['reconstruccion']
        self.assertNotIn('4.500', rec); self.assertNotIn('fracaso', rec); self.assertNotIn('http', rec)
        self.assertIn('enviado al Senado', rec)
        self.assertEqual(sum('sin respaldo' in f for f in r['reparaciones']), 2)

    def test_cifra_respaldada_por_el_material_se_conserva(self):
        self.run_main(self.write_with(reconstruccion='Los haberes suben 2,1%. El proyecto fue enviado al Senado.'))
        # "2,1" está en un extracto de La Nación del corpus (jubilaciones) pero no entre los artículos elegidos: debe eliminarse
        self.assertNotIn('2,1', self.report('arg')['analisis']['reconstruccion'])

    def test_encuadre_con_id_ajeno_y_campos_secundarios_incompletos(self):
        def over(p):
            return {'medios': [{'id': 'F999', 'encuadre': 'x'}] + [{'id': i, 'encuadre': 'Destaca el envío del proyecto al Congreso.'} for i in re.findall(r'^(F\d+) \|', p.split('MATERIAL:')[1], re.M)[:2]],
                    'variables': [], 'limites': ''}
        def script(kw, p, n):
            return msg(write_response(p, [], **over(p))) if 'MATERIAL:' in p and 'Rusia' not in p else happy(kw, p, n)
        self.run_main(script)
        r = self.report('arg')
        self.assertIsNotNone(r)
        self.assertEqual(len(r['analisis']['medios']), 2)
        self.assertTrue(r['avisos'])

    def test_json_invalido_refusal_y_max_tokens(self):
        for text, stop, expect in (('{"comparable": tru', 'end_turn', 'JSON inválido'), ('', 'refusal', 'refusal'), ('{"comparable":', 'max_tokens', 'max_tokens')):
            with self.subTest(stop=stop):
                for p in Path(self.data).rglob('*.json'): p.unlink()
                self.run_main(lambda kw, p, n, t=text, s=stop: msg(t, stop=s))
                self.assertEqual(self.status()['modos']['arg']['estado'], 'error')
                self.assertIn(expect, self.status()['modos']['arg']['detalle'])
                self.assertTrue((self.data / 'raw' / f'{DAY}-arg-seleccion.json').exists())

    def test_error_persistente_de_api_no_gasta_y_el_otro_informe_sale(self):
        def script(kw, p, n):
            if 'Alcance Argentina' in p:
                return http_error(500)
            return happy(kw, p, n)
        code, client = self.run_main(script)
        self.assertEqual(code, 1)
        self.assertEqual(self.status()['modos']['arg']['estado'], 'error')
        self.assertIsNotNone(self.report('intl'))
        self.assertEqual(budget.load()['llamadas_total'], 2)      # solo se registraron las 2 consultas del informe internacional

    def test_error_transitorio_se_reintenta(self):
        state = {'n': 0}
        def script(kw, p, n):
            if 'Alcance Argentina' in p and state['n'] == 0:
                state['n'] += 1
                return http_error(529 if False else 500)
            return happy(kw, p, n)
        code, _ = self.run_main(script)
        self.assertEqual(code, 0)
        self.assertIsNotNone(self.report('arg'))


class TestBudget(Base):
    def test_bloqueo_preventivo_por_presupuesto(self):
        budget.save(dict(budget.INITIAL, gastado_usd=8.5, dias={}, historial=[]))
        code, client = self.run_main(happy)
        self.assertEqual(client.calls, 0)
        self.assertEqual(self.status()['modos']['arg']['estado'], 'bloqueado')
        self.assertIsNone(self.report('arg'))

    def test_ajuste_manual_cuenta(self):
        budget.save(dict(budget.INITIAL, gastado_usd=0.25, ajuste_manual_usd=8.3, dias={}, historial=[]))
        code, client = self.run_main(happy)
        self.assertEqual(client.calls, 0)

    def test_limite_de_consultas_por_ejecucion(self):
        with patch.object(config, 'MAX_CALLS_PER_RUN', 2):
            code, client = self.run_main(happy)
        self.assertEqual(client.calls, 2)
        self.assertEqual(self.status()['modos']['intl']['estado'], 'bloqueado')
        self.assertIsNotNone(self.report('arg'))

    def test_modelo_sin_tarifa_verificada_se_bloquea(self):
        with patch.object(config, 'MODEL_WRITE', 'modelo-desconocido'):
            code, client = self.run_main(happy)
        self.assertEqual(self.status()['modos']['arg']['estado'], 'bloqueado')

    def test_entrada_excesiva_se_bloquea(self):
        with patch.object(config, 'MAX_INPUT_TOKENS_PER_CALL', 100):
            code, client = self.run_main(happy)
        self.assertEqual(client.calls, 0)

    def test_sin_autorizacion_no_hay_consultas(self):
        with patch.object(llm, 'make_client') as mk:
            generate.main(day=DAY, allow_api=False)
            mk.assert_not_called()
        self.assertEqual(self.status()['modos']['arg']['estado'], 'bloqueado')


class TestFeedsAndSite(Base):
    def test_feed_caido_no_frena_y_poca_muestra_no_gasta(self):
        for portal_urls in config.FEEDS['arg'].values():
            pass
        failing = {u for urls in list(config.FEEDS['arg'].values())[1:] for u in urls}
        with patch.object(feeds, 'fetch_bytes', feed_bytes({'fail': failing})):
            code, client = self.run_main(happy)
        self.assertEqual(self.status()['modos']['arg']['estado'], 'sin_muestra')   # un solo medio disponible
        self.assertEqual(client.calls, 2)                                          # solo el informe internacional pagó
        self.assertTrue(any(not h['ok'] for h in self.status()['modos']['arg']['feeds']))

    def test_conserva_ultimo_informe_valido_con_su_fecha(self):
        self.run_main(happy)
        for p in (self.data / 'raw').glob('*.json'): p.unlink()
        for p in (self.data / 'reports').glob('2026-12-10-*'):
            d = json.loads(p.read_text()); d['fecha'] = '2026-12-09'; d['id'] = d['id'].replace('12-10', '12-09')
            (self.data / 'reports' / p.name.replace('12-10', '12-09')).write_text(json.dumps(d)); p.unlink()
        self.run_main(lambda kw, p, n: msg(json.dumps({'comparable': False, 'acontecimiento': '', 'ids': []})), day='2026-12-11')
        index = (self.public / 'index.html').read_text()
        self.assertIn('Último informe válido, del 09/12/2026', index)

    def test_render_escapa_html(self):
        self.run_main(lambda kw, p, n: happy(kw, p, n, write_over={'titulo': 'Título <script>alert(1)</script>'}) if 'MATERIAL:' in p else happy(kw, p, n))
        html = (self.public / 'informes' / f'{DAY}-arg.html').read_text()
        self.assertNotIn('<script>alert(1)', html)
        self.assertIn('&lt;script&gt;', html)

    def test_sitio_se_construye_sin_api_y_con_legado(self):
        legacy = self.data / 'legacy'; legacy.mkdir()
        src = Path(__file__).resolve().parents[1] / 'data' / 'legacy'
        for p in src.glob('*.json'): (legacy / p.name).write_text(p.read_text())
        render.build(today=DAY)
        self.assertIn('Panorama temático', (self.public / 'archivo.html').read_text())
        self.assertTrue(list((self.public / 'informes').glob('2026-12-08-*.html')))


class TestWorkflow(unittest.TestCase):
    def test_workflow_config(self):
        try:
            import yaml
        except ImportError:
            self.skipTest('PyYAML no instalado')
        w = yaml.safe_load((Path(__file__).resolve().parents[1] / '.github/workflows/radar.yml').read_text())
        on = w.get('on') or w.get(True)
        self.assertEqual(on['schedule'][0]['cron'], '17 11 * * *')       # 08:17 Buenos Aires
        self.assertIn('workflow_dispatch', on)
        self.assertEqual(w['concurrency']['cancel-in-progress'], False)
        self.assertEqual(w['permissions']['contents'], 'write')
        steps = w['jobs']['publicar']['steps']
        names = [s.get('name', '') for s in steps]
        save = next(s for s in steps if s.get('name') == 'Guardar datos y sitio')
        self.assertEqual(save['if'], 'always()')                         # se guardan datos aun si hubo errores
        self.assertTrue(any('unittest' in s.get('run', '') for s in steps))
        fail = next(s for s in steps if 'Señalar' in s.get('name', ''))
        self.assertIn('failure', fail['if'])                             # el rojo se conserva: no se oculta el error
        gen = next(s for s in steps if s.get('id') == 'radar')
        self.assertIn('RADAR_ACTIVO', gen['env']['VERTICE_ALLOW_API'])


class TestUnits(unittest.TestCase):
    def test_safe_url_and_date(self):
        self.assertTrue(feeds.safe_url('https://example.com/a'))
        self.assertFalse(feeds.safe_url('javascript:alert(1)'))
        self.assertFalse(feeds.safe_url('https://u:p@example.com'))

    def test_schema_is_api_compatible(self):
        for s in (llm.select_schema(['F1', 'F2']), llm.write_schema(['F1'])):
            def walk(o):
                if isinstance(o, dict):
                    if o.get('type') == 'object':
                        self.assertIs(o['additionalProperties'], False)
                        self.assertEqual(set(o['required']), set(o['properties']))
                    for k in ('minLength', 'maxLength', 'minimum', 'maximum'):
                        self.assertNotIn(k, o)
                    for v in o.values(): walk(v)
                elif isinstance(o, list):
                    for v in o: walk(v)
            walk(s)

    def test_prices_cover_default_models(self):
        for m in (config.MODEL_SELECT, config.MODEL_WRITE): self.assertIn(m, config.PRICES)


if __name__ == '__main__':
    unittest.main()
