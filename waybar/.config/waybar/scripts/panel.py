#!/usr/bin/python3
"""Detail popups for the Waybar pills: "cpu", "ram", "gpu" and "net" show a card with more
numbers, "audio" a mixer (output device, master volume, one slider per app, microphone), "vpn" the
WireGuard tunnels to switch, "media" the player controls (seek, volume, switching players) and
"tray" the tray apps with their menus.

    panel.py cpu|ram|gpu|net|audio|vpn|media|tray

A click on a pill opens its card, a second click on the same pill closes it; a click on another
pill swaps the card. Escape or a click outside closes it too (popup.py); moving the mouse away
does not. The card reads its data once a
second, only while it is open. Like calendar.py it is a plain GTK window, so it gets the Dracula
GTK theme; Hyprland floats it under the cursor (window rule for "waybar-panel" in windowrules.lua).
Colors, fonts and radii follow docs/design.md.
"""
import glob
import hashlib
import json
import math
import os
import re
import signal
import subprocess
import sys
import threading
import time
import urllib.parse
import urllib.request

import cairo
import gi

gi.require_version("Gtk", "3.0")
gi.require_version("Gdk", "3.0")
gi.require_version("Pango", "1.0")
gi.require_version("PangoCairo", "1.0")
gi.require_version("GdkPixbuf", "2.0")
from gi.repository import Gdk, GdkPixbuf, Gio, GLib, Gtk, Pango, PangoCairo  # noqa: E402

import media  # noqa: E402  (scripts/media.py: the players and their cover cache)
import popup  # noqa: E402  (scripts/popup.py: one popup at a time, closes on a click outside)
import tray  # noqa: E402  (scripts/tray.py: the tray items)

KINDS = ("cpu", "ram", "gpu", "net", "audio", "vpn", "media", "tray")
CLASS = "waybar-panel"
GLib.set_prgname(CLASS)  # the Wayland app id (Hyprland's window class)

# Dracula (waybar/colors.css)
CUR = (0x44, 0x47, 0x5A)  # empty part of meters and core columns
# Same colors as the icons of the pills: CPU orange, RAM yellow, GPU green; network down cyan, up pink
ORANGE, GREEN, YELLOW, PURPLE = (0xFF, 0xB8, 0x6C), (0x50, 0xFA, 0x7B), (0xF1, 0xFA, 0x8C), (0xBD, 0x93, 0xF9)
CYAN, PINK = (0x8B, 0xE9, 0xFD), (0xFF, 0x79, 0xC6)

CSS = b"""
    /* "panel-card", not "card": the GTK theme styles .card with a square background and border */
    .panel-card { padding: 14px 16px 16px 16px; font-family: "Mona Sans"; font-size: 13px; }
    .panel-card.audio { padding: 14px 10px 10px 10px; }
    .title { font-size: 14px; font-weight: 600; }
    .sub, .key, .section { color: rgba(248, 248, 242, 0.6); }
    .sub { font-size: 12px; }
    /* Audio: device and slider rows share one icon column and one height; sections 12px apart */
    .section { margin: 12px 6px 4px 6px; }
    .val { font-family: "MonaspiceNe Nerd Font"; font-feature-settings: "tnum"; }
    .procs { border-top: 1px solid rgba(248, 248, 242, 0.08); padding-top: 8px; margin-top: 8px; }
    .icon { font-family: "MonaspiceNe Nerd Font Propo"; min-width: 20px; }
    button.device, button.mute, button.tunnel, button.control, button.entry {
        min-height: 0; min-width: 0; padding: 6px; border: none; border-radius: 6px;
        background: none; box-shadow: none; outline: none;
    }
    /* pressed looks like hover: the theme's pressed style moved the icon off center */
    button.device:hover, button.device:active, button.mute:hover, button.mute:active,
    button.tunnel:hover, button.tunnel:active, button.control:hover, button.control:active,
    button.entry:hover, button.entry:active {
        background: #44475a; border: none; box-shadow: none; outline: none; padding: 6px;
    }
    /* Media: the track, the transport buttons and the big play button in the clock's gradient */
    .track { font-size: 15px; font-weight: 600; }
    button.control { font-family: "MonaspiceNe Nerd Font Propo"; font-size: 18px; padding: 6px 10px; }
    button.control:hover, button.control:active { padding: 6px 10px; }
    button.control.off { color: rgba(248, 248, 242, 0.35); }
    button.control.on { color: #bd93f9; }
    button.play, button.play:hover, button.play:active {
        min-width: 44px; min-height: 44px; padding: 0; margin: 0 8px; border: none; border-radius: 50%;
        background-image: linear-gradient(135deg, #bd93f9, #ff79c6 55%, #8be9fd);
        color: #282a36; font-size: 22px; box-shadow: none; outline: none;
    }
    button.play:hover { box-shadow: 0 0 12px rgba(189, 147, 249, 0.6); }
    .time { font-size: 12px; color: rgba(248, 248, 242, 0.6); }
    /* Tray: the app menus open inline under their app, behind a thin line */
    .attention { color: #ff79c6; }
    /* "tray-menu", not "menu": the GTK theme styles .menu as a dark popup box */
    .tray-menu { margin: 0 0 4px 22px; padding-left: 8px; border-left: 1px solid rgba(248, 248, 242, 0.12); }
    button.entry { padding: 4px 8px; }
    button.entry:hover, button.entry:active { padding: 4px 8px; }
    .tray-menu separator { margin: 4px 8px; background: rgba(248, 248, 242, 0.08); min-height: 1px; }
    /* "current", not GTK's own "default" class, which the theme styles */
    button.device.current { background: rgba(189, 147, 249, 0.16); }
    .muted { color: rgba(248, 248, 242, 0.35); }
    .up { color: #50fa7b; }
    scale trough { min-height: 6px; border-radius: 3px; background: #44475a; }
    scale highlight { border-radius: 3px; background-image: linear-gradient(90deg, #bd93f9, #ff79c6); }
    scale slider { min-width: 12px; min-height: 12px; border-radius: 50%; background: #f8f8f2; border: none; box-shadow: none; }
"""


def rgb(color, alpha=1.0):
    return (color[0] / 255, color[1] / 255, color[2] / 255, alpha)


def label(text="", css=None, xalign=0.0, ellipsize=False):
    widget = Gtk.Label(label=text, xalign=xalign)
    if css:
        for name in css.split():
            widget.get_style_context().add_class(name)
    if ellipsize:
        widget.set_ellipsize(Pango.EllipsizeMode.END)
    return widget


class Row(Gtk.Box):
    """Key on the left, value (tabular digits) on the right."""

    def __init__(self, key, key_css="key"):
        super().__init__(spacing=16)
        self.key = label(key, key_css, ellipsize=True)
        self.value = label("", "val", xalign=1.0)
        self.pack_start(self.key, True, True, 0)
        self.pack_end(self.value, False, False, 0)

    def set(self, value, key=None):
        self.value.set_label(value)
        if key is not None:
            self.key.set_label(key)


class Canvas(Gtk.Box):
    """A drawing surface without a window of its own (a Gtk.DrawingArea has one), so it is drawn
    together with the card and its background."""

    def __init__(self):
        super().__init__()
        self.connect("draw", self.on_draw)


