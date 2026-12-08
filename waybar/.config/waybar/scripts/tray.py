#!/usr/bin/python3
"""Waybar tray pill: one icon for all tray apps (StatusNotifierItem) instead of a row of app icons.
A click opens the tray card (panel.py tray) with the apps, their menus and where their window is.

Waybar's own tray module is the StatusNotifierWatcher, the service apps register their tray items
with. The prism look has no tray module, so this script takes that role. Waybar runs it once per
bar that shows the pill: the first instance owns the watcher name, the others queue for it and
take over when it exits (Waybar restart). Apps register again whenever the watcher changes.

Prints a JSON line for "custom/tray" (return-type json) whenever the items change: the number of
apps as text, "alt" "attention" while one of them needs attention (Status NeedsAttention), and
empty text (Waybar hides the pill) without any.

The instance that owns the watcher also writes what the tray card shows to
$XDG_RUNTIME_DIR/waybar-tray.json, with each app's icon as a PNG in $XDG_RUNTIME_DIR/waybar-tray/:
reading the items over D-Bus took the card 0.3 s (Electron apps answer slowly), the file takes
nothing. The helpers below (entries, read_item, ...) are shared with the card, which falls back to
D-Bus without the file.
"""
import hashlib
import json
import os
import re
import signal
import sys

import gi

gi.require_version("GdkPixbuf", "2.0")
from gi.repository import GdkPixbuf, Gio, GLib  # noqa: E402

WATCHER = "org.kde.StatusNotifierWatcher"
WATCHER_PATH = "/StatusNotifierWatcher"
ITEM = "org.kde.StatusNotifierItem"
TIMEOUT = 500  # ms per D-Bus call: a hanging app must not stall the pill or the card
RUNTIME = os.environ.get("XDG_RUNTIME_DIR", "/tmp")
CACHE_FILE = os.path.join(RUNTIME, "waybar-tray.json")
ICON_DIR = os.path.join(RUNTIME, "waybar-tray")
ICON_SIZE = 56  # twice the size in the card, for sharp scaling

INTROSPECTION = """
<node>
  <interface name="org.kde.StatusNotifierWatcher">
    <method name="RegisterStatusNotifierItem"><arg name="service" type="s" direction="in"/></method>
    <method name="RegisterStatusNotifierHost"><arg name="service" type="s" direction="in"/></method>
    <property name="RegisteredStatusNotifierItems" type="as" access="read"/>
    <property name="IsStatusNotifierHostRegistered" type="b" access="read"/>
    <property name="ProtocolVersion" type="i" access="read"/>
    <signal name="StatusNotifierItemRegistered"><arg type="s"/></signal>
    <signal name="StatusNotifierItemUnregistered"><arg type="s"/></signal>
    <signal name="StatusNotifierHostRegistered"/>
    <signal name="StatusNotifierHostUnregistered"/>
  </interface>
</node>
"""


def split_entry(entry):
    """":1.52/StatusNotifierItem" -> (":1.52", "/StatusNotifierItem")."""
    service, _, path = entry.partition("/")
    return service, "/" + path


def call(bus, service, path, iface, method, args=None, reply=None):
    try:
        return bus.call_sync(service, path, iface, method, args, reply, Gio.DBusCallFlags.NONE, TIMEOUT, None)
    except GLib.Error:
        return None


def prop(bus, service, path, iface, name):
    """One property, unpacked, or None. Some apps (Electron) fail GetAll for properties they lack,
    so every property is read on its own."""
    result = call(bus, service, path, "org.freedesktop.DBus.Properties", "Get", GLib.Variant("(ss)", (iface, name)))
    return result.unpack()[0] if result else None


def entries(bus):
    """The registered items ("service/path") from whoever owns the watcher name."""
    return prop(bus, WATCHER, WATCHER_PATH, WATCHER, "RegisteredStatusNotifierItems") or []


def pixmap_png(pixmaps):
    """The IconPixmap (ARGB32 in network byte order, several sizes) closest to ICON_SIZE as a PNG
    in ICON_DIR, named after its content; None without a usable one."""
    best = None
    for i in range(pixmaps.n_children()):
        child = pixmaps.get_child_value(i)
        width, height = child.get_child_value(0).get_int32(), child.get_child_value(1).get_int32()
        if width > 0 and height > 0 and (best is None or abs(width - ICON_SIZE) < abs(best[0] - ICON_SIZE)):
            best = (width, height, child.get_child_value(2).get_data_as_bytes().get_data())
    if not best or len(best[2]) != best[0] * best[1] * 4:
        return None
    width, height, argb = best
    path = os.path.join(ICON_DIR, hashlib.sha1(argb).hexdigest() + ".png")
    if not os.path.exists(path):
        rgba = bytearray(len(argb))
        rgba[0::4], rgba[1::4], rgba[2::4], rgba[3::4] = argb[1::4], argb[2::4], argb[3::4], argb[0::4]
        os.makedirs(ICON_DIR, exist_ok=True)
        GdkPixbuf.Pixbuf.new_from_bytes(GLib.Bytes.new(bytes(rgba)), GdkPixbuf.Colorspace.RGB, True, 8,
                                        width, height, width * 4).savev(path, "png", [], [])
    return path


