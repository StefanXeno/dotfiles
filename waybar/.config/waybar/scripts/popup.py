"""Shared behavior of the Waybar popups (calendar.py, panel.py) and the key overview (keys.py).

A popup is one transparent window over the whole monitor (window rule for "waybar-calendar",
"waybar-panel" and "waybar-keys" in windowrules.lua) with the card drawn under the cursor, that is
under the clicked pill, or in the middle of the monitor. Every click lands in this window: inside the card it goes to the card, outside it
closes the popup. Moving the mouse away does not. Escape closes too. The bar is a layer above all
windows, so its pills stay clickable while a popup is open.

Two windows (the card plus a backdrop) did not work: Hyprland either let clicks pass through the
backdrop (no_focus) or kept the pointer on the card (stay_focused), which also blocked hypr-shot.

The frame matches a focused window of the prism look (docs/design.md): 2px purple-pink-cyan
gradient, 10px radius, soft purple glow. It is drawn with cairo as two concentric rounded rectangles
(10px outside, 8px inside); nested GTK boxes with CSS radii did not line up at the corners.
"""
import glob
import json
import math
import os
import signal
import subprocess

import cairo
import gi

gi.require_version("Gtk", "3.0")
gi.require_version("Gdk", "3.0")
from gi.repository import Gdk, GLib, Gtk  # noqa: E402

# Dracula (waybar/colors.css): background, the purple-pink-cyan border gradient and the purple of
# the glow (like the focused window's shadow in hypr/looks/prism.lua)
BACKGROUND = (0x28 / 255, 0x2A / 255, 0x36 / 255)
GRADIENT = ((0xBD, 0x93, 0xF9), (0xFF, 0x79, 0xC6), (0x8B, 0xE9, 0xFD))
GLOW = (0xBD / 255, 0x93 / 255, 0xF9 / 255)
BORDER, RADIUS = 2, 10
SHADOW, SHADOW_Y = 16, 0  # glow around the card, centered like Hyprland's window shadow
TOP = 62  # under the bar: 8px margin + 38px bar + 16px gap
EDGE = 14  # the outer gap: the card never gets closer to the screen edge


def _popups():
    """(pid, kind) of the open popups. Only a Python interpreter that runs calendar.py, panel.py
    or keys.py itself counts: a shell, an editor or grep with that path in its command line must
    never be killed."""
    found = []
    for path in glob.glob("/proc/[0-9]*/cmdline"):
        try:
            with open(path, "rb") as f:
                argv = [a.decode(errors="replace") for a in f.read().split(b"\0") if a]
        except OSError:
            continue
        if len(argv) < 2 or not os.path.basename(argv[0]).startswith("python"):
            continue
        script = os.path.basename(argv[1])
        if not argv[1].endswith("/waybar/scripts/" + script) or script not in ("calendar.py", "panel.py", "keys.py"):
            continue
        if script == "panel.py":
            kind = argv[2] if len(argv) > 2 else ""
        else:
            kind = script[:-3]
        found.append((int(path.split("/")[2]), kind))
    return found


def claim(kind):
    """One popup at a time, the calendar included: close every other open popup. Returns True
    when one of the same kind was open, so this click only closes it (a second click on a pill)."""
    same = False
    for pid, other in _popups():
        if pid == os.getpid():
            continue
        try:
            os.kill(pid, signal.SIGTERM)
        except ProcessLookupError:
            pass
        same = same or other == kind
    return same


def _hyprctl(*args):
    try:
        return subprocess.run(["hyprctl", *args], capture_output=True, text=True, timeout=2).stdout
    except (OSError, subprocess.TimeoutExpired):
        return ""


def _monitor_and_cursor():
    """Logical size of the focused monitor and the cursor x relative to it."""
    try:
        monitor = next(m for m in json.loads(_hyprctl("-j", "monitors")) if m.get("focused"))
        scale = monitor.get("scale", 1) or 1
        width, height = monitor["width"] / scale, monitor["height"] / scale
        cursor_x = float(_hyprctl("cursorpos").split(",")[0]) - monitor["x"]
        return int(width), int(height), cursor_x
    except (StopIteration, ValueError, KeyError, IndexError):
        return 1920, 1080, 960


def _rounded(cr, x, y, width, height, radius):
    cr.new_sub_path()
    cr.arc(x + width - radius, y + radius, radius, -math.pi / 2, 0)
    cr.arc(x + width - radius, y + height - radius, radius, 0, math.pi / 2)
    cr.arc(x + radius, y + height - radius, radius, math.pi / 2, math.pi)
    cr.arc(x + radius, y + radius, radius, math.pi, 3 * math.pi / 2)
    cr.close_path()