class Meter(Canvas):
    """Thin bar for a share (0..1)."""

    def __init__(self, color):
        super().__init__()
        self.color, self.fraction = color, 0.0
        self.set_size_request(-1, 6)
        self.set_margin_top(3)
        self.set_margin_bottom(7)

    def set(self, fraction):
        self.fraction = max(0.0, min(1.0, fraction))
        self.queue_draw()

    def on_draw(self, _w, cr):
        width, height = self.get_allocated_width(), self.get_allocated_height()
        rounded(cr, 0, 0, width, height, 3)
        cr.set_source_rgba(*rgb(CUR))
        cr.fill()
        if self.fraction > 0:
            rounded(cr, 0, 0, max(height, width * self.fraction), height, 3)
            cr.set_source_rgba(*rgb(self.color))
            cr.fill()


class Spark(Canvas):
    """History of the last minute (0..100), filled line."""

    def __init__(self, color, values=(), samples=60):
        super().__init__()
        self.color, self.samples, self.values = color, samples, list(values)[-samples:]
        self.set_size_request(-1, 44)
        self.set_margin_top(4)
        self.set_margin_bottom(8)

    def push(self, value):
        self.values = (self.values + [max(0.0, min(100.0, value))])[-self.samples:]
        self.queue_draw()

    def on_draw(self, _w, cr):
        width, height = self.get_allocated_width(), self.get_allocated_height()
        rounded(cr, 0, 0, width, height, 4)  # chart area: fills from the right while it is open
        cr.set_source_rgba(*rgb(CUR, 0.35))
        cr.fill()
        if len(self.values) < 2:
            return
        step = width / (self.samples - 1)
        start = width - step * (len(self.values) - 1)  # the newest sample sits at the right edge
        points = [(start + i * step, height - 2 - v / 100 * (height - 4)) for i, v in enumerate(self.values)]
        cr.move_to(start, height)
        for x, y in points:
            cr.line_to(x, y)
        cr.line_to(width, height)
        cr.close_path()
        cr.set_source_rgba(*rgb(self.color, 0.15))
        cr.fill()
        cr.move_to(*points[0])
        for x, y in points[1:]:
            cr.line_to(x, y)
        cr.set_source_rgba(*rgb(self.color))
        cr.set_line_width(2)
        cr.stroke()


