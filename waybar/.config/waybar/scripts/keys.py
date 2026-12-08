#!/usr/bin/python3
"""Overview of every Hyprland key binding (Super + F1 or Super + /), drawn as a popup card in the
middle of the monitor (popup.py). Typing filters the list; Escape or a click outside closes it.

The list comes from the running Hyprland (hyprctl binds), so it is always complete. Each bind's
description in hypr/.config/hypr/config/binds.lua is "Section: what it does"; binds with the same
description share one row (Super + 1/2/3), binds without one land in "Other".
"""
import json
import subprocess
import sys

import gi

gi.require_version("Gtk", "3.0")
gi.require_version("Gdk", "3.0")
from gi.repository import Gdk, GLib, Gtk  # noqa: E402

import popup  # noqa: E402  (scripts/popup.py: one popup at a time, closes on a click outside)

CLASS = "waybar-keys"
GLib.set_prgname(CLASS)

if popup.claim("keys"):
    sys.exit(0)

# Section order; sections not listed here follow in the order they come
SECTIONS = ["Apps", "Windows", "Focus", "Move windows", "Workspaces", "Super + A", "Resize mode",
            "Tools", "Media", "Mouse"]
COLUMNS = 3

# Modifier bits of hyprctl's modmask, in the order they are shown
MODS = [(64, "Super"), (4, "Ctrl"), (8, "Alt"), (1, "Shift")]
# Chips that are not keys: "then" between the steps of a submap, "or" between alternative keys.
# Markers instead of the plain characters, so the "/" key stays a key.
THEN, OR = ("›",), ("/",)
# Keys that enter a submap
SUBMAPS = {"prefix": ["Super", "A", THEN], "resize": ["Super", "A", THEN, "R", THEN]}
KEY_NAMES = {
    "mouse:272": "Left drag", "mouse:273": "Right drag",
    "mouse_up": "Wheel ↑", "mouse_down": "Wheel ↓", "Left": "←", "Right": "→", "Up": "↑",
    "Down": "↓", "Return": "Enter", "Escape": "Esc", "period": ".", "slash": "/", "Minus": "−",
    "Plus": "+", "XF86AudioRaiseVolume": "Vol +", "XF86AudioLowerVolume": "Vol −",
    "XF86AudioMute": "Mute", "XF86AudioMicMute": "Mic mute", "XF86AudioPlay": "Play",
    "XF86AudioPause": "Pause", "XF86AudioNext": "Next", "XF86AudioPrev": "Prev",
    "XF86Calculator": "Calc", "Control_L": "Ctrl",
}

# Dracula (waybar/colors.css) and the fonts of the bar (docs/design.md)
CSS = b"""
    .keys { padding: 16px 20px 18px 20px; font-family: "Mona Sans"; font-size: 14px; color: #f8f8f2; }
    .title { color: #bd93f9; font-weight: bold; font-size: 18px; }
    .hint { color: rgba(248, 248, 242, 0.6); font-size: 13px; }
    entry { background: #44475a; color: #f8f8f2; border: none; border-radius: 6px; box-shadow: none;
            padding: 4px 10px; min-height: 0; caret-color: #bd93f9; }
    entry:focus { box-shadow: inset 0 0 0 1px #bd93f9; }
    .section { color: #ff79c6; font-weight: bold; margin-top: 10px; }
    .key { background: #44475a; color: #f8f8f2; border-radius: 6px; padding: 1px 7px;
           font-family: "MonaspiceNe Nerd Font Propo"; font-weight: bold; font-size: 12px; }
    .then { color: rgba(248, 248, 242, 0.6); font-size: 12px; }
    .desc { color: #f8f8f2; }
    .empty { color: rgba(248, 248, 242, 0.6); margin: 20px; }
"""


def key_name(bind):
    """Readable name; binds by keycode (the number row, the keypad) come with an empty key."""
    key, code = bind.get("key", ""), bind.get("keycode", 0)
    if bind.get("catch_all"):  # a catchall bind has no key of its own
        return "any key"
    if not key and 10 <= code <= 19:
        return str((code - 9) % 10)
    if not key:
        return {82: "Num −", 86: "Num +"}.get(code, f"code {code}")
    return KEY_NAMES.get(key, key)


def key_chips(names):
    """Digits in one chip (1/2/3, four or more in a row 1–9); other keys one chip each with a
    "/" between them."""
    if all(n.isdigit() for n in names):
        digits = sorted(int(n) for n in names)
        if len(digits) >= 4 and digits == list(range(digits[0], digits[-1] + 1)):
            return [f"{digits[0]}–{digits[-1]}"]
        return ["/".join(str(d) for d in digits)]
    chips = []
    for name in names:
        chips += ([OR] if chips else []) + [name]
    return chips


