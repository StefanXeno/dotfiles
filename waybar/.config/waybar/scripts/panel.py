#!/usr/bin/python3
"""Detail popups for the Waybar pills: "cpu", "ram", "gpu" and "net" show a card with more
numbers, "audio" a mixer (output device, master volume, one slider per app, microphone), "vpn" the
WireGuard tunnels to switch.

    panel.py cpu|ram|gpu|net|audio|vpn

A click on a pill opens its card, a second click on the same pill closes it; a click on another
pill swaps the card. Escape or a click outside closes it too (popup.py); moving the mouse away
does not. The card reads its data once a
second, only while it is open. Like calendar.py it is a plain GTK window, so it gets the Dracula
GTK theme; Hyprland floats it under the cursor (window rule for "waybar-panel" in windowrules.lua).
Colors, fonts and radii follow docs/design.md.
"""
import glob
import json
import math
import os
import signal
import subprocess
import sys
import time

import gi

gi.require_version("Gtk", "3.0")
gi.require_version("Gdk", "3.0")
gi.require_version("Pango", "1.0")
from gi.repository import Gdk, GLib, Gtk, Pango  # noqa: E402

import popup  # noqa: E402  (scripts/popup.py: one popup at a time, closes on a click outside)

KINDS = ("cpu", "ram", "gpu", "net", "audio", "vpn")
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
    button.device, button.mute, button.tunnel {
        min-height: 0; min-width: 0; padding: 6px; border: none; border-radius: 6px;
        background: none; box-shadow: none; outline: none;
    }
    /* pressed looks like hover: the theme's pressed style moved the icon off center */
    button.device:hover, button.device:active, button.mute:hover, button.mute:active,
    button.tunnel:hover, button.tunnel:active {
        background: #44475a; border: none; box-shadow: none; outline: none; padding: 6px;
    }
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
            "vpn": VpnCard}[kind]()
    card.get_style_context().add_class("panel-card")
    if kind not in ("audio", "vpn"):
        card.set_size_request(330, -1)
    elif kind == "vpn":
        card.set_size_request(300, -1)
    card.update()

    popup.run(card, f"Waybar {kind}", tick=card.update)


if __name__ == "__main__":
    main()