class Cores(Canvas):
    """One small column per logical CPU, filled by its load."""

    def __init__(self, count):
        super().__init__()
        self.loads = [0.0] * count
        self.columns = min(8, count)
        self.rows = math.ceil(count / self.columns)
        self.set_size_request(-1, self.rows * 38)
        self.set_margin_bottom(8)

    def set(self, loads):
        self.loads = loads
        self.queue_draw()

    def on_draw(self, _w, cr):
        width, gap = self.get_allocated_width(), 4
        cell_w = (width - gap * (self.columns - 1)) / self.columns
        cell_h = 34
        for i, load in enumerate(self.loads):
            x = (i % self.columns) * (cell_w + gap)
            y = (i // self.columns) * (cell_h + gap)
            rounded(cr, x, y, cell_w, cell_h, 4)
            cr.set_source_rgba(*rgb(CUR))
            cr.fill_preserve()
            cr.save()
            cr.clip()
            fill = cell_h * load / 100
            cr.rectangle(x, y + cell_h - fill, cell_w, fill)
            cr.set_source_rgba(*rgb(ORANGE))
            cr.fill()
            cr.restore()


def rounded(cr, x, y, width, height, radius):
    radius = min(radius, width / 2, height / 2)
    cr.new_sub_path()
    cr.arc(x + width - radius, y + radius, radius, -math.pi / 2, 0)
    cr.arc(x + width - radius, y + height - radius, radius, 0, math.pi / 2)
    cr.arc(x + radius, y + height - radius, radius, math.pi / 2, math.pi)
    cr.arc(x + radius, y + radius, radius, math.pi, 3 * math.pi / 2)
    cr.close_path()


def header(title, sub):
    box = Gtk.Box(spacing=16)
    box.set_margin_bottom(10)
    box.pack_start(label(title, "title"), False, False, 0)
    box.pack_end(label(sub, "sub", xalign=1.0), False, False, 0)
    return box


# ---------- data ----------

def read(path, default=""):
    try:
        with open(path) as f:
            return f.read()
    except OSError:
        return default


def cpu_times():
    """Per line of /proc/stat ("cpu", "cpu0", ...): (busy, total) jiffies."""
    times = {}
    for line in read("/proc/stat").splitlines():
        if not line.startswith("cpu"):
            break
        name, *fields = line.split()
        values = [int(v) for v in fields]
        idle = values[3] + values[4]
        times[name] = (sum(values) - idle, sum(values))
    return times


def process_stats():
    """Per command name: (cpu jiffies, rss bytes), summed over its processes (firefox has many)."""
    page = os.sysconf("SC_PAGE_SIZE")
    stats = {}
    for path in glob.glob("/proc/[0-9]*/stat"):
        data = read(path)
        if not data:
            continue
        name = data[data.find("(") + 1:data.rfind(")")]
        try:  # the program file names it better: the kernel cuts comm to 15 characters
            exe = os.path.basename(os.readlink(path[:-4] + "exe")).removesuffix(" (deleted)")
            if exe and not exe[0].isdigit():  # some tools are installed as "<version>" files
                name = exe
        except OSError:  # processes of other users
            pass
        fields = data[data.rfind(")") + 2:].split()
        jiffies, rss = int(fields[11]) + int(fields[12]), int(fields[21]) * page
        old = stats.get(name, (0, 0))
        stats[name] = (old[0] + jiffies, old[1] + rss)
    return stats


def hwmon_temps():
    """AMD k10temp labels (Tctl, Tccd1, ...) to °C. The PCI path is stable, the hwmon number is not."""
    temps = {}
    for label_file in glob.glob("/sys/devices/pci0000:00/0000:00:18.3/hwmon/hwmon*/temp*_label"):
        value = read(label_file.replace("_label", "_input")).strip()
        if value:
            temps[read(label_file).strip()] = int(value) / 1000
    return temps


def meminfo():
    info = {}
    for line in read("/proc/meminfo").splitlines():
        key, value = line.split(":", 1)
        info[key] = int(value.split()[0]) * 1024
    return info


def history(key):
    """The last minute of "cpu" or "gpu" load (%) or "rx" / "tx" traffic (bytes per second) from
    waybar-stats.service (stats-history.py), so a graph opens full. Empty when the service does
    not run or its file is stale."""
    path = os.path.join(os.environ.get("XDG_RUNTIME_DIR", "/tmp"), "waybar-stats.json")
    try:
        with open(path) as f:
            data = json.load(f)
    except (OSError, ValueError):
        return []
    return data.get(key, []) if time.time() - data.get("time", 0) < 5 else []


def gib(value):
    return f"{value / 2**30:.1f}"


def net_devices():
    """Physical network interfaces that are up (a VPN tunnel's traffic also passes one of them, so
    it is not counted twice). Same choice as stats-history.py."""
    return [os.path.basename(d) for d in glob.glob("/sys/class/net/*")
            if os.path.exists(d + "/device") and read(d + "/operstate").strip() == "up"]


def net_bytes():
    """{interface: (received, sent)} bytes since boot of the physical interfaces that are up."""
    return {dev: (int(read(f"/sys/class/net/{dev}/statistics/rx_bytes", "0") or 0),
                  int(read(f"/sys/class/net/{dev}/statistics/tx_bytes", "0") or 0)) for dev in net_devices()}


def net_delta(last, now):
    """(received, sent) bytes between two net_bytes() samples, as in stats-history.py: only
    interfaces up in both count (one that just came up would add all its bytes since boot), and a
    counter that started over counts as 0."""
    rx = sum(max(0, now[d][0] - last[d][0]) for d in now if d in last)
    tx = sum(max(0, now[d][1] - last[d][1]) for d in now if d in last)
    return rx, tx


def rate(value):
    """Bytes per second as Mbit/s, like the bar (scripts/net.py): 0.4, 7.3, 24, 940 Mbit/s."""
    value = value * 8 / 1e6
    if value < 0.05:
        return "0 Mbit/s"
    return f"{value:.1f} Mbit/s" if value < 10 else f"{value:.0f} Mbit/s"


def size(value):
    for unit, step in (("TB", 1e12), ("GB", 1e9), ("MB", 1e6), ("kB", 1e3)):
        if value >= step:
            return f"{value / step:.1f} {unit}"
    return f"{value:.0f} B"


def run_json(*cmd):
    try:
        return json.loads(subprocess.run(cmd, capture_output=True, text=True, timeout=2).stdout or "[]")
    except (OSError, ValueError, subprocess.TimeoutExpired):
        return []


def wireguard():
    """[(name, connected)] of the WireGuard connections in NetworkManager."""
    try:
        out = subprocess.run(["nmcli", "-t", "-f", "NAME,TYPE,ACTIVE", "connection", "show"],
                             capture_output=True, text=True, timeout=2).stdout
    except (OSError, subprocess.TimeoutExpired):
        return []
    tunnels = []
    for line in out.splitlines():
        name, kind, active = (line.rsplit(":", 2) + ["", ""])[:3]
        if kind == "wireguard":
            tunnels.append((name.replace("\\:", ":"), active == "yes"))
    return tunnels


# ---------- cards ----------

class CpuCard(Gtk.Box):
    def __init__(self):
        super().__init__(orientation=Gtk.Orientation.VERTICAL)
        model = next((line.split(":", 1)[1].strip() for line in read("/proc/cpuinfo").splitlines()
                      if line.startswith("model name")), "CPU")
        model = model.replace("AMD ", "").replace(" Processor", "").replace("-Core", " cores")
        threads = os.cpu_count() or 1
        self.pack_start(header("CPU", f"{model} · {threads} threads"), False, False, 0)
        self.load = Row("Load")
        self.spark = Spark(ORANGE, history("cpu"))
        self.cores = Cores(threads)
        self.temp, self.clock, self.avg = Row("Temperature"), Row("Clock"), Row("Load average (1, 5, 15 min)")
        for widget in (self.load, self.spark, self.cores, self.temp, self.clock, self.avg):
            self.pack_start(widget, False, False, 0)
        self.procs = ProcessList("CPU · RAM")
        self.pack_start(self.procs, False, False, 0)
        self.last, self.last_procs = cpu_times(), process_stats()

    def update(self):
        now, procs = cpu_times(), process_stats()
        delta = {k: (now[k][0] - self.last[k][0], now[k][1] - self.last[k][1]) for k in now if k in self.last}
        busy, total = delta.get("cpu", (0, 1))
        load = 100 * busy / max(total, 1)
        self.load.set(f"{load:.0f} %")
        self.spark.push(load)
        self.cores.set([100 * b / max(t, 1) for k, (b, t) in sorted(
            ((k, v) for k, v in delta.items() if k != "cpu"), key=lambda kv: int(kv[0][3:]))])
        temps = hwmon_temps()
        if "Tctl" in temps:
            ccd = " / ".join(f"{v:.0f} °C" for k, v in sorted(temps.items()) if k.startswith("Tccd"))
            self.temp.set(f"{temps['Tctl']:.0f} °C" + (f"  (CCD {ccd})" if ccd else ""))
        freqs = [int(read(f, "0")) for f in glob.glob("/sys/devices/system/cpu/cpu[0-9]*/cpufreq/scaling_cur_freq")]
        if freqs:
            self.clock.set(f"{sum(freqs) / len(freqs) / 1e6:.2f} GHz")
        self.avg.set(" ".join(read("/proc/loadavg").split()[:3]))
        usage = {name: (100 * (j - self.last_procs.get(name, (j, 0))[0]) / max(total, 1), rss)
                 for name, (j, rss) in procs.items()}
        top = sorted(usage.items(), key=lambda kv: kv[1][0], reverse=True)[:5]
        self.procs.set([(name, f"{cpu:4.0f} % · {gib(rss)} GiB") for name, (cpu, rss) in top])
        self.last, self.last_procs = now, procs


class RamCard(Gtk.Box):
    def __init__(self):
        super().__init__(orientation=Gtk.Orientation.VERTICAL)
        total = meminfo().get("MemTotal", 0)
        # The kernel keeps some memory for itself: 31.3 GiB visible on 32 GB of modules
        self.pack_start(header("Memory", f"{math.ceil(total / 2**30 / 8) * 8} GB"), False, False, 0)
        self.used, self.used_meter = Row("Used"), Meter(YELLOW)
        self.cache = Row("Cache and buffers")
        self.swap, self.swap_meter = Row("Swap"), Meter(PURPLE)
        for widget in (self.used, self.used_meter, self.cache, self.swap, self.swap_meter):
            self.pack_start(widget, False, False, 0)
        self.procs = ProcessList("RAM")
        self.pack_start(self.procs, False, False, 0)

    def update(self):
        info = meminfo()
        total, available = info.get("MemTotal", 1), info.get("MemAvailable", 0)
        used = total - available
        self.used.set(f"{gib(used)} / {gib(total)} GiB")
        self.used_meter.set(used / total)
        self.cache.set(f"{gib(info.get('Cached', 0) + info.get('Buffers', 0))} GiB")
        swap_total = info.get("SwapTotal", 0)
        swap_used = swap_total - info.get("SwapFree", 0)
        self.swap.set(f"{gib(swap_used)} / {gib(swap_total)} GiB")
        self.swap_meter.set(swap_used / swap_total if swap_total else 0)
        top = sorted(process_stats().items(), key=lambda kv: kv[1][1], reverse=True)[:5]
        self.procs.set([(name, f"{gib(rss)} GiB") for name, (_j, rss) in top])


class GpuCard(Gtk.Box):
    QUERY = "name,utilization.gpu,memory.used,memory.total,temperature.gpu,power.draw,power.limit,fan.speed,clocks.gr"

    def __init__(self):
        super().__init__(orientation=Gtk.Orientation.VERTICAL)
        first = self.query()
        name = first[0].replace("NVIDIA ", "").replace("GeForce ", "") if first else "No NVIDIA GPU"
        vram = f" · {round(float(first[3]) / 1024)} GB" if first else ""
        self.pack_start(header("GPU", name + vram), False, False, 0)
        self.load, self.spark = Row("Load"), Spark(GREEN, history("gpu"))
        self.vram, self.vram_meter = Row("VRAM"), Meter(GREEN)
        self.temp, self.power, self.fan = Row("Temperature"), Row("Power"), Row("Fan · clock")
        for widget in (self.load, self.spark, self.vram, self.vram_meter, self.temp, self.power, self.fan):
            self.pack_start(widget, False, False, 0)

    def query(self):
        try:
            out = subprocess.run(["nvidia-smi", f"--query-gpu={self.QUERY}", "--format=csv,noheader,nounits"],
                                 capture_output=True, text=True, timeout=2).stdout
        except (OSError, subprocess.TimeoutExpired):
            return None
        fields = [f.strip() for f in out.splitlines()[0].split(",")] if out.strip() else None
        return fields if fields and len(fields) == 9 else None

    def update(self):
        fields = self.query()
        if not fields:
            return
        _name, load, used, total, temp, power, limit, fan, clock = fields
        self.load.set(f"{load} %")
        self.spark.push(float(load))
        self.vram.set(f"{float(used) / 1024:.1f} / {float(total) / 1024:.0f} GiB")
        self.vram_meter.set(float(used) / max(float(total), 1))
        self.temp.set(f"{float(temp):.0f} °C")
        self.power.set(f"{float(power):.0f} / {float(limit):.0f} W")
        self.fan.set(f"{fan} % · {clock} MHz")


class RateSpark(Spark):
    """Spark for bytes per second: scaled to the largest value shown (at least 64 kB/s), so quiet
    traffic stays a low line instead of filling the chart."""

    FLOOR = 64e3

    def __init__(self, color, values=()):
        self.raw = list(values)[-60:]
        super().__init__(color)
        self.rescale()

    def push(self, value):
        self.raw = (self.raw + [max(0.0, value)])[-self.samples:]
        self.rescale()
        self.queue_draw()

    def rescale(self):
        top = max(self.raw + [self.FLOOR])
        self.values = [100 * v / top for v in self.raw]


class NetCard(Gtk.Box):
    def __init__(self):
        super().__init__(orientation=Gtk.Orientation.VERTICAL)
        devices = net_devices()
        speeds = [read(f"/sys/class/net/{d}/speed").strip() for d in devices]
        link = " · ".join(f"{d} {int(s) // 1000 if int(s) >= 1000 else s} {'Gbit/s' if int(s) >= 1000 else 'Mbit/s'}"
                          if s.lstrip("-").isdigit() and int(s) > 0 else d for d, s in zip(devices, speeds))
        self.pack_start(header("Network", link or "offline"), False, False, 0)
        # Upload above download, as in the bar (scripts/net.py)
        self.up, self.up_spark = Row("Upload"), RateSpark(PINK, history("tx"))
        self.down, self.down_spark = Row("Download"), RateSpark(CYAN, history("rx"))
        self.address, self.gateway = Row("Address"), Row("Gateway")
        self.total, self.vpn = Row("Since boot (up · down)"), Row("VPN")
        for widget in (self.up, self.up_spark, self.down, self.down_spark, self.address, self.gateway,
                       self.total, self.vpn):
            self.pack_start(widget, False, False, 0)
        self.last, self.last_time = net_bytes(), time.monotonic()

    def update(self):
        now, now_time = net_bytes(), time.monotonic()
        seconds = max(now_time - self.last_time, 0.001)
        down, up = (b / seconds for b in net_delta(self.last, now))
        self.last, self.last_time = now, now_time
        self.down.set(rate(down))
        self.down_spark.push(down)
        self.up.set(rate(up))
        self.up_spark.push(up)
        addrs = [f"{a['local']}/{a['prefixlen']}" for i in run_json("ip", "-j", "-4", "addr", "show")
                 if i.get("ifname") in net_devices() for a in i.get("addr_info", [])]
        self.address.set(", ".join(addrs) or "none")
        routes = run_json("ip", "-j", "route", "show", "default")
        self.gateway.set(", ".join(f"{r['gateway']} ({r['dev']})" for r in routes if "gateway" in r) or "none")
        self.total.set(f"{size(sum(tx for _, tx in now.values()))} · {size(sum(rx for rx, _ in now.values()))}")
        up_tunnels = [name for name, connected in wireguard() if connected]
        self.vpn.set(", ".join(up_tunnels) or "off")
        style = self.vpn.value.get_style_context()
        if up_tunnels:
            style.add_class("up")
        else:
            style.remove_class("up")


class VpnCard(Gtk.Box):
    """The WireGuard tunnels from NetworkManager; a click switches one on or off (like scripts/vpn.sh,
    nmcli needs no sudo). The list is read again every second, so it follows changes from elsewhere."""

    def __init__(self):
        super().__init__(orientation=Gtk.Orientation.VERTICAL)
        self.get_style_context().add_class("audio")  # same tight padding as the mixer's device rows
        self.pack_start(header("VPN", "WireGuard · click to switch"), False, False, 0)
        self.get_children()[0].set_margin_start(6)
        self.get_children()[0].set_margin_end(6)
        self.list = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=2)
        self.pack_start(self.list, False, False, 0)
        self.shown, self.busy = None, set()

    def switch(self, name, connected):
        self.busy.add(name)
        self.shown = None  # redraw with "connecting ..." at once
        self.update()
        proc = subprocess.Popen(["nmcli", "connection", "down" if connected else "up", name],
                                stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

        def done():
            if proc.poll() is None:
                return True  # check again
            self.busy.discard(name)
            if proc.returncode != 0:
                subprocess.Popen(["notify-send", "-a", "VPN", "-u", "critical", "VPN", f"Could not switch {name}"])
            self.shown = None
            self.update()
            return False
        GLib.timeout_add(200, done)

    def update(self):
        tunnels = wireguard()
        state = (tuple(tunnels), tuple(sorted(self.busy)))
        if state == self.shown:
            return
        self.shown = state
        for child in self.list.get_children():
            self.list.remove(child)
        if not tunnels:
            self.list.pack_start(label("No WireGuard connection in NetworkManager", "sub"), False, False, 6)
        for name, connected in tunnels:
            button = Gtk.Button(relief=Gtk.ReliefStyle.NONE)
            button.set_can_focus(False)
            button.get_style_context().add_class("tunnel")
            if connected:
                button.get_style_context().add_class("current")
            row = Gtk.Box(spacing=10)
            icon = label("\U000f0582", "icon")  # shield, green while connected
            icon.get_style_context().add_class("up" if connected else "muted")
            row.pack_start(icon, False, False, 0)
            row.pack_start(label(name), True, True, 0)
            status = "connecting ..." if name in self.busy and not connected else \
                "disconnecting ..." if name in self.busy else "connected" if connected else "off"
            row.pack_end(label(status, "sub", xalign=1.0), False, False, 0)
            button.add(row)
            button.connect("clicked", lambda _b, n=name, c=connected: n not in self.busy and self.switch(n, c))
            self.list.pack_start(button, False, False, 0)
        self.list.show_all()


class ProcessList(Gtk.Box):
    def __init__(self, unit):
        super().__init__(orientation=Gtk.Orientation.VERTICAL)
        self.get_style_context().add_class("procs")
        self.pack_start(Row("Top processes"), False, False, 0)
        self.get_children()[0].set(unit)
        self.rows = [Row("", key_css=None) for _ in range(5)]
        for row in self.rows:
            self.pack_start(row, False, False, 0)

    def set(self, entries):
        for row, (name, value) in zip(self.rows, entries):
            row.set(value, key=name)


# ---------- audio ----------

def pactl(*args):
    try:
        return subprocess.run(["pactl", *args], capture_output=True, text=True, timeout=2).stdout
    except (OSError, subprocess.TimeoutExpired):
        return ""


def pactl_json(kind):
    try:
        return json.loads(pactl("-f", "json", "list", kind) or "[]")
    except json.JSONDecodeError:
        return []


def volume_of(entry):
    channels = entry.get("volume", {}).values()
    values = [int(c["value_percent"].rstrip("%")) for c in channels if "value_percent" in c]
    return round(sum(values) / len(values)) if values else 0


def short_device(description):
    """"Arctis Nova 7X Gen 2 Analog Stereo" -> "Arctis Nova 7X Gen 2": drop the codec words."""
    for word in (" Analog Stereo", " Digital Stereo", " High Definition Audio Controller", " HD Audio Controller"):
        description = description.replace(word, "")
    return description


# Nerd Font icons for known apps, a note for the rest
APP_ICONS = {"spotify": "\uf1bc", "firefox": "\uf269", "vesktop": "\uf086", "discord": "\uf086", "chrome": "\uf268"}


def app_icon(name):
    return next((icon for key, icon in APP_ICONS.items() if key in name.lower()), "\uf001")


class Slider(Gtk.Box):
    """Icon (click: mute), name, slider, percent. Ignores updates while the user drags it."""

    def __init__(self, icon, name, on_volume, on_mute):
        super().__init__(spacing=8)
        self.on_volume, self.dragging, self.updating = on_volume, False, False
        mute = Gtk.Button(relief=Gtk.ReliefStyle.NONE)
        mute.get_style_context().add_class("mute")
        self.icon = label(icon, "icon", xalign=0.5)
        mute.add(self.icon)
        mute.connect("clicked", lambda _b: on_mute())
        self.name = label(name, ellipsize=True)
        self.name.set_size_request(110, -1)
        self.scale = Gtk.Scale.new_with_range(Gtk.Orientation.HORIZONTAL, 0, 100, 1)
        self.scale.set_draw_value(False)
        self.scale.set_size_request(150, -1)
        self.scale.connect("value-changed", self.changed)
        self.scale.connect("button-press-event", lambda *_: setattr(self, "dragging", True))
        self.scale.connect("button-release-event", lambda *_: setattr(self, "dragging", False))
        self.percent = label("", "val", xalign=1.0)
        self.percent.set_size_request(44, -1)
        for widget, expand in ((mute, False), (self.name, False), (self.scale, True), (self.percent, False)):
            self.pack_start(widget, expand, expand, 0)

    def changed(self, scale):
        self.percent.set_label(f"{scale.get_value():.0f}%")
        if not self.updating:
            self.on_volume(int(scale.get_value()))

    def set(self, volume, muted):
        for widget in (self.icon, self.name):
            (widget.get_style_context().add_class if muted else widget.get_style_context().remove_class)("muted")
        if self.dragging:
            return
        self.updating = True
        self.scale.set_value(volume)
        self.percent.set_label(f"{volume}%")
        self.updating = False


class AudioCard(Gtk.Box):
    def __init__(self):
        super().__init__(orientation=Gtk.Orientation.VERTICAL)
        self.set_size_request(380, -1)
        self.get_style_context().add_class("audio")
        title = header("Audio", "click an icon to mute")
        title.set_margin_start(6)
        title.set_margin_end(6)
        self.pack_start(title, False, False, 0)
        self.devices = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=2)
        self.pack_start(self.devices, False, False, 0)
        self.pack_start(label("Output", "section"), False, False, 0)
        self.master = Slider("\uf028", "Volume", lambda v: pactl("set-sink-volume", "@DEFAULT_SINK@", f"{v}%"),
                             lambda: pactl("set-sink-mute", "@DEFAULT_SINK@", "toggle"))
        self.pack_start(self.master, False, False, 0)
        self.pack_start(label("Apps", "section"), False, False, 0)
        self.apps = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=2)
        self.pack_start(self.apps, False, False, 0)
        self.pack_start(label("Microphone", "section"), False, False, 0)
        self.mic = Slider("\uf130", "Input", lambda v: pactl("set-source-volume", "@DEFAULT_SOURCE@", f"{v}%"),
                          lambda: pactl("set-source-mute", "@DEFAULT_SOURCE@", "toggle"))
        self.pack_start(self.mic, False, False, 0)
        self.device_key = self.app_key = None
        self.app_rows = {}

    def update(self):
        default_sink = pactl("get-default-sink").strip()
        default_source = pactl("get-default-source").strip()
        sinks = pactl_json("sinks")
        key = tuple((s["name"], s["name"] == default_sink) for s in sinks)
        if key != self.device_key:  # rebuild only when the device list or the default changes
            self.device_key = key
            for child in self.devices.get_children():
                child.destroy()
            for sink in sinks:
                self.devices.pack_start(self.device_row(sink, sink["name"] == default_sink), False, False, 0)
            self.devices.show_all()
        for sink in sinks:
            if sink["name"] == default_sink:
                self.master.set(volume_of(sink), sink.get("mute", False))
        for source in pactl_json("sources"):
            if source["name"] == default_source:
                self.mic.set(volume_of(source), source.get("mute", False))
        inputs = pactl_json("sink-inputs")
        key = tuple(i["index"] for i in inputs)
        if key != self.app_key:
            self.app_key = key
            for child in self.apps.get_children():
                child.destroy()
            self.app_rows = {}
            for entry in inputs:
                index, props = entry["index"], entry.get("properties", {})
                name = props.get("application.name") or props.get("application.process.binary") or props.get("media.name", "?")
                row = Slider(app_icon(name), name,
                             lambda v, i=index: pactl("set-sink-input-volume", str(i), f"{v}%"),
                             lambda i=index: pactl("set-sink-input-mute", str(i), "toggle"))
                self.app_rows[index] = row
                self.apps.pack_start(row, False, False, 0)
            if not inputs:
                self.apps.pack_start(label("Nothing is playing", "key"), False, False, 0)
            self.apps.show_all()
        for entry in inputs:
            if entry["index"] in self.app_rows:
                self.app_rows[entry["index"]].set(volume_of(entry), entry.get("mute", False))

    @staticmethod
    def device_row(sink, is_default):
        button = Gtk.Button(relief=Gtk.ReliefStyle.NONE)
        button.get_style_context().add_class("device")
        if is_default:
            button.get_style_context().add_class("current")
        box = Gtk.Box(spacing=10)
        icon = "\uf025" if "usb" in sink["name"] or "headset" in sink.get("description", "").lower() else "\uf028"
        box.pack_start(label(icon, "icon", xalign=0.5), False, False, 0)
        name = label(short_device(sink.get("description", sink["name"])), ellipsize=True)
        name.set_max_width_chars(36)
        box.pack_start(name, True, True, 0)
        button.add(box)
        button.connect("clicked", lambda _b: pactl("set-default-sink", sink["name"]))
        return button


