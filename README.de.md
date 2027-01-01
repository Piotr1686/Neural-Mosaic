<p align="center">
  <img src="assets/icon/logo.png" width="130" alt="Logo von Neural-Mosaic: eine Spectre-Kachel aus kleinen bunten Spectres" />
</p>

<h1 align="center">Neural-Mosaic</h1>

<p align="center"><a href="README.md">English</a> · <a href="README.pl.md">Polski</a> · <strong>Deutsch</strong> · <a href="README.es.md">Español</a></p>

**Mach aus einem Foto ein Bild aus Tausenden anderer Fotos.** Oder aus Buchstaben, Hieroglyphen und Emojis. Ein kostenloses Programm für Windows: ohne Konto, ohne Grafikkarte, und deine Bilder bleiben auf deinem Rechner.

<p align="center">
  <img src="assets/readme/hero.jpg" width="100%" alt="Ein Papagei aus Tausenden Fotos, mit einer Lupe, die die einzelnen Fotos zeigt" />
</p>
<p align="center"><em>Ein Papagei, Tausende Fotos. Unter der Lupe ist jedes Stück ein eigenes Foto, zugeschnitten auf die Form eines <em>Spectre</em>.</em></p>

<p align="center">
  <a href="https://github.com/Piotr1686/Neural-Mosaic/releases/tag/v5.7.0-beta.1"><strong>⬇️ Für Windows herunterladen</strong></a> &nbsp;·&nbsp;
  <a href="https://piotr1686.github.io/Neural-Mosaic/viewer.html"><strong>🔍 In ein 16K-Mosaik zoomen</strong></a> &nbsp;·&nbsp;
  <a href="#schnellstart"><strong>🚀 Schnellstart</strong></a> &nbsp;·&nbsp;
  <a href="#47-kachelformen"><strong>🔷 Alle 47 Kachelformen</strong></a>
</p>

<p align="center">
  <img src="https://github.com/Piotr1686/Neural-Mosaic/actions/workflows/ci.yml/badge.svg" alt="CI" />
  <img src="https://img.shields.io/badge/Python-3.10%E2%80%933.12-3776AB?style=flat-square&logo=python&logoColor=white" alt="Python 3.10–3.12" />
  <img src="https://img.shields.io/badge/Platform-Windows-0078D6?style=flat-square" alt="Windows" />
  <img src="https://img.shields.io/badge/License-MIT-green?style=flat-square" alt="MIT" />
</p>

## Was kannst du damit machen?

