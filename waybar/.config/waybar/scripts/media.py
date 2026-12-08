#!/usr/bin/python3
"""Waybar media module: what is playing right now, from any MPRIS player (playerctl).

Prints a JSON line every half second for a "custom/media" module (return-type json):
player icon, "Title · Artist" and, if the player reports it, "1:23 / 3:45".
The cover art is copied to $XDG_RUNTIME_DIR/waybar-cover.png for the "image#cover" module,
which is told to reload with SIGRTMIN+8. Nothing playing gives empty text, so Waybar hides it.
The shown player is written to $XDG_RUNTIME_DIR/waybar-media-player for the click actions and the
media card (panel.py media), its title to $XDG_RUNTIME_DIR/waybar-media-title for the window title
module (window.py). A playing player comes first; among players of the same status, the one picked
last in the media card ($XDG_RUNTIME_DIR/waybar-media-pinned).

Browsers (Firefox, Chrome) report the length of a web video only after a play/pause, so the
script does a short pause + play when a new track starts (see nudge_for_length). Players that still
report no length get only the title instead of a time stuck at 00:00. Firefox also drops length
and position again later (YouTube): once a track had real values, the script keeps its clock
(see remember_times) and shares it with the media card ($XDG_RUNTIME_DIR/waybar-media-clock.json).
"""
import contextlib
import fcntl
import hashlib
import html
import json
import os
import re
import shutil
import signal
import subprocess
import sys
import threading
import time
import urllib.parse
import urllib.request

import gi

gi.require_version("GdkPixbuf", "2.0")
from gi.repository import GdkPixbuf, GLib  # noqa: E402

MAX_LEN = 40
COVER_SIGNAL = 8
RUNTIME = os.environ.get("XDG_RUNTIME_DIR", "/tmp")
COVER = os.path.join(RUNTIME, "waybar-cover.png")
CACHE = os.path.join(RUNTIME, "waybar-covers")
PLAYER_FILE = os.path.join(RUNTIME, "waybar-media-player")
PIN_FILE = os.path.join(RUNTIME, "waybar-media-pinned")
# Raw title of the shown track, so the window title module (window.py) can leave out a title
# that only repeats it
TITLE_FILE = os.path.join(RUNTIME, "waybar-media-title")
CLOCK_FILE = os.path.join(RUNTIME, "waybar-media-clock.json")  # the shown track's clock, for the card
# Larger square copy of the current cover for the lock screen (hypr/.config/hypr/hyprlock.conf),
# kept up to date so hyprlock shows it at once instead of after its first reload
LOCK_COVER = os.path.expanduser("~/.cache/hyprlock/cover.png")
FIELDS = ["status", "playerName", "title", "artist", "album", "position", "mpris:length", "mpris:artUrl",
          "playerInstance"]
SEP = "\x1f"

PLAYER_ICONS = {
    "firefox": "\U000f0239",   # nf-md-firefox
    "chromium": "",      # nf-fa-chrome
    "chrome": "",
    "spotify": "",       # nf-fa-spotify
    "vlc": "\U000f057c",       # nf-md-vlc
    "mpv": "",           # nf-fa-play_circle
}
BROWSERS = ("firefox", "chrom")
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


# Seconds after a new track starts playing at which to nudge while its length is still missing.
# The first tries come quick; YouTube's autoplay often still loads the video (or shows an ad) then,
# and the nudge only helps once the video plays, so later tries follow at growing gaps.
NUDGE_AT = (1.0, 3.5, 6.0, 10.0, 15.0, 25.0, 40.0, 60.0)


