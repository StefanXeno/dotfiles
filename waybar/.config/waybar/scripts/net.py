#!/usr/bin/python3
"""Waybar network modules (group/network in looks/prism.jsonc):

    net.py        custom/network: upload above download in Mbit/s, in small type so both fit the
                  bar's height; one JSON line every 2 s
    net.py icon   custom/network-icon: the link icon next to it (ethernet, Wi-Fi or offline)

Replaces Waybar's built-in network module: that one prints each rate in bytes as one token
("2.8kB/s"), so the unit could neither be dimmed like in the other pills (docs/design.md) nor
shared by both values.
Counts the physical interfaces that are up, like the network card (scripts/panel.py): a VPN
tunnel's traffic also passes one of them, so it is not counted twice.
"""
import glob
import json
import os
import sys
import time

INTERVAL = 2
UNIT = "<span alpha='60%' weight='normal'>{}</span>"  # dim units, as in modules.jsonc
STACK = "<span size='7.5pt' line_height='0.9'>{}</span>"  # two lines in the 30px segment
DOWN = "<span color='#8be9fd'>\U000f0045</span>"  # cyan arrow down
UP = "<span color='#ff79c6'>\U000f005d</span>"  # pink arrow up


def sample():
    """{interface: (rx, tx)}: bytes since boot of the physical interfaces that are up"""
    devices = {}
    for dev in glob.glob("/sys/class/net/*"):
        try:
            if not os.path.exists(dev + "/device") or open(dev + "/operstate").read().strip() != "up":
                continue
            rx = int(open(dev + "/statistics/rx_bytes").read())
            tx = int(open(dev + "/statistics/tx_bytes").read())
        except (OSError, ValueError):
            continue
        devices[os.path.basename(dev)] = (rx, tx)
    return devices


def mbit(value):
    """Bytes per second as Mbit/s, at most three digits so the bar barely moves: 0.4, 7.3, 24, 940"""
    value = value * 8 / 1_000_000
    if value < 0.05:
        return "0"
    return f"{value:.1f}" if value < 10 else f"{value:.0f}"


def icon():
    """Link icon: Wi-Fi when a wireless interface is up, else ethernet; offline when none is"""
    up = sample()
    if not up:
        glyph, cls, tip = "\U000f0319", "disconnected", "No network connection"
    elif any(os.path.exists(f"/sys/class/net/{d}/wireless") for d in up):
        glyph, cls, tip = "\uf1eb", "connected", "Wi-Fi: " + ", ".join(sorted(up))
    else:
        glyph, cls, tip = "\U000f0200", "connected", "Ethernet: " + ", ".join(sorted(up))
    print(json.dumps({"text": glyph, "class": cls, "tooltip": tip + "\nClick for details"}), flush=True)


def main():
    last, last_time = sample(), time.monotonic()
    while True:
        time.sleep(INTERVAL)
        now, now_time = sample(), time.monotonic()
        if not now:
            out = {"text": "\U000f0319 offline", "class": "disconnected", "tooltip": "No network connection"}
        else:
            seconds = max(now_time - last_time, 0.001)
            # Only interfaces up in both samples: one that just came up has no rate yet
            down = sum(rx - last[d][0] for d, (rx, _) in now.items() if d in last) / seconds
            up = sum(tx - last[d][1] for d, (_, tx) in now.items() if d in last) / seconds
            down, up = max(down, 0), max(up, 0)
            # Upload above download, numbers right-aligned to three places (Monaspace digits and
            # spaces are equally wide), so both lines keep their width
            lines = (f"{arrow}{value:>3} {UNIT.format('Mbit/s')}" for arrow, value in ((UP, mbit(up)), (DOWN, mbit(down))))
            out = {
                "text": STACK.format("\n".join(lines)),
                "class": "connected",
                "tooltip": f"{', '.join(sorted(now))}\nDown {mbit(down)} Mbit/s, up {mbit(up)} Mbit/s\nClick for details",
            }
        print(json.dumps(out), flush=True)
        last, last_time = now, now_time


if __name__ == "__main__":
    if sys.argv[1:] == ["icon"]:
        icon()
    else:
        main()