# ---------- media ----------

COVER_SIZE = 104
PLAY, PAUSE, PREVIOUS, NEXT = "\U000f040a", "\U000f03e4", "\U000f04ae", "\U000f04ad"
SHUFFLE = "\U000f049d"
LOOP = {"None": "\U000f0456", "Playlist": "\U000f0456", "Track": "\U000f0458"}  # repeat, repeat once
NEXT_LOOP = {"None": "Playlist", "Playlist": "Track", "Track": "None"}


def playerctl(player, *args):
    """stdout of a playerctl command for one player, None when it fails (not supported)."""
    return playerctl_all(player, args)[0]


def playerctl_all(player, *commands):
    """Several playerctl commands at once (each one is a process start): their stdout, None for
    the ones that fail."""
    try:
        procs = [subprocess.Popen(["playerctl", "--player", player, *args], stdout=subprocess.PIPE,
                                  stderr=subprocess.DEVNULL, text=True) for args in commands]
    except OSError:
        return [None] * len(commands)
    results = []
    for proc in procs:
        try:
            out = proc.communicate(timeout=2)[0]
        except subprocess.TimeoutExpired:
            proc.kill()
            out = None
        results.append(out.strip() if out is not None and proc.returncode == 0 else None)
    return results


def player_streams(name):
    """The audio streams of a player ("firefox" -> Firefox's sink inputs). Their volume is the
    player's volume: browsers ignore the MPRIS volume."""
    base = name.lower().split(".")[0]
    streams = []
    for entry in pactl_json("sink-inputs"):
        props = entry.get("properties", {})
        if base in (props.get("application.name", "") + " " + props.get("application.process.binary", "")).lower():
            streams.append(entry)
    return streams