def remember_times(p, known):
    """Firefox keeps the length and position of a YouTube video only for moments: after a nudge
    it reported them for a second, then dropped the length and reset the position to 0 (also in
    the middle of a track). Once a track had real values, keep its clock here: count on while it
    plays, hold while paused, and resync whenever the player reports real values again.
    known maps (player, title) -> [position in us, length in us, time of position, status]."""
    key = (p["playerName"], p["title"])
    now = time.monotonic()
    if p["mpris:length"].isdigit() and int(p["mpris:length"]) > 0 and p["position"].isdigit():
        known[key] = [int(p["position"]), int(p["mpris:length"]), now, p["status"]]
        return
    clock = known.get(key)
    if clock is None:
        return
    position, length, since, status = clock
    if status == "Playing":
        position = min(position + int((now - since) * 1_000_000), length)
    known[key] = [position, length, now, p["status"]]
    p["position"], p["mpris:length"] = str(position), str(length)


def load_clock():
    """The shown track's clock as remember_times keeps it, from CLOCK_FILE (time.monotonic is the
    same in every process); empty without one."""
    try:
        with open(CLOCK_FILE) as f:
            player, title, clock = json.load(f)
        return {(player, title): clock}
    except (OSError, ValueError):
        return {}


def nudge_for_length(p, nudges):
    """Browsers report the length of a web video only after a play/pause: do a short pause +
    play (a 0.1 s gap) at the NUDGE_AT times while the length is still missing, so the time shows
    without a click. nudges maps track -> (first seen, tries)."""
    if p["status"] != "Playing" or progress(p):
        return
    if not any(b in p["playerName"].lower() for b in BROWSERS):
        return
    key = (p["playerName"], p["title"])
    now = time.monotonic()
    seen, tries = nudges.setdefault(key, (now, 0))
    if tries >= len(NUDGE_AT) or now - seen < NUDGE_AT[tries]:
        return
    # A late start (a poll missed) counts as one try, not as a burst of them
    nudges[key] = (seen, sum(1 for at in NUDGE_AT if at <= now - seen))
    player = ["playerctl", "--player", p["playerName"]]
    subprocess.run(player + ["pause"], check=False)
    time.sleep(0.1)
    subprocess.run(player + ["play"], check=False)