def _draw_card(widget, cr):
    """Glow, gradient border and background; GTK draws the card's content on top."""
    alloc = widget.get_allocation()
    x, y = SHADOW, SHADOW
    width, height = alloc.width - 2 * SHADOW, alloc.height - 2 * SHADOW - SHADOW_Y
    for grow in range(SHADOW, 0, -2):  # rings fading outwards, about 35 % next to the border
        _rounded(cr, x - grow, y - grow + SHADOW_Y, width + 2 * grow, height + 2 * grow, RADIUS + grow)
        cr.set_source_rgba(*GLOW, 0.05)
        cr.fill()
    gradient = cairo.LinearGradient(x, y, x + width, y + height)
    for stop, (r, g, b) in zip((0, 0.5, 1), GRADIENT):
        gradient.add_color_stop_rgb(stop, r / 255, g / 255, b / 255)
    _rounded(cr, x, y, width, height, RADIUS)
    cr.set_source(gradient)
    cr.fill()
    _rounded(cr, x + BORDER, y + BORDER, width - 2 * BORDER, height - 2 * BORDER, RADIUS - BORDER)
    cr.set_source_rgb(*BACKGROUND)
    cr.fill()
    return False


def build_card(content):
    """The card widget: content inside the drawn border, plus room around it for the shadow."""
    card = Gtk.Box()
    card.connect("draw", _draw_card)
    content.set_margin_start(SHADOW + BORDER)
    content.set_margin_end(SHADOW + BORDER)
    content.set_margin_top(SHADOW + BORDER)
    content.set_margin_bottom(SHADOW + SHADOW_Y + BORDER)
    card.add(content)
    return card


def _clear(_widget, cr):
    # save/restore: GTK hands this cairo context on to the card. With OPERATOR_SOURCE left set,
    # every half-transparent fill of the card (shadow, highlights, chart area) replaced the pixels
    # instead of blending and punched see-through holes down to the desktop.
    cr.save()
    cr.set_source_rgba(0, 0, 0, 0)
    cr.set_operator(cairo.OPERATOR_SOURCE)
    cr.paint()
    cr.restore()
    return False  # let GTK draw the card on top


def run(content, title, on_scroll=None, tick=None, center=False, focus=None):
    """Show content as a card under the cursor (center: in the middle of the monitor); run the
    GTK main loop until the popup closes. on_scroll(event) gets the scroll events over the card;
    tick() runs once a second; focus is the widget that gets the keyboard focus."""
    width, height, cursor_x = _monitor_and_cursor()
    win = Gtk.Window(title=title)
    win.set_decorated(False)
    win.set_default_size(width, height)
    visual = win.get_screen().get_rgba_visual()
    if visual:
        win.set_visual(visual)
    win.set_app_paintable(True)

    card = build_card(content)
    card.show_all()

    if tick:
        GLib.timeout_add(1000, lambda: tick() or True)
    card_width = card.get_preferred_width().natural_width - 2 * SHADOW
    x = int(max(EDGE, min(cursor_x - card_width / 2, width - card_width - EDGE)))
    y = TOP
    if center:
        card_height = card.get_preferred_height().natural_height - 2 * SHADOW - SHADOW_Y
        x = int(max(EDGE, (width - card_width) / 2))
        y = int(max(TOP, (height - card_height) / 2))
    fixed = Gtk.Fixed()
    fixed.put(card, x - SHADOW, y - SHADOW)
    win.add(fixed)

    win.connect("draw", _clear)

    def inside(event):
        # root coordinates: relative to this window even when a child widget got the event first
        box = card.get_allocation()
        left, top = box.x + SHADOW, box.y + SHADOW
        right, bottom = box.x + box.width - SHADOW, box.y + box.height - SHADOW - SHADOW_Y
        return left <= event.x_root < right and top <= event.y_root < bottom

    win.add_events(Gdk.EventMask.BUTTON_PRESS_MASK | Gdk.EventMask.SCROLL_MASK | Gdk.EventMask.SMOOTH_SCROLL_MASK)
    # Buttons and sliders in the card handle their own clicks; whatever reaches the window and is
    # not over the card is a click outside
    win.connect("button-press-event", lambda _w, e: inside(e) or Gtk.main_quit())
    if on_scroll:
        win.connect("scroll-event", lambda _w, e: inside(e) and on_scroll(e))
    win.connect("key-press-event", lambda _w, e: e.keyval == Gdk.KEY_Escape and Gtk.main_quit())
    win.connect("destroy", Gtk.main_quit)
    win.show_all()
    win.set_focus(focus)  # None: no focus ring on the first button of the card
    Gtk.main()
