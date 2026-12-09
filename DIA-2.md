# Actualización día 2
Reemplazar los archivos del paquete conservando sus rutas, incluido .github/workflows/radar.yml. No subir el ZIP como archivo al repositorio. La carpeta public ya está regenerada. No hace falta ejecutar la API para desplegarla.

La generación programada queda desactivada. Para generar borradores, ejecutar manualmente el workflow con autorizar_api marcado, solo tras comprobar saldo y presupuesto. Hasta dos consultas por ejecución diaria; no es un límite monetario garantizado. Los borradores quedan en data/drafts, fuera de public. Si el repositorio es público, los borradores también serán visibles en GitHub.

Revisar cada borrador: mismo hecho, actores y fecha, enlaces y titulares originales, evidencia de encuadres, límites RSS, inferencias y escenarios. Corregir JSON si corresponde. Para aprobar localmente: python approve.py ID --revisado (sin prefijo report- ni extensión). Subir el JSON aprobado de data y los HTML regenerados de public. No aprobar sin revisión humana. No se verifica semánticamente el hecho ni se consultan enlaces automáticamente.

Pruebas locales: python -m unittest discover -s tests -v. Render gratuito: python render.py. Los panoramas antiguos se conservan en el archivo, no en portada. No hay nuevos informes reales incluidos.