def square_cover(src, dst, size=256):
    """Centered square crop of the cover as PNG (hyprlock rounds the corners itself)."""
    pb = GdkPixbuf.Pixbuf.new_from_file(src)
    side = min(pb.get_width(), pb.get_height())
    pb = pb.new_subpixbuf((pb.get_width() - side) // 2, (pb.get_height() - side) // 2, side, side)
    pb.scale_simple(size, size, GdkPixbuf.InterpType.BILINEAR).savev(dst, "png", [], [])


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


class Covers:
    """Shows the cover of the current track in COVER without blocking the text: a new cover is
    fetched and rounded in a background thread into a cache, the old one stays until it is ready.
    Covers seen before (switching players, repeated tracks) come from the cache at once."""

    def __init__(self):
        self.shown = None
        self.wanted = None
        self.pending = set()
        self.lock = threading.Lock()
        os.makedirs(CACHE, exist_ok=True)
        os.makedirs(os.path.dirname(LOCK_COVER), exist_ok=True)

    def cached(self, url):
        return os.path.join(CACHE, hashlib.sha1(url.encode()).hexdigest() + ".png")

    def install(self, path):
        """Put a cover in place (path None removes it), with its lock screen copy, and tell
        Waybar to reload the image."""
        for src, dst in ((path, COVER), (path and path[:-4] + "-lock.png", LOCK_COVER)):
            if src and os.path.exists(src):
                shutil.copyfile(src, dst + ".tmp")
                os.replace(dst + ".tmp", dst)
            else:
                with contextlib.suppress(FileNotFoundError):
                    os.remove(dst)
        subprocess.run(["pkill", f"-RTMIN+{COVER_SIGNAL}", "-x", "waybar"], check=False)

    def fetch(self, url):
        tmp = self.cached(url) + f".{threading.get_ident()}.tmp"
        try:
            if url.startswith("file://"):
                shutil.copyfile(urllib.parse.unquote(url[7:]), tmp)
            else:
                with urllib.request.urlopen(url, timeout=5) as r, open(tmp, "wb") as f:
                    f.write(r.read())
            square_cover(tmp, self.cached(url)[:-4] + "-lock.png")
            round_cover(tmp)
            os.replace(tmp, self.cached(url))
        except (OSError, GLib.Error):
            # Browsers write the cover file a moment after the track changes: the next
            # show() call tries again
            with contextlib.suppress(FileNotFoundError):
                os.remove(tmp)
        with self.lock:
            self.pending.discard(url)
            if self.wanted == url and os.path.exists(self.cached(url)):
                self.install(self.cached(url))
                self.shown = url

    def show(self, url):
        """Show the cover of url ("" = none)."""
        with self.lock:
            self.wanted = url
            if url == self.shown:
                return
            if not url.startswith(("file://", "http://", "https://")):
                self.install(None)
                self.shown = url
            elif os.path.exists(self.cached(url)):
                self.install(self.cached(url))
                self.shown = url
            elif url not in self.pending:
                self.pending.add(url)
                threading.Thread(target=self.fetch, args=(url,), daemon=True).start()

    def visible(self):
        return bool(self.shown) and os.path.exists(COVER)


class Leader:
    """Waybar runs this script once per bar (monitor). Only the instance holding the lock fetches
    covers, nudges browsers and records the player; the others only print the text, so two
    instances never race over the cover files or nudge the same track twice. When the leader
    exits (Waybar restart), another instance takes the lock over."""

    def __init__(self):
        self.file = open(os.path.join(RUNTIME, "waybar-media.lock"), "w")
        self.held = False

    def check(self):
        if not self.held:
            try:
                fcntl.flock(self.file, fcntl.LOCK_EX | fcntl.LOCK_NB)
                self.held = True
            except BlockingIOError:
                pass
        return self.held


def main():
    signal.signal(signal.SIGPIPE, signal.SIG_DFL)
    covers = Covers()
    leader = Leader()
    nudges = {}
    known_times = {}
    shown_title = None
    while True:
        lead = leader.check()
        try:
            with open(PIN_FILE) as f:
                pinned = f.read().strip()
        except OSError:
            pinned = ""
        found = sorted((p for p in players() if p["status"] in ("Playing", "Paused")),
                       key=lambda p: (p["status"] != "Playing", p["playerName"] != pinned))
        if not found:
            out = {"text": "", "class": "stopped"}
            if lead:
                covers.show("")
        else:
            p = found[0]
            remember_times(p, known_times)
            if lead:
                # The media card picks the clock up, so it shows the time Firefox dropped too
                clock = known_times.get((p["playerName"], p["title"]))
                with open(CLOCK_FILE + ".tmp", "w") as f:
                    json.dump([p["playerName"], p["title"], clock], f)
                os.replace(CLOCK_FILE + ".tmp", CLOCK_FILE)
                # The click actions (play/pause, next, ...) act on the player shown here
                with open(PLAYER_FILE, "w") as f:
                    f.write(p["playerName"])
                nudge_for_length(p, nudges)
                covers.show(p["mpris:artUrl"])
            name = p["playerName"].lower()
            icon = PAUSED_ICON if p["status"] == "Paused" else next(
                (i for key, i in PLAYER_ICONS.items() if key in name), DEFAULT_ICON)
            text = f"{icon}  {html.escape(shorten(label(p), MAX_LEN))}"
            time_text = progress(p)
            if time_text:
                text += f"  <span alpha='60%'>{time_text}</span>"
            tooltip = "\n".join(html.escape(x) for x in (
                p["title"], p["artist"], p["album"]) if x.strip()) + f"\n<i>{html.escape(p['playerName'])}</i>"
            # "nocover": no image next to the text, so the CSS rounds both ends of the pill
            has_cover = covers.visible() if lead else os.path.exists(COVER)
            classes = [p["status"].lower()] + ([] if has_cover else ["nocover"])
            out = {"text": text, "tooltip": tooltip, "class": classes, "alt": name}
        title = found[0]["title"] if found else ""
        if lead and title != shown_title:
            with open(TITLE_FILE, "w") as f:
                f.write(title)
            shown_title = title
        print(json.dumps(out), flush=True)
        time.sleep(0.5)

if __name__ == "__main__":
    sys.exit(main())
