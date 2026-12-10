# Vértice Austral 3.0

Comparación diaria de cómo distintos medios cubren un mismo acontecimiento. Sitio estático en Cloudflare Pages; la generación corre en GitHub Actions a las 8:17 (Buenos Aires). Las visitas nunca llaman a la API.

## Cómo funciona (una pasada por informe, Argentina e Internacional por separado)

1. **Código determinista** (`feeds.py`): lee RSS, normaliza, deduplica, arma una lista corta de titulares de las últimas 24 h. Un feed caído no frena a los demás.
2. **Etapa 1, modelo barato** (`claude-haiku-5-5`): elige UN hecho cubierto por al menos dos medios. Responde solo ids (JSON Schema).
3. **Etapa 2, modelo de redacción** (`claude-sonnet-5-5`): verifica que sea el mismo hecho y redacta con el marco de `doctrina_editorial.md`. Titulares, medios, fechas y enlaces los pone el código, no el modelo.
4. **Validación** (`validate.py`): errores críticos se rechazan; desviaciones corregibles se reparan localmente (sin pagar de nuevo).
5. **Publicación** (`render.py`): HTML + sitemap + robots. Si no hay comparación válida, queda el último informe válido con su fecha.

Toda respuesta paga se guarda en `data/raw/` **antes** de validarla. Si la validación falla, `python reprocess.py` la revalida gratis.

## Qué es crítico y qué se corrige

| Crítico (no se publica) | Corregible (se publica, queda registrado en `reparaciones`/`avisos`) |
|---|---|
| ids inexistentes, un solo medio, hechos incompatibles, campos esenciales vacíos, salida anómala (>1000 palabras), stop_reason ≠ end_turn | exceso de palabras, hasta 2 artículos por medio (se recorta), acontecimiento largo (se trunca), enlaces/cifras/citas sin respaldo (se elimina la oración), variables o límites faltantes |

## Control de gasto (`budget.py`, `data/budget.json`)

Tarifas verificadas el 2026-12-10: Haiku 5.5 USD 0,10/0,50 y Sonnet 5.5 USD 2/10 por millón de tokens (entrada/salida). Antes de cada consulta se calcula el peor caso y se bloquea si supera lo disponible (tope USD 10 menos reserva de 1,50), si se pasan 4 consultas por ejecución o por día, o si el modelo no tiene tarifa cargada. El gasto se asienta en el acto. Es una estimación local: **la consola de Anthropic manda**. Si difiere, sumá la diferencia en `ajuste_manual_usd`.

## Instalación (una sola vez)

1. En tu repo `verticeaustral-v2`, reemplazá todo el contenido con el de este ZIP (misma estructura, incluida `.github/workflows/radar.yml`). Borrá del repo el ZIP viejo y `engine.py`, `approve.py`, `DIA-2.md`, `tests/test_radar.py` si quedaran. Con GitHub Desktop: copiar archivos, Commit, Push.
2. Settings → Secrets and variables → Actions → **Secrets**: `ANTHROPIC_API_KEY` (ya la tenés).
3. Mismo lugar → pestaña **Variables** → New repository variable: `RADAR_ACTIVO` = `true`. Es el interruptor general: si lo borrás o ponés otro valor, el workflow solo reconstruye el sitio y no paga nada.
4. En la consola de Anthropic, **fijá un límite de gasto mensual de USD 5** (Settings → Limits) y desactivá la recarga automática. Es el único tope duro real.
5. Cloudflare Pages ya está configurado (Build command `exit 0`, output `public`). Si cambiás de dominio, editá `SITE_URL` en `config.py`.

## Comprobación única en producción

Actions → *Radar diario* → Run workflow → `normal`. Debe costar unos USD 0,03. Verificá: (a) el paso "Generar informes" termina en verde, (b) `data/reports/` tiene uno o dos JSON, (c) en `data/status.json` los dos modos dicen `publicado` o `sin_muestra` (ambos son resultados sanos), (d) `data/budget.json` muestra el gasto, (e) la portada en ventana privada, con los enlaces a las fuentes. Si dice `error`, abrí `data/raw/` y el log, y corré **Run workflow → reprocesar** después de que se corrija el código: no paga.

## Pruebas

`pip install -r requirements.txt pyyaml && python3 -m unittest discover -s tests -v` (sin red, sin créditos). Para reconstruir el sitio sin API: `python3 render.py`.
