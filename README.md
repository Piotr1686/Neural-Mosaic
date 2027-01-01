<p align="center">
  <img src="assets/icon/logo.png" width="130" alt="Neural-Mosaic logo: a spectre tile built of small coloured spectres" />
</p>

<h1 align="center">Neural-Mosaic</h1>

<p align="center"><strong>English</strong> · <a href="README.pl.md">Polski</a> · <a href="README.de.md">Deutsch</a> · <a href="README.es.md">Español</a></p>

**Turn a photo into a picture made of thousands of other photos.** Or of letters, hieroglyphs and emoji. A free desktop app for Windows; no account, no GPU, your pictures stay on your computer.

<p align="center">
  <img src="assets/readme/hero.jpg" width="100%" alt="A parrot built from thousands of photographs, with a magnifying glass showing the single photos" />
</p>
<p align="center"><em>One parrot, thousands of photographs. Under the magnifying glass every piece is a separate photo, cut to the shape of a <em>spectre</em>.</em></p>

<p align="center">
  <a href="https://github.com/Piotr1686/Neural-Mosaic/releases/tag/v5.7.0-beta.1"><strong>⬇️ Download for Windows</strong></a> &nbsp;·&nbsp;
  <a href="https://piotr1686.github.io/Neural-Mosaic/viewer.html"><strong>🔍 Zoom into a 16K mosaic</strong></a> &nbsp;·&nbsp;
  <a href="#quick-start"><strong>🚀 Quick start</strong></a> &nbsp;·&nbsp;
  <a href="#47-tile-shapes"><strong>🔷 All 47 tile shapes</strong></a>
</p>

<p align="center">
  <img src="https://github.com/Piotr1686/Neural-Mosaic/actions/workflows/ci.yml/badge.svg" alt="CI" />
  <img src="https://img.shields.io/badge/Python-3.10%E2%80%933.12-3776AB?style=flat-square&logo=python&logoColor=white" alt="Python 3.10–3.12" />
  <img src="https://img.shields.io/badge/Platform-Windows-0078D6?style=flat-square" alt="Windows" />
  <img src="https://img.shields.io/badge/License-MIT-green?style=flat-square" alt="MIT" />
</p>

## What can you make with it?