def player_icon(name):
    return next((icon for key, icon in media.PLAYER_ICONS.items() if key in name.lower()), media.DEFAULT_ICON)


class Cover(Canvas):
    """The cover as a rounded square; a gradient tile with the player's icon without one. Covers
    come from media.py's cache (the square lock screen copy) or are fetched in the background."""

    def __init__(self):
        super().__init__()
        self.set_size_request(COVER_SIZE, COVER_SIZE)
        self.set_valign(Gtk.Align.START)
        self.url, self.pixbuf, self.icon = None, None, media.DEFAULT_ICON

    @staticmethod
    def cached(url):
        return os.path.join(media.CACHE, hashlib.sha1(url.encode()).hexdigest() + "-lock.png")

    def set(self, url, icon):
        if icon != self.icon:
            self.icon = icon
            self.queue_draw()
        if url == self.url:
            return
        self.url, self.pixbuf = url, None
        path = urllib.parse.unquote(url[7:]) if url.startswith("file://") else self.cached(url)
        if url and os.path.exists(path):
            self.load(path)
        elif url.startswith(("http://", "https://")):
            threading.Thread(target=self.fetch, args=(url,), daemon=True).start()
        self.queue_draw()

    def fetch(self, url):
        os.makedirs(media.CACHE, exist_ok=True)
        tmp = self.cached(url) + ".card.tmp"
        try:
            with urllib.request.urlopen(url, timeout=5) as r, open(tmp, "wb") as f:
                f.write(r.read())
            media.square_cover(tmp, tmp + ".png")
            os.replace(tmp + ".png", self.cached(url))
        except (OSError, GLib.Error):
            return
        finally:
            for path in (tmp, tmp + ".png"):
                if os.path.exists(path):
                    os.remove(path)
        GLib.idle_add(lambda: self.url == url and self.load(self.cached(url)))

    def load(self, path):
        try:
            pb = GdkPixbuf.Pixbuf.new_from_file(path)
        except GLib.Error:
            return False
        side = min(pb.get_width(), pb.get_height())
        pb = pb.new_subpixbuf((pb.get_width() - side) // 2, (pb.get_height() - side) // 2, side, side)
        self.pixbuf = pb.scale_simple(COVER_SIZE, COVER_SIZE, GdkPixbuf.InterpType.BILINEAR)
        self.queue_draw()
        return False

    def on_draw(self, _w, cr):
        rounded(cr, 0, 0, COVER_SIZE, COVER_SIZE, 8)
        if self.pixbuf:
            cr.save()
            cr.clip()
            Gdk.cairo_set_source_pixbuf(cr, self.pixbuf, 0, 0)
            cr.paint()
            cr.restore()
            return False
        gradient = cairo_gradient(COVER_SIZE)
        cr.set_source(gradient)
        cr.fill()
        layout = PangoCairo.create_layout(cr)
        layout.set_font_description(Pango.FontDescription("MonaspiceNe Nerd Font Propo 34"))
        layout.set_text(self.icon, -1)
        width, height = layout.get_pixel_size()
        cr.move_to((COVER_SIZE - width) / 2, (COVER_SIZE - height) / 2)
        cr.set_source_rgba(*rgb(PURPLE))
        PangoCairo.show_layout(cr, layout)
        return False


def cairo_gradient(size):
    """The purple-pink-cyan gradient of the theme, faint, as the tile behind a missing cover."""
    gradient = cairo.LinearGradient(0, 0, size, size)
    for stop, color in ((0, PURPLE), (0.55, PINK), (1, CYAN)):
        gradient.add_color_stop_rgba(stop, *rgb(color, 0.22))
    return gradient


def managed(widget):
    """Show the widget and its children now, and keep popup.run's show_all() away from it: the
    card shows or hides it itself."""
    widget.show_all()
    widget.set_no_show_all(True)
    return widget


def control(icon, action, css="control"):
    button = Gtk.Button(relief=Gtk.ReliefStyle.NONE)
    button.set_can_focus(False)
    button.get_style_context().add_class(css)
    button.add(label(icon, xalign=0.5))
    button.connect("clicked", lambda _b: action())
    return button


class MediaCard(Gtk.Box):
    """The selected player: cover, track, seek bar, transport buttons (shuffle and repeat only when
    the player supports them) and its volume; below, with several players, the list to switch."""

    def __init__(self):
        super().__init__(orientation=Gtk.Orientation.VERTICAL)
        self.set_size_request(380, -1)
        self.get_style_context().add_class("audio")
        # Track clocks (media.remember_times), started from the pill's, for players that drop
        # their position and length (Firefox with YouTube)
        self.clocks = media.load_clock()
        title = header("Media", "")
        title.set_margin_start(6)
        title.set_margin_end(6)
        self.source = title.get_children()[1]
        self.pack_start(title, False, False, 0)
        self.empty = label("Nothing is playing", "key")
        self.empty.set_margin_start(6)
        self.empty.set_margin_bottom(6)
        self.pack_start(managed(self.empty), False, False, 0)
        self.body = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        self.pack_start(self.body, False, False, 0)

        top = Gtk.Box(spacing=14)
        top.set_margin_start(6)
        top.set_margin_end(6)
        self.cover = Cover()
        top.pack_start(self.cover, False, False, 0)
        info = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=2)
        info.set_valign(Gtk.Align.CENTER)
        self.track = label("", "track")
        self.track.set_line_wrap(True)
        self.track.set_lines(2)
        self.track.set_ellipsize(Pango.EllipsizeMode.END)
        self.track.set_max_width_chars(24)
        self.artist = label("", ellipsize=True)
        self.album = label("", "sub", ellipsize=True)
        for widget in (self.track, managed(self.artist), managed(self.album)):
            widget.set_max_width_chars(24)
            info.pack_start(widget, False, False, 0)
        top.pack_start(info, True, True, 0)
        self.body.pack_start(top, False, False, 0)

        self.seek = Gtk.Scale.new_with_range(Gtk.Orientation.HORIZONTAL, 0, 1, 1)
        self.seek.set_draw_value(False)
        self.seek.set_margin_top(10)
        self.seek.connect("value-changed", self.seeked)
        self.seek.connect("button-press-event", lambda *_: setattr(self, "dragging", True))
        self.seek.connect("button-release-event", self.released)
        self.body.pack_start(managed(self.seek), False, False, 0)
        times = self.times = Gtk.Box()
        times.set_margin_start(6)
        times.set_margin_end(6)
        self.position = label("", "val time")
        self.length = label("", "val time", xalign=1.0)
        times.pack_start(self.position, True, True, 0)
        times.pack_end(self.length, False, False, 0)
        self.body.pack_start(managed(times), False, False, 0)

        controls = Gtk.Box(spacing=4)
        controls.set_halign(Gtk.Align.CENTER)
        controls.set_margin_top(6)
        controls.set_margin_bottom(8)
        self.shuffle = control(SHUFFLE, lambda: self.command("shuffle", "Toggle"))
        self.play = control(PLAY, lambda: self.command("play-pause"), css="play")
        self.loop = control(LOOP["None"], lambda: self.command("loop", NEXT_LOOP.get(self.loop_state, "None")))
        for widget in (managed(self.shuffle), control(PREVIOUS, lambda: self.command("previous")), self.play,
                       control(NEXT, lambda: self.command("next")), managed(self.loop)):
            controls.pack_start(widget, False, False, 0)
        self.body.pack_start(controls, False, False, 0)

        self.volume = Slider("\U000f057e", "Volume", self.set_volume, self.toggle_mute)
        self.body.pack_start(managed(self.volume), False, False, 0)
        self.players_title = label("Players", "section")
        self.body.pack_start(managed(self.players_title), False, False, 0)
        self.players = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=2)
        self.body.pack_start(managed(self.players), False, False, 0)

        managed(self.body)
        self.selected, self.player = None, None
        self.dragging, self.updating = False, False
        self.list_key = self.caps_key = None
        self.loop_state, self.streams = "None", []
        try:  # start with the player the pill shows
            with open(media.PLAYER_FILE) as f:
                self.pill_player = f.read().strip()
        except OSError:
            self.pill_player = ""

    # --- actions ---

    def command(self, *args):
        if self.player:
            playerctl(self.player["playerInstance"], *args)
            self.caps_key = None  # read shuffle and repeat again
            GLib.timeout_add(150, lambda: self.update() and False)

    def seeked(self, scale):
        self.position.set_label(media.fmt_time(int(scale.get_value() * 1_000_000)))
        if not self.updating and not self.dragging:
            self.command("position", str(int(scale.get_value())))

    def released(self, scale, _event):
        self.dragging = False
        self.command("position", str(int(scale.get_value())))

    def set_volume(self, value):
        if self.streams:
            for stream in self.streams:
                pactl("set-sink-input-volume", str(stream["index"]), f"{value}%")
        elif self.player:
            playerctl(self.player["playerInstance"], "volume", f"{value / 100:.2f}")

    def toggle_mute(self):
        for stream in self.streams:
            pactl("set-sink-input-mute", str(stream["index"]), "toggle")

    def select(self, instance, name):
        """Control this player; the pill shows it too while no other one plays (media.py)."""
        self.selected = instance
        with open(media.PIN_FILE, "w") as f:
            f.write(name)
        self.update()

    # --- state ---

    def update(self):
        found = media.players()
        self.empty.set_visible(not found)
        self.body.set_visible(bool(found))
        if not found:
            self.source.set_label("")
            return
        instances = [p["playerInstance"] for p in found]
        if self.selected not in instances:
            pill = [p for p in found if p["playerName"] == self.pill_player]
            self.selected = (pill or found)[0]["playerInstance"]
        p = self.player = found[instances.index(self.selected)]
        name = p["playerName"]
        media.remember_times(p, self.clocks)

        self.source.set_label(name[:1].upper() + name[1:])
        self.track.set_label(media.NOISE.sub("", p["title"]).strip() or name)
        self.artist.set_label(p["artist"])
        self.album.set_label(p["album"])
        self.artist.set_visible(bool(p["artist"].strip()))
        self.album.set_visible(bool(p["album"].strip()))
        self.cover.set(p["mpris:artUrl"], player_icon(name))
        self.play.get_children()[0].set_label(PAUSE if p["status"] == "Playing" else PLAY)

        length = int(p["mpris:length"]) / 1_000_000 if p["mpris:length"].isdigit() else 0
        position = int(p["position"]) / 1_000_000 if p["position"].isdigit() else 0
        # Without a length (a browser before its first pause, live streams) there is nothing to seek
        self.seek.set_visible(length > 0)
        self.times.set_visible(length > 0)
        self.length.set_label(media.fmt_time(int(length * 1_000_000)))
        if not self.dragging:
            self.updating = True
            self.seek.set_range(0, max(length, 1))
            self.seek.set_value(min(position, length))
            self.updating = False
            self.position.set_label(media.fmt_time(int(position * 1_000_000)))

        # Shuffle and repeat: only for players that answer (Spotify, mpv); browsers do not
        caps_key = (self.selected, p["title"])
        if caps_key != self.caps_key:
            self.caps_key = caps_key
            shuffle, loop = playerctl_all(self.selected, ("shuffle",), ("loop",))
            self.shuffle.set_visible(shuffle is not None)
            self.loop.set_visible(loop is not None)
            for button, on in ((self.shuffle, shuffle == "On"), (self.loop, loop not in (None, "None"))):
                button.get_style_context().add_class("on" if on else "off")
                button.get_style_context().remove_class("off" if on else "on")
            self.loop_state = loop or "None"
            self.loop.get_children()[0].set_label(LOOP.get(self.loop_state, LOOP["None"]))

        self.streams = player_streams(name)
        if self.streams:
            volume = round(sum(volume_of(s) for s in self.streams) / len(self.streams))
            self.volume.set(volume, all(s.get("mute", False) for s in self.streams))
            self.volume.show()
        else:
            mpris = playerctl(self.selected, "volume")
            self.volume.set(round(float(mpris) * 100) if mpris else 0, False)
            self.volume.set_visible(mpris is not None)

        self.update_players(found)

    def update_players(self, found):
        key = tuple((p["playerInstance"], p["status"], p["title"]) for p in found) + (self.selected,)
        if key == self.list_key:
            return
        self.list_key = key
        for child in self.players.get_children():
            child.destroy()
        several = len(found) > 1
        self.players_title.set_visible(several)
        self.players.set_visible(several)
        if not several:
            return
        for p in found:
            button = Gtk.Button(relief=Gtk.ReliefStyle.NONE)
            button.set_can_focus(False)
            button.get_style_context().add_class("device")
            if p["playerInstance"] == self.selected:
                button.get_style_context().add_class("current")
            row = Gtk.Box(spacing=10)
            row.pack_start(label(player_icon(p["playerName"]), "icon", xalign=0.5), False, False, 0)
            name = p["playerName"]
            row.pack_start(label(name[:1].upper() + name[1:]), False, False, 0)
            row.pack_start(label(media.label(p), "sub", ellipsize=True), True, True, 0)
            status = label(PLAY if p["status"] == "Playing" else PAUSE, "icon", xalign=0.5)
            status.get_style_context().add_class("up" if p["status"] == "Playing" else "muted")
            row.pack_end(status, False, False, 0)
            button.add(row)
            button.connect("clicked", lambda _b, i=p["playerInstance"], n=name: self.select(i, n))
            button.show_all()  # one by one: show_all() stops at the managed list box
            self.players.pack_start(button, False, False, 0)


