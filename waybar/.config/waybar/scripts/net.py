#!/usr/bin/python3
"""Waybar network module (custom/network): download and upload per second, one JSON line every 2 s.

Replaces Waybar's built-in network module because that one prints a rate as one token
("2.8kB/s"), so the unit could not be dimmed like the units of the other pills (docs/design.md).
Counts the physical interfaces that are up, like the network card (scripts/panel.py): a VPN
tunnel's traffic also passes one of them, so it is not counted twice.
"""
import glob
import json
import os
import time

INTERVAL = 2
UNIT = "<span alpha='60%' weight='normal'>{}</span>"  # dim units, as in modules.jsonc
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


def rate(value, markup=True):
    """Bytes per second with decimal prefixes like Waybar's own module: 2.8kB/s"""
    for prefix in ("", "k", "M", "G"):
        if value < 1000 or prefix == "G":
            break
        value /= 1000
    number = f"{value:.0f}" if prefix == "" else f"{value:.1f}"
    unit = f"{prefix}B/s"
    return number + (UNIT.format(unit) if markup else unit)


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
            out = {
                "text": f"{DOWN}{rate(down)} {UP}{rate(up)}",
                "class": "connected",
                "tooltip": f"{', '.join(sorted(now))}\nDown {rate(down, False)}, up {rate(up, False)}\nClick for details",
            }
        print(json.dumps(out), flush=True)
        last, last_time = now, now_time


if __name__ == "__main__":
    main()
