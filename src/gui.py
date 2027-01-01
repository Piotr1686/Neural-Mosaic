"""
src/gui.py
----------
Main application window for NeuroMosaic built with CustomTkinter.

Provides three tabs:
  * Smart Photo Mosaic — colour-matched photomosaic using SmartEngine.
  * Symbol Mosaic (Typo) — typography-based mosaic using TypoEngine.
  * Tile Library — visual browser for data/library_* tile collections.
"""
import os
import pickle
import sys
os.environ["KMP_DUPLICATE_LIB_OK"] = "TRUE"

from .app_paths import USER_DIR, enter_user_dir, open_folder
enter_user_dir()     # before any module reads data/ or the environment

import numpy as np
import customtkinter as ctk
import tkinter
from tkinter import filedialog, messagebox
import threading
from datetime import datetime
from pathlib import Path
from PIL import Image
from sklearn.decomposition import PCA
from matplotlib.figure import Figure
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from .app_icon import LOGO_FILE, NEON_FILE, load_art, set_app_id, set_window_icon
from .engine_smart import SmartEngine, shape_names
from .engine_typo import TypoEngine
from .render_control import RenderCancelled
from .render_settings import write_render_settings
from .preview import PreviewRenderer
from .glyph_preview import glyph_sheet
from .grout_preview import (layout_thumbnail, palette_names, palette_swatch,
                            scheme_image, view_zoom)
from .shape_groups import layout_titles, resolve_layout
from .i18n import (current_language, languages, retranslate,
                   to_english, tr)
from . import indexer_typo
from .indexer_smart import SmartIndexer, LIBRARY_DIRS
from .library_dirs import PACK_DIR
from .photo_io import PHOTO_TYPES, PhotoImporter, photos_in, upright
from .photo_packs import LICENCE_FILE, PACK_SIZES, PHOTO_KB, PackDownloader
from .font_groups import GROUP_LABELS
from .theme_apply import ThemeApplier, set_role
from .themes import THEMES, get_theme, thumbnail
from .ui_prefs import load_prefs, save_prefs

ctk.set_appearance_mode("Dark")
ctk.set_default_color_theme("blue")

STARTER_TARGET = 500

# Menu text -> SmartEngine.with_photos() choice.
_PHOTO_CHOICES = {
    "All photos": "all",
    "My own photos only": "own",
    "Downloaded photos only": "downloaded",
}

# Grout level labels, indexed 1..3 to match src.grout level ids. The wording
# names the STRUCTURE, not the number, because the number alone reads backwards
# (level 2 keeps the big outlines and drops the small ones).
_GROUT_LEVELS = (
    "Each tile",
    "Groups",
    "Super-groups",
)

# Stroke style + colour choices come from src.grout (single source of truth,
# same rule as SHAPE_MODES -> shape_names for the shape dropdown).
from src.grout import color_names as _grout_color_names
from src.grout import style_names as _grout_style_names
_GROUT_STYLES = _grout_style_names()
_GROUT_COLORS = _grout_color_names()

_THUMB_DIR = Path("data/.thumbs")
_THUMB_CACHE_PX = 200    # resolution stored on disk
_THUMB_DISPLAY_PX = 120  # size rendered in grid
_GRID_COLS = 5
_SMART_INDEX = Path("data/smart_index.pkl")

# Lightness thresholds (normalised 0–1, derived from PIL grayscale mean)
_L_RANGES = {
    "Dark":   (0.00, 0.35),
    "Mid":    (0.35, 0.65),
    "Bright": (0.65, 1.00),
}
# Texture threshold: std-dev of grayscale channel (normalised)
_TEX_THRESHOLD = 0.10

# Tile Library pagination — hard caps so huge libraries (hundreds of
# thousands of tiles) can never flood the Tk widget tree or RAM.
_LIB_PAGE_SIZE = 200   # tiles added to the grid per Refresh / Load More
_LIB_SCAN_CAP = 2000   # max files examined per click (thumbnail cost)


