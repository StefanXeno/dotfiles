#!/usr/bin/python3
"""Waybar headset module: the battery of wireless headsets (UPower), and a warning before it runs
empty.

Prints a JSON line for "custom/headset" (return-type json) whenever the battery changes: the level
as text, class "low" at 20 % and below (the value turns red), "charging" while charging, and empty
text (Waybar hides it) without a headset. The kernel driver reports the battery to UPower
(SteelSeries Arctis and others), so this only listens to UPower's signals: no polling.

A low headset battery causes audio dropouts, so at 20 % and again at 10 % (discharging) a critical
notification says to charge it; charging starts the warnings over. Waybar runs the script once
per bar: only the instance holding the lock warns, like media.py.
"""
import fcntl
import json
import os
import signal
import subprocess
import sys

from gi.repository import Gio, GLib

UPOWER = "org.freedesktop.UPower"
DEVICE = "org.freedesktop.UPower.Device"
HEADSETS = (17, 19)  # UPower device types: headset, headphones
CHARGING, FULL, PENDING_CHARGE = 1, 4, 5
WARN_AT = (20, 10)
CHARGE_ICON = "\U000f0241"  # nf-md-flash
RUNTIME = os.environ.get("XDG_RUNTIME_DIR", "/tmp")


def headsets(bus):
    """[(model, percent, state)] of the present headsets."""
    try:
        paths = bus.call_sync(UPOWER, "/org/freedesktop/UPower", UPOWER, "EnumerateDevices", None,
                              GLib.VariantType("(ao)"), Gio.DBusCallFlags.NONE, 2000, None).unpack()[0]
    except GLib.Error:
        return []
    found = []
    for path in paths:
        try:
            props = bus.call_sync(UPOWER, path, "org.freedesktop.DBus.Properties", "GetAll",
                                  GLib.Variant("(s)", (DEVICE,)), None, Gio.DBusCallFlags.NONE, 2000, None)
        except GLib.Error:
            continue
        p = props.unpack()[0]
        if p.get("Type") in HEADSETS and p.get("IsPresent", True):
            found.append((p.get("Model") or "Headset", round(p.get("Percentage", 0)), p.get("State", 0)))
    return found


class Warner:
    """Critical notification when a discharging headset reaches a WARN_AT level, once per level."""

    def __init__(self):
        self.lock = open(os.path.join(RUNTIME, "waybar-headset.lock"), "w")
        self.warned = {}  # model -> lowest level warned about

    def leads(self):
        try:
            fcntl.flock(self.lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
            return True
        except BlockingIOError:
            return False

    def check(self, model, percent, state):
        if state in (CHARGING, FULL, PENDING_CHARGE):
            self.warned.pop(model, None)
            return
        level = min((w for w in WARN_AT if percent <= w), default=None)
        if level is None or self.warned.get(model, 101) <= level or not self.leads():
            return
        self.warned[model] = level
        subprocess.Popen(["notify-send", "-a", "Headset", "-u", "critical", "-i", "audio-headset",
                          f"Headset battery at {percent} %",
                          f"{model}: charge it soon, a low battery causes audio dropouts."])


def main():
    signal.signal(signal.SIGPIPE, signal.SIG_DFL)
    signal.signal(signal.SIGINT, signal.SIG_DFL)
    signal.signal(signal.SIGTERM, signal.SIG_DFL)
    bus = Gio.bus_get_sync(Gio.BusType.SYSTEM)
    warner = Warner()
    shown = [None]

    def update(*_):
        found = headsets(bus)
        for model, percent, state in found:
            warner.check(model, percent, state)
        if not found:
            out = {"text": "", "class": "none"}
        else:
            # The emptiest headset counts; the tooltip lists all
            model, percent, state = min(found, key=lambda h: h[1])
            charging = state in (CHARGING, PENDING_CHARGE)
            text = f"{percent}<span alpha='60%' weight='normal'>%</span>"
            if charging:
                text += f" <span alpha='60%'>{CHARGE_ICON}</span>"
            tooltip = "\n".join(f"{m}: {p} %" + (", charging" if s in (CHARGING, PENDING_CHARGE) else
                                                 ", full" if s == FULL else "") for m, p, s in found)
            out = {"text": text, "tooltip": tooltip,
                   "class": ["low"] * (percent <= WARN_AT[0]) + ["charging"] * charging}
        line = json.dumps(out)
        if line != shown[0]:
            print(line, flush=True)
            shown[0] = line

    # Battery changes come as PropertiesChanged of the device; headsets come and go with the
    # dongle (DeviceAdded/DeviceRemoved)
    bus.signal_subscribe(UPOWER, "org.freedesktop.DBus.Properties", "PropertiesChanged", None, DEVICE,
                         Gio.DBusSignalFlags.NONE, update)
    bus.signal_subscribe(UPOWER, UPOWER, None, "/org/freedesktop/UPower", None, Gio.DBusSignalFlags.NONE, update)
    update()
    # A slow fallback in case a driver changes the level without a signal
    GLib.timeout_add_seconds(60, lambda: update() or True)
    GLib.MainLoop().run()


if __name__ == "__main__":
    sys.exit(main())
