<p align="center">
  <img src="assets/icon/logo.png" width="130" alt="Logotipo de Neural-Mosaic: una tesela spectre formada por pequeños spectres de colores" />
</p>

<h1 align="center">Neural-Mosaic</h1>

<p align="center"><a href="README.md">English</a> · <a href="README.pl.md">Polski</a> · <a href="README.de.md">Deutsch</a> · <strong>Español</strong></p>

**Convierte una foto en una imagen hecha con miles de otras fotos.** O con letras, jeroglíficos y emojis. Un programa gratuito para Windows: sin cuenta, sin tarjeta gráfica, y tus fotos se quedan en tu ordenador.

<p align="center">
  <img src="assets/readme/hero.jpg" width="100%" alt="Un loro formado por miles de fotografías, con una lupa que muestra las fotos una a una" />
</p>
<p align="center"><em>Un loro, miles de fotografías. Bajo la lupa, cada pieza es una foto distinta, recortada con la forma de un <em>spectre</em>.</em></p>

<p align="center">
  <a href="https://github.com/Piotr1686/Neural-Mosaic/releases/tag/v5.7.0-beta.1"><strong>⬇️ Descargar para Windows</strong></a> &nbsp;·&nbsp;
  <a href="https://piotr1686.github.io/Neural-Mosaic/viewer.html"><strong>🔍 Amplía un mosaico 16K</strong></a> &nbsp;·&nbsp;
  <a href="#inicio-rápido"><strong>🚀 Inicio rápido</strong></a> &nbsp;·&nbsp;
  <a href="#47-formas-de-tesela"><strong>🔷 Las 47 formas de tesela</strong></a>
</p>

<p align="center">
  <img src="https://github.com/Piotr1686/Neural-Mosaic/actions/workflows/ci.yml/badge.svg" alt="CI" />
  <img src="https://img.shields.io/badge/Python-3.10%E2%80%933.12-3776AB?style=flat-square&logo=python&logoColor=white" alt="Python 3.10–3.12" />
  <img src="https://img.shields.io/badge/Platform-Windows-0078D6?style=flat-square" alt="Windows" />
  <img src="https://img.shields.io/badge/License-MIT-green?style=flat-square" alt="MIT" />
</p>

## ¿Qué puedes hacer con él?

