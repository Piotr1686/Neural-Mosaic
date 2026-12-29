"""
src/theme_apply.py
------------------
Puts a theme from ``src/themes.py`` on a live customtkinter window.

Tk has no transparent widgets, so the pattern is a plain image label lying under
the other children of each container. Every such label shows the part of ONE big
image that belongs to its position, so the pattern runs unbroken across them.
"""
import tkinter

import customtkinter as ctk
from PIL import ImageTk

from .themes import get_theme, pattern_image

_CONTROLS = (ctk.CTkComboBox, ctk.CTkOptionMenu, ctk.CTkEntry, ctk.CTkTextbox,
             ctk.CTkProgressBar, ctk.CTkSegmentedButton, ctk.CTkCheckBox)


def set_role(widget, role: str):
    """Mark how a widget is coloured: "primary", "danger", "accent" or "keep"."""
    widget._nm_role = role
    return widget


class ThemeApplier:
    """Recolours the window and keeps the background labels aligned."""

    def __init__(self, app):
        self.app = app
        self.theme = None
        self._photo = None           # Tk drops images nobody references
        self._backs = []             # (holder, label, scrolls)

    def add_background(self, container):
        """Give *container* a patterned background (call once per container)."""
        # The holder clips the image, so an outlined container keeps its border.
        inset = 3 if getattr(container, "_nm_role", None) == "outline" else 0
        holder = tkinter.Frame(container, bd=0, highlightthickness=0)
        holder.place(x=inset, y=inset, relwidth=1, relheight=1,
                     width=-2 * inset, height=-2 * inset)
        holder.lower()
        label = tkinter.Label(holder, bd=0, highlightthickness=0, anchor="nw")
        label.place(x=0, y=0)
        canvas = getattr(container, "_canvas", None)
        if canvas is not None:       # CTkFrame paints its colour on a canvas
            container.tk.call("lower", canvas._w)
        self._backs.append((holder, label, isinstance(container, ctk.CTkScrollableFrame)))
        container.bind("<Configure>", lambda _e: self._align(), add="+")

    def _align(self):
        x0, y0 = self.app.winfo_rootx(), self.app.winfo_rooty()
        for holder, label, scrolls in self._backs:
            # The window may be closing: holders vanish one by one.
            if not holder.winfo_exists() or not holder.winfo_ismapped():
                continue
            x, y = x0 - holder.winfo_rootx(), y0 - holder.winfo_rooty()
            if scrolls:
                y = 0                # the pattern scrolls with the content
            if (x, y) != getattr(label, "_nm_at", None):
                label._nm_at = (x, y)
                label.place(x=x, y=y)

    def apply(self, name: str):
        self.theme = theme = get_theme(name)
        self._photo = ImageTk.PhotoImage(pattern_image(name), master=self.app)
        for holder, label, _ in self._backs:
            holder.configure(bg=theme.base)
            label.configure(image=self._photo, bg=theme.base)
        self.app.configure(fg_color=theme.base)
        self._walk(self.app, theme.base)
        self._align()

    def recolour(self, widget, behind: str | None = None):
        """Colour widgets created after ``apply``."""
        self._paint(widget, behind or self.theme.base)

    def _walk(self, parent, behind):
        for child in parent.winfo_children():
            self._paint(child, behind)

    def _paint(self, w, behind):
        t, role = self.theme, getattr(w, "_nm_role", None)
        if role == "keep" or isinstance(w, tkinter.Toplevel):
            return
        if isinstance(w, ctk.CTkTabview):
            w.configure(fg_color=t.base, bg_color=t.base,
                        segmented_button_fg_color=t.panel,
                        segmented_button_unselected_color=t.panel,
                        segmented_button_unselected_hover_color=t.hover,
                        segmented_button_selected_color=t.selected,
                        segmented_button_selected_hover_color=t.selected)
            for tab in w._tab_dict.values():
                tab.configure(fg_color=t.base, bg_color=t.base)
                self._walk(tab, t.base)
            return
        if isinstance(w, ctk.CTkScrollableFrame):
            w.configure(fg_color=t.base, bg_color=t.base,
                        scrollbar_button_color=t.border,
                        scrollbar_button_hover_color=t.hover)
            self._walk(w, t.base)
            return
        if isinstance(w, ctk.CTkButton):
            colours = {"primary": (t.accent, t.accent_hover, t.on_accent),
                       "danger": (t.danger, "#a83232", "#f0f0f0")}
            fg, hover, text = colours.get(role, (t.panel, t.hover, "#dfe2e7"))
            w.configure(fg_color=fg, hover_color=hover, text_color=text,
                        border_color=t.border, bg_color=behind,
                        border_width=0 if role in colours else 1)
            return
        if isinstance(w, _CONTROLS):
            self._paint_control(w, behind)
            return
        if isinstance(w, ctk.CTkLabel):
            w.configure(bg_color=behind)
            if role == "accent":
                w.configure(fg_color=t.accent, text_color=t.on_accent)
            return
        if isinstance(w, ctk.CTkFrame):
            if role == "accent":
                w.configure(fg_color=t.accent, bg_color=behind)
                return
            inner = behind
            if role == "outline":
                w.configure(fg_color=t.base, border_width=1, border_color=t.border)
                inner = t.base
            elif w.cget("fg_color") != "transparent" and role != "base":
                w.configure(fg_color=t.panel)
                inner = t.panel
            elif role == "base":
                w.configure(fg_color=t.base)
                inner = t.base
            w.configure(bg_color=behind)
            self._walk(w, inner)
            return
        if type(w) in (tkinter.Frame, tkinter.Label):
            return                   # our own background holders
        self._walk(w, behind)        # Tk helpers that CTk puts around widgets

    def _paint_control(self, w, behind):
        t = self.theme
        w.configure(bg_color=behind)
        if isinstance(w, ctk.CTkSegmentedButton):
            w.configure(fg_color=t.panel, unselected_color=t.panel,
                        unselected_hover_color=t.hover,
                        selected_color=t.selected, selected_hover_color=t.selected)
        elif isinstance(w, ctk.CTkOptionMenu):
            w.configure(fg_color=t.panel, button_color=t.border,
                        button_hover_color=t.hover)
        elif isinstance(w, ctk.CTkComboBox):
            w.configure(fg_color=t.panel, border_color=t.border,
                        button_color=t.border, button_hover_color=t.hover)
        elif isinstance(w, ctk.CTkCheckBox):
            w.configure(fg_color=t.accent, hover_color=t.hover,
                        border_color="#8a9099", checkmark_color=t.on_accent)
        elif isinstance(w, ctk.CTkProgressBar):
            w.configure(fg_color=t.panel, progress_color=t.accent)
        elif isinstance(w, ctk.CTkEntry):
            w.configure(fg_color=t.panel, border_color=t.border)
        else:
            w.configure(fg_color=t.panel)
