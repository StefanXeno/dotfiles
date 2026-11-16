#!/usr/bin/python3
"""Small calendar popup for the Waybar clock: a click opens it, a second click (or Escape, or
clicking elsewhere) closes it. A plain GTK window, so it gets the Dracula GTK theme; Hyprland
floats it under the clock (window rule for the class "waybar-calendar" in windowrules.lua).

The month is a grid of plain labels instead of a GtkCalendar: that widget draws day names and
week numbers with the same style (so they cannot get different colors), lets a click move the
highlight away from today, and misplaces its content as soon as it gets padding. Only today is
highlighted. The arrows or scrolling change the month, a click on the month goes back to today.
"""
import datetime
import locale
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
# Month and day names in the language of LC_TIME (German here, like the clock in the bar).
# No "import calendar": this script's own name hides that module.
locale.setlocale(locale.LC_TIME, "")

# Second click on the clock: close the open popup instead of opening another one
others = [int(pid) for pid in subprocess.run(
    ["pgrep", "-f", r"waybar/scripts/calendar\.py$"], capture_output=True, text=True,
).stdout.split() if int(pid) != os.getpid()]
if others:
    for pid in others:
        os.kill(pid, signal.SIGTERM)
    sys.exit(0)

# Dracula colors (waybar/colors.css): the month in pink, day names in purple, week numbers in
# cyan behind a thin line, days in the text color, days of the neighbor months dimmed
CSS = b"""
    /* Same frame as the swaync panel (swaync/style.css): purple at 60 % */
    window { border: 2px solid rgba(189, 147, 249, 0.6); border-radius: 14px; }
    .calendar { padding: 14px 18px 18px 18px; font-size: 16px; }
    .month { color: #ff79c6; font-weight: bold; padding: 4px 12px; }
    .nav { color: #bd93f9; padding: 2px 10px; min-height: 0; min-width: 0; }
    .day-name { color: #bd93f9; font-weight: bold; }
    .week, .week-head { color: #8be9fd; font-size: 13px; }
    .week-head { font-weight: bold; }
    separator { background: rgba(98, 114, 164, 0.6); min-width: 1px; margin: 0 6px; }
    .day { min-width: 48px; min-height: 40px; border-radius: 12px; }
    .other-month { color: rgba(248, 248, 242, 0.35); }
    .today { background: #bd93f9; color: #282a36; font-weight: bold; }
"""
ROWS = 6  # always six weeks, so the popup keeps its size from month to month


class Month(Gtk.Box):
    def __init__(self):
        super().__init__(orientation=Gtk.Orientation.VERTICAL, spacing=8)
        self.get_style_context().add_class("calendar")
        self.today = datetime.date.today()
        self.year, self.month = self.today.year, self.today.month

        header = Gtk.Box(spacing=4)
        self.title = Gtk.Button(relief=Gtk.ReliefStyle.NONE)
        self.title.get_style_context().add_class("month")
        self.title.set_tooltip_text("Back to today")
        self.title.connect("clicked", lambda _b: self.show_month(self.today.year, self.today.month))
        header.pack_start(self.nav("pan-start-symbolic", -1), False, False, 0)
        header.set_center_widget(self.title)
        header.pack_end(self.nav("pan-end-symbolic", 1), False, False, 0)
        self.pack_start(header, False, False, 0)

        # Column 0 week numbers, column 1 the line, columns 2-8 Monday to Sunday
        self.grid = Gtk.Grid(row_spacing=2, column_spacing=2)
        self.grid.attach(self.label("KW", "week-head"), 0, 0, 1, 1)
        line = Gtk.Separator(orientation=Gtk.Orientation.VERTICAL)
        self.grid.attach(line, 1, 0, 1, ROWS + 1)
        monday = self.today - datetime.timedelta(days=self.today.weekday())
        for col in range(7):
            name = (monday + datetime.timedelta(days=col)).strftime("%a")
            self.grid.attach(self.label(name, "day-name"), col + 2, 0, 1, 1)
        self.weeks = [self.label("", "week") for _ in range(ROWS)]
        self.days = [[self.label("", "day") for _ in range(7)] for _ in range(ROWS)]
        for row in range(ROWS):
            self.grid.attach(self.weeks[row], 0, row + 1, 1, 1)
            for col in range(7):
                self.grid.attach(self.days[row][col], col + 2, row + 1, 1, 1)
        self.pack_start(self.grid, False, False, 0)
        self.show_month(self.year, self.month)

    def nav(self, icon, step):
        button = Gtk.Button.new_from_icon_name(icon, Gtk.IconSize.BUTTON)
        button.set_relief(Gtk.ReliefStyle.NONE)
        button.get_style_context().add_class("nav")
        button.connect("clicked", lambda _b: self.step(step))
        return button

    @staticmethod
    def label(text, css_class):
        label = Gtk.Label(label=text)
        label.get_style_context().add_class(css_class)
        return label

    def step(self, months):
        index = self.year * 12 + self.month - 1 + months
        self.show_month(index // 12, index % 12 + 1)

    def show_month(self, year, month):
        self.year, self.month = year, month
        self.title.set_label(datetime.date(year, month, 1).strftime("%B %Y"))
        first = datetime.date(year, month, 1)
        start = first - datetime.timedelta(days=first.weekday())  # Monday of the first week
        weeks = [[start + datetime.timedelta(days=7 * row + col) for col in range(7)]
                 for row in range(ROWS)]
        for row, week in enumerate(weeks):
            self.weeks[row].set_label(str(week[0].isocalendar()[1]))
            for col, day in enumerate(week):
                label = self.days[row][col]
                label.set_label(str(day.day))
                style = label.get_style_context()
                for css_class, on in (("other-month", day.month != month), ("today", day == self.today)):
                    (style.add_class if on else style.remove_class)(css_class)


def main():
    signal.signal(signal.SIGINT, signal.SIG_DFL)
    css = Gtk.CssProvider()
    css.load_from_data(CSS)
    Gtk.StyleContext.add_provider_for_screen(
        Gdk.Screen.get_default(), css, Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION)

    win = Gtk.Window(title="Calendar")
    win.set_decorated(False)
    win.set_resizable(False)
    month = Month()
    win.add(month)

    win.add_events(Gdk.EventMask.SCROLL_MASK | Gdk.EventMask.SMOOTH_SCROLL_MASK)

    def on_scroll(_w, event):
        if event.direction == Gdk.ScrollDirection.SMOOTH:
            if abs(event.delta_y) >= 0.5:
                month.step(1 if event.delta_y > 0 else -1)
        elif event.direction in (Gdk.ScrollDirection.UP, Gdk.ScrollDirection.DOWN):
            month.step(1 if event.direction == Gdk.ScrollDirection.DOWN else -1)
        return True

    win.connect("scroll-event", on_scroll)
    win.connect("key-press-event", lambda _w, e: e.keyval == Gdk.KEY_Escape and Gtk.main_quit())
    # Clicking elsewhere closes it, but only once it had the focus: right after it opens, GTK
    # reports a focus-out before Hyprland focuses the window
    win.connect("focus-in-event", lambda *_: win.connect("focus-out-event", lambda *_: Gtk.main_quit()))
    win.connect("destroy", Gtk.main_quit)
    win.show_all()
    Gtk.main()


if __name__ == "__main__":
    main()
