# Miguel Rosas · Simulación numérica

El inglés abre en `/` y el español en `/es/`. Las rutas, las traducciones y los metadatos se generan a partir de las mismas fuentes. El sitio publicado solo necesita archivos estáticos.

## Revisión local

Usar Python 3.10 o superior con las dependencias de `requirements.txt`. Desde la raíz de la rama de rediseño, ejecutar en un entorno virtual:

```sh
python3 -m pip install -r requirements.txt
python3 tools/build.py
python3 tools/check.py
python3 tools/offline.py
```

La primera compilación crea `public/` y `.generated/`. El último paso crea `preview/`, con rutas relativas. Son directorios regenerables. No guardar originales allí.

- Abrir `preview/index.html` directamente desde el disco. Las vistas `desktop.html`, `tablet.html` y `mobile.html` en esa carpeta contienen la web interactiva en ventanas de 1440 × 900, 820 × 1180 y 390 × 844.
- Para probar por HTTP, ejecutar `python3 -m http.server 1313 --bind 127.0.0.1 --directory public` y visitar [la portada](http://127.0.0.1:1313/). El servidor solo debe exponer el directorio compilado.
- `node tools/controls.cjs` comprueba la lógica de controles con elementos simulados. Con el servidor activo, Chromium con soporte H.264 y Playwright para Node, ejecutar `node tools/review.cjs` en otra terminal. La variable `CHROMIUM` permite indicar la ruta del ejecutable. La prueba recorre las rutas del sitemap en cuatro anchos, revisa los controles y guarda capturas en `review/`. Inspeccionar las composiciones, corregir y volver a ejecutar. Este paso requiere un navegador funcional.

## Edición

- `web/en.yaml` y `web/es.yaml` contienen los textos generales. La dirección de contacto se lee de `content/_index.md` y los perfiles de `content/authors/admin/_index.md`. Los enlaces de contacto abren el cliente de correo del visitante. No hay almacenamiento de consultas.
- `web/templates/` contiene las plantillas Jinja. En `web/static/site.css`, las variables de `:root` definen paleta y espaciados. Heros regular y bold se sirven en WOFF2 desde el propio sitio. Los controles viven en `web/static/site.js`.
- Para agregar una publicación, crear `content/publication/<slug>/index.md` con el mismo encabezado que las existentes. Incluir título original, lista completa de autores, fecha ISO entre comillas, publicación, DOI como URL o enlace al PDF y resúmenes en ambos idiomas. Usar solo trabajos publicados. El generador conserva las rutas bibliográficas antiguas mediante redirecciones a Investigación.
- Para regenerar los PDF públicos, usar `python3 tools/cv.py` con XeLaTeX, fontspec y TeX Gyre Heros. Revisar que cada idioma ocupe una página y no incluya identificadores personales, domicilio ni contactos de terceros. El PDF anterior fue retirado de la salida, sin reescribir el historial Git.

## Servicios, notas y consultas

Los archivos `web/topics-es.yaml` y `web/topics-en.yaml` comparten claves. Cada entrada tiene una ruta por idioma, un título, una descripción y enlaces a otras páginas en `related`. Las notas definen `sections`. Los estudios definen `question`, `example`, `inputs`, `delivery` y `check`. Enlazar los temas nuevos desde las páginas existentes. La verificación comprueba que se pueda llegar a cada página desde la portada en su idioma.

Los botones de cotización al final de los estudios, notas y casos abren un borrador con el tema de la página en el asunto. Para medir consultas, contar los correos recibidos por tema, descontando duplicados. El visitante puede editar el asunto. No se guardan clics, formularios ni datos de visitantes en el sitio. En Search Console, comparar impresiones, clics y consultas por página e idioma en periodos equivalentes. Un correo por sí solo no identifica el canal por el que llegó el visitante.

La URL de referencia en `config/_default/hugo.yaml` debe coincidir con el destino final de la redirección de producción. Esta dirección se usa en los metadatos, el sitemap y robots.txt.

## Nuevo caso

Usar únicamente demostraciones conceptuales propias. Mantener fuera del repositorio y de sus ramas todo material sensible de empresas u operaciones. Revisar también geometrías, cifras, ubicaciones, logotipos, audio, rótulos, miniaturas y metadatos. La lista de publicación controla el sitio generado, pero no oculta archivos en GitHub.


1. Una vez revisado el material, agregar el identificador a `web/public-cases.txt`. Crear una carpeta en `web/cases/` con identificador permanente en minúsculas y guiones. Usar un caso existente como estructura. La carpeta define la dirección en ambos idiomas.
2. Preparar `meta.yaml` con orden de catálogo, orden de portada, método, duración ISO 8601, velocidad de reproducción relativa al tiempo simulado y fecha de creación. Anotar en `cover_size` el ancho y alto de `cover.webp` en píxeles como `[ancho, alto]`. Incluir en `charts` una fila por gráfico con clave de datos, unidad, límite del eje y decimales. Registrar por separado en `upload_date` la fecha y hora de la primera publicación del video en el sitio, con zona horaria y entre comillas (por ejemplo, `'2026-12-26T13:48:39-03:00'`). Conservar esa fecha al actualizar la ficha.
3. Incorporar solo magnitudes autorizadas a `results.json`. Los arreglos siguen el orden de las configuraciones. En `en.yaml` y `es.yaml`, cada entrada de `plots` define título y etiquetas. Usar `capability` para explicar en primera persona qué decisión permite evaluar la simulación, `seo` para el título de búsqueda, `summary` para la descripción y `field` para una pregunta y una propuesta de comprobación. En el texto, expresiones como `{power[0]:.2f}` insertan una cifra de ese archivo. El formato regional se aplica al compilar.
4. Incluir `video.mp4` completo sin deformar, `poster.webp` vertical, `clip.mp4` silencioso sin títulos y `cover.webp` como portada. Usar H.264 y fast start. Para conservar las velocidades, seleccionar cuadros de la secuencia original. Crear `share-en.jpg` y `share-es.jpg` con `python3 tools/share.py` (ImageMagick y fuentes TeX Gyre). Ajustar las vistas previas si el título es largo.
5. Comprobar el contexto industrial, método, condiciones comparables, incertidumbres y alcance. Una imagen de ambiente no acredita una instalación real. No añadir información de prospección ni material de clientes. Ejecutar la compilación y pruebas locales.

Los agregados públicos de los cuatro casos iniciales se pueden actualizar con `python3 tools/results.py /ruta/a/LinkedInShowcase`. El script compara los resúmenes con las series de potencia, caudal, registros de sensores y la tabla de atascos. La fuerza sísmica corresponde al estanque sin la reacción del anillo, registrada por separado. `bash tools/media.sh /ruta/a/LinkedInShowcase` reproduce los recortes de presentación con FFmpeg. Para renovar solo los videos, clips y portadas de los casos 06, 07, 09, 13 y 14, añade el argumento `textures` o el número de dos dígitos de un caso. Luego ejecuta `python3 tools/share.py` para regenerar las imágenes sociales. Ambos pasos reemplazan los datos o medios preparados. No son necesarios en una compilación normal.

## Producción

Se conserva Hugo para ensamblar las páginas y los archivos estáticos. Las plantillas propias sustituyen los bloques de presentación de Academic. Sus módulos quedan desactivados y sus versiones anteriores se conservan en Go. Las fuentes académicas siguen en Markdown. Solo se envía al generador el contenido público seleccionado.

```sh
python3 tools/build.py --prepare
hugo --cleanDestinationDir --minify
python3 tools/check.py
```

La preparación escribe documentos completos con front matter en `.generated/content` y medios en `.generated/static`. Hugo 0.124.1 usa las plantillas de `layouts/` y genera `public/`. No editar `public/` ni añadirlo a Git. Verificar la versión de producción antes de integrar. Para Netlify también se actualizó la etapa previa a Hugo.

La rama de trabajo se encuentra en la copia local `.worktrees/consulting` del proyecto original. Para traerla al repositorio principal desde la raíz original, cuando Git tenga permisos de escritura, ejecutar:

```sh
git fetch ./.worktrees/consulting refs/heads/redesign/simulation-consulting:refs/heads/redesign/simulation-consulting
git switch redesign/simulation-consulting
```

Conservar la copia local hasta verificar la importación. El remoto de la copia apunta al repositorio local. Para publicar, después de la autorización y revisión del resultado, integrar la rama en `main` del repositorio original y enviar esa rama a GitHub. El flujo de Pages se activa al actualizar `main` o al dispararlo manualmente. No hace falta cambiar el dominio.
