import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from datetime import datetime, timezone
import engine, generate, render


def articles():
    return [dict(id=f'F{i}',portal=p,titulo=t,resumen='inflación y economía',link=f'https://example.com/{i}',fecha='2026-12-08T09:00:00+00:00') for i,(p,t) in enumerate([('Clarín','Inflación y presupuesto'),('La Nación','Inflación y dólar'),('Infobae','Inflación en Argentina')],1)]


def analysis(items):
    return {'titulo':'PRUEBA: comparación <script>','sintesis':'Texto de prueba, no publicado','medios':[{'portal':a['portal'],'encuadre':'Descripción','tono':'Tono','limites':'Muestra limitada','fuentes':[a['id']]} for a in items], 'convergencias':'Comparación','escenarios':[{'titulo':'Escenario','descripcion':'Hipótesis','indicador':'Indicador','fuentes':[items[0]['id']]}], 'limitaciones':'Solo muestra de prueba'}


class Tests(unittest.TestCase):
    def test_topic(self):
        topic, selected=engine.choose_topic('arg',articles())
        self.assertEqual(topic,'Política económica')
        self.assertEqual(len(selected),3)
        self.assertEqual(engine.choose_topic('arg',articles()[:1]),(None,[]))
    def test_invalid_reference(self):
        a=articles(); r=analysis(a); engine.validate(r,a)
        r['medios'][0]['fuentes']=['F2']
        with self.assertRaises(ValueError): engine.validate(r,a)
    def test_url(self):
        self.assertTrue(engine.safe_url('https://example.com/news'))
        self.assertFalse(engine.safe_url('javascript:alert(1)'))
        self.assertFalse(engine.safe_url('https://user:pass@example.com'))
    def test_date(self):
        self.assertEqual(engine.entry_date({'published_parsed':(2026,12,8,9,0,0,1,342,0)}),datetime(2026,12,8,9,tzinfo=timezone.utc))
    def test_render_escape_and_archive(self):
        with tempfile.TemporaryDirectory() as tmp:
            data=Path(tmp)/'data'; data.mkdir(); public=Path(tmp)/'public'
            a=articles(); r={'id':'2026-12-08-arg','fecha':'2026-12-08','modo':'arg','tema':'Política económica','generado':'2026-12-08T12:00:00+00:00','modelo':'test','analisis':analysis(a),'fuentes':a,'sin_muestra':[]}
            (data/'report-2026-12-08-arg.json').write_text(json.dumps(r))
            with patch.object(render,'DATA',data),patch.object(render,'PUBLIC',public): render.build()
            html=(public/'informes/2026-12-08-arg.html').read_text()
            self.assertIn('&lt;script&gt;',html); self.assertIn('id="fuente-F1"',html)
            self.assertIn('informes/2026-12-08-arg.html',(public/'archivo.html').read_text())
    def test_daily_limit_and_failure_retains_report(self):
        with tempfile.TemporaryDirectory() as tmp:
            data=Path(tmp)/'data'; public=Path(tmp)/'public'
            a=articles(); result=dict(analysis(a), acontecimiento='Hecho de prueba', seleccion=[x['id'] for x in a])
            def collect(mode,now): return (a if mode=='arg' else [],set(),[])
            with patch.object(generate,'DATA',data),patch.object(render,'DATA',data),patch.object(render,'PUBLIC',public),patch.dict('os.environ',{'ANTHROPIC_API_KEY':'test','VERTICE_ALLOW_API':'1'}),patch.object(generate,'collect',side_effect=collect),patch.object(generate,'analyze',return_value=(result,{'entrada':1,'salida':1})) as api:
                self.assertEqual(generate.main(),0); self.assertEqual(generate.main(),0)
                self.assertEqual(api.call_count,1)
                self.assertEqual(len(list(data.glob('report-*.json'))),1)
                self.assertTrue((public/'index.html').exists())
                self.assertIn('Hecho de prueba',(public/'index.html').read_text())
                self.assertNotIn('titulares ficticios',(public/'index.html').read_text())
                self.assertTrue(list((public/'informes').glob('*.html')))
    def test_candidate_pool(self):
        self.assertEqual(len(engine.candidate_pool('arg',articles())),3)
        self.assertEqual(engine.candidate_pool('arg',articles()[:1]),[])

    def test_event_validation(self):
        a=articles(); r={'comparable':True,'acontecimiento':'Hecho de prueba','seleccion':['F1','F2','F3'],'analisis':analysis(a)}
        result, selected=engine.validate_event(r,a)
        self.assertEqual(len(selected),3)
        self.assertEqual(result['acontecimiento'],'Hecho de prueba')
        r['seleccion']=['F1']; self.assertRaises(engine.AnalysisError,engine.validate_event,r,a)

    def test_two_articles_same_portal(self):
        a=articles(); a[2]['portal']=a[0]['portal']
        report=analysis(a[:2]); report['medios'][0]['fuentes'].append('F3')
        response={'comparable':True,'acontecimiento':'Hecho de prueba','seleccion':['F1','F2','F3'],'analisis':report}
        result, selected=engine.validate_event(response,a)
        self.assertEqual(len(selected),3)
        self.assertEqual(len(result['medios']),2)
        report['medios'][0]['fuentes'].remove('F3')
        with self.assertRaises(engine.AnalysisError): engine.validate_event(response,a)
        response['seleccion']=['F1','F3']
        with self.assertRaises(engine.AnalysisError): engine.validate_event(response,a)

    def test_no_common_event(self):
        self.assertEqual(engine.validate_event({'comparable':False,'acontecimiento':'','seleccion':[],'analisis':None},articles()),(None,[]))
        with self.assertRaises(engine.AnalysisError):
            engine.validate_event({'comparable':False,'acontecimiento':'x','seleccion':[],'analisis':None},articles())

    def test_home_event_and_legacy(self):
        with tempfile.TemporaryDirectory() as tmp:
            data=Path(tmp)/'data'; data.mkdir(); public=Path(tmp)/'public'
            a=articles(); r={'id':'2026-12-08-arg-v21','fecha':'2026-12-08','modo':'arg','tema':'Hecho de prueba','acontecimiento':'Hecho de prueba','version_editorial':2,'revision_editorial':{'aprobado':True},'generado':'2026-12-08T12:00:00+00:00','modelo':'test','analisis':analysis(a),'fuentes':a,'sin_muestra':[]}
            (data/'report-new.json').write_text(json.dumps(r))
            old={**r,'id':'2026-12-08-arg','version_editorial':1}; (data/'report-old.json').write_text(json.dumps(old))
            with patch.object(render,'DATA',data),patch.object(render,'PUBLIC',public): render.build()
            html=(public/'index.html').read_text()
            self.assertIn('ANATOMÍA DE UNA NOTICIA',html)
            self.assertIn('https://example.com/1',html)
            self.assertNotIn('Panoramas temáticos anteriores',html)
            self.assertNotIn('titulares ficticios',html)
            self.assertTrue((public/'assets/editorial-21.css').exists())

    def test_no_key(self):
        with patch.dict('os.environ',{'ANTHROPIC_API_KEY':''}):
            with patch.object(generate,'collect') as collect:
                self.assertEqual(generate.main(),1); collect.assert_not_called()

if __name__=='__main__': unittest.main()
