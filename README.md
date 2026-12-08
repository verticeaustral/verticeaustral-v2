# Vértice Austral 2.0

Observatorio independiente de inteligencia mediática. El sitio público es HTML estático, sin servidor Streamlit. La actualización editorial automatizada se ejecuta por separado en GitHub Actions.

## Publicar (sin contratar alojamiento)

1. Descomprimí el ZIP. Creá un repositorio de GitHub nuevo llamado `verticeaustral-v2` (preferentemente privado si todavía no decidiste la licencia; comprobá la cuota de Actions). Así no modificás la aplicación anterior. Subí el **contenido** de la carpeta descomprimida a la rama `main`, incluida la carpeta `.github/workflows` y el archivo `public/_headers`. No subas el ZIP como un único archivo. Con GitHub Desktop podés crear/publicar el repositorio, copiar los archivos a su carpeta local y hacer Commit + Push. Verificá que `public/index.html` y `.github/workflows/radar.yml` aparezcan en GitHub.
2. En Cloudflare: **Workers & Pages → Create application → Pages → Connect to Git / Import an existing Git repository**. Autorizá el repositorio nuevo. Elegí estos valores:

   | Opción | Valor |
   |---|---|
   | Project name | `verticeaustral` (o el disponible) |
   | Production branch | `main` |
   | Framework preset | None |
   | Build command | `exit 0` |
   | Build output directory | `public` |
   | Root directory | vacío / raíz del repositorio |
   | Environment variables | ninguna |

   Guardá y desplegá. Cloudflare asigna un subdominio `pages.dev`. La portada funciona aunque no hayas configurado Anthropic. No uses Workers con un servidor Python para este despliegue. No pongas la clave de Anthropic en Cloudflare ni en el HTML.
3. En GitHub, repositorio nuevo: **Settings → Secrets and variables → Actions → New repository secret**. Nombre `ANTHROPIC_API_KEY`, valor tu clave de Anthropic. No la pegues en el código, el chat o un commit. Desactivá la recarga automática si querés usar solo el crédito disponible.
4. En **Actions**, habilitá workflows si GitHub lo solicita. Abrí **Actualizar radar Vértice Austral → Run workflow → Run workflow**. El workflow usa permisos `contents: write` para guardar `data/` y `public/`; si tu organización o protección de rama impide el push, revisá esa política (no desactives controles de seguridad globales sin necesidad). Cuando se complete, verificá el log, los archivos de informes y el nuevo despliegue en Cloudflare. Si Cloudflare no recibe el evento de push, podés reintentar el despliegue desde el panel y revisar la integración Git.
5. Verificá el dominio en ventana privada, los enlaces a fuentes y las fechas. Solo después de comprobar el contenido real, relanzá la página. No es necesario desactivar el sitio anterior todavía. El enlace `streamlit.app` no es transferible a Cloudflare: compartí la nueva URL.

## Cómo funciona

- `config.py`: feeds originales, y temas/keywords editables en español e inglés.
- `engine.py`: extracción RSS, fecha UTC, deduplicación, selección de hasta cinco artículos por medio y llamada a Claude Haiku 4.5; valida esquema y referencias. El alias del modelo se puede configurar con `ANTHROPIC_MODEL`.
- `generate.py`: elige un tema por radar (Argentina e Internacional); exige al menos dos medios y tres artículos; genera como máximo un intento de API por modo/día en ejecuciones normales, usando estado persistente en `data/status.json`. Si una ejecución se cancela o no logra guardar el estado en GitHub, podría repetirse un intento. No reintenta automáticamente llamadas fallidas. No borra los informes anteriores.
- `render.py`: genera HTML, portada, archivo, páginas de cada informe, metodología, servicios y 404. `data/` contiene los JSON históricos; no se guardan resúmenes RSS completos.
- `.github/workflows/radar.yml`: cron diario a las 11:17 UTC (08:17 Buenos Aires), más ejecución manual. GitHub puede retrasar la ejecución y deshabilitar cron de repositorios públicos inactivos 60 días; el sitio estático continúa accesible con la última edición.
- `legacy/`: código Streamlit original sin modificar, conservado como referencia, no publicado por Cloudflare. Requiere sus dependencias anteriores y actualización del modelo si se vuelve a ejecutar.

## Costos y seguridad

Las visitas no llaman a Anthropic. El límite de salida es 2.000 tokens por informe, no hay reintentos del SDK y se acota el corpus. No es un límite monetario estricto: el precio depende del uso, el proveedor y los créditos. Comprobá el consumo real en Anthropic, empezá con un crédito bajo y sin recarga automática; revisar el presupuesto antes de ampliar la frecuencia. Cloudflare Pages y GitHub tienen cuotas y condiciones de uso que conviene controlar. No hay cobros ni formularios de terceros en esta versión: el contacto abre el cliente de correo del visitante (`mailto:`).

## Pruebas locales

Para ver el diseño sin API, abrí `public/index.html` en el navegador o ejecutá `python -m http.server 8000 --directory public` y visitá `http://localhost:8000`. No se necesitan dependencias para reconstruir el HTML existente: `python render.py`.

Para ejecutar el motor, instalá Python 3.12 y `pip install -r requirements.txt`; configurá `ANTHROPIC_API_KEY` en tu entorno y ejecutá `python generate.py`. Esta operación consume crédito si hay muestra suficiente.

Pruebas sin llamadas externas: `python -m unittest discover -s tests -v`.

## Pendientes antes de comercializar

- Primera ejecución real y revisión editorial de informes: el repositorio arranca sin informes para no inventar contenido.
- Verificar disponibilidad y condiciones de uso de cada RSS, en especial uso comercial. No se publica el contenido integral de los artículos.
- Confirmar posibles incompatibilidades laborales y la descripción profesional antes del relanzamiento.
- Elegir licencia explícita si se publica el código como open source (no se adjudica licencia automáticamente).
- Habilitar analítica web cuando esté publicado; si se inserta un script externo, ajustar la política CSP en `public/_headers` al proveedor elegido y revisar la privacidad.

### Identidad editorial

Newsreader y Libre Franklin se cargan desde Google Fonts (sin costo), con Georgia y Arial como alternativas si falla la conexión. La política CSP permite únicamente los orígenes de estilos y fuentes necesarios.
