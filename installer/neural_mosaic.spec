# PyInstaller recipe for the Windows program (one folder, no console).
#
#   pip install -r requirements.txt pyinstaller
#   pyinstaller installer/neural_mosaic.spec --noconfirm
#   dist/Neural-Mosaic/Neural-Mosaic.exe --self-test FOLDER     (see launcher.py)
#
# Build in a clean environment: PyInstaller packs what it finds installed.
import sys
from importlib.metadata import distributions
from pathlib import Path

from PyInstaller.utils.hooks import collect_data_files

ROOT = Path(SPECPATH).parent
ASSETS = ("fonts", "icon", "lang", "packs", "web")      # read at run time

datas = [(str(ROOT / "assets" / name), f"assets/{name}") for name in ASSETS]
datas += [(str(ROOT / "LICENSE"), ".")]
datas += collect_data_files("customtkinter")

# Licence texts of Python and of the installed libraries, which must go with them.
for name in ("LICENSE.txt", "LICENSE_PYTHON.txt"):
    if (Path(sys.base_prefix) / name).is_file():
        datas.append((str(Path(sys.base_prefix) / name), "licenses/python"))
for dist in distributions():
    for file in dist.files or ():
        if (".dist-info" in str(file) and file.name.upper().startswith(
                ("LICENSE", "LICENCE", "COPYING", "NOTICE"))):
            datas.append((str(file.locate()), f"licenses/{dist.metadata['Name']}"))

analysis = Analysis(
    [str(ROOT / "installer" / "launcher.py")],
    pathex=[str(ROOT)],
    datas=datas,
    hiddenimports=["imagehash"],
    # torch: only the unused src/ai_core.py. The rest is pulled in by libraries.
    excludes=["torch", "torchvision", "transformers", "src.ai_core", "pytest", "IPython",
              "PyQt5", "PyQt6", "PySide2", "PySide6", "wx", "gi"],
)
# OpenCV's video decoder (about 30 MB): the program only draws outlines with cv2.
analysis.binaries = [b for b in analysis.binaries if "opencv_videoio_ffmpeg" not in b[0]]
pyz = PYZ(analysis.pure)
exe = EXE(
    pyz, analysis.scripts, [],
    exclude_binaries=True,
    name="Neural-Mosaic",
    icon=str(ROOT / "assets" / "icon" / "app.ico"),
    console=False,
    upx=False,                       # packed files alarm antivirus programs
)
COLLECT(exe, analysis.binaries, analysis.datas, name="Neural-Mosaic", upx=False)