- 🎁 **Un regalo.** El retrato de alguien hecho con sus propias fotos: una boda, un aniversario, el primer año. De lejos es una cara; de cerca, cada tesela es un recuerdo.
- 🖼️ **Una impresión grande.** Hasta 15 360 píxeles de ancho: 130 × 73 cm en calidad fotográfica, el doble como póster.
- 🔤 **Un póster hecho de escritura.** Una cara dibujada con caracteres chinos, jeroglíficos, letra manuscrita o emojis. No hace falta una colección de fotos.
- 🌐 **Una imagen que se puede ampliar.** El programa convierte el mosaico en una página web lista, como en la [galería en vivo](https://piotr1686.github.io/Neural-Mosaic/viewer.html).

## Cómo funciona, en 30 segundos

| <img src="assets/readme/step_photo.jpg" alt="Una foto de un loro" /> | <img src="assets/readme/step_library.jpg" alt="Una cuadrícula de fotos pequeñas de la colección" /> | <img src="assets/readme/step_mosaic.jpg" alt="El mosaico terminado del loro" /> |
|:---:|:---:|:---:|
| **1. Eliges una foto** | **2. El programa conoce tu colección**<br>tus fotos o un paquete ya preparado, según los colores de cada zona | **3. Cada tesela recibe la foto que mejor encaja**<br>y la misma no se repite cerca |

## Inicio rápido

**Qué necesitas**

- **Windows 11** de 64 bits. Windows 10 también debería funcionar, pero no se ha probado.
- **8 GB de memoria**; 16 GB para mosaicos 16K con una colección muy grande.
- **Unos 2 GB de espacio en disco** con el paquete de fotos pequeño, 4,5 GB con el grande.
- No hacen falta Python ni tarjeta gráfica. Internet, solo para la descarga.

**Instalar y abrir**

1. Abre la [página de descarga](https://github.com/Piotr1686/Neural-Mosaic/releases/tag/v5.7.0-beta.1) y descarga el archivo que termina en `-Setup.exe` (115 MB).
2. Ejecútalo. Se instala solo para tu cuenta y no necesita permisos de administrador.
3. Windows puede mostrar *«Windows protegió su PC»*, porque el programa no tiene una firma de pago. Pulsa **Más información** y luego **Ejecutar de todas formas**.

¿Prefieres no instalar nada? El archivo `-portable.zip` de la misma página funciona desde cualquier carpeta. También sirve si un antivirus retiene el instalador nuevo mientras lo analiza. Es la primera beta del instalador: si algo falla, [avísame](https://github.com/Piotr1686/Neural-Mosaic/issues).

<details>
<summary>Ejecutar desde el código fuente (Python 3.10, 3.11 o 3.12)</summary>

La versión 3.13 y las posteriores todavía no funcionan. La primera orden descarga unos 350 MB: el programa, sus fuentes y la galería en línea.

```bash
git clone --depth 1 https://github.com/Piotr1686/Neural-Mosaic.git
cd Neural-Mosaic
pip install -r requirements.txt
python -m src.gui
```

</details>

Después, en el programa:

1. Pulsa **Paquete de fotos: 5 000** y espera a la descarga y al índice, unos 5 minutos con una conexión rápida.
2. Pulsa **Elegir imagen** y abre tu foto.
3. Elige una **Forma de la tesela**; su patrón aparece al momento. **Crear vista previa** muestra tu foto con ella.
4. Elige la carpeta de salida y pulsa **CREAR MOSAICO DE FOTOS**.

**Un mosaico solo con tus fotos:** pulsa **Importar tus fotos…** o **Importar una carpeta entera…**, después **Crear / actualizar índice**, y en **Fotos en el mosaico** elige **Solo mis fotos**. El programa guarda copias más pequeñas y no modifica los originales. Lo ideal son unos miles de fotos; con menos, las mismas se repiten más a menudo.

El programa habla español, inglés, polaco y alemán (*Apariencia e idioma…*). Cerca del 60 % de las fotos de los paquetes tienen licencia **no comercial**; si piensas vender el resultado, marca **Solo licencias libres**. [Más sobre fotos y licencias (en inglés)](docs/GUIDE.md#building-the-tile-library).

<p align="center">
  <img src="assets/demo.gif" width="90%" alt="El programa en acción: forma, bordes, vista previa, tema e idioma" />
</p>

## ¿Por qué Neural-Mosaic?

- **Más que cuadrados.** 47 formas de tesela, desde hexágonos y piezas de puzle hasta patrones de Penrose y el spectre.
- **Dos programas en uno.** Mosaicos de fotos, e imágenes hechas con letras, símbolos y escrituras antiguas.
- **Tus fotos se quedan contigo.** Todo se calcula en tu propio ordenador, sin cuenta y sin suscripción.
- **Gratuito y abierto.** Sin marca de agua ni versión de pago; el código tiene licencia MIT.

## Una foto, muchos mosaicos

Siempre el mismo loro; solo cambia la forma de las teselas. La lupa muestra las fotos reales.

<table>
  <tr>
    <td width="50%" align="center"><img src="assets/readme/mosaic_square.jpg" alt="square: el clásico" /><br><sub><code>square</code>: el clásico</sub></td>
    <td width="50%" align="center"><img src="assets/readme/mosaic_hexagon.jpg" alt="hexagon, con contorno en flores de siete" /><br><sub><code>hexagon</code>, con contorno en flores de siete</sub></td>
  </tr>
  <tr>
    <td width="50%" align="center"><img src="assets/readme/mosaic_kites.jpg" alt="kites: seis en cada hexágono" /><br><sub><code>kites</code>: seis en cada hexágono</sub></td>
    <td width="50%" align="center"><img src="assets/readme/mosaic_penrose.jpg" alt="penrose: nunca llega a ser un patrón repetido" /><br><sub><code>penrose</code>: nunca llega a ser un patrón repetido</sub></td>
  </tr>
  <tr>
    <td width="50%" align="center"><img src="assets/readme/mosaic_girih.jpg" alt="girih: ornamento islámico medieval" /><br><sub><code>girih</code>: ornamento islámico medieval</sub></td>
    <td width="50%" align="center"><img src="assets/readme/mosaic_sunflower_grande.jpg" alt="sunflower_grande: la espiral del girasol" /><br><sub><code>sunflower_grande</code>: la espiral del girasol</sub></td>
  </tr>
  <tr>
    <td width="50%" align="center"><img src="assets/readme/mosaic_voronoi.jpg" alt="voronoi: como tierra agrietada" /><br><sub><code>voronoi</code>: como tierra agrietada</sub></td>
    <td width="50%" align="center"><img src="assets/readme/mosaic_puzzle_classic.jpg" alt="puzzle_classic: un rompecabezas" /><br><sub><code>puzzle_classic</code>: un rompecabezas</sub></td>
  </tr>
</table>

### Acércate

| <img src="assets/readme/spectre_far.jpg" alt="El mosaico completo del loro" /> | <img src="assets/readme/spectre_near.jpg" alt="Más cerca: aparecen los contornos de las teselas" /> | <img src="assets/readme/spectre_tiles.jpg" alt="De cerca: cada tesela es una foto distinta" /> |
|:---:|:---:|:---:|
| La imagen completa | Unos pasos más cerca | Fotografías sueltas |

### Deja que otros la amplíen

Un mosaico 16K es un solo archivo de unos 100 MB: tarda en abrirse y es difícil de enviar. **Exportar para ampliar en el navegador (DZI)...** lo corta en trozos pequeños, como un mapa en línea, y el navegador carga solo lo que se ve. Se amplía con suavidad desde el retrato completo hasta una sola foto: [pruébalo en la galería](https://piotr1686.github.io/Neural-Mosaic/viewer.html).

1. Pulsa **Exportar para ampliar en el navegador (DZI)...** y elige el mosaico terminado y una carpeta.
2. Haz doble clic en el nuevo archivo `.html`. Se abre en el navegador, también sin internet.
3. Para mostrarlo a otros, pon el archivo `.html` y la carpeta `_files` juntos en cualquier servidor web. [Cómo publicarlo gratis](docs/GUIDE.md#a-mosaic-to-zoom-into-dzi) (en inglés).

Sirve para una página de boda o de familia, un portafolio o una pantalla grande en una fiesta. Para imprimir, usa el archivo JPG o PNG normal.

## O constrúyela con escritura

El segundo motor usa caracteres en lugar de fotos: los densos forman las sombras y los ligeros, las luces. Incluye más de 23 000 caracteres en siete grupos de fuentes.

<p align="center">
  <img src="assets/readme/symbols.jpg" width="90%" alt="El loro hecho con escrituras antiguas, símbolos y letra manuscrita, cada uno con un primer plano" />
</p>
<p align="center"><em>A la izquierda, la imagen completa; a la derecha, los caracteres de cerca. De arriba abajo: escrituras antiguas en blanco sobre negro, símbolos y letra manuscrita.</em></p>

## 47 formas de tesela

Desde simples cuadrados hasta fractales y las espirales de un girasol. Cualquiera se puede reunir también en grupos mayores y contornear con juntas de 12 estilos, desde una línea fina hasta neón y grietas rellenas de oro.

<p align="center">
  <img src="assets/readme/shapes.png" width="100%" alt="Las 47 formas de tesela con sus nombres" />
</p>

### ¿Por qué el spectre?

La mayoría de los fotomosaicos usan una cuadrícula, y el ojo distingue sus filas y columnas. El **spectre**, una tesela de 14 lados [publicada en 2023](https://arxiv.org/abs/2305.17743), llena el plano sin llegar nunca a un patrón que se repita con regularidad, así que la cuadrícula no compite con la imagen. Por eso es el emblema del proyecto: el logotipo es un spectre formado por spectres más pequeños. [La historia completa (en inglés)](docs/posts/aperiodic-monotile-mosaic.md).

## Bajo el capó

Para programadores: Python, NumPy y OpenCV, sin red neuronal en los motores. Cuatro partes que merecen una mirada más de cerca:

- **Cada tesela se compara con toda la biblioteca.** 455 000 fotos con 75 rasgos de color cada una, en un solo producto de matrices float32 en la CPU. Un mosaico 16K tarda 4,7 minutos en un portátil.
- **Memoria reducida de 10 GB a 4 GB** en 16K sin cambiar ni un píxel: primero medir y luego corregir bajo un invariante. [El caso práctico (en inglés)](docs/ENGINEERING.md#performance-engineering--taking-16k-from-10-gb-to-4-gb).
- **Teselados exactos.** Los patrones de Penrose, girih, hiperbólicos y spectre se calculan, no se dibujan; las pruebas comprueban que no dejan huecos, y sumas de control exactas al píxel protegen los 47.
- **Variedad sin colores equivocados.** Repetir una foto se penaliza solo dentro de un margen de color fijo, así que un cielo limpio sigue limpio.

Unas 1000 pruebas automáticas. Sin nube ni telemetría.

## Para saber más

- [Guía de uso (en inglés)](docs/GUIDE.md): todas las opciones, línea de comandos, tamaños de impresión, solución de problemas
- [Bajo el capó (en inglés)](docs/ENGINEERING.md): algoritmos, rendimiento, estructura del proyecto
- [Photomosaics on an aperiodic monotile (en inglés)](docs/posts/aperiodic-monotile-mosaic.md): la historia del spectre
- [Colaborar (en inglés)](CONTRIBUTING.md): cómo ayudar, también con traducciones

## Próximos pasos

- Una versión para Linux
- Formas de tesela propias como complementos

## Agradecimientos

- [COCO](https://cocodataset.org/) y las personas que publicaron en Flickr las fotos de los paquetes
- Smith, Myers, Kaplan y Goodman-Strauss por el spectre ([artículo](https://arxiv.org/abs/2305.17743)); `src/spectre_tiling.py` es una adaptación del [código de Craig S. Kaplan](https://cs.uwaterloo.ca/~csk/spectre/)
- [Google Noto Fonts](https://fonts.google.com/noto), [CustomTkinter](https://github.com/TomSchimansky/CustomTkinter), [OpenSeadragon](https://openseadragon.github.io/), [Openverse](https://openverse.org/) y los museos con colecciones abiertas

---

Creado por **Piotr Łazowski** ([Piotr1686](https://github.com/Piotr1686)). [Licencia MIT](LICENSE): úsalo, cámbialo, construye sobre él. Las fuentes incluidas conservan sus propias licencias (`assets/fonts/licenses/`).