# ---------- tray ----------

DBUSMENU = "com.canonical.dbusmenu"
DOTS, CHECK, CHEVRON = "\U000f01d8", "\U000f012c", "\U000f0142"


def item_icon(item, size=28):
    """The item's icon as a pixbuf: its pixmap, saved as PNG by tray.py, or its icon name from
    the theme."""
    name = item["icon"] or item["icon_name"]
    if not name:
        return None
    if name.startswith("/"):
        try:
            return GdkPixbuf.Pixbuf.new_from_file_at_size(name, size, size)
        except GLib.Error:
            return None
    theme = Gtk.IconTheme.get_default()
    if item["icon_theme_path"]:
        theme.append_search_path(item["icon_theme_path"])
    try:
        return theme.load_icon(name, size, Gtk.IconLookupFlags.FORCE_SIZE)
    except GLib.Error:
        return None


def tray_items(bus):
    """The tray apps as tray.py last saw them; over D-Bus when it has not saved them (slower)."""
    try:
        with open(tray.CACHE_FILE) as f:
            return json.load(f)
    except (OSError, ValueError):
        return [tray.read_item(bus, entry) for entry in tray.entries(bus)]


def app_window(item, clients):
    """The app's window in Hyprland, matched by the first word of the item id or name
    ("vesktop_status_icon_1" -> class "vesktop")."""
    word = re.split(r"[\s_.\-]+", (item["id"] or item["name"]).lower())[0]
    return next((c for c in clients if word and word in c.get("class", "").lower()), None) if word else None