def _spread_dropdown_columns(widget, columns=2):
    """Lay a CTk dropdown out in `columns` side-by-side columns.

    The shape list is 50 entries long — as one column that is taller than the
    screen, so Tk turns it into a scrolling menu and the list can only be read
    by dragging. A CTk dropdown is a ``tkinter.Menu`` underneath, and Tk menus
    support a per-entry ``columnbreak``: the entry it is set on starts a new
    column, so the whole list opens at once.

    Safe to call on any CTkComboBox/CTkOptionMenu; a no-op if the widget has no
    dropdown or Tk refuses the option. Values are fixed at construction here, so
    one call after building the widget is enough (Tk rebuilds the entries only
    when ``values`` is reconfigured).
    """
    menu = getattr(widget, "_dropdown_menu", None)
    if menu is None or columns < 2:
        return
    try:
        last = menu.index("end")
        if last is None:
            return
        count = last + 1
        per_column = -(-count // columns)      # ceil, so the last column is the short one
        for i in range(per_column, count, per_column):
            menu.entryconfigure(i, columnbreak=1)
    except tkinter.TclError:
        pass                                    # older Tk: fall back to one column


class _TextboxStream:
    """Mirror a stdout/stderr stream into a CTkTextbox.

    Everything written to the wrapped stream (plain ``print`` from the
    engines, indexers, AND ``tqdm`` progress bars) is forwarded both to the
    original terminal stream and to the GUI console, so the sidebar shows
    exactly what PowerShell shows.  Carriage returns (used by tqdm to redraw
    a bar in place) overwrite the current console line instead of spamming
    new ones.  Writes are marshalled onto the Tk main loop via ``after``.
    """

    def __init__(self, textbox: "ctk.CTkTextbox", after_fn, original):
        self._textbox = textbox
        self._after = after_fn
        self._original = original

    def write(self, s):
        if self._original is not None:
            try:
                self._original.write(s)
                self._original.flush()
            except Exception:
                pass
        if s:
            self._after(0, lambda text=s: self._append(text))
        return len(s)

    def _append(self, s):
        try:
            tb = self._textbox
            s = s.replace("\r\n", "\n")
            if "\r" in s:
                # tqdm redraw — keep only the text after the last CR and
                # overwrite the current (last) console line.
                tail = s.split("\r")[-1]
                tb.delete("end-1c linestart", "end-1c")
                tb.insert("end", tail)
            else:
                tb.insert("end", s)
            tb.see("end")
        except Exception:
            pass

    def flush(self):
        if self._original is not None:
            try:
                self._original.flush()
            except Exception:
                pass

    def isatty(self):
        # Delegate so tqdm keeps its rich, in-place progress format when the
        # app was launched from a real terminal.
        return bool(self._original is not None and self._original.isatty())


class App(ctk.CTk):
    def __init__(self):
        super().__init__()
        # Slightly enlarge every widget/font for readability.
        ctk.set_widget_scaling(1.1)

        self.title("Neural-Mosaic 5.7 (Solid Geometry)")
        self.geometry("1250x900")
        set_window_icon(self)
        neon = load_art(NEON_FILE)      # shown while a preview is empty
        self._neon_img = neon and ctk.CTkImage(
            light_image=neon, dark_image=neon, size=(200, 200))

        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(0, weight=1)

        # Shared fonts (created after the root window exists).
        self.FONT_CONSOLE = ctk.CTkFont(size=12)
        self.FONT_SMALL = ctk.CTkFont(size=12)

        self.prefs = load_prefs()
        self.theme = get_theme(self.prefs["theme"])
        self._appearance_win = None
        self._said = {}              # label -> (English text, values) last shown
        self.output_dir = None
        self._active_dl: PackDownloader | None = None
        self._lib_images: list = []   # keeps CTkImage refs alive
        self._lib_loading = False
        self._lib_selected: set[Path] = set()
        self._lib_cell_frames: dict[Path, ctk.CTkFrame] = {}
        self._lib_paths: list[Path] = []  # filtered+sorted scan list (paginated)
        self._lib_scan_pos = 0            # resume index into _lib_paths
        self._lib_shown = 0               # tiles currently in the grid
        self._preview_smart = PreviewRenderer()
        # Separate renderer: restyling borders must not discard a photo preview
        # that is still being matched.
        self._preview_borders = PreviewRenderer(serial=True)
        self._base_p = None          # (photo preview without grout, its key)
        self._rendering_p = False    # a photo preview is being matched
        self._showing_scheme_p = False
        self._preview_typo = PreviewRenderer()
        self._preview_glyphs = PreviewRenderer(serial=True)
        self._showing_glyphs_t = False   # glyph sample (not a photo) on screen
        self._preview_img_ref_p = None
        self._preview_img_ref_t = None
        self._preview_pil_p = None        # last full-res preview (for refit on resize)
        self._preview_pil_t = None
        self._preview_last_fit_p = None
        self._preview_last_fit_t = None

        self._init_sidebar()
        self._init_tabs()
        self._init_theme()
        self._set_texts(self.prefs["language"])

        # Mirror all stdout/stderr (engine prints + tqdm bars) into the
        # sidebar console so the GUI shows exactly what the terminal shows.
        self._stdout_orig = sys.stdout
        self._stderr_orig = sys.stderr
        sys.stdout = _TextboxStream(self.console, self.after, self._stdout_orig)
        sys.stderr = _TextboxStream(self.console, self.after, self._stderr_orig)
        self.protocol("WM_DELETE_WINDOW", self._on_close)

        self.smart_engine = None
        self.typo_engine = TypoEngine()

    def _on_close(self):
        sys.stdout = self._stdout_orig
        sys.stderr = self._stderr_orig
        self.destroy()

    # --- LANGUAGE ---
    # Widgets are created with English texts and translated afterwards; what the
    # program reads back from them goes through to_english().

    def _set_texts(self, code):
        retranslate(self, code)
        for label, (text, values) in list(self._said.items()):
            if label.winfo_exists():
                label.configure(text=tr(text, **values))
        if self._appearance_win is not None and self._appearance_win.winfo_exists():
            self._appearance_win.title(tr("Appearance & Language"))

    def _say(self, label, text, **values):
        """Show a changing text, and remember it for a change of language."""
        self._said[label] = (text, values)
        label.configure(text=tr(text, **values))

    def _on_language(self, name):
        code = {v: k for k, v in languages().items()}[name]
        self.prefs["language"] = code
        save_prefs(self.prefs)
        self._set_texts(code)
        self._mark_theme()

    # --- APPEARANCE ---

    def _init_theme(self):
        """Mark the few widgets with a special role, then paint the window."""
        for btn in (self.btn_load_smart, self.btn_input_p, self.btn_run_p,
                    self.btn_input_t, self.btn_run_t):
            set_role(btn, "primary")
        for btn in (self.btn_stop_dl, self.btn_cancel_p, self.btn_cancel_t):
            set_role(btn, "danger")
        for frame in (self.lbl_preview_p.master, self.lbl_preview_t.master):
            set_role(frame, "outline")
        set_role(self.sidebar, "base")
        self._themer = ThemeApplier(self)
        for box in (self, self.sidebar, self.tab_photo, self.tab_typo,
                    self.tab_library, self.frame_settings_p,
                    self.frame_settings_t, self.lib_scroll,
                    self.lbl_preview_p.master, self.lbl_preview_t.master):
            self._themer.add_background(box)
        self._themer.apply(self.prefs["theme"])

    def _set_theme(self, name):
        self.prefs["theme"] = name
        save_prefs(self.prefs)
        self.theme = get_theme(name)
        self._themer.apply(name)
        self._mark_palette()
        self._mark_layout()
        for path, cell in self._lib_cell_frames.items():
            cell.configure(fg_color=self.theme.accent if path in self._lib_selected
                           else self.theme.panel)
        self._mark_theme()

    def _open_appearance(self):
        """Theme and language picker; both change the running program at once."""
        if self._appearance_win is not None and self._appearance_win.winfo_exists():
            self._appearance_win.focus()
            return
        win = self._appearance_win = ctk.CTkToplevel(self)
        win.title(tr("Appearance & Language"))
        set_window_icon(win)
        win.resizable(False, False)
        win.transient(self)
        ctk.CTkLabel(win, text=tr("Background theme"),
                     font=ctk.CTkFont(size=16, weight="bold")).grid(
            row=0, column=0, columnspan=3, pady=(16, 6))
        self._theme_cards = {}
        for i, (name, theme) in enumerate(THEMES.items()):
            img = thumbnail(name)
            card = ctk.CTkButton(
                win, text=tr(theme.label), compound="top",
                image=ctk.CTkImage(light_image=img, dark_image=img, size=img.size),
                fg_color="transparent", border_width=3,
                command=lambda n=name: self._set_theme(n))
            card.grid(row=1 + i // 3, column=i % 3, padx=8, pady=8)
            self._theme_cards[name] = card
        ctk.CTkLabel(win, text=tr("Language"),
                     font=ctk.CTkFont(size=16, weight="bold")).grid(
            row=3, column=0, columnspan=3, pady=(10, 4))
        names = languages()
        self.menu_language = ctk.CTkOptionMenu(
            win, values=list(names.values()), command=self._on_language)
        self.menu_language.set(names[current_language()])
        self.menu_language.grid(row=4, column=0, columnspan=3, pady=(0, 10))
        ctk.CTkButton(win, text=tr("Close"), width=100, command=win.destroy).grid(
            row=5, column=0, columnspan=3, pady=(4, 16))
        self._mark_theme()

    def _mark_theme(self):
        win = self._appearance_win
        if win is None or not win.winfo_exists():
            return
        t = self.theme
        win.configure(fg_color=t.base)
        for child in win.winfo_children():
            if isinstance(child, ctk.CTkButton):
                child.configure(fg_color=t.panel, hover_color=t.hover,
                                bg_color=t.base, border_color=t.border)
            elif isinstance(child, ctk.CTkLabel):
                child.configure(bg_color=t.base)
        self._theme_cards[self.prefs["theme"]].configure(border_color=t.accent)

    # --- scheme colours ---

    def _set_palette(self, name):
        self.prefs["palette"] = name
        save_prefs(self.prefs)
        self._mark_palette()
        self._update_layout_bar()
        self._refresh_border_preview()

    def _on_colour_groups(self):
        self.prefs["colour_groups"] = bool(self.check_groups.get())
        save_prefs(self.prefs)
        self._update_layout_bar()
        self._refresh_border_preview()

    def _mark_palette(self):
        for name, btn in self._palette_btns.items():
            btn.configure(border_color=self.theme.accent
                          if name == self.prefs["palette"] else self.theme.panel)

    def _show_scheme_bar(self, visible):
        """The colours belong to the scheme, so they show up only with it."""
        if visible and not self.scheme_bar.winfo_manager():
            self.scheme_bar.pack(pady=(6, 0))
        elif not visible:
            self.scheme_bar.pack_forget()

    def _init_sidebar(self):
        self.sidebar = ctk.CTkFrame(self, width=250, corner_radius=0)
        self.sidebar.grid(row=0, column=0, sticky="nsew")

        art = load_art(LOGO_FILE)
        self.logo = ctk.CTkLabel(
            self.sidebar, text="NEURAL\nMOSAIC", compound="top",
            image=art and ctk.CTkImage(light_image=art, dark_image=art, size=(96, 96)),
            font=ctk.CTkFont(size=22, weight="bold"))
        self.logo.grid(row=0, column=0, padx=20, pady=(20, 10))

        # --- INDEXING SECTION ---
        self.btn_load_smart = ctk.CTkButton(self.sidebar, text="Load Smart Index", command=self.load_index)
        self.btn_load_smart.grid(row=1, column=0, padx=20, pady=(10, 5))

        self.btn_update_smart = ctk.CTkButton(self.sidebar, text="Update / Create Index", command=self.run_smart_indexer)
        self.btn_update_smart.grid(row=2, column=0, padx=20, pady=(5, 10))

        # --- TILE LIBRARY SECTION ---
        ctk.CTkLabel(self.sidebar, text="TILE LIBRARY", font=ctk.CTkFont(size=11, weight="bold"), text_color="#aaaaaa").grid(row=3, column=0, pady=(10, 2))

        self.lbl_library_status = ctk.CTkLabel(self.sidebar, text="EMPTY", text_color="red")
        self.lbl_library_status.grid(row=4, column=0, pady=(0, 4))

        # Ready-made photo packs (src/photo_packs.py).
        pack_box = ctk.CTkFrame(self.sidebar, fg_color="transparent")
        pack_box.grid(row=5, column=0, padx=15, pady=(2, 6))
        self._pack_btns = []
        for size in PACK_SIZES:
            btn = ctk.CTkButton(
                pack_box, width=220, text="",
                command=lambda n=size: self.download_pack(n))
            self._say(btn, "Photo Pack: {count} (~{gb} GB)",
                      count=size, gb=size * PHOTO_KB / 1e6)
            btn.pack(pady=2)
            self._pack_btns.append(btn)
        self.check_free_packs = ctk.CTkCheckBox(
            pack_box, text="Free licences only", font=self.FONT_SMALL,
            checkbox_width=18, checkbox_height=18)
        self.check_free_packs.pack(pady=(4, 0))

        import_box = ctk.CTkFrame(self.sidebar, fg_color="transparent")
        import_box.grid(row=8, column=0, padx=15, pady=(2, 6))
        self.btn_import = ctk.CTkButton(
            import_box, text="Import Your Photos...",
            width=220, command=self.import_photos,
        )
        self.btn_import.pack(pady=2)
        self.btn_import_folder = ctk.CTkButton(
            import_box, text="Import a Whole Folder...",
            width=220, command=self.import_folder,
        )
        self.btn_import_folder.pack(pady=2)

        self.progress_dl = ctk.CTkProgressBar(self.sidebar, width=220)
        self.progress_dl.set(0)
        self.progress_dl.grid(row=9, column=0, padx=15, pady=(0, 4))
        self.progress_dl.grid_remove()

        self.btn_stop_dl = ctk.CTkButton(
            self.sidebar, text="Stop Download",
            width=220,
            command=self._stop_download,
        )
        self.btn_stop_dl.grid(row=10, column=0, padx=15, pady=(0, 6))
        self.btn_stop_dl.grid_remove()

        # --- OUTPUT SETTINGS ---
        ctk.CTkLabel(self.sidebar, text="OUTPUT SETTINGS", font=ctk.CTkFont(size=11, weight="bold"), text_color="#aaaaaa").grid(row=11, column=0, pady=(10, 5))

        self.btn_out_dir = ctk.CTkButton(self.sidebar, text="Set Output Folder", command=self.select_output_dir)
        self.btn_out_dir.grid(row=12, column=0, padx=20, pady=5)

        self.entry_project_name = ctk.CTkEntry(self.sidebar, placeholder_text="Project Name")
        self.entry_project_name.grid(row=13, column=0, padx=20, pady=5)

        self.console = ctk.CTkTextbox(self.sidebar, width=220, font=self.FONT_CONSOLE)
        self.console.grid(row=14, column=0, padx=10, pady=20, sticky="nsew")
        self.sidebar.grid_rowconfigure(14, weight=1)

        self.btn_appearance = ctk.CTkButton(
            self.sidebar, text="Appearance & Language...", width=220,
            command=self._open_appearance)
        self.btn_appearance.grid(row=15, column=0, padx=15, pady=(0, 16))

        self._check_library_status()

    def _init_tabs(self):
        self.tabview = ctk.CTkTabview(self)
        self.tabview.grid(row=0, column=1, padx=20, pady=20, sticky="nsew")

        self.tab_photo = self.tabview.add("Smart Photo Mosaic")
        self.tab_typo = self.tabview.add("Symbol Mosaic (Typo)")
        self.tab_library = self.tabview.add("Tile Library")

        self._setup_photo_tab()
        self._setup_typo_tab()
        self._setup_library_tab()

    def _make_quickstart_frame(self, parent, steps: list):
        outer = ctk.CTkFrame(parent, fg_color="#3d4147", corner_radius=8)
        outer.pack(fill="x", padx=10, pady=(0, 14))

        set_role(ctk.CTkFrame(outer, width=3, corner_radius=0), "accent").pack(
            side="left", fill="y"
        )

        content = ctk.CTkFrame(outer, fg_color="transparent")
        content.pack(side="left", fill="both", expand=True, padx=(8, 12), pady=10)

        ctk.CTkLabel(
            content,
            text="Quick Start",
            font=ctk.CTkFont(size=13, weight="bold"),
            text_color="#c9cdd4",
        ).pack(anchor="w", pady=(0, 8))

        for i, step in enumerate(steps, 1):
            row = ctk.CTkFrame(content, fg_color="transparent")
            row.pack(anchor="w", fill="x", pady=2)

            set_role(ctk.CTkLabel(
                row,
                text=str(i),
                width=22, height=22,
                corner_radius=11,
                font=ctk.CTkFont(size=11, weight="bold"),
            ), "accent").pack(side="left", padx=(0, 10))

            ctk.CTkLabel(
                row,
                text=step,
                font=ctk.CTkFont(size=13),
                text_color="#c9cdd4",
                justify="left",
                anchor="w",
                wraplength=400,
            ).pack(side="left", anchor="w")

    def _make_info_banner(self, parent, title, subtitle, steps, warn=None):
        """Return (not place) an explainer banner frame; caller grids/packs it."""
        outer = ctk.CTkFrame(parent, fg_color="#3d4147", corner_radius=8)

        set_role(ctk.CTkFrame(outer, width=3, corner_radius=0), "accent").pack(
            side="left", fill="y"
        )

        content = ctk.CTkFrame(outer, fg_color="transparent")
        content.pack(side="left", fill="both", expand=True, padx=(8, 12), pady=10)

        ctk.CTkLabel(
            content, text=title,
            font=ctk.CTkFont(size=14, weight="bold"),
            text_color="#c9cdd4",
        ).pack(anchor="w", pady=(0, 2))

        ctk.CTkLabel(
            content, text=subtitle,
            font=ctk.CTkFont(size=12),
            text_color="#c9cdd4",
            justify="left", anchor="w", wraplength=820,
        ).pack(anchor="w", pady=(0, 8))

        for i, step in enumerate(steps, 1):
            row = ctk.CTkFrame(content, fg_color="transparent")
            row.pack(anchor="w", fill="x", pady=2)
            set_role(ctk.CTkLabel(
                row, text=str(i),
                width=22, height=22, corner_radius=11,
                font=ctk.CTkFont(size=11, weight="bold"),
            ), "accent").pack(side="left", padx=(0, 10))
            ctk.CTkLabel(
                row, text=step,
                font=ctk.CTkFont(size=12),
                text_color="#c9cdd4",
                justify="left", anchor="w", wraplength=780,
            ).pack(side="left", anchor="w")

        if warn:
            label = ctk.CTkLabel(
                content, text="",
                font=ctk.CTkFont(size=12),
                text_color=("#8a5a00", "#e0b060"),
                justify="left", anchor="w", wraplength=820,
            )
            self._say(label, warn, n=_LIB_PAGE_SIZE)
            label.pack(anchor="w", pady=(8, 0))

        return outer

    def _setup_photo_tab(self):
        outer = self.tab_photo
        # uniform: a wide preview image must not squeeze the settings
        outer.grid_columnconfigure((0, 1), weight=1, uniform="half")
        outer.grid_rowconfigure(0, weight=1)
        outer.grid_rowconfigure(1, weight=0)

        # LEFT — settings
        frame = ctk.CTkScrollableFrame(outer, fg_color="transparent")
        frame.grid(row=0, column=0, sticky="nsew", padx=(10, 4), pady=(10, 0))
        self.frame_settings_p = frame

        ctk.CTkLabel(frame, text="REGIONAL COLOR MOSAIC", font=ctk.CTkFont(size=18, weight="bold")).pack(pady=10)

        self._make_quickstart_frame(frame, [
            "Get photos  —  sidebar → Photo Pack",
            "Your own photos: Import, then Update / Create Index",
            "Next time  —  sidebar → Load Smart Index",
            "Select input image  (button below)",
            "Set output folder & project name  (sidebar)",
            "Configure settings and click  RENDER",
        ])

        self.btn_input_p = ctk.CTkButton(frame, text="Select Input Image", command=self.select_input_p)
        self.btn_input_p.pack(pady=10)

        ctk.CTkLabel(frame, text="Photos in the Mosaic").pack(pady=(10, 0))
        self.menu_photos = ctk.CTkOptionMenu(
            frame, width=220,
            values=["All photos", "My own photos only", "Downloaded photos only"])
        self.menu_photos.set("All photos")
        self.menu_photos.pack(pady=5)

        ctk.CTkLabel(frame, text="Output Resolution").pack(pady=(10, 0))
        self.seg_res_p = ctk.CTkSegmentedButton(frame, values=["2K", "4K", "8K", "16K"])
        self.seg_res_p.set("8K")
        self.seg_res_p.pack(pady=5)

        ctk.CTkLabel(frame, text="Tile Size Multiplier", font=("Arial", 12, "bold")).pack(pady=(15, 0))
        self.seg_scale_p = ctk.CTkSegmentedButton(
            frame, values=["0.5", "0.75", "1.0", "1.75", "2.0"],
        )
        self.seg_scale_p.set("1.0")
        self.seg_scale_p.configure(command=self._on_tile_scale_changed)
        self.seg_scale_p.pack(pady=5)

        ctk.CTkLabel(frame, text="Tile Shape").pack(pady=(10, 0))
        # Single source of truth: the engine's SHAPE_MODES registry, which is
        # ordered alphabetically so this list is scannable by name.
        self.combo_shape = ctk.CTkComboBox(
            frame, values=shape_names(), command=self._on_shape_selected,
        )
        self.combo_shape.set("")
        self.combo_shape.pack(pady=5)
        # The shapes do not fit on screen as one column — open them as two.
        _spread_dropdown_columns(self.combo_shape, columns=2)

        self.check_mirror = ctk.CTkCheckBox(
            frame, text="Allow Mirroring  (small library)",
            command=self._on_mirror_toggled)
        self.check_mirror.select()
        self.check_mirror.pack(pady=(15, 5))

        self.check_edge_aware = ctk.CTkCheckBox(
            frame, text="Edge-Aware Matching  (large library)",
            command=self._on_edge_aware_toggled)
        self.check_edge_aware.deselect()
        self.check_edge_aware.pack(pady=5)

        # Tile Borders: one control for both separator effects. "Gap (uniform)"
        # maps to border_mode (tiles rendered at 94% of the cell -> uniform
        # black gap); "Grout: ..." maps to grout_preset (lines drawn on the
        # finished mosaic — hierarchical L1/L2/L3 for square/hexagon/triangle/
        # kites, flat single-width for all other shapes; _apply_grout picks
        # the mode per shape). The engine still accepts both independently;
        # the GUI deliberately exposes them as mutually exclusive to avoid
        # the confusing checkbox+dropdown combinatorics.
        ctk.CTkLabel(frame, text="Tile Borders").pack(pady=(10, 0))
        self.combo_borders = ctk.CTkOptionMenu(
            frame, values=["Off", "Gap (uniform)",
                           "Grout: thin", "Grout: medium", "Grout: thick"],
            command=self._on_borders_changed)
        self.combo_borders.set("Off")
        self.combo_borders.pack(pady=5)

        # Which STRUCTURE the grout outlines. The levels already existed (an
        # edge is classified by the highest group it separates), but only their
        # thickness was user-facing, so every level was always drawn at once.
        # Picking a level means dropping the ones BELOW it: for kites, level 2
        # stops outlining the single kites and leaves the 6-kite hexagons, and
        # level 3 leaves only the 7-hexagon flowers.
        self.seg_grout_level = ctk.CTkSegmentedButton(
            frame, values=list(_GROUT_LEVELS), command=self._on_borders_changed)
        self.seg_grout_level.set(_GROUT_LEVELS[0])
        self.seg_grout_level.pack(pady=(0, 5))

        # HOW the tiles are grouped: miniatures of the selected shape. Shown only
        # while groups are visible somewhere (outlined or coloured); the anchor
        # keeps their place in the column.
        layout_anchor = ctk.CTkFrame(frame, fg_color="transparent", height=1)
        layout_anchor.pack()
        self.layout_bar = ctk.CTkFrame(layout_anchor, fg_color="transparent")
        self._layout_btns = {}
        self._layout_shown = None        # (shape, palette) of the miniatures
        self._layout_images = {}

        # Stroke style + colour of the grout lines (user verdict 2026-07-19:
        # all 10 decorative styles + basic palette). Only read when a
        # "Grout: ..." preset is active; "solid"/"black" reproduce the
        # classic pass byte-for-byte.
        self.combo_grout_style = ctk.CTkOptionMenu(
            frame, values=[f"Style: {s}" for s in _GROUT_STYLES],
            command=self._on_borders_changed)
        self.combo_grout_style.set(f"Style: {_GROUT_STYLES[0]}")
        self.combo_grout_style.pack(pady=(0, 5))

        self.combo_grout_color = ctk.CTkOptionMenu(
            frame, values=[f"Color: {c}" for c in _GROUT_COLORS],
            command=self._on_borders_changed)
        self.combo_grout_color.set(f"Color: {_GROUT_COLORS[0]}")
        self.combo_grout_color.pack(pady=(0, 5))

        # Opt-in sidecar <mosaic>_settings.json, so a render can be repeated.
        # (The used-tiles report is CLI only: --save-used-tiles.)
        self.check_save_settings = ctk.CTkCheckBox(
            frame, text="Save Render Settings  (JSON)")
        self.check_save_settings.deselect()
        self.check_save_settings.pack(pady=5)

        ctk.CTkLabel(frame, text="POST-PROCESSING",
                     font=("Arial", 12, "bold")).pack(pady=(20, 5))

        ctk.CTkLabel(frame, text="Color Blend").pack(pady=(10, 0))
        self.seg_blend = ctk.CTkSegmentedButton(
            frame, values=["0%", "10%", "20%", "30%", "40%"],
        )
        self.seg_blend.set("0%")
        self.seg_blend.pack(pady=5)

        ctk.CTkLabel(frame, text="Tile Tint").pack(pady=(10, 0))
        self.seg_tint = ctk.CTkSegmentedButton(
            frame, values=["0%", "10%", "20%", "30%", "40%"],
        )
        self.seg_tint.set("0%")
        self.seg_tint.pack(pady=5)

        # RIGHT — preview pane
        prev_frame = ctk.CTkFrame(outer, fg_color="#33363b", corner_radius=8)
        prev_frame.grid(row=0, column=1, sticky="nsew", padx=(4, 10), pady=(10, 0))
        prev_frame.grid_columnconfigure(0, weight=1)
        prev_frame.grid_rowconfigure(2, weight=1)

        ctk.CTkLabel(
            prev_frame, text="PREVIEW",
            font=ctk.CTkFont(size=13, weight="bold"),
            text_color="#a8adb5",
        ).grid(row=0, column=0, pady=(10, 0))

        head_p = ctk.CTkFrame(prev_frame, fg_color="transparent")
        head_p.grid(row=1, column=0, pady=(4, 0))
        ctrl_p = ctk.CTkFrame(head_p, fg_color="transparent")
        ctrl_p.pack()

        # Colours of the shape scheme. Not a render setting: a mosaic takes its
        # colours from the photos.
        self.scheme_bar = ctk.CTkFrame(head_p, fg_color="transparent")
        self._palette_btns = {}
        for name in palette_names():
            img = palette_swatch(name)
            btn = set_role(ctk.CTkButton(
                self.scheme_bar, text="", width=62, height=26, border_width=3,
                corner_radius=5, fg_color="transparent", hover=False,
                image=ctk.CTkImage(light_image=img, dark_image=img, size=(44, 14)),
                command=lambda n=name: self._set_palette(n)), "keep")
            btn.grid(row=0, column=len(self._palette_btns), padx=2)
            self._palette_btns[name] = btn
        self.check_groups = ctk.CTkCheckBox(
            self.scheme_bar, text="Colour groups",
            command=self._on_colour_groups)
        if self.prefs["colour_groups"]:
            self.check_groups.select()
        self.check_groups.grid(row=1, column=0, columnspan=len(self._palette_btns),
                               pady=(6, 0))
        self._mark_palette()
        self._update_grout_controls()

        self.seg_zoom_p = ctk.CTkSegmentedButton(
            ctrl_p,
            values=["¼", "½", "Full"],
            font=ctk.CTkFont(size=11),
            width=160,
        )
        self.seg_zoom_p.set("½")
        self.seg_zoom_p.pack(side="left", padx=(0, 8))

        self.btn_preview_p = ctk.CTkButton(
            ctrl_p, text="Generate Preview", width=130,
            command=self._trigger_smart_preview,
        )
        self.btn_preview_p.pack(side="left")
        self.btn_preview_p.configure(state="disabled")  # no shape selected yet

        self.lbl_preview_p = ctk.CTkLabel(
            prev_frame,
            text="Select image and load index\nto enable preview",
            image=self._neon_img, compound="top",
            text_color="#a8adb5",
            font=ctk.CTkFont(size=14),
        )
        self.lbl_preview_p.grid(row=2, column=0, padx=8, pady=8)
        self.lbl_preview_p.bind("<Configure>", self._on_preview_resize_p)

        self.lbl_preview_status_p = ctk.CTkLabel(
            prev_frame, text="", text_color="#a8adb5",
            font=self.FONT_SMALL,
        )
        self.lbl_preview_status_p.grid(row=3, column=0, pady=(0, 8))

        self.progress_render_p = ctk.CTkProgressBar(prev_frame, width=260)
        self.progress_render_p.set(0)
        self.progress_render_p.grid(row=4, column=0, pady=(0, 10))
        self.progress_render_p.grid_remove()

        # Cancel is only visible while a render thread is running; it sets the
        # threading.Event polled by SmartEngine._do_render at loop boundaries.
        self.cancel_event_p = None
        self.btn_cancel_p = ctk.CTkButton(
            prev_frame, text="Cancel render", width=140, height=28,
           
            command=self._cancel_render_p,
        )
        self.btn_cancel_p.grid(row=5, column=0, pady=(0, 10))
        self.btn_cancel_p.grid_remove()

        self.btn_run_p = ctk.CTkButton(
            outer,
            text="RENDER SMART MOSAIC",
            height=50,
            font=ctk.CTkFont(size=14, weight="bold"),
            command=self.run_photo,
        )
        self.btn_run_p.grid(row=1, column=0, columnspan=2, sticky="ew", padx=20, pady=(10, 5))

        # Deep Zoom export — independent of the render above; works on any
        # existing image, builds a DZI pyramid via src/tools/make_dzi.
        self.btn_dzi_p = ctk.CTkButton(
            outer,
            text="Export Deep Zoom (DZI)...",
            height=36,
            command=self.export_dzi,
        )
        self.btn_dzi_p.grid(row=2, column=0, columnspan=2, sticky="ew", padx=20, pady=(0, 5))

        # DZI export progress — hidden until an export starts (shown/hidden with
        # grid()/grid_remove() like the render bars). make_dzi drives it via
        # progress_cb; a full 16K pyramid is tens of thousands of tiles.
        self.progress_dzi_p = ctk.CTkProgressBar(outer, width=260)
        self.progress_dzi_p.set(0)
        self.progress_dzi_p.grid(row=3, column=0, columnspan=2, sticky="ew",
                                 padx=20, pady=(0, 15))
        self.progress_dzi_p.grid_remove()

    _TYPO_PLACEHOLDER = "Tick a Font Group\nto see its glyphs"

    def _setup_typo_tab(self):
        outer = self.tab_typo
        # uniform: a wide preview image must not squeeze the settings
        outer.grid_columnconfigure((0, 1), weight=1, uniform="half")
        outer.grid_rowconfigure(0, weight=1)
        outer.grid_rowconfigure(1, weight=0)

        # LEFT — settings
        frame = ctk.CTkScrollableFrame(outer, fg_color="transparent")
        frame.grid(row=0, column=0, sticky="nsew", padx=(10, 4), pady=(10, 0))
        self.frame_settings_t = frame

        ctk.CTkLabel(frame, text="SYMBOL MOSAIC (GLOBAL FONTS)", font=ctk.CTkFont(size=18, weight="bold")).pack(pady=10)

        self._make_quickstart_frame(frame, [
            "Select input image  (button below)",
            "Set output folder & project name  (sidebar)",
            "Configure font/symbol settings and click  RENDER",
        ])

        self.btn_load_typo = ctk.CTkButton(frame, text="Load Typo Index (Fast)", command=self.load_typo_index)
        self.btn_load_typo.pack(pady=5)

        self.lbl_typo_status = ctk.CTkLabel(frame, text="Status: Not Loaded", text_color="red")
        self.lbl_typo_status.pack(pady=(0, 10))

        self.btn_scan_fonts = ctk.CTkButton(frame, text="Update / Create Font Index", width=200, command=self.scan_fonts)
        self.btn_scan_fonts.pack(pady=5)

        self.btn_add_fonts = ctk.CTkButton(frame, text="Add Your Fonts...", width=200, command=self.add_fonts)
        self.btn_add_fonts.pack(pady=5)

        ctk.CTkLabel(frame, text="--------------------------------").pack(pady=10)

        self.btn_input_t = ctk.CTkButton(frame, text="Select Input Image", command=self.select_input_t)
        self.btn_input_t.pack(pady=10)

        ctk.CTkLabel(frame, text="Output Resolution").pack(pady=(10, 0))
        self.seg_res_t = ctk.CTkSegmentedButton(frame, values=["4K", "8K", "16K"])
        self.seg_res_t.set("8K")
        self.seg_res_t.pack(pady=5)

        ctk.CTkLabel(frame, text="Symbol Size Multiplier", font=("Arial", 12, "bold")).pack(pady=(15, 0))
        self.seg_scale_t = ctk.CTkSegmentedButton(
            frame, values=["0.5", "0.75", "1.0", "1.75", "2.0"],
        )
        self.seg_scale_t.set("1.0")
        self.seg_scale_t.pack(pady=5)

        ctk.CTkLabel(frame, text="Font Groups (select one or more)",
                     font=("Arial", 12, "bold")).pack(pady=(15, 5))

        self.font_group_vars = {}
        groups_frame = ctk.CTkFrame(frame, fg_color="transparent")
        groups_frame.pack(pady=5, padx=20, fill="x")

        # Nothing is ticked at start; ticking a group shows random glyphs from it.
        for group_key, label in GROUP_LABELS.items():
            var = ctk.BooleanVar(value=False)
            cb = ctk.CTkCheckBox(
                groups_frame, text=label, variable=var,
                command=self._on_font_groups_changed,
            )
            cb.pack(anchor="w", pady=2)
            self.font_group_vars[group_key] = var

        ctk.CTkLabel(frame, text="Style Mode").pack(pady=(10, 0))
        self.combo_mode = ctk.CTkComboBox(
            frame, width=180,
            values=["black_on_white", "white_on_black"],
            command=self._on_typo_mode_changed,
        )
        self.combo_mode.set("black_on_white")
        self.combo_mode.pack(pady=5)

        ctk.CTkLabel(frame, text="Variation (lower = sharper, higher = organic)").pack(pady=(10, 0))
        self.seg_variation = ctk.CTkSegmentedButton(
            frame, values=["5", "20", "50"],
        )
        self.seg_variation.set("20")
        self.seg_variation.pack(pady=5)

        # RIGHT — preview pane
        prev_frame = ctk.CTkFrame(outer, fg_color="#33363b", corner_radius=8)
        prev_frame.grid(row=0, column=1, sticky="nsew", padx=(4, 10), pady=(10, 0))
        prev_frame.grid_columnconfigure(0, weight=1)
        prev_frame.grid_rowconfigure(2, weight=1)

        ctk.CTkLabel(
            prev_frame, text="PREVIEW",
            font=ctk.CTkFont(size=13, weight="bold"),
            text_color="#a8adb5",
        ).grid(row=0, column=0, pady=(10, 0))

        ctrl_t = ctk.CTkFrame(prev_frame, fg_color="transparent")
        ctrl_t.grid(row=1, column=0, pady=(4, 0))

        self.seg_zoom_t = ctk.CTkSegmentedButton(
            ctrl_t,
            values=["¼", "½", "Full"],
            font=ctk.CTkFont(size=11),
            width=160,
        )
        self.seg_zoom_t.set("½")
        self.seg_zoom_t.pack(side="left", padx=(0, 8))

        self.btn_preview_t = ctk.CTkButton(
            ctrl_t, text="Generate Preview", width=130,
            command=self._trigger_typo_preview,
        )
        self.btn_preview_t.pack(side="left")

        self.lbl_preview_t = ctk.CTkLabel(
            prev_frame,
            text=self._TYPO_PLACEHOLDER,
            image=self._neon_img, compound="top",
            text_color="#a8adb5",
            font=ctk.CTkFont(size=14),
        )
        self.lbl_preview_t.grid(row=2, column=0, padx=8, pady=8)
        self.lbl_preview_t.bind("<Configure>", self._on_preview_resize_t)

        self.lbl_preview_status_t = ctk.CTkLabel(
            prev_frame, text="", text_color="#a8adb5",
            font=self.FONT_SMALL,
        )
        self.lbl_preview_status_t.grid(row=3, column=0, pady=(0, 8))

        self.progress_render_t = ctk.CTkProgressBar(prev_frame, width=260)
        self.progress_render_t.set(0)
        self.progress_render_t.grid(row=4, column=0, pady=(0, 10))
        self.progress_render_t.grid_remove()

        self.cancel_event_t = None
        self.btn_cancel_t = ctk.CTkButton(
            prev_frame, text="Cancel render", width=140, height=28,
           
            command=self._cancel_render_t,
        )
        self.btn_cancel_t.grid(row=5, column=0, pady=(0, 10))
        self.btn_cancel_t.grid_remove()

        self.btn_run_t = ctk.CTkButton(
            outer,
            text="RENDER SYMBOL MOSAIC",
            height=50,
            font=ctk.CTkFont(size=14, weight="bold"),
            command=self.run_typo,
        )
        self.btn_run_t.grid(row=1, column=0, columnspan=2, sticky="ew", padx=20, pady=(10, 15))

    # --- PREVIEW ---

    _ZOOM_SHORT_EDGE = {"¼": 450, "½": 900, "Full": 1800}

    def _update_grout_controls(self, _choice=None):
        """Enable only the grout menus that affect the current render."""
        grout = to_english(self.combo_borders.get()).startswith("Grout: ")
        state = "normal" if grout else "disabled"
        self.combo_grout_style.configure(state=state)
        self.combo_grout_color.configure(state=state)
        self.seg_grout_level.configure(state=state)
        self._update_layout_bar()

    # --- group layouts -------------------------------------------------------

    def _group_layout(self, shape):
        """The layout chosen for *shape*, or its default."""
        try:
            return resolve_layout(shape, self.prefs["layouts"].get(shape))
        except ValueError:                   # hand-edited or outdated choice
            return resolve_layout(shape)

    def _set_layout(self, shape, layout):
        self.prefs["layouts"][shape] = layout
        save_prefs(self.prefs)
        self._mark_layout()
        self._refresh_border_preview()

    def _update_layout_bar(self):
        """Show the layout miniatures when they have an effect on screen."""
        shape = self.combo_shape.get()
        grout = to_english(self.combo_borders.get()).startswith("Grout: ")
        outlined = grout and to_english(self.seg_grout_level.get()) != _GROUT_LEVELS[0]
        if shape not in shape_names() or not (outlined
                                              or self.prefs["colour_groups"]):
            self.layout_bar.pack_forget()
            self.layout_bar.master.configure(height=1)
            return
        if not self.layout_bar.winfo_manager():
            self.layout_bar.pack(pady=(4, 8))
        wanted = (shape, self.prefs["palette"])
        if self._layout_shown == wanted:
            self._mark_layout()
            return
        if self._layout_shown is None or self._layout_shown[0] != shape:
            self._build_layout_buttons(shape)
        self._layout_shown = wanted
        layouts = list(self._layout_btns)

        def _draw():
            for n in layouts:
                img = layout_thumbnail(shape, n, wanted[1])
                self.after(0, lambda n=n, img=img: self._put_layout_image(
                    wanted, n, img))
        threading.Thread(target=_draw, daemon=True).start()

    def _build_layout_buttons(self, shape):
        for btn in self._layout_btns.values():
            btn.destroy()
        self._layout_btns, self._layout_images = {}, {}
        # A button created without an image never shows one set later; the blank
        # also gives the buttons their final size at once.
        blank = Image.new("RGBA", (140, 105), (0, 0, 0, 0))
        for i, (n, title) in enumerate(layout_titles(shape).items()):
            btn = set_role(ctk.CTkButton(
                self.layout_bar, text=tr(title), compound="top",
                image=ctk.CTkImage(light_image=blank, size=blank.size), width=156, height=136,
                border_width=3, corner_radius=6, font=self.FONT_SMALL,
                command=lambda n=n: self._set_layout(shape, n)), "keep")
            btn.grid(row=i // 2, column=i % 2, padx=4, pady=4)
            self._layout_btns[n] = btn
        self._mark_layout()

    def _put_layout_image(self, wanted, n, img):
        if self._layout_shown != wanted or n not in self._layout_btns:
            return                           # another shape was picked meanwhile
        self._layout_images[n] = ctk.CTkImage(light_image=img, dark_image=img,
                                              size=img.size)
        self._layout_btns[n].configure(image=self._layout_images[n])

    def _mark_layout(self):
        shape = self.combo_shape.get()
        if shape not in shape_names():
            return
        chosen, t = self._group_layout(shape), self.theme
        for n, btn in self._layout_btns.items():
            btn.configure(fg_color=t.panel, hover_color=t.hover, bg_color=t.base,
                          text_color="#dfe2e7",
                          border_color=t.accent if n == chosen else t.border)

    def _border_settings(self):
        """Map the 'Tile Borders' menu to engine kwargs.

        Returns ``(border_mode, grout_preset, grout_level, grout_style,
        grout_color)``: the uniform-gap flag, the grout preset (None when no
        grout), the smallest structure the grout outlines, and the stroke
        style/colour. Gap and grout are mutually exclusive by construction.
        """
        level = _GROUT_LEVELS.index(to_english(self.seg_grout_level.get())) + 1
        style = to_english(self.combo_grout_style.get()).removeprefix("Style: ")
        color = to_english(self.combo_grout_color.get()).removeprefix("Color: ")
        val = to_english(self.combo_borders.get())
        if val == "Gap (uniform)":
            return True, None, level, style, color
        if val.startswith("Grout: "):
            return False, val.removeprefix("Grout: "), level, style, color
        return False, None, level, style, color

    def _on_shape_selected(self, choice):
        """Show the shape's tiling scheme in the preview pane and unlock rendering.

        The scheme is drawn from the engine's geometry with the current borders.
        It never starts a photo render: that stays on the Generate Preview button.
        """
        self._update_grout_controls()
        if not choice:
            self._preview_borders.cancel()
            self._preview_pil_p = None
            self._preview_last_fit_p = None
            self._showing_scheme_p = False
            self._show_scheme_bar(False)
            self._show_placeholder(self.lbl_preview_p,
                                   "Select a Tile Shape\nto enable preview")
            self._say(self.lbl_preview_status_p, "")
            self.btn_preview_p.configure(state="disabled")
            return
        if not self._rendering_p:
            self.btn_preview_p.configure(state="normal")
        self._refresh_border_preview()

    # --- live border preview -------------------------------------------------

    def _on_borders_changed(self, _choice=None):
        self._update_grout_controls()
        self._refresh_border_preview()

    def _on_tile_scale_changed(self, _value=None):
        # A photo preview on screen stays until the user asks for a new one.
        # Nothing on screen yet = the first scheme is still being drawn.
        if self._showing_scheme_p or self._preview_pil_p is None:
            self._refresh_border_preview()

    def _preview_key(self):
        """What a photo preview must match to be reused under new borders."""
        return (self.combo_shape.get(), float(self.seg_scale_p.get() or "1.0"),
                self._border_settings()[0])

    def _refresh_border_preview(self):
        """Redraw the borders: over the photo preview when it fits, else over
        the shape scheme. Runs off the Tk thread, debounced."""
        shape = self.combo_shape.get()
        if shape not in shape_names():
            return
        key = self._preview_key()
        _, scale, border_mode = key
        _, preset, level, style, color = self._border_settings()
        base = None
        if self._base_p is not None and self._base_p[1] == key:
            base = self._base_p[0]
        engine = self.smart_engine
        layout = self._group_layout(shape)
        palette, groups = self.prefs["palette"], self.prefs["colour_groups"]
        # Fractal seams (koch_snowflake) take seconds to stroke.
        if not self._rendering_p:
            self._say(self.lbl_preview_status_p, "Drawing borders...")

        def _job():
            if base is None:
                return scheme_image(shape, view_zoom(scale), border_mode,
                                    preset, level, style, color,
                                    palette=palette, colour_groups=groups,
                                    layout=layout)
            if preset is None:
                return base
            return engine.overlay_grout(base, shape, scale, preset,
                                        level=level, style=style, color=color,
                                        layout=layout)

        self._preview_borders.request_job(
            _job,
            on_done=lambda img: self.after(
                0, lambda: self._show_border_preview(img, shape, base is None)),
            on_error=lambda msg: self.after(
                0, lambda: self._say(
                    self.lbl_preview_status_p, "Preview error: {msg}", msg=msg)),
        )

    def _show_border_preview(self, pil_img, shape, is_scheme):
        self._showing_scheme_p = is_scheme
        self._show_scheme_bar(is_scheme)
        self._show_smart_preview(pil_img)
        if self._rendering_p:
            self._say(self.lbl_preview_status_p, "Rendering preview...")
        elif is_scheme:
            self._say(self.lbl_preview_status_p,
                      "Shape scheme: {shape}  —  click Generate Preview to render",
                      shape=shape)
        else:
            self._say_size(self.lbl_preview_status_p, pil_img)

    def _say_size(self, label, pil_img):
        w, h = map(str, pil_img.size)
        self._say(label, "Preview  {w}×{h} px", w=w, h=h)

    def _trigger_smart_preview(self):
        if self.smart_engine is None or not getattr(self, "path_p", None):
            self._say(self.lbl_preview_status_p, "Load index and select an image first")
            return
        if not self.combo_shape.get():
            self._say(self.lbl_preview_status_p, "Select a Tile Shape first")
            return
        engine = self._engine_for_choice()
        if engine is None:
            self._say(self.lbl_preview_status_p, "No such photos in the index")
            return
        # allow_mirror / edge_aware affect matching but render_preview reads them
        # from engine.settings (not kwargs). Sync from the checkboxes here, on the
        # main thread before the debounced render fires, so the preview reflects
        # the current settings instead of the last full render's state.
        self.smart_engine.settings["allow_mirror"] = bool(self.check_mirror.get())
        self.smart_engine.settings["edge_aware"] = bool(self.check_edge_aware.get())
        border_mode = self._border_settings()[0]
        params = {
            "shape_mode": self.combo_shape.get(),
            "tile_scale": float(self.seg_scale_p.get() or "1.0"),
            "border_mode": border_mode,
        }
        # Matched without grout: the borders are laid on top afterwards, with
        # whatever the menus say by then, and can be restyled without a re-render.
        key = self._preview_key()
        short_edge = self._ZOOM_SHORT_EDGE.get(to_english(self.seg_zoom_p.get()), 900)
        self.btn_preview_p.configure(state="disabled")
        self._say(self.lbl_preview_status_p, "Rendering preview...")
        self._rendering_p = True
        self._preview_smart.request(
            engine,
            self.path_p,
            short_edge=short_edge,
            params=params,
            on_done=lambda img: self.after(
                0, lambda i=img: self._on_smart_preview_done(i, key)),
            on_error=lambda msg: self.after(
                0, lambda m=msg: self._on_smart_preview_error(m)),
        )

    def _on_smart_preview_done(self, pil_img, key):
        self._rendering_p = False
        self._base_p = (pil_img, key)
        self.btn_preview_p.configure(state="normal")
        self._refresh_border_preview()

    def _on_smart_preview_error(self, msg):
        self._rendering_p = False
        self.btn_preview_p.configure(state="normal")
        self._say(self.lbl_preview_status_p, "Preview error: {msg}", msg=msg)

    def _fit_preview(self, label, pil_img, which, avail):
        """Scale pil_img to fill the available label area and show it.

        Allows upscaling so small zoom levels still fill the (large) preview
        pane — the old hard 440x560 cap left the image tiny in a big frame.
        """
        avail_w = max(avail[0] - 16, 80)
        avail_h = max(avail[1] - 16, 80)
        img_w, img_h = pil_img.size
        scale = min(avail_w / img_w, avail_h / img_h)
        disp_w = max(1, int(img_w * scale))
        disp_h = max(1, int(img_h * scale))
        ctk_img = ctk.CTkImage(light_image=pil_img, dark_image=pil_img, size=(disp_w, disp_h))
        if which == "p":
            self._preview_img_ref_p = ctk_img
        else:
            self._preview_img_ref_t = ctk_img
        label.configure(image=ctk_img, text="")

    def _show_placeholder(self, label, text):
        """Shrink the empty preview to the neon tile and its text, so the
        background shows."""
        label.configure(image=self._neon_img or "", text=tr(text))
        label.grid_configure(sticky="")

    def _avail_for(self, label):
        # A placeholder is only as big as its text: stretch it before measuring.
        if not label.grid_info().get("sticky"):
            label.grid_configure(sticky="nsew")
            self.update_idletasks()
        w, h = label.winfo_width(), label.winfo_height()
        if w <= 1 or h <= 1:
            w, h = 560, 620
        return w, h

    def _show_smart_preview(self, pil_img):
        self._preview_pil_p = pil_img
        self._preview_last_fit_p = None
        self._fit_preview(self.lbl_preview_p, pil_img, "p", self._avail_for(self.lbl_preview_p))

    def _on_preview_resize_p(self, event):
        if self._preview_pil_p is None:
            return
        size = (event.width, event.height)
        if size == self._preview_last_fit_p:
            return
        self._preview_last_fit_p = size
        self._fit_preview(self.lbl_preview_p, self._preview_pil_p, "p", size)

    def _typo_engine_for_groups(self, selected_groups):
        """Return a TypoEngine filtered to selected_groups, cached by group set.

        Rebuilds (re-reads the index) only when the selection changes, so
        previews that only tweak scale/mode/zoom reuse the same engine.
        """
        key = frozenset(selected_groups)
        if getattr(self, "_typo_preview_key", None) != key:
            self._typo_preview_engine = TypoEngine(selected_groups=selected_groups)
            self._typo_preview_key = key
        return self._typo_preview_engine

    # --- glyph sample ---------------------------------------------------------

    def _selected_font_groups(self):
        return [k for k, v in self.font_group_vars.items() if v.get()]

    def _on_font_groups_changed(self):
        """Show random glyphs from the ticked groups. Never renders the photo:
        that stays on the Generate Preview button."""
        # A photo preview still in flight was started for the old groups.
        self._preview_typo.cancel()
        self.btn_preview_t.configure(state="normal")
        groups = self._selected_font_groups()
        if not groups:
            self._preview_glyphs.cancel()
            self._showing_glyphs_t = False
            self._preview_pil_t = None
            self._preview_last_fit_t = None
            self._show_placeholder(self.lbl_preview_t, self._TYPO_PLACEHOLDER)
            self._say(self.lbl_preview_status_t, "")
            return
        library, mode = self.typo_engine.library, to_english(self.combo_mode.get())
        self._preview_glyphs.request_job(
            lambda: glyph_sheet(library, groups, mode),
            on_done=lambda img: self.after(0, lambda: self._show_glyph_sheet(img)),
            on_error=lambda msg: self.after(
                0, lambda: self._say(
                    self.lbl_preview_status_t, "Glyph preview: {msg}", msg=msg)),
        )

    def _on_typo_mode_changed(self, _choice=None):
        # A photo preview on screen stays until the user asks for a new one.
        if self._showing_glyphs_t:
            self._on_font_groups_changed()

    def _show_glyph_sheet(self, pil_img):
        if not self._selected_font_groups():
            return                            # everything was unticked meanwhile
        self._show_typo_preview(pil_img)
        self._showing_glyphs_t = True
        self._say(self.lbl_preview_status_t, "Random glyphs  —  click Generate Preview to render")

    def _trigger_typo_preview(self):
        if not getattr(self, "path_t", None):
            self._say(self.lbl_preview_status_t, "Load typo index and select an image first")
            return
        # Match run_typo: the preview must reflect the selected Font Groups,
        # not the all-groups self.typo_engine used only as a load sanity check.
        selected_groups = self._selected_font_groups()
        if not selected_groups:
            self._say(self.lbl_preview_status_t, "Select at least one Font Group")
            return
        engine = self._typo_engine_for_groups(selected_groups)
        if not engine.library:
            self._say(self.lbl_preview_status_t, "No glyphs after filter — select more groups")
            return
        params = {
            "mode": to_english(self.combo_mode.get()),
            "scale": float(self.seg_scale_t.get() or "1.0"),
            "variation": int(self.seg_variation.get()),
        }
        short_edge = self._ZOOM_SHORT_EDGE.get(to_english(self.seg_zoom_t.get()), 900)
        self._preview_glyphs.cancel()
        self.btn_preview_t.configure(state="disabled")
        self._say(self.lbl_preview_status_t, "Rendering preview...")
        self._preview_typo.request(
            engine,
            self.path_t,
            short_edge=short_edge,
            params=params,
            on_done=lambda img: self.after(0, lambda i=img: self._show_typo_preview(i)),
            on_error=lambda msg: self.after(
                0, lambda m=msg: self._on_typo_preview_error(m)),
        )

    def _on_typo_preview_error(self, msg):
        self.btn_preview_t.configure(state="normal")
        self._say(self.lbl_preview_status_t, "Preview error: {msg}", msg=msg)

    def _show_typo_preview(self, pil_img):
        self._showing_glyphs_t = False
        self._preview_pil_t = pil_img
        self._preview_last_fit_t = None
        self._fit_preview(self.lbl_preview_t, pil_img, "t", self._avail_for(self.lbl_preview_t))
        self._say_size(self.lbl_preview_status_t, pil_img)
        self.btn_preview_t.configure(state="normal")

    def _on_preview_resize_t(self, event):
        if self._preview_pil_t is None:
            return
        size = (event.width, event.height)
        if size == self._preview_last_fit_t:
            return
        self._preview_last_fit_t = size
        self._fit_preview(self.lbl_preview_t, self._preview_pil_t, "t", size)

    # --- TILE LIBRARY ---

    def _check_library_status(self):
        all_dirs = LIBRARY_DIRS
        total = sum(
            len(list(d.glob("*.jpg"))) + len(list(d.glob("*.png")))
            for d in all_dirs if d.exists()
        )
        if total == 0:
            text, color = "EMPTY", "#ff4444"
        elif total < STARTER_TARGET:
            text, color = "{n} images", "#ff9900"
        elif total < 5000:
            text, color = "{n} images", "#ffdd00"
        else:
            text, color = "{n} images", "#33cc55"
        self._say(self.lbl_library_status, text, n=total)
        self.lbl_library_status.configure(text_color=color)

    def _run_download(self, work):
        """Run *work* in the background with the progress bar and Stop button.

        One download at a time: the buttons are off until it ends.
        """
        buttons = [*self._pack_btns, self.btn_import, self.btn_import_folder]

        def _begin():
            for btn in buttons:
                btn.configure(state="disabled")
            self.progress_dl.grid()
            self.progress_dl.configure(mode="indeterminate")
            self.progress_dl.start()
            self.btn_stop_dl.grid()

        def _end():
            self._active_dl = None
            self.progress_dl.stop()
            self.progress_dl.grid_remove()
            self.btn_stop_dl.grid_remove()
            for btn in buttons:
                btn.configure(state="normal")
            self._check_library_status()

        def _work():
            try:
                work()
            except Exception as exc:
                self.log("Download error: {exc}", exc=exc)
            finally:
                self.after(0, _end)

        _begin()
        threading.Thread(target=_work, daemon=True).start()

    def _stop_download(self):
        if self._active_dl is not None:
            self._active_dl.stop()
            self.log("Stop requested — finishing current image and saving state...")

    def download_pack(self, size):
        """Fetch a ready-made pack, then index it, so a mosaic can follow."""
        free_only = bool(self.check_free_packs.get())
        licences = (
            "Every photo has a licence that also allows commercial use, as long "
            "as its author is credited."
            if free_only else
            "About 60% of the photos have NON-COMMERCIAL licences: a mosaic made "
            "with them must not be sold or used in advertising. For such work "
            "cancel and tick \"Free licences only\".")
        if not messagebox.askokcancel(tr("Download photo pack"), tr(
                "{count} photos from the public COCO dataset, up to about {gb} GB. "
                "Photos you already have are skipped, and the index is built at "
                "the end.\n\n{licences}\n\nThe licence and author's page of each "
                "photo are saved in {file}.",
                count=size, gb=size * PHOTO_KB / 1e6, licences=tr(licences),
                file=(PACK_DIR.parent / LICENCE_FILE).resolve())):
            return

        def _progress(done, total):
            if done % 20 == 0 or done == total:
                self.after(0, lambda: self.progress_dl.set(done / total))

        def _determinate():
            self.progress_dl.stop()
            self.progress_dl.configure(mode="determinate")
            self.progress_dl.set(0)

        def _work():
            pack = PackDownloader(size, free_only)
            pack.on_message = self.log
            pack.on_progress = _progress
            self._active_dl = pack
            self.after(0, _determinate)
            saved = pack.run()
            self.log("Photo pack: {saved} new files.", saved=saved)
            if pack.stopped:
                self.log("Click the same pack to continue, or 'Update / Create "
                         "Index' to use the photos you have.")
            elif saved or not _SMART_INDEX.is_file():
                self.after(0, self.run_smart_indexer)
        self._run_download(_work)

    def import_photos(self):
        paths = filedialog.askopenfilenames(
            filetypes=[(tr("Images"), " ".join("*" + t for t in PHOTO_TYPES)),
                       (tr("All files"), "*.*")]
        )
        if paths:
            self._import(lambda: paths)

    def import_folder(self):
        """Add every photo of a folder and its subfolders."""
        folder = filedialog.askdirectory()
        if folder:
            self._import(lambda: photos_in(folder))

    def _import(self, find):
        """Add the photos that *find* returns; it runs off the Tk thread."""
        def _progress(done, total):
            self.after(0, lambda: self.progress_dl.set(done / total))

        def _determinate():
            self.progress_dl.stop()
            self.progress_dl.configure(mode="determinate")
            self.progress_dl.set(0)

        def _work():
            paths = find()
            if not paths:
                self.log("No photos in this folder.")
                return
            job = PhotoImporter(paths)
            job.on_progress = _progress
            self._active_dl = job
            self.after(0, _determinate)
            added = job.run()
            self.log("Your photos added: {n}. They are smaller copies; the originals "
                     "were not changed.", n=added)
            if job.already:
                self.log("Already in the library: {n}", n=job.already)
            if job.failed:
                self.log("Could not be read: {n} ({names})", n=len(job.failed),
                         names=", ".join(job.failed[:5]))
            if added:
                self.log("Now click 'Update / Create Index' to use them.")
        self._run_download(_work)

    def _engine_for_choice(self):
        """The engine with the photos chosen in the menu, or None if it has none."""
        engine = self.smart_engine.with_photos(
            _PHOTO_CHOICES[to_english(self.menu_photos.get())])
        if engine.paths:
            return engine
        self.log("The index has no such photos. Add them, click 'Update / Create "
                 "Index', or choose 'All photos'.")
        return None

    def log(self, msg, **values):
        # stdout is mirrored into the sidebar console by _TextboxStream, so a
        # plain print reaches both the terminal and the GUI exactly once.
        print(tr(msg, **values))

    # --- ENGINE AND INDEX MANAGEMENT ---

    def run_smart_indexer(self):
        def _run():
            self.log("Starting Smart Indexer... (Wait)")
            try:
                idx = SmartIndexer()
                idx.run()
                self.log("Indexing Complete! Reloading Engine...")
                self.smart_engine = SmartEngine()
                self.log("Engine Reloaded with new data.")
            except Exception as e:
                self.log("Indexer Error: {e}", e=e)
        threading.Thread(target=_run, daemon=True).start()

    def load_index(self):
        def _load():
            self.log("Loading Smart Index from disk...")
            try:
                self.smart_engine = SmartEngine()
                self.log("Smart Engine Ready!")
            except Exception as e:
                self.log("Error: {e}", e=e)
        threading.Thread(target=_load, daemon=True).start()

    def load_typo_index(self):
        def _show(text, color, values):
            self._say(self.lbl_typo_status, text, **values)
            self.lbl_typo_status.configure(text_color=color)

        def _set_status(text, color, **values):
            # Tkinter is not thread-safe: marshal the widget update onto the
            # main loop instead of configuring from this worker thread.
            self.after(0, lambda: _show(text, color, values))

        def _load():
            try:
                if not indexer_typo.INDEX_FILE.exists():    # the first time
                    self.log("No font index yet: creating it, please wait...")
                    _set_status("Status: Creating the index...", "#ffaa00")
                    indexer_typo.main()
                self.log("Loading Font Index from disk...")
                self.typo_engine = TypoEngine()
                self._typo_preview_key = None       # its engine has the old index
                if self.typo_engine.library:
                    count = len(self.typo_engine.library)
                    self.log("SUCCESS: Loaded {count} symbols.", count=count)
                    _set_status("Status: Ready ({n} sym)", "#33cc55", n=count)
                else:
                    self.log("ERROR: Index empty.")
                    _set_status("Status: Missing", "#ff4444")
            except Exception as e:
                self.log("Error loading typo index: {e}", e=e)
                _set_status("Status: Error", "#ff4444")
            finally:
                self.after(0, lambda: self._allow_font_index(True))
        self._allow_font_index(False)
        threading.Thread(target=_load, daemon=True).start()

    def _allow_font_index(self, allowed):
        """Two scans at once would write the same file."""
        for button in (self.btn_load_typo, self.btn_scan_fonts, self.btn_add_fonts):
            button.configure(state="normal" if allowed else "disabled")

    def scan_fonts(self):
        def _scan():
            self.log("Starting Font Scan...")
            # In this process: an installed program has no Python to start.
            try:
                indexer_typo.main()
                self.log("Font scan complete.")
                self.after(0, self.load_typo_index)     # allows the buttons again
            except Exception as e:
                self.log("Error: {e}", e=e)
                self.after(0, lambda: self._allow_font_index(True))
        self._allow_font_index(False)
        threading.Thread(target=_scan, daemon=True).start()

    def add_fonts(self):
        paths = filedialog.askopenfilenames(
            filetypes=[(tr("Fonts"), "*.ttf *.otf"), (tr("All files"), "*.*")])
        if not paths:
            return
        try:
            added = indexer_typo.add_own_fonts(paths)
        except OSError as e:
            self.log("Error: {e}", e=e)
            return
        self.log("Your fonts added: {n}", n=added)
        if added:
            self.scan_fonts()

    def _open_data_folder(self):
        folder = USER_DIR / "data"
        try:
            folder.mkdir(parents=True, exist_ok=True)
            open_folder(folder)
        except OSError as e:
            self.log("Error: {e}", e=e)

    def select_output_dir(self):
        self.output_dir = filedialog.askdirectory()
        if self.output_dir:
            self.log("Output: {out_dir}", out_dir=self.output_dir)

    # Mirroring and edge-aware matching are mutually exclusive: ticking one
    # unticks the other. Neither is ever disabled, so switching takes one click.
    def _on_mirror_toggled(self):
        if self.check_mirror.get():
            self.check_edge_aware.deselect()

    def _on_edge_aware_toggled(self):
        if self.check_edge_aware.get():
            self.check_mirror.deselect()

    def select_input_p(self):
        self.path_p = filedialog.askopenfilename()
        if self.path_p:
            # The cached preview shows the previous image.
            self._preview_smart.cancel()
            self._rendering_p = False
            self._base_p = None
            if self.combo_shape.get():
                self.btn_preview_p.configure(state="normal")
                self._refresh_border_preview()
            self._say(self.lbl_preview_status_p, "Image selected — click Generate Preview")

    def select_input_t(self):
        self.path_t = filedialog.askopenfilename()
        if self.path_t:
            self._say(self.lbl_preview_status_t, "Image selected — click Generate Preview")

    def _get_auto_filename(self, prefix, ext):
        if not self.output_dir:
            self.log("ERROR: Set Output Folder first!")
            return None
        proj = self.entry_project_name.get().strip() or "Mosaic"
        ts = datetime.now().strftime("%Y%m%d_%H%M%S")
        return os.path.join(self.output_dir, f"{proj}_{prefix}_{ts}{ext}")

    def run_photo(self):
        if not self.smart_engine or not getattr(self, 'path_p', None):
            self.log("Error: Load Smart Index and Select Image first!")
            return
        if not self.combo_shape.get():
            self.log("Error: Select a Tile Shape first!")
            return
        engine = self._engine_for_choice()
        if engine is None:
            return
        photos = _PHOTO_CHOICES[to_english(self.menu_photos.get())]
        out = self._get_auto_filename("Smart", ".jpg")
        if not out:
            return

        self.smart_engine.settings["allow_mirror"] = bool(self.check_mirror.get())
        self.smart_engine.settings["edge_aware"] = bool(self.check_edge_aware.get())
        res = self.seg_res_p.get()
        shape = self.combo_shape.get()
        scale = float(self.seg_scale_p.get() or "1.0")
        border_mode, grout_preset, grout_level, grout_style, grout_color = \
            self._border_settings()
        grout_layout = self._group_layout(shape)
        blend_strength = int((self.seg_blend.get() or "0%").replace("%", "")) / 100.0
        tint_strength = int((self.seg_tint.get() or "0%").replace("%", "")) / 100.0
        save_settings = bool(self.check_save_settings.get())
        input_path = self.path_p

        if res in ("8K", "16K"):
            self.log("NOTE: {res} rendering requires ~2-4 GB free RAM. "
                     "Close other applications for best performance.", res=res)

        self.btn_run_p.configure(state="disabled")
        self.progress_render_p.set(0)
        self.progress_render_p.grid()
        self.cancel_event_p = threading.Event()
        self.btn_cancel_p.configure(state="normal")
        self.btn_cancel_p.grid()

        def _progress(done, total):
            frac = done / total if total else 0
            self.after(0, lambda f=frac: self.progress_render_p.set(f))

        cancel_event = self.cancel_event_p

        def _run():
            try:
                engine.create_mosaic(
                    input_path, out, res, shape,
                    tile_scale=scale, border_mode=border_mode,
                    blend_strength=blend_strength, tint_strength=tint_strength,
                    grout_preset=grout_preset,
                    grout_level=grout_level,
                    grout_style=grout_style,
                    grout_color=grout_color,
                    grout_layout=grout_layout,
                    progress_cb=_progress, cancel_event=cancel_event,
                )
                self.log("DONE! Smart Mosaic saved.")
                if save_settings:
                    # What the engine really used: it drops edge-aware on a
                    # 75-dim index.
                    edge_aware, mirror = engine._resolve_matching_modes()
                    path = write_render_settings(
                        out, input_path=input_path, resolution=res,
                        tile_scale=scale, shape=shape, photos=photos,
                        mirror=mirror, edge_aware=edge_aware,
                        border_mode=border_mode, grout_preset=grout_preset,
                        grout_level=grout_level, grout_style=grout_style,
                        grout_color=grout_color, grout_layout=grout_layout,
                        blend_strength=blend_strength,
                        tint_strength=tint_strength,
                    )
                    self.log("Render settings saved: {name}", name=path.name)
            except RenderCancelled:
                self.log("Render cancelled - no output file written.")
            except Exception as e:
                self.log("Error: {e}", e=e)
                import traceback
                traceback.print_exc()
            finally:
                self.after(0, self._finish_render_p)
        threading.Thread(target=_run, daemon=True).start()

    def _cancel_render_p(self):
        if self.cancel_event_p is not None:
            self.cancel_event_p.set()
            self.btn_cancel_p.configure(state="disabled")
            self.log("Cancelling render...")

    def _finish_render_p(self):
        self.progress_render_p.grid_remove()
        self.btn_cancel_p.grid_remove()
        self.cancel_event_p = None
        self.btn_run_p.configure(state="normal")

    def export_dzi(self):
        in_path = filedialog.askopenfilename(
            title=tr("Select mosaic image to export as Deep Zoom"),
            initialdir=getattr(self, "output_dir", None) or None,
            filetypes=[(tr("Images"), "*.jpg *.jpeg *.png"), (tr("All files"), "*.*")],
        )
        if not in_path:
            return
        out_dir = filedialog.askdirectory(title=tr("Select output folder for the DZI pyramid"))
        if not out_dir:
            return

        in_path = Path(in_path)
        out_dir = Path(out_dir)
        self.btn_dzi_p.configure(state="disabled")
        self.progress_dzi_p.set(0)
        self.progress_dzi_p.grid()
        self.log("Exporting Deep Zoom: {name} -> {out_dir}  (skip-if-exists)",
                 name=in_path.name, out_dir=out_dir)

        def _progress(done, total):
            frac = done / total if total else 0
            self.after(0, lambda f=frac: self.progress_dzi_p.set(f))

        def _run():
            try:
                from .tools.make_dzi import make_dzi
                page = make_dzi(in_path, out_dir, skip_existing=True, progress_cb=_progress)
                self.log("DONE! Open this file in your browser: {page}", page=page)
            except Exception as e:
                self.log("Error: {e}", e=e)
                import traceback
                traceback.print_exc()
            finally:
                self.after(0, lambda: self.btn_dzi_p.configure(state="normal"))
                self.after(0, self.progress_dzi_p.grid_remove)
        threading.Thread(target=_run, daemon=True).start()

    def run_typo(self):
        if not getattr(self, 'path_t', None):
            self.log("Error: Select Input Image first")
            return
        out = self._get_auto_filename("Symbol", ".png")
        if not out:
            return

        res = self.seg_res_t.get()
        mode = to_english(self.combo_mode.get())
        scale = float(self.seg_scale_t.get() or "1.0")
        selected_groups = self._selected_font_groups()
        if not selected_groups:
            self.log("ERROR: Select at least one Font Group!")
            return
        variation = int(self.seg_variation.get())

        # Reuse the group-filtered engine the preview already built (cached by
        # group set, resolved on the main thread) instead of re-reading the
        # index pickle on every render.
        active_engine = self._typo_engine_for_groups(selected_groups)
        if not active_engine.library:
            self.log("ERROR: No glyphs after filter. Select more groups.")
            return

        self.btn_run_t.configure(state="disabled")
        self.progress_render_t.set(0)
        self.progress_render_t.grid()
        self.cancel_event_t = threading.Event()
        self.btn_cancel_t.configure(state="normal")
        self.btn_cancel_t.grid()

        def _progress(done, total):
            frac = done / total if total else 0
            self.after(0, lambda f=frac: self.progress_render_t.set(f))

        cancel_event = self.cancel_event_t

        def _run():
            self.log("Starting Multi-Font Render...")
            self.log("Groups: {names}", names=", ".join(
                tr(GROUP_LABELS[g]) for g in selected_groups))
            try:
                active_engine.process(
                    self.path_t, out, res, mode,
                    scale=scale,
                    variation=variation,
                    progress_cb=_progress, cancel_event=cancel_event,
                )
                self.log("DONE! Symbol Mosaic saved.")
            except RenderCancelled:
                self.log("Render cancelled - no output file written.")
            except Exception as e:
                self.log("Error: {e}", e=e)
                import traceback
                traceback.print_exc()
            finally:
                self.after(0, self._finish_render_t)
        threading.Thread(target=_run, daemon=True).start()

    def _cancel_render_t(self):
        if self.cancel_event_t is not None:
            self.cancel_event_t.set()
            self.btn_cancel_t.configure(state="disabled")
            self.log("Cancelling render...")

    def _finish_render_t(self):
        self.progress_render_t.grid_remove()
        self.btn_cancel_t.grid_remove()
        self.cancel_event_t = None
        self.btn_run_t.configure(state="normal")

    # ------------------------------------------------------------------ #
    # Tab 3: Tile Library Browser                                         #
    # ------------------------------------------------------------------ #

    def _setup_library_tab(self):
        outer = self.tab_library
        outer.grid_columnconfigure(0, weight=1)
        outer.grid_rowconfigure(0, weight=0)   # explainer
        outer.grid_rowconfigure(1, weight=0)   # header
        outer.grid_rowconfigure(2, weight=0)   # filter
        outer.grid_rowconfigure(3, weight=1)   # grid
        outer.grid_rowconfigure(4, weight=0)   # action bar

        # Explainer banner — what this tab is for and how to use it
        self._make_info_banner(
            outer,
            "What is the Tile Library?",
            "This is the quality-control panel for your tile collection — the "
            "photos used as mosaic pieces. Use it BEFORE rendering.",
            [
                "Click  Refresh  to load thumbnails of every tile "
                "(library + imported photos).",
                "Filter by filename, lightness or texture to find weak tiles "
                "(too dark, flat/boring).",
                "Click tiles to select them, then  Export Bad Tiles  to add them "
                "to excluded.txt — the indexer skips them, no files deleted.",
                "LAB Coverage Map  shows whether your tiles cover the full colour "
                "range (gaps = poorer matches).",
            ],
            warn="⚠  Tiles load in pages of {n} — click  Load More  to continue scanning. "
                 "With huge libraries use the filters to narrow the search.",
        ).grid(row=0, column=0, sticky="ew", padx=10, pady=(10, 0))

        # Header row
        header = ctk.CTkFrame(outer, fg_color="transparent")
        header.grid(row=1, column=0, sticky="ew", padx=10, pady=(10, 0))
        header.columnconfigure(1, weight=1)

        ctk.CTkLabel(
            header, text="TILE LIBRARY BROWSER",
            font=ctk.CTkFont(size=18, weight="bold"),
        ).grid(row=0, column=0, sticky="w")

        self.lbl_lib_count = ctk.CTkLabel(header, text="-- tiles", text_color="#aaaaaa")
        self.lbl_lib_count.grid(row=0, column=2, sticky="e", padx=10)

        ctk.CTkButton(
            header, text="Refresh", width=90,
            command=self._lib_refresh,
        ).grid(row=0, column=3, sticky="e")

        ctk.CTkButton(
            header, text="Open Data Folder", width=140,
            command=self._open_data_folder,
        ).grid(row=0, column=4, sticky="e", padx=(8, 0))

        # Filter bar — row 0: filename + sort / row 1: lightness + texture
        filter_frame = ctk.CTkFrame(outer, fg_color="#3d4147", corner_radius=6)
        filter_frame.grid(row=2, column=0, sticky="ew", padx=10, pady=(8, 0))
        filter_frame.columnconfigure(1, weight=1)

        ctk.CTkLabel(filter_frame, text="Filter:", width=50).grid(
            row=0, column=0, padx=(10, 4), pady=(8, 4))

        self.entry_lib_filter = ctk.CTkEntry(
            filter_frame, placeholder_text="filename contains...")
        self.entry_lib_filter.grid(row=0, column=1, sticky="ew", padx=4, pady=(8, 4))
        self.entry_lib_filter.bind("<Return>", lambda _e: self._lib_refresh())

        ctk.CTkLabel(filter_frame, text="Sort:", width=40).grid(
            row=0, column=2, padx=(8, 4), pady=(8, 4))

        self.combo_lib_sort = ctk.CTkComboBox(
            filter_frame, width=160,
            values=["Name A-Z", "Name Z-A", "Newest first", "Oldest first"],
            command=lambda _v: self._lib_refresh(),
        )
        self.combo_lib_sort.set("Name A-Z")
        self.combo_lib_sort.grid(row=0, column=3, padx=(0, 10), pady=(8, 4))

        row1 = ctk.CTkFrame(filter_frame, fg_color="transparent")
        row1.grid(row=1, column=0, columnspan=4, sticky="w", padx=10, pady=(0, 8))

        ctk.CTkLabel(row1, text="Lightness:", width=72,
                     font=ctk.CTkFont(size=12)).pack(side="left", padx=(0, 4))
        self.seg_lib_light = ctk.CTkSegmentedButton(
            row1, values=["All", "Dark", "Mid", "Bright"], width=260,
            command=lambda _v: self._lib_refresh(),
        )
        self.seg_lib_light.set("All")
        self.seg_lib_light.pack(side="left", padx=(0, 20))

        ctk.CTkLabel(row1, text="Texture:", width=60,
                     font=ctk.CTkFont(size=12)).pack(side="left", padx=(0, 4))
        self.seg_lib_texture = ctk.CTkSegmentedButton(
            row1, values=["All", "Flat", "Textured"], width=210,
            command=lambda _v: self._lib_refresh(),
        )
        self.seg_lib_texture.set("All")
        self.seg_lib_texture.pack(side="left")

        # Main scrollable grid
        self.lib_scroll = ctk.CTkScrollableFrame(outer, fg_color="transparent")
        self.lib_scroll.grid(row=3, column=0, sticky="nsew", padx=10, pady=5)
        for c in range(_GRID_COLS):
            self.lib_scroll.grid_columnconfigure(c, weight=1)

        self._lib_show_placeholder("Click  Refresh  to load the tile grid")

        # Action bar
        action_bar = ctk.CTkFrame(outer, fg_color="transparent")
        action_bar.grid(row=4, column=0, sticky="ew", padx=10, pady=(0, 10))

        self.lbl_lib_status = ctk.CTkLabel(action_bar, text="Ready", text_color="#aaaaaa")
        self.lbl_lib_status.pack(side="left", padx=5)

        self.btn_export_bad = ctk.CTkButton(
            action_bar, text="Export Bad Tiles...", width=160,
            state="disabled",
            command=self._lib_export_bad_tiles,
        )
        self.btn_export_bad.pack(side="right", padx=5)

        self.btn_lib_more = ctk.CTkButton(
            action_bar, text="Load More", width=110,
            state="disabled",
            command=self._lib_load_more,
        )
        self.btn_lib_more.pack(side="right", padx=5)

        ctk.CTkButton(
            action_bar, text="LAB Coverage Map", width=160,
            command=self._lib_show_lab_map,
        ).pack(side="right", padx=5)

    # ---- Library helpers ----

    def _lib_show_placeholder(self, text: str):
        for w in self.lib_scroll.winfo_children():
            w.destroy()
        ctk.CTkLabel(
            self.lib_scroll,
            text=text,
            text_color="#a8adb5",
            font=ctk.CTkFont(size=14),
        ).grid(row=0, column=0, columnspan=_GRID_COLS, pady=80)

    def _lib_collect_paths(self) -> list[Path]:
        all_dirs = LIBRARY_DIRS
        paths: list[Path] = []
        for d in all_dirs:
            if d.exists():
                paths.extend(d.glob("*.jpg"))
                paths.extend(d.glob("*.jpeg"))
                paths.extend(d.glob("*.png"))

        filter_text = self.entry_lib_filter.get().strip().lower()
        if filter_text:
            paths = [p for p in paths if filter_text in p.name.lower()]

        sort_mode = to_english(self.combo_lib_sort.get())
        if sort_mode == "Name A-Z":
            paths.sort(key=lambda p: p.name.lower())
        elif sort_mode == "Name Z-A":
            paths.sort(key=lambda p: p.name.lower(), reverse=True)
        elif sort_mode == "Newest first":
            paths.sort(key=lambda p: p.stat().st_mtime, reverse=True)
        elif sort_mode == "Oldest first":
            paths.sort(key=lambda p: p.stat().st_mtime)

        return paths

    def _lib_make_thumb(self, src: Path) -> tuple[Path, dict]:
        """Return (thumb_path, stats) — stats = {L, texture} normalised 0–1.

        Thumbnail is cached in _THUMB_DIR. Stats are computed from the cached
        thumbnail so repeated refreshes are free.
        """
        _THUMB_DIR.mkdir(parents=True, exist_ok=True)
        size_tag = src.stat().st_size
        dest = _THUMB_DIR / f"{src.stem}_{size_tag}.jpg"

        if dest.exists():
            with Image.open(dest) as thumb:
                arr = np.array(thumb.convert("L"), dtype=np.float32)
        else:
            with Image.open(src) as img:
                img = upright(img)
                img.thumbnail((_THUMB_CACHE_PX, _THUMB_CACHE_PX), Image.LANCZOS)
                rgb = img.convert("RGB")
                rgb.save(dest, "JPEG", quality=85)
                arr = np.array(rgb.convert("L"), dtype=np.float32)

        return dest, {
            "L": float(arr.mean() / 255.0),
            "texture": float(arr.std() / 255.0),
        }

    def _lib_passes_filter(self, stats: dict) -> bool:
        L, tex = stats["L"], stats["texture"]

        light_mode = to_english(self.seg_lib_light.get())
        if light_mode != "All":
            lo, hi = _L_RANGES[light_mode]
            if not (lo <= L < hi):
                return False

        texture_mode = to_english(self.seg_lib_texture.get())
        if texture_mode == "Flat" and tex >= _TEX_THRESHOLD:
            return False
        if texture_mode == "Textured" and tex < _TEX_THRESHOLD:
            return False

        return True

    def _lib_refresh(self):
        if self._lib_loading:
            return
        self._lib_loading = True
        self._lib_selected.clear()
        self._lib_cell_frames.clear()
        self.btn_export_bad.configure(state="disabled")
        self.btn_lib_more.configure(state="disabled")
        self.after(0, lambda: self._say(self.lbl_lib_status, "Scanning..."))
        threading.Thread(target=self._lib_load_grid,
                         kwargs={"fresh": True}, daemon=True).start()

    def _lib_load_more(self):
        if self._lib_loading:
            return
        self._lib_loading = True
        self.btn_lib_more.configure(state="disabled")
        self.after(0, lambda: self._say(self.lbl_lib_status, "Loading more..."))
        threading.Thread(target=self._lib_load_grid,
                         kwargs={"fresh": False}, daemon=True).start()

    def _lib_load_grid(self, fresh: bool = True):
        """Scan the library incrementally and append one page to the grid.

        Pagination guards: at most _LIB_PAGE_SIZE thumbnails are added and
        at most _LIB_SCAN_CAP files are examined per call, so a huge
        library (hundreds of thousands of tiles) can never flood the Tk
        widget tree or RAM. 'Load More' resumes from self._lib_scan_pos.
        """
        try:
            if fresh:
                self._lib_paths = self._lib_collect_paths()
                self._lib_scan_pos = 0
                self._lib_shown = 0
                self._lib_images = []
                self._lib_cell_frames.clear()
                # Runs on a worker thread; _check_library_status configures
                # sidebar widgets, so marshal it onto the main loop (Tk is
                # not thread-safe).
                self.after(0, self._check_library_status)

                if not self._lib_paths:
                    self.after(0, lambda: self._say(self.lbl_lib_count, "0 tiles"))
                    self.after(0, lambda: self._lib_show_placeholder(
                        "No tiles found. Download tiles using the sidebar."))
                    self.after(0, lambda: self._say(self.lbl_lib_status, "Ready — 0 tiles"))
                    return

                self.after(0, lambda: [w.destroy()
                                       for w in self.lib_scroll.winfo_children()])

            paths = self._lib_paths
            total = len(paths)
            px = _THUMB_DISPLAY_PX
            page_shown = 0
            scanned = 0

            while self._lib_scan_pos < total:
                if not self._lib_loading:
                    break
                if page_shown >= _LIB_PAGE_SIZE or scanned >= _LIB_SCAN_CAP:
                    break

                src = paths[self._lib_scan_pos]
                self._lib_scan_pos += 1
                scanned += 1

                try:
                    thumb_path, stats = self._lib_make_thumb(src)
                    if not self._lib_passes_filter(stats):
                        continue

                    pil_img = Image.open(thumb_path).copy()
                    ctk_img = ctk.CTkImage(
                        light_image=pil_img, dark_image=pil_img,
                        size=(px, px),
                    )
                    self._lib_images.append(ctk_img)

                    r = self._lib_shown // _GRID_COLS
                    c = self._lib_shown % _GRID_COLS
                    name = src.name if len(src.name) <= 16 else src.name[:14] + ".."

                    def _add(row=r, col=c, img=ctk_img, lbl=name, path=src):
                        cell = ctk.CTkFrame(
                            self.lib_scroll,
                            fg_color=self.theme.panel,
                            corner_radius=6,
                            width=px + 14,
                            height=px + 28,
                        )
                        cell.grid(row=row, column=col, padx=4, pady=4, sticky="n")
                        cell.grid_propagate(False)
                        img_lbl = ctk.CTkLabel(cell, image=img, text="")
                        img_lbl.pack(pady=(5, 2))
                        name_lbl = ctk.CTkLabel(
                            cell, text=lbl,
                            font=ctk.CTkFont(size=11),
                            text_color="#999999",
                        )
                        name_lbl.pack()
                        self._lib_cell_frames[path] = cell
                        handler = lambda _e, p=path, c=cell: self._lib_toggle_tile(p, c)
                        cell.bind("<Button-1>", handler)
                        img_lbl.bind("<Button-1>", handler)
                        name_lbl.bind("<Button-1>", handler)

                    self.after(0, _add)
                    self._lib_shown += 1
                    page_shown += 1

                except Exception:
                    pass

                if scanned % 25 == 0:
                    done = self._lib_scan_pos
                    self.after(0, lambda n=done: self._say(
                        self.lbl_lib_status, "Scanning {n}/{total}...",
                        n=n, total=total))

            remaining = total - self._lib_scan_pos

            if self._lib_shown == 0 and remaining == 0:
                self.after(0, lambda: self._lib_show_placeholder(
                    "No tiles match the current filters."))

            n_shown = self._lib_shown
            self.after(0, lambda: self._say(
                self.lbl_lib_count, "{n} / {total} tiles", n=n_shown, total=total))

            if remaining > 0:
                self.after(0, lambda: self.btn_lib_more.configure(
                    state="normal"))
                status = ("Ready — {n} tiles shown, "
                          "{left} files not scanned yet (Load More)")
            else:
                status = "Ready — {n} tiles shown of {total} scanned"
            self.after(0, lambda: self._say(self.lbl_lib_status, status, n=n_shown,
                                            left=remaining, total=total))

        finally:
            self._lib_loading = False

    # ---- Tile selection + export ----

    def _lib_toggle_tile(self, path: Path, cell: ctk.CTkFrame):
        if path in self._lib_selected:
            self._lib_selected.discard(path)
            cell.configure(fg_color=self.theme.panel)
        else:
            self._lib_selected.add(path)
            cell.configure(fg_color=self.theme.accent)

        n = len(self._lib_selected)
        if n == 0:
            self.btn_export_bad.configure(state="disabled")
            self._say(self.lbl_lib_status, "Ready")
        else:
            self.btn_export_bad.configure(state="normal")
            self._say(self.lbl_lib_status,
                      "{n} selected — click Export Bad Tiles to save", n=n)

    def _lib_export_bad_tiles(self):
        if not self._lib_selected:
            return
        by_dir: dict[Path, list[Path]] = {}
        for p in self._lib_selected:
            by_dir.setdefault(p.parent, []).append(p)

        newly_added = 0
        for parent, paths in by_dir.items():
            excluded_file = parent / "excluded.txt"
            existing: set[str] = set()
            if excluded_file.exists():
                existing = set(excluded_file.read_text(encoding="utf-8").splitlines())
            new_names = {p.name for p in paths}
            combined = existing | new_names
            excluded_file.write_text("\n".join(sorted(combined)), encoding="utf-8")
            newly_added += len(new_names - existing)

        total = len(self._lib_selected)
        self._say(self.lbl_lib_status,
                  "Exported {new} new tile(s) ({total} selected) to excluded.txt",
                  new=newly_added, total=total)

    # ---- LAB Coverage Map ----

    def _lib_show_lab_map(self):
        if not _SMART_INDEX.exists():
            self._say(self.lbl_lib_status, "LAB Map: smart_index.pkl not found — run Update / Create Index first")
            return

        self._say(self.lbl_lib_status, "Building LAB map...")
        threading.Thread(target=self._lib_build_lab_map, daemon=True).start()

    def _lib_build_lab_map(self):
        try:
            with open(_SMART_INDEX, "rb") as f:
                data = pickle.load(f)

            features = data["features"]          # (N, 79)
            N = len(features)

            # Mean LAB per tile — first 75 dims, every 3rd channel
            mean_L = features[:, 0:75:3].mean(axis=1) * 100           # 0..100
            mean_a = features[:, 1:75:3].mean(axis=1) * 255 - 128     # -128..127
            mean_b = features[:, 2:75:3].mean(axis=1) * 255 - 128     # -128..127

            # 2-component PCA of the full 75-dim LAB vectors
            pca = PCA(n_components=2, random_state=0)
            proj = pca.fit_transform(features[:, :75])
            var1 = pca.explained_variance_ratio_[0]
            var2 = pca.explained_variance_ratio_[1]

            self.after(0, lambda: self._lib_open_map_window(
                N, mean_L, mean_a, mean_b, proj, var1, var2))

        except Exception as exc:
            msg = str(exc)
            self.after(0, lambda: self._say(self.lbl_lib_status,
                                            "LAB Map error: {msg}", msg=msg))

    def _lib_open_map_window(self, N, mean_L, mean_a, mean_b, proj, var1, var2):
        win = ctk.CTkToplevel(self)
        win.title(tr("LAB Coverage Map — {n} tiles indexed", n=N))
        win.geometry("960x500")
        set_window_icon(win)
        win.grab_set()

        bg = "#1a1a2e"
        panel_bg = "#0d0d1a"
        tick_col = "#666688"
        label_col = "#aaaacc"
        title_col = "#ccccee"

        fig = Figure(figsize=(9.6, 4.8), facecolor=bg)

        # --- Plot 1: a-b hex bin (colour gamut coverage) ---
        ax1 = fig.add_subplot(121)
        ax1.set_facecolor(panel_bg)
        hb = ax1.hexbin(
            mean_a, mean_b,
            C=mean_L, reduce_C_function=np.mean,
            gridsize=28, cmap="RdYlGn", mincnt=1,
        )
        ax1.axhline(0, color="#334", lw=0.6, zorder=0)
        ax1.axvline(0, color="#334", lw=0.6, zorder=0)
        ax1.set_xlabel(tr("a*  (green ←→ red)"), color=label_col, fontsize=10)
        ax1.set_ylabel(tr("b*  (blue ←→ yellow)"), color=label_col, fontsize=10)
        ax1.set_title(tr("Colour Gamut Coverage (a–b)"), color=title_col, fontsize=11, pad=8)
        ax1.tick_params(colors=tick_col, labelsize=8)
        for spine in ax1.spines.values():
            spine.set_edgecolor("#334466")
        cb1 = fig.colorbar(hb, ax=ax1, pad=0.02)
        cb1.set_label(tr("mean L*"), color=label_col, fontsize=9)
        cb1.ax.yaxis.set_tick_params(color=tick_col, labelcolor=tick_col)

        # --- Plot 2: PCA scatter coloured by L* ---
        ax2 = fig.add_subplot(122)
        ax2.set_facecolor(panel_bg)
        sc = ax2.scatter(
            proj[:, 0], proj[:, 1],
            c=mean_L, cmap="plasma",
            s=3, alpha=0.45, linewidths=0, rasterized=True,
        )
        ax2.set_xlabel(f"PC1  ({var1:.0%} var)", color=label_col, fontsize=10)
        ax2.set_ylabel(f"PC2  ({var2:.0%} var)", color=label_col, fontsize=10)
        ax2.set_title(tr("PCA Diversity  (colour = L*)"), color=title_col, fontsize=11, pad=8)
        ax2.tick_params(colors=tick_col, labelsize=8)
        for spine in ax2.spines.values():
            spine.set_edgecolor("#334466")
        cb2 = fig.colorbar(sc, ax=ax2, pad=0.02)
        cb2.set_label("L*", color=label_col, fontsize=9)
        cb2.ax.yaxis.set_tick_params(color=tick_col, labelcolor=tick_col)

        fig.tight_layout(pad=1.8)

        canvas = FigureCanvasTkAgg(fig, master=win)
        canvas.draw()
        canvas.get_tk_widget().pack(fill="both", expand=True, padx=6, pady=6)

        self._say(self.lbl_lib_status,
                  "LAB Map — {n} tiles, PC1+PC2 = {var} variance",
                  n=N, var=f"{var1 + var2:.0%}")


if __name__ == "__main__":
    set_app_id()
    app = App()
    app.mainloop()