- 🎁 **A gift.** A portrait of someone made of their own photos: a wedding, an anniversary, a first year. From across the room it is one face; up close, every tile is a memory.
- 🖼️ **A large print.** Up to 15,360 pixels wide: 130 × 73 cm in photo quality, twice that as a poster.
- 🔤 **A poster made of writing.** A face drawn with Chinese characters, hieroglyphs, handwriting or emoji. No photo collection needed.
- 🌐 **A picture people can zoom into.** The program makes a ready web page from your mosaic, like the [live gallery](https://piotr1686.github.io/Neural-Mosaic/viewer.html).

## How it works, in 30 seconds

| <img src="assets/readme/step_photo.jpg" alt="A photo of a parrot" /> | <img src="assets/readme/step_library.jpg" alt="A grid of small photos from the collection" /> | <img src="assets/readme/step_mosaic.jpg" alt="The finished mosaic of the parrot" /> |
|:---:|:---:|:---:|
| **1. You choose a photo** | **2. The program knows your collection**<br>your own photos or a ready-made pack, by the colours in each part | **3. Every tile gets the photo that fits best**<br>and the same one is not used again nearby |

## Quick start

**What you need**

- **Windows 11**, 64-bit. Windows 10 should work too, but it has not been tested.
- **8 GB of memory**; 16 GB for 16K mosaics from a very large collection.
- **About 2 GB of disk space** with the smaller photo pack, 4.5 GB with the larger one.
- No Python and no graphics card needed. Internet only for the download.

**Install and start**

1. Open the [download page](https://github.com/Piotr1686/Neural-Mosaic/releases/tag/v5.7.0-beta.1) and get the file ending in `-Setup.exe` (115 MB).
2. Run it. It installs for your account only and needs no administrator rights.
3. Windows may say *"Windows protected your PC"*, because the program has no paid signature. Click **More info**, then **Run anyway**.

Prefer not to install? The `-portable.zip` file on the same page runs from any folder. It also helps when an antivirus program holds the new installer back until it has been analysed. This is the first beta of the installer: if something goes wrong, please [tell me](https://github.com/Piotr1686/Neural-Mosaic/issues).

<details>
<summary>Run from source (Python 3.10, 3.11 or 3.12)</summary>

Version 3.13 and newer will not work yet. The first command downloads about 350 MB: the program, its fonts and the online gallery.

```bash
git clone --depth 1 https://github.com/Piotr1686/Neural-Mosaic.git
cd Neural-Mosaic
pip install -r requirements.txt
python -m src.gui
```

</details>

Then, in the program:

1. Click **Photo Pack: 5,000** and wait for the download and the index, about 5 minutes on a fast connection.
2. Click **Select Input Image** and pick your photo.
3. Choose a **Tile Shape**; its pattern appears at once. **Generate Preview** shows your photo in it.
4. Set an output folder and click **RENDER SMART MOSAIC**.

**A mosaic of your own photos only:** click **Import Your Photos…** or **Import a Whole Folder…**, then **Update / Create Index**, and set **Photos in the Mosaic** to **My own photos only**. The program keeps smaller copies and never changes your originals. A few thousand photos give the best result; with fewer, the same ones come back more often.

The program speaks English, Polish, German and Spanish (*Appearance & Language…*). About 60% of the photos in the packs are licensed for **non-commercial** use; tick **Free licences only** if you plan to sell the result. [More about photos and licences](docs/GUIDE.md#building-the-tile-library).

<p align="center">
  <img src="assets/demo.gif" width="90%" alt="The program at work: choosing a shape, borders, a preview, a theme and a language" />
</p>

## Why Neural-Mosaic?

- **More than squares.** 47 tile shapes, from hexagons and jigsaw pieces to Penrose tilings and the spectre.
- **Two programs in one.** Mosaics from photos, and pictures drawn with letters, symbols and ancient scripts.
- **Your photos stay with you.** Everything is computed on your own computer, without an account or a subscription.
- **Free and open.** No watermark and no paid version; the code is under the MIT licence.

## One photo, many mosaics

The same parrot every time; only the shape of the tiles changes. The magnifying glass shows the actual photos.

<table>
  <tr>
    <td width="50%" align="center"><img src="assets/readme/mosaic_square.jpg" alt="square: the classic" /><br><sub><code>square</code>: the classic</sub></td>
    <td width="50%" align="center"><img src="assets/readme/mosaic_hexagon.jpg" alt="hexagon, outlined in flowers of seven" /><br><sub><code>hexagon</code>, outlined in flowers of seven</sub></td>
  </tr>
  <tr>
    <td width="50%" align="center"><img src="assets/readme/mosaic_kites.jpg" alt="kites: six in every hexagon" /><br><sub><code>kites</code>: six in every hexagon</sub></td>
    <td width="50%" align="center"><img src="assets/readme/mosaic_penrose.jpg" alt="penrose: never settles into a repeating pattern" /><br><sub><code>penrose</code>: never settles into a repeating pattern</sub></td>
  </tr>
  <tr>
    <td width="50%" align="center"><img src="assets/readme/mosaic_girih.jpg" alt="girih: medieval Islamic ornament" /><br><sub><code>girih</code>: medieval Islamic ornament</sub></td>
    <td width="50%" align="center"><img src="assets/readme/mosaic_sunflower_grande.jpg" alt="sunflower_grande: a sunflower's spiral" /><br><sub><code>sunflower_grande</code>: a sunflower's spiral</sub></td>
  </tr>
  <tr>
    <td width="50%" align="center"><img src="assets/readme/mosaic_voronoi.jpg" alt="voronoi: like cracked earth" /><br><sub><code>voronoi</code>: like cracked earth</sub></td>
    <td width="50%" align="center"><img src="assets/readme/mosaic_puzzle_classic.jpg" alt="puzzle_classic: a jigsaw" /><br><sub><code>puzzle_classic</code>: a jigsaw</sub></td>
  </tr>
</table>

### Step closer

| <img src="assets/readme/spectre_far.jpg" alt="The whole mosaic of the parrot" /> | <img src="assets/readme/spectre_near.jpg" alt="A closer view: the outlines of the tiles appear" /> | <img src="assets/readme/spectre_tiles.jpg" alt="Close up: every tile is a separate photo" /> |
|:---:|:---:|:---:|
| The whole picture | A few steps closer | Single photographs |

### Let others zoom in

A 16K mosaic is one file of about 100 MB: slow to open and hard to send. **Export Deep Zoom (DZI)...** cuts it into small pieces, like an online map, so a browser loads only what is on the screen. You zoom smoothly from the whole portrait down to a single photo: [try it in the gallery](https://piotr1686.github.io/Neural-Mosaic/viewer.html).

1. Click **Export Deep Zoom (DZI)...**, choose the finished mosaic and a folder.
2. Double-click the new `.html` file. It opens in your browser, also without the internet.
3. To show it to others, put the `.html` file and the `_files` folder next to each other on any web server. [How to publish it for free](docs/GUIDE.md#a-mosaic-to-zoom-into-dzi).

Good for a wedding or family page, a portfolio or a big screen at an event. For printing, use the ordinary JPG or PNG.

## Or build it from writing

The second engine uses characters instead of photos: dense ones for the shadows, light ones for the highlights. More than 23,000 characters in seven font groups are included.

<p align="center">
  <img src="assets/readme/symbols.jpg" width="90%" alt="The parrot built of ancient scripts, symbols and handwriting, each with a close-up" />
</p>
<p align="center"><em>Left: the whole picture. Right: the characters up close. From the top: ancient scripts in white on black, symbols, handwriting.</em></p>

## 47 tile shapes

From plain squares to fractals and the spirals of a sunflower. Any of them can also be gathered into larger groups and outlined with grout in 12 styles, from a thin line to neon and gold-filled cracks.

<p align="center">
  <img src="assets/readme/shapes.png" width="100%" alt="All 47 tile shapes with their names" />
</p>

### Why the spectre?

Most photomosaics sit on a square grid, and the eye picks out its rows and columns. The **spectre**, a 14-sided tile [published in 2023](https://arxiv.org/abs/2305.17743), fills the plane without ever settling into a regularly repeating pattern, so the grid does not compete with the picture. That is why it became the emblem of this project: the logo is a spectre built of smaller spectres. [Read the full story](docs/posts/aperiodic-monotile-mosaic.md).

## Under the hood

For programmers: Python, NumPy and OpenCV, without a neural network in the engines. Four parts worth a closer look:

- **Every tile is compared with the whole library.** 455,000 photos, 75 colour features each, as one float32 matrix product on the CPU. A 16K mosaic takes 4.7 minutes on a laptop.
- **Memory cut from 10 GB to 4 GB** in 16K without changing a single pixel, by measuring first and fixing under an invariant. [The case study](docs/ENGINEERING.md#performance-engineering--taking-16k-from-10-gb-to-4-gb).
- **Exact tilings.** Penrose, girih, hyperbolic and spectre tilings are computed, not drawn; tests check that they leave no gaps, and pixel-exact hashes guard all 47.
- **Variety without wrong colours.** A repeated photo is penalised only within a fixed colour budget, so a clear sky stays clear.

About 1,000 automated tests. No cloud, no telemetry.

## Read more

- [User guide](docs/GUIDE.md): every option, the command line, print sizes, troubleshooting
- [Under the hood](docs/ENGINEERING.md): algorithms, performance, project structure
- [Photomosaics on an aperiodic monotile](docs/posts/aperiodic-monotile-mosaic.md): the story of the spectre
- [Contributing](CONTRIBUTING.md): how to help, also with a translation

## What's next

- A version for Linux
- Your own tile shapes as plug-ins

## Thanks

- [COCO](https://cocodataset.org/) and the photographers on Flickr whose pictures fill the packs
- Smith, Myers, Kaplan and Goodman-Strauss for the spectre ([paper](https://arxiv.org/abs/2305.17743)); `src/spectre_tiling.py` is ported from [Craig S. Kaplan's code](https://cs.uwaterloo.ca/~csk/spectre/)
- [Google Noto Fonts](https://fonts.google.com/noto), [CustomTkinter](https://github.com/TomSchimansky/CustomTkinter), [OpenSeadragon](https://openseadragon.github.io/), [Openverse](https://openverse.org/) and the museums with open collections

---

Made by **Piotr Łazowski** ([Piotr1686](https://github.com/Piotr1686)). [MIT licence](LICENSE): use it, change it, build on it. The bundled fonts keep their own licences (`assets/fonts/licenses/`).