def has_menu(item):
    """Items without a menu say so with no path or "/NO_DBUSMENU"."""
    return item["menu"] not in ("", "/", "/NO_DBUSMENU")


def menu_text(text):
    """Menu labels mark their shortcut key with "_" ("_Quit"); "__" is a real underscore."""
    return re.sub(r"_(_?)", r"\1", text or "")


class TrayCard(Gtk.Box):
    """The tray apps: icon, name and where the app is (its workspace, or the background). A click
    calls the app's own tray action (usually: show the window), a right click or the dots open
    its tray menu inline, a middle click its secondary action."""

    def __init__(self):
        super().__init__(orientation=Gtk.Orientation.VERTICAL)
        self.set_size_request(340, -1)
        self.get_style_context().add_class("audio")
        title = header("Tray", "right click: menu")
        title.set_margin_start(6)
        title.set_margin_end(6)
        self.pack_start(title, False, False, 0)
        self.list = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=2)
        self.pack_start(self.list, False, False, 0)
        self.bus = Gio.bus_get_sync(Gio.BusType.SESSION)
        self.open, self.expanded, self.shown, self.icons = None, set(), None, {}

    def update(self):
        items = tray_items(self.bus)
        clients = run_json("hyprctl", "-j", "clients")
        workspaces = [(window := app_window(item, clients)) and window["workspace"]["name"] for item in items]
        state = (json.dumps(items), tuple(workspaces), self.open, tuple(sorted(self.expanded)))
        if state == self.shown:
            return
        self.shown = state
        for child in self.list.get_children():
            child.destroy()
        if not items:
            self.list.pack_start(label("No app in the tray", "key"), False, False, 6)
        for item, workspace in zip(items, workspaces):
            self.list.pack_start(self.app_row(item, workspace), False, False, 0)
            if item["entry"] == self.open:
                self.list.pack_start(self.menu(item), False, False, 0)
        self.list.show_all()

    def app_row(self, item, workspace):
        entry, status = item["entry"], item["status"]
        button = Gtk.Button(relief=Gtk.ReliefStyle.NONE)
        button.set_can_focus(False)
        button.get_style_context().add_class("device")
        if entry == self.open:
            button.get_style_context().add_class("current")
        row = Gtk.Box(spacing=10)
        key = item["icon"] or item["icon_name"]
        if key not in self.icons:
            self.icons[key] = item_icon(item)
        icon = Gtk.Image.new_from_pixbuf(self.icons[key]) if self.icons[key] else label("", "icon", xalign=0.5)
        row.pack_start(icon, False, False, 0)
        text = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        text.set_valign(Gtk.Align.CENTER)
        text.pack_start(label(item["name"], ellipsize=True), False, False, 0)
        if status == "NeedsAttention":
            where = label("needs attention", "sub attention")
        else:
            where = label(f"window on workspace {workspace}" if workspace else
                          "idle" if status == "Passive" else "in the background", "sub")
        text.pack_start(where, False, False, 0)
        row.pack_start(text, True, True, 0)
        if has_menu(item):
            row.pack_end(control(DOTS, lambda: self.toggle(entry), css="mute"), False, False, 0)
        button.add(row)
        button.connect("button-release-event", lambda _b, e: self.clicked(item, e.button))
        return button

    def clicked(self, item, button):
        if button == 3 or (button == 1 and item["item_is_menu"]):
            if has_menu(item):
                self.toggle(item["entry"])
            return True
        service, path = tray.split_entry(item["entry"])
        method = "SecondaryActivate" if button == 2 else "Activate"
        tray.call(self.bus, service, path, tray.ITEM, method, GLib.Variant("(ii)", (0, 0)))
        Gtk.main_quit()
        return True

    def toggle(self, entry):
        self.open = None if self.open == entry else entry
        self.expanded.clear()
        self.update()

    def menu(self, item):
        """The app's tray menu (com.canonical.dbusmenu), read when it opens."""
        service, menu_path = tray.split_entry(item["entry"])[0], item["menu"]
        tray.call(self.bus, service, menu_path, DBUSMENU, "AboutToShow", GLib.Variant("(i)", (0,)))
        result = tray.call(self.bus, service, menu_path, DBUSMENU, "GetLayout", GLib.Variant("(iias)", (0, -1, [])))
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        box.get_style_context().add_class("tray-menu")
        if result:
            self.fill_menu(box, service, menu_path, result.unpack()[1])
        return box

    def fill_menu(self, box, service, menu_path, node):
        for item_id, props, children in node[2]:
            if not props.get("visible", True):
                continue
            if props.get("type") == "separator":
                box.pack_start(Gtk.Separator(), False, False, 0)
                continue
            button = Gtk.Button(relief=Gtk.ReliefStyle.NONE)
            button.set_can_focus(False)
            button.get_style_context().add_class("entry")
            button.set_sensitive(props.get("enabled", True))
            row = Gtk.Box(spacing=8)
            toggle = props.get("toggle-type")
            if toggle:
                mark = label(CHECK if props.get("toggle-state") == 1 else "", "icon", xalign=0.5)
                row.pack_start(mark, False, False, 0)
            row.pack_start(label(menu_text(props.get("label"))), True, True, 0)
            if children:
                row.pack_end(label(CHEVRON, "icon sub", xalign=0.5), False, False, 0)
            button.add(row)
            if children:
                button.connect("clicked", lambda _b, i=item_id: self.expand(i))
            else:
                button.connect("clicked", lambda _b, i=item_id: self.activate(service, menu_path, i))
            box.pack_start(button, False, False, 0)
            if children and item_id in self.expanded:
                sub = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
                sub.get_style_context().add_class("tray-menu")
                self.fill_menu(sub, service, menu_path, (item_id, props, children))
                box.pack_start(sub, False, False, 0)

    def expand(self, item_id):
        self.expanded ^= {item_id}
        self.update()

    def activate(self, service, menu_path, item_id):
        tray.call(self.bus, service, menu_path, DBUSMENU, "Event",
                  GLib.Variant("(isvu)", (item_id, "clicked", GLib.Variant("i", 0), int(time.time()))))
        Gtk.main_quit()


# ---------- window ----------

def main():
    kind = sys.argv[1] if len(sys.argv) > 1 else ""
    if kind not in KINDS:
        sys.exit(f"usage: {os.path.basename(sys.argv[0])} {'|'.join(KINDS)}")
    # One popup at a time: a second click on the same pill closes it, another pill swaps it
    if popup.claim(kind):
        sys.exit(0)

    signal.signal(signal.SIGINT, signal.SIG_DFL)
    signal.signal(signal.SIGTERM, signal.SIG_DFL)
    css = Gtk.CssProvider()
    css.load_from_data(CSS)
    Gtk.StyleContext.add_provider_for_screen(Gdk.Screen.get_default(), css, Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION)

    card = {"cpu": CpuCard, "ram": RamCard, "gpu": GpuCard, "net": NetCard, "audio": AudioCard,
            "vpn": VpnCard, "media": MediaCard, "tray": TrayCard}[kind]()
    card.get_style_context().add_class("panel-card")
    if kind not in ("audio", "vpn", "media", "tray"):
        card.set_size_request(330, -1)
    elif kind == "vpn":
        card.set_size_request(300, -1)
    card.update()

    popup.run(card, f"Waybar {kind}", tick=card.update)


if __name__ == "__main__":
    main()
