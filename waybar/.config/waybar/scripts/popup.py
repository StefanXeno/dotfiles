"""Shared behavior of the Waybar popups (calendar.py, panel.py).

A popup stays open until a click outside of it: a transparent backdrop window over the monitor
catches that click (Hyprland never focuses it, window rule "Waybar backdrop" in windowrules.lua).
Closing on focus loss instead made the popup vanish as soon as the mouse left it. The bar is a
layer above all windows, so its pills stay clickable while a popup is open. Escape closes too.
"""
import cairo
import gi

gi.require_version("Gtk", "3.0")
gi.require_version("Gdk", "3.0")
from gi.repository import Gdk, Gtk  # noqa: E402

BACKDROP_TITLE = "Waybar backdrop"


def _clear(_widget, cr):
    cr.set_source_rgba(0, 0, 0, 0)
    cr.set_operator(cairo.OPERATOR_SOURCE)
    cr.paint()
    return True


def run(win):
    """Show win above a click-catching backdrop and run the GTK main loop until either closes."""
    backdrop = Gtk.Window(title=BACKDROP_TITLE)
    backdrop.set_decorated(False)
    visual = backdrop.get_screen().get_rgba_visual()
    if visual:
        backdrop.set_visual(visual)
    backdrop.set_app_paintable(True)
    backdrop.connect("draw", _clear)
    backdrop.add_events(Gdk.EventMask.BUTTON_PRESS_MASK)
    backdrop.connect("button-press-event", lambda *_: Gtk.main_quit())

    for window in (backdrop, win):
        window.connect("key-press-event", lambda _w, e: e.keyval == Gdk.KEY_Escape and Gtk.main_quit())
        window.connect("destroy", Gtk.main_quit)
    backdrop.show_all()  # first, so the popup maps above it
    win.show_all()
    Gtk.main()
