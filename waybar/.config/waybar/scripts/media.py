#!/usr/bin/python3
"""Waybar media module: what is playing right now, from any MPRIS player (playerctl).

Prints one JSON line per second for a "custom/media" module (return-type json):
player icon, "Title · Artist" and, if the player reports it, "1:23 / 3:45".
The cover art is copied to $XDG_RUNTIME_DIR/waybar-cover.png for the "image#cover" module,
which is told to reload with SIGRTMIN+8. Nothing playing gives empty text, so Waybar hides it.

Browsers (Firefox, Chrome) often report no track length for web videos; then only the title
is shown instead of a time stuck at 00:00.
"""
import html
import json
import os
import re
import shutil
import signal
import subprocess
import sys
import time
import urllib.parse
import urllib.request

import gi

gi.require_version("GdkPixbuf", "2.0")
from gi.repository import GdkPixbuf, GLib  # noqa: E402

MAX_LEN = 48
COVER_SIGNAL = 8
COVER = os.path.join(os.environ.get("XDG_RUNTIME_DIR", "/tmp"), "waybar-cover.png")
FIELDS = ["status", "playerName", "title", "artist", "album", "position", "mpris:length", "mpris:artUrl"]
SEP = "\x1f"

PLAYER_ICONS = {
    "firefox": "\U000f0239",   # nf-md-firefox
    "chromium": "",      # nf-fa-chrome
    "chrome": "",
    "spotify": "",       # nf-fa-spotify
    "vlc": "\U000f057c",       # nf-md-vlc
    "mpv": "",           # nf-fa-play_circle
}
DEFAULT_ICON = "\U000f075a"    # nf-md-music_note
PAUSED_ICON = ""         # nf-fa-pause


def players():
    """All players with their metadata, the playing ones first."""
    fmt = SEP.join("{{%s}}" % f for f in FIELDS)
    try:
        out = subprocess.run(
            ["playerctl", "--all-players", "metadata", "--format", fmt],
            capture_output=True, text=True, timeout=2,
        ).stdout
    except (OSError, subprocess.TimeoutExpired):
        return []
    result = []
    for line in out.splitlines():
        values = line.split(SEP)
        if len(values) == len(FIELDS):
            result.append(dict(zip(FIELDS, values)))
    return sorted(result, key=lambda p: p["status"] != "Playing")


def fmt_time(microseconds):
    seconds = int(microseconds) // 1_000_000
    hours, rest = divmod(seconds, 3600)
    return f"{hours}:{rest // 60:02}:{rest % 60:02}" if hours else f"{rest // 60}:{rest % 60:02}"


def shorten(text, limit):
    return text if len(text) <= limit else text[: limit - 1].rstrip() + "…"


# Noise in web video titles: "(Official Video)", "[Visualiser]", "(Lyrics)", ...
NOISE = re.compile(
    r"\s*[\(\[][^\)\]]*\b(official|video|audio|lyrics?|visuali[sz]er|hd|4k|hq|mv)\b[^\)\]]*[\)\]]",
    re.IGNORECASE)


def label(p):
    title, artist = NOISE.sub("", p["title"]).strip(), p["artist"].strip()
    # Web videos often repeat the artist in the title ("Artist - Song (Live)")
    if artist and artist.replace(" ", "").lower() not in title.replace(" ", "").lower():
        return f"{title} · {artist}"
    return title or artist


def progress(p):
    length = p["mpris:length"]
    if not length.isdigit() or int(length) <= 0:
        return ""
    position = p["position"] if p["position"].isdigit() else "0"
    return f"{fmt_time(position)} / {fmt_time(length)}"


def round_cover(path, size=64, radius=14):
    """Crop the cover to a centered square (video thumbnails are wide) with rounded corners."""
    pb = GdkPixbuf.Pixbuf.new_from_file(path)
    side = min(pb.get_width(), pb.get_height())
    pb = pb.new_subpixbuf((pb.get_width() - side) // 2, (pb.get_height() - side) // 2, side, side)
    pb = pb.scale_simple(size, size, GdkPixbuf.InterpType.BILINEAR).add_alpha(False, 0, 0, 0)
    stride, pixels = pb.get_rowstride(), bytearray(pb.get_pixels())
    for y in range(size):
        for x in range(size):
            # distance from the nearest corner circle center; outside it is transparent
            dx = max(radius - x, x - (size - 1 - radius), 0)
            dy = max(radius - y, y - (size - 1 - radius), 0)
            if dx * dx + dy * dy > radius * radius:
                pixels[y * stride + x * 4 + 3] = 0
    GdkPixbuf.Pixbuf.new_from_bytes(
        GLib.Bytes.new(bytes(pixels)), GdkPixbuf.Colorspace.RGB, True, 8, size, size, stride,
    ).savev(path, "png", [], [])


def update_cover(art_url, last):
    """Copy the cover to COVER and signal Waybar when it changed. Returns the new art URL."""
    if art_url == last:
        return last
    try:
        if art_url.startswith("file://"):
            shutil.copyfile(urllib.parse.unquote(art_url[7:]), COVER + ".tmp")
        elif art_url.startswith(("http://", "https://")):
            with urllib.request.urlopen(art_url, timeout=5) as r, open(COVER + ".tmp", "wb") as f:
                f.write(r.read())
        else:
            raise OSError("no cover")
        round_cover(COVER + ".tmp")
        os.replace(COVER + ".tmp", COVER)
    except (OSError, GLib.Error):
        try:
            os.remove(COVER)
        except FileNotFoundError:
            pass
    subprocess.run(["pkill", f"-RTMIN+{COVER_SIGNAL}", "-x", "waybar"], check=False)
    return art_url


def main():
    signal.signal(signal.SIGPIPE, signal.SIG_DFL)
    last_art = None
    while True:
        found = [p for p in players() if p["status"] in ("Playing", "Paused")]
        if not found:
            out = {"text": "", "class": "stopped"}
            last_art = update_cover("", last_art)
        else:
            p = found[0]
            name = p["playerName"].lower()
            icon = PAUSED_ICON if p["status"] == "Paused" else next(
                (i for key, i in PLAYER_ICONS.items() if key in name), DEFAULT_ICON)
            text = f"{icon}  {html.escape(shorten(label(p), MAX_LEN))}"
            time_text = progress(p)
            if time_text:
                text += f"  <span alpha='60%'>{time_text}</span>"
            tooltip = "\n".join(html.escape(x) for x in (
                p["title"], p["artist"], p["album"]) if x.strip()) + f"\n<i>{html.escape(p['playerName'])}</i>"
            out = {"text": text, "tooltip": tooltip, "class": p["status"].lower(), "alt": name}
            last_art = update_cover(p["mpris:artUrl"], last_art)
        print(json.dumps(out), flush=True)
        time.sleep(1)


if __name__ == "__main__":
    sys.exit(main())