def read_item(bus, entry):
    """What the pill and the card need of an item, in one GetAll call."""
    service, path = split_entry(entry)
    result = call(bus, service, path, "org.freedesktop.DBus.Properties", "GetAll", GLib.Variant("(s)", (ITEM,)))
    props = result.get_child_value(0) if result else None

    def value(name):
        found = props.lookup_value(name, None) if props else None
        return found.unpack() if found is not None else None

    pixmaps = props.lookup_value("IconPixmap", None) if props else None
    item = {"entry": entry, "id": value("Id") or "", "status": value("Status") or "Active",
            "menu": value("Menu") or "", "item_is_menu": bool(value("ItemIsMenu")),
            "icon": pixmap_png(pixmaps) if pixmaps is not None else None,
            "icon_name": value("IconName") or "", "icon_theme_path": value("IconThemePath") or ""}
    item["name"] = app_name({"Title": value("Title"), "ToolTip": value("ToolTip"), "Id": item["id"]})
    return item


def app_name(props):
    """The app's name: its title, else the title of its tooltip, else its id made readable
    ("vesktop_status_icon_1" -> "Vesktop")."""
    tooltip = props.get("ToolTip")
    for name in (props.get("Title"), tooltip[2] if tooltip and len(tooltip) > 2 else None):
        if name and name.strip():
            return name.strip()
    item_id = re.sub(r"[_-]?status[_-]?icon.*|[_-]?tray.*|[_-]\d+$", "", props.get("Id") or "", flags=re.I)
    words = re.split(r"[_\-.]+", item_id)
    return " ".join(w[:1].upper() + w[1:] for w in words if w) or "App"


class Watcher:
    """The StatusNotifierWatcher service, while this instance owns its name."""

    def __init__(self, bus, changed):
        self.bus, self.changed, self.items, self.watches = bus, changed, [], {}
        info = Gio.DBusNodeInfo.new_for_xml(INTROSPECTION).interfaces[0]
        bus.register_object(WATCHER_PATH, info, self.method, self.get, None)

    def method(self, _bus, sender, _path, _iface, name, args, invocation):
        if name == "RegisterStatusNotifierItem":
            service = args.unpack()[0]
            # Apps pass either their object path (the sender is the service) or a bus name
            entry = sender + service if service.startswith("/") else service + "/StatusNotifierItem"
            if entry not in self.items:
                self.items.append(entry)
                bus_name = split_entry(entry)[0]
                if bus_name not in self.watches:
                    self.watches[bus_name] = Gio.bus_watch_name_on_connection(
                        self.bus, bus_name, Gio.BusNameWatcherFlags.NONE, None, self.vanished)
                self.emit("StatusNotifierItemRegistered", entry)
        invocation.return_value(None)

    def vanished(self, _bus, bus_name):
        Gio.bus_unwatch_name(self.watches.pop(bus_name))
        for entry in [e for e in self.items if split_entry(e)[0] == bus_name]:
            self.items.remove(entry)
            self.emit("StatusNotifierItemUnregistered", entry)

    def emit(self, signal_name, entry):
        self.bus.emit_signal(None, WATCHER_PATH, WATCHER, signal_name, GLib.Variant("(s)", (entry,)))
        self.changed()

    def get(self, _bus, _sender, _path, _iface, name):
        if name == "RegisteredStatusNotifierItems":
            return GLib.Variant("as", self.items)
        if name == "IsStatusNotifierHostRegistered":
            # The pill and its card are the host; apps that see none fall back to old XEmbed icons
            return GLib.Variant("b", True)
        return GLib.Variant("i", 0)


def main():
    signal.signal(signal.SIGPIPE, signal.SIG_DFL)
    signal.signal(signal.SIGINT, signal.SIG_DFL)
    signal.signal(signal.SIGTERM, signal.SIG_DFL)
    bus = Gio.bus_get_sync(Gio.BusType.SESSION)
    state = {"owner": False, "pending": False, "shown": None}

    def update():
        state["pending"] = False
        # The owner answers from its own list: a blocking call to its own name would wait on itself
        found = list(watcher.items) if state["owner"] else entries(bus)
        items = [read_item(bus, e) for e in found]
        if state["owner"]:
            with open(CACHE_FILE + ".tmp", "w") as f:
                json.dump(items, f)
            os.replace(CACHE_FILE + ".tmp", CACHE_FILE)
        attention = any(i["status"] == "NeedsAttention" for i in items)
        names = sorted(i["name"] for i in items)
        out = {
            "text": str(len(found)) if found else "",
            "alt": "attention" if attention else "default",
            "class": "attention" if attention else "default",
            "tooltip": "Tray: " + ", ".join(names) + "\nClick for the apps and their menus" if names else "",
        }
        line = json.dumps(out)
        if line != state["shown"]:
            print(line, flush=True)
            state["shown"] = line
        return False

    def changed(*_):
        # Several signals arrive in a burst (registration, status, icon): update once after them
        if not state["pending"]:
            state["pending"] = True
            GLib.timeout_add(150, update)

    watcher = Watcher(bus, changed)

    def acquired(*_):
        state["owner"] = True
        changed()

    def lost(*_):
        state["owner"] = False
        watcher.items.clear()
        changed()

    Gio.bus_own_name_on_connection(bus, WATCHER, Gio.BusNameOwnerFlags.NONE, acquired, lost)
    # Another instance's watcher (or a Waybar tray) and the items' own status changes
    bus.signal_subscribe(None, WATCHER, None, WATCHER_PATH, None, Gio.DBusSignalFlags.NONE, changed)
    bus.signal_subscribe(None, ITEM, None, None, None, Gio.DBusSignalFlags.NONE, changed)
    bus.signal_subscribe("org.freedesktop.DBus", "org.freedesktop.DBus", "NameOwnerChanged", None, WATCHER,
                         Gio.DBusSignalFlags.NONE, changed)
    changed()
    GLib.MainLoop().run()


if __name__ == "__main__":
    sys.exit(main())