def load():
    """[(section, [(description, [[chip, ...], ...]), ...]), ...] from hyprctl binds."""
    try:
        binds = json.loads(subprocess.run(["hyprctl", "-j", "binds"], capture_output=True,
                                          text=True, timeout=3).stdout)
    except (OSError, ValueError, subprocess.TimeoutExpired):
        binds = []
    rows = {}  # (section, description) -> {(prefix chips, mods): [key names]}
    for b in binds:
        desc = b.get("description") or ""
        section, _, text = desc.partition(": ")
        if not text:
            section, text = "Other", desc or f'{b.get("dispatcher", "")} {b.get("arg", "")}'.strip()
        mods = tuple(name for bit, name in MODS if b.get("modmask", 0) & bit)
        name = key_name(b)
        if name in mods:  # Ctrl tapped on its own (find the mouse): show it once
            mods = ()
        combo = (tuple(SUBMAPS.get(b.get("submap", ""), [])), mods)
        keys = rows.setdefault((section, text), {}).setdefault(combo, [])
        if name not in keys:
            keys.append(name)
    sections = {}
    for (section, text), combos in rows.items():
        lines = []
        for (prefix, mods), keys in combos.items():
            lines.append(list(prefix) + list(mods) + key_chips(keys))
        sections.setdefault(section, []).append((text, lines))
    order = SECTIONS + [s for s in sections if s not in SECTIONS]
    return [(s, sections[s]) for s in order if s in sections]


class Overview(Gtk.Box):
    def __init__(self, sections):
        super().__init__(orientation=Gtk.Orientation.VERTICAL, spacing=8)
        self.get_style_context().add_class("keys")
        self.entries = []  # (search text, row widget, section)
        self.headers = {}  # section -> (header label, [row widgets])

        top = Gtk.Box(spacing=16)
        top.pack_start(self.label("Shortcuts", "title"), False, False, 0)
        top.pack_start(self.label("Type to search · Esc closes · Super is the Windows key", "hint"), False, False, 0)
        self.search = Gtk.SearchEntry(placeholder_text="Search")
        self.search.set_width_chars(28)
        self.search.connect("search-changed", self.filter)
        top.pack_end(self.search, False, False, 0)
        self.pack_start(top, False, False, 0)

        columns = Gtk.Box(spacing=40)
        self.pack_start(columns, True, True, 0)
        boxes = [Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4) for _ in range(COLUMNS)]
        sizes = [0] * COLUMNS
        for col in boxes:
            columns.pack_start(col, True, True, 0)
        # The key column lines up within each column of sections
        keys_width = [Gtk.SizeGroup(mode=Gtk.SizeGroupMode.HORIZONTAL) for _ in range(COLUMNS)]
        for section, rows in sections:
            # Next section into the shortest column, in order, so the columns end about level
            col = min(range(COLUMNS), key=lambda i: sizes[i])
            sizes[col] += len(rows) + 2
            header = self.label(section, "section")
            boxes[col].pack_start(header, False, False, 0)
            widgets = []
            for text, lines in rows:
                row = self.row(text, lines, keys_width[col])
                boxes[col].pack_start(row, False, False, 0)
                keys = " ".join(c for line in lines for c in line if isinstance(c, str))
                search = f"{section} {text} {keys}".lower()
                self.entries.append((search, row, section))
                widgets.append(row)
            self.headers[section] = (header, widgets)
        self.empty = self.label("No shortcut matches", "empty")
        self.empty.set_no_show_all(True)
        self.pack_start(self.empty, False, False, 0)

    @staticmethod
    def label(text, css_class):
        label = Gtk.Label(label=text, xalign=0)
        label.get_style_context().add_class(css_class)
        return label

    def row(self, text, lines, keys_width):
        row = Gtk.Box(spacing=14)
        keys = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=3)
        for line in lines:
            chips = Gtk.Box(spacing=4)
            for chip in line:
                if isinstance(chip, tuple):
                    chips.pack_start(self.label(chip[0], "then"), False, False, 0)
                else:
                    chips.pack_start(self.label(chip, "key"), False, False, 0)
            keys.pack_start(chips, False, False, 0)
        keys_width.add_widget(keys)
        row.pack_start(keys, False, False, 0)
        desc = self.label(text, "desc")
        desc.set_valign(Gtk.Align.CENTER)
        row.pack_start(desc, True, True, 0)
        return row

    def filter(self, entry):
        words = entry.get_text().lower().split()
        shown = {}
        for search, row, section in self.entries:
            visible = all(w in search for w in words)
            row.set_visible(visible)
            shown[section] = shown.get(section, False) or visible
        for section, (header, _rows) in self.headers.items():
            header.set_visible(shown.get(section, False))
        self.empty.set_visible(not any(shown.values()))


def main():
    style = Gtk.CssProvider()
    style.load_from_data(CSS)
    Gtk.StyleContext.add_provider_for_screen(Gdk.Screen.get_default(), style,
                                             Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION)
    overview = Overview(load())
    # Keep the size of the full list while filtering, so the card does not jump around
    overview.show_all()
    size = overview.get_preferred_size()[1]
    overview.set_size_request(size.width, size.height)
    popup.run(overview, "Shortcuts", center=True, focus=overview.search)


if __name__ == "__main__":
    main()
