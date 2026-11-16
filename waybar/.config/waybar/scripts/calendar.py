#!/usr/bin/python3
"""Small calendar popup for the Waybar clock: a click opens it, a second click (or Escape, or
clicking elsewhere) closes it. A plain GTK window, so it gets the Dracula GTK theme; Hyprland
floats it under the clock (window rule for the class "waybar-calendar" in windowrules.lua).
"""
import os
import signal
import subprocess
import sys

import gi

gi.require_version("Gtk", "3.0")
gi.require_version("Gdk", "3.0")
from gi.repository import Gdk, GLib, Gtk  # noqa: E402

CLASS = "waybar-calendar"
# The Wayland app id (Hyprland's window class) comes from the program name
GLib.set_prgname(CLASS)

# Second click on the clock: close the open popup instead of opening another one
others = [int(pid) for pid in subprocess.run(
    ["pgrep", "-f", r"waybar/scripts/calendar\.py$"], capture_output=True, text=True,
).stdout.split() if int(pid) != os.getpid()]
if others:
    for pid in others:
        os.kill(pid, signal.SIGTERM)
    sys.exit(0)


def main():
    signal.signal(signal.SIGINT, signal.SIG_DFL)
    win = Gtk.Window(title="Calendar")
    win.set_decorated(False)
    win.set_resizable(False)

    css = Gtk.CssProvider()
    css.load_from_data(b"""
        window { border: 2px solid #bd93f9; border-radius: 14px; }
        calendar { padding: 10px; font-size: 13px; }
        /* GtkCalendar offsets the week numbers by the padding of this node but the days not,
           so the inherited padding shifted the week numbers into the wrong row */
        calendar.highlight { padding: 0; }
        /* The day padding makes the rows taller, but GtkCalendar draws each number at the top of
           its row and the selection over the whole row. So the padding goes below the number
           only, and the selection is clipped to the number (the radius makes up for the
           padding that clipping takes off the corners). */
        calendar.day-number { padding: 0 10px 20px 10px; }
        calendar:selected {
            background: #bd93f9; color: #282a36; background-clip: content-box;
            padding: 0 6px 20px 6px; border-radius: 12px / 6px 6px 26px 26px;
        }
        calendar.header { color: #ff79c6; }
    """)
    Gtk.StyleContext.add_provider_for_screen(
        Gdk.Screen.get_default(), css, Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION)

    cal = Gtk.Calendar()
    cal.set_display_options(
        Gtk.CalendarDisplayOptions.SHOW_HEADING
        | Gtk.CalendarDisplayOptions.SHOW_DAY_NAMES
        | Gtk.CalendarDisplayOptions.SHOW_WEEK_NUMBERS)
    win.add(cal)

    win.connect("key-press-event", lambda _w, e: e.keyval == Gdk.KEY_Escape and Gtk.main_quit())
    # Clicking elsewhere closes it, but only once it had the focus: right after it opens, GTK
    # reports a focus-out before Hyprland focuses the window
    win.connect("focus-in-event", lambda *_: win.connect("focus-out-event", lambda *_: Gtk.main_quit()))
    win.connect("destroy", Gtk.main_quit)
    win.show_all()
    Gtk.main()


if __name__ == "__main__":
    main()