- 🎁 **Ein Geschenk.** Das Porträt eines Menschen aus seinen eigenen Fotos: Hochzeit, Jubiläum, das erste Lebensjahr. Von Weitem ein Gesicht, aus der Nähe ist jede Kachel eine Erinnerung.
- 🖼️ **Ein großer Druck.** Bis zu 15.360 Pixel breit: 130 × 73 cm in Fotoqualität, als Poster doppelt so groß.
- 🔤 **Ein Poster aus Schrift.** Ein Gesicht aus chinesischen Zeichen, Hieroglyphen, Handschrift oder Emojis. Eine Fotosammlung ist nicht nötig.
- 🌐 **Ein Bild zum Hineinzoomen.** Das Programm macht aus dem Mosaik eine fertige Webseite, wie in der [Live-Galerie](https://piotr1686.github.io/Neural-Mosaic/viewer.html).

## So funktioniert es, in 30 Sekunden

| <img src="assets/readme/step_photo.jpg" alt="Ein Foto eines Papageis" /> | <img src="assets/readme/step_library.jpg" alt="Ein Raster kleiner Fotos aus der Sammlung" /> | <img src="assets/readme/step_mosaic.jpg" alt="Das fertige Mosaik des Papageis" /> |
|:---:|:---:|:---:|
| **1. Du wählst ein Foto** | **2. Das Programm kennt deine Sammlung**<br>eigene Fotos oder ein fertiges Paket, nach den Farben in jedem Bereich | **3. Jede Kachel bekommt das passendste Foto**<br>und dasselbe taucht in der Nähe nicht noch einmal auf |

## Schnellstart

**Was du brauchst**

- **Windows 11**, 64 Bit. Windows 10 sollte auch funktionieren, wurde aber nicht getestet.
- **8 GB Arbeitsspeicher**; 16 GB für 16K-Mosaike aus einer sehr großen Sammlung.
- **Etwa 2 GB Speicherplatz** mit dem kleineren Fotopaket, 4,5 GB mit dem größeren.
- Python und eine Grafikkarte sind nicht nötig. Internet nur zum Herunterladen.

**Installieren und starten**

1. Die [Download-Seite](https://github.com/Piotr1686/Neural-Mosaic/releases/tag/v5.7.0-beta.1) öffnen und die Datei mit der Endung `-Setup.exe` laden (115 MB).
2. Die Datei starten. Das Programm wird nur für dein Konto installiert und braucht keine Administratorrechte.
3. Windows meldet vielleicht *„Der Computer wurde durch Windows geschützt“*, weil das Programm keine bezahlte Signatur hat. Auf **Weitere Informationen** und dann auf **Trotzdem ausführen** klicken.

Lieber ohne Installation? Die Datei `-portable.zip` auf derselben Seite läuft aus jedem Ordner. Sie hilft auch, wenn ein Virenschutz das neue Installationsprogramm bis zum Ende seiner Prüfung zurückhält. Dies ist die erste Beta des Installationsprogramms: Wenn etwas nicht klappt, [sag mir bitte Bescheid](https://github.com/Piotr1686/Neural-Mosaic/issues).

<details>
<summary>Aus dem Quellcode starten (Python 3.10, 3.11 oder 3.12)</summary>

Version 3.13 und neuere funktionieren noch nicht. Der erste Befehl lädt etwa 350 MB: das Programm, seine Schriften und die Online-Galerie.

```bash
git clone --depth 1 https://github.com/Piotr1686/Neural-Mosaic.git
cd Neural-Mosaic
pip install -r requirements.txt
python -m src.gui
```

</details>

Danach im Programm:

1. Auf **Fotopaket: 5.000** klicken und auf Download und Index warten, etwa 5 Minuten bei schneller Verbindung.
2. Auf **Bild auswählen** klicken und dein Foto öffnen.
3. Eine **Kachelform** wählen; ihr Muster erscheint sofort. **Vorschau erstellen** zeigt dein Foto darin.
4. Zielordner wählen und auf **FOTOMOSAIK ERSTELLEN** klicken.

**Ein Mosaik nur aus eigenen Fotos:** auf **Eigene Fotos importieren…** oder **Ganzen Ordner importieren…** klicken, dann auf **Index neu erstellen**, und bei **Fotos im Mosaik** die Option **Nur meine eigenen Fotos** wählen. Das Programm speichert kleinere Kopien und verändert deine Originale nicht. Am besten sind einige tausend Fotos; bei weniger wiederholen sich dieselben öfter.

Das Programm spricht Deutsch, Englisch, Polnisch und Spanisch (*Aussehen & Sprache…*). Etwa 60 % der Fotos in den Paketen sind nur für **nicht kommerzielle** Nutzung lizenziert; wenn du das Ergebnis verkaufen willst, kreuze **Nur freie Lizenzen** an. [Mehr über Fotos und Lizenzen (Englisch)](docs/GUIDE.md#building-the-tile-library).

<p align="center">
  <img src="assets/demo.gif" width="90%" alt="Das Programm bei der Arbeit: Form, Ränder, Vorschau, Hintergrund und Sprache" />
</p>

## Warum Neural-Mosaic?

- **Mehr als Quadrate.** 47 Kachelformen, von Sechsecken und Puzzleteilen bis zu Penrose-Mustern und dem Spectre.
- **Zwei Programme in einem.** Mosaike aus Fotos und Bilder aus Buchstaben, Symbolen und alten Schriften.
- **Deine Fotos bleiben bei dir.** Alles wird auf deinem eigenen Rechner berechnet, ohne Konto und ohne Abo.
- **Kostenlos und offen.** Kein Wasserzeichen und keine Bezahlversion; der Code steht unter der MIT-Lizenz.

## Ein Foto, viele Mosaike

Immer derselbe Papagei; nur die Form der Kacheln ändert sich. Die Lupe zeigt die echten Fotos.

<table>
  <tr>
    <td width="50%" align="center"><img src="assets/readme/mosaic_square.jpg" alt="square: der Klassiker" /><br><sub><code>square</code>: der Klassiker</sub></td>
    <td width="50%" align="center"><img src="assets/readme/mosaic_hexagon.jpg" alt="hexagon, umrandet als Blüten zu sieben" /><br><sub><code>hexagon</code>, umrandet als Blüten zu sieben</sub></td>
  </tr>
  <tr>
    <td width="50%" align="center"><img src="assets/readme/mosaic_kites.jpg" alt="kites: sechs in jedem Sechseck" /><br><sub><code>kites</code>: sechs in jedem Sechseck</sub></td>
    <td width="50%" align="center"><img src="assets/readme/mosaic_penrose.jpg" alt="penrose: wird nie zu einem sich wiederholenden Muster" /><br><sub><code>penrose</code>: wird nie zu einem sich wiederholenden Muster</sub></td>
  </tr>
  <tr>
    <td width="50%" align="center"><img src="assets/readme/mosaic_girih.jpg" alt="girih: mittelalterliches islamisches Ornament" /><br><sub><code>girih</code>: mittelalterliches islamisches Ornament</sub></td>
    <td width="50%" align="center"><img src="assets/readme/mosaic_sunflower_grande.jpg" alt="sunflower_grande: die Spirale der Sonnenblume" /><br><sub><code>sunflower_grande</code>: die Spirale der Sonnenblume</sub></td>
  </tr>
  <tr>
    <td width="50%" align="center"><img src="assets/readme/mosaic_voronoi.jpg" alt="voronoi: wie rissige Erde" /><br><sub><code>voronoi</code>: wie rissige Erde</sub></td>
    <td width="50%" align="center"><img src="assets/readme/mosaic_puzzle_classic.jpg" alt="puzzle_classic: ein Puzzle" /><br><sub><code>puzzle_classic</code>: ein Puzzle</sub></td>
  </tr>
</table>

### Geh näher heran

| <img src="assets/readme/spectre_far.jpg" alt="Das ganze Mosaik des Papageis" /> | <img src="assets/readme/spectre_near.jpg" alt="Näher: Die Umrisse der Kacheln werden sichtbar" /> | <img src="assets/readme/spectre_tiles.jpg" alt="Ganz nah: Jede Kachel ist ein eigenes Foto" /> |
|:---:|:---:|:---:|
| Das ganze Bild | Ein paar Schritte näher | Einzelne Fotos |

### Lass andere hineinzoomen

Ein 16K-Mosaik ist eine einzige Datei von etwa 100 MB: Sie öffnet langsam und lässt sich schlecht verschicken. **Export zum Zoomen im Browser (DZI)...** zerlegt es in kleine Stücke, wie eine Online-Karte, sodass der Browser nur lädt, was zu sehen ist. Man zoomt fließend vom ganzen Porträt bis zum einzelnen Foto: [in der Galerie ausprobieren](https://piotr1686.github.io/Neural-Mosaic/viewer.html).

1. Auf **Export zum Zoomen im Browser (DZI)...** klicken, das fertige Mosaik und einen Ordner wählen.
2. Die neue `.html`-Datei doppelklicken. Sie öffnet sich im Browser, auch ohne Internet.
3. Um es anderen zu zeigen, die `.html`-Datei und den Ordner `_files` nebeneinander auf einen beliebigen Webserver legen. [So geht es kostenlos](docs/GUIDE.md#a-mosaic-to-zoom-into-dzi) (auf Englisch).

Gut für eine Hochzeits- oder Familienseite, ein Portfolio oder einen großen Bildschirm bei einer Feier. Zum Drucken die normale JPG- oder PNG-Datei verwenden.

## Oder baue es aus Schrift

Die zweite Engine nutzt Zeichen statt Fotos: dichte für die Schatten, leichte für die Lichter. Über 23.000 Zeichen in sieben Schriftgruppen sind dabei.

<p align="center">
  <img src="assets/readme/symbols.jpg" width="90%" alt="Der Papagei aus alten Schriften, Symbolen und Handschrift, jeweils mit Nahaufnahme" />
</p>
<p align="center"><em>Links das ganze Bild, rechts die Zeichen aus der Nähe. Von oben: alte Schriften in Weiß auf Schwarz, Symbole, Handschrift.</em></p>

## 47 Kachelformen

Von einfachen Quadraten bis zu Fraktalen und den Spiralen einer Sonnenblume. Jede Form lässt sich auch zu größeren Gruppen zusammenfassen und mit Fugen in 12 Stilen umranden, von der dünnen Linie bis zu Neon und goldgefüllten Rissen.

<p align="center">
  <img src="assets/readme/shapes.png" width="100%" alt="Alle 47 Kachelformen mit Namen" />
</p>

### Warum der Spectre?

Die meisten Fotomosaike liegen auf einem Quadratraster, und das Auge findet seine Reihen und Spalten. Der **Spectre**, eine [2023 veröffentlichte](https://arxiv.org/abs/2305.17743) Kachel mit 14 Seiten, füllt die Ebene, ohne je ein regelmäßig wiederkehrendes Muster zu bilden; das Raster lenkt also nicht vom Bild ab. Deshalb ist er das Zeichen dieses Projekts: Das Logo ist ein Spectre aus kleineren Spectres. [Die ganze Geschichte (Englisch)](docs/posts/aperiodic-monotile-mosaic.md).

## Unter der Haube

Für Programmierer: Python, NumPy und OpenCV, ohne neuronales Netz in den Engines. Vier Teile, die einen genaueren Blick lohnen:

- **Jede Kachel wird mit der ganzen Bibliothek verglichen.** 455.000 Fotos mit je 75 Farbmerkmalen, als ein float32-Matrixprodukt auf der CPU. Ein 16K-Mosaik dauert auf einem Laptop 4,7 Minuten.
- **Speicherbedarf von 10 GB auf 4 GB gesenkt**, bei 16K und ohne ein einziges Pixel zu ändern: erst messen, dann unter einer Invariante verbessern. [Die Fallstudie (Englisch)](docs/ENGINEERING.md#performance-engineering--taking-16k-from-10-gb-to-4-gb).
- **Exakte Parkettierungen.** Penrose-, Girih-, hyperbolische und Spectre-Muster werden berechnet, nicht gezeichnet; Tests prüfen, dass keine Lücken bleiben, und pixelgenaue Prüfsummen sichern alle 47.
- **Vielfalt ohne falsche Farben.** Eine Wiederholung wird nur innerhalb eines festen Farbbudgets bestraft; ein klarer Himmel bleibt also klar.

Rund 1000 automatische Tests. Keine Cloud, keine Telemetrie.

## Weiterlesen

- [Handbuch (Englisch)](docs/GUIDE.md): alle Optionen, Kommandozeile, Druckgrößen, Problemlösung
- [Unter der Haube (Englisch)](docs/ENGINEERING.md): Algorithmen, Leistung, Projektstruktur
- [Photomosaics on an aperiodic monotile (Englisch)](docs/posts/aperiodic-monotile-mosaic.md): die Geschichte des Spectre
- [Mitmachen (Englisch)](CONTRIBUTING.md): wie du helfen kannst, auch mit Übersetzungen

## Wie es weitergeht

- Eine Version für Linux
- Eigene Kachelformen als Plug-ins

## Dank

- [COCO](https://cocodataset.org/) und die Fotografinnen und Fotografen auf Flickr, deren Bilder die Pakete füllen
- Smith, Myers, Kaplan und Goodman-Strauss für den Spectre ([Artikel](https://arxiv.org/abs/2305.17743)); `src/spectre_tiling.py` ist aus dem [Code von Craig S. Kaplan](https://cs.uwaterloo.ca/~csk/spectre/) übertragen
- [Google Noto Fonts](https://fonts.google.com/noto), [CustomTkinter](https://github.com/TomSchimansky/CustomTkinter), [OpenSeadragon](https://openseadragon.github.io/), [Openverse](https://openverse.org/) und die Museen mit offenen Sammlungen

---

Von **Piotr Łazowski** ([Piotr1686](https://github.com/Piotr1686)). [MIT-Lizenz](LICENSE): nutzen, ändern, darauf aufbauen. Die mitgelieferten Schriften behalten ihre eigenen Lizenzen (`assets/fonts/licenses/`).
