#!/usr/bin/python3
"""Waybar window title module: the title of the focused window on this bar's monitor.

Prints a JSON line for a "custom/window" module whenever the title changes. The title is left
out while it repeats what the media module already shows (a browser playing a video has the
video title as window title), so the bar does not show the same text twice. media.py writes the
playing title to $XDG_RUNTIME_DIR/waybar-media-title.

The bar's own popups (calendar, detail cards, key overview) are windows too, but never the title:
while one is open the bar keeps the window before it, so the left side does not jump.

Hyprland's event socket tells when windows, titles or workspaces change; the media title is
checked every second. Waybar runs this once per bar and sets WAYBAR_OUTPUT_NAME to its monitor.
"""
import json
import os
import re
import select
import signal
import socket
import sys

RUNTIME = os.environ.get("XDG_RUNTIME_DIR", "/tmp")
HYPR = os.path.join(RUNTIME, "hypr", os.environ.get("HYPRLAND_INSTANCE_SIGNATURE", ""))
MEDIA_TITLE = os.path.join(RUNTIME, "waybar-media-title")
OUTPUT = os.environ.get("WAYBAR_OUTPUT_NAME", "")
POPUPS = ("waybar-calendar", "waybar-panel", "waybar-keys")  # scripts/popup.py, windowrules.lua
EVENTS = (b"activewindow", b"windowtitle", b"workspace", b"focusedmon", b"openwindow",
          b"closewindow", b"movewindow", b"moveworkspace")


def request(cmd):
    """One JSON request on Hyprland's command socket (what hyprctl -j does, without a process)."""
    with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as s:
        s.connect(os.path.join(HYPR, ".socket.sock"))
        s.sendall(b"j/" + cmd.encode())
        data = b""
        while chunk := s.recv(65536):
            data += chunk
    return json.loads(data)


def normalize(text):
    return re.sub(r"\W+", "", text).lower()


def title():
    """Title of the last focused window on the active workspace of this bar's monitor, popups left
    out."""
    monitors = request("monitors")
    monitor = next((m for m in monitors if m["name"] == OUTPUT), None)
    if monitor is None:
        monitor = next((m for m in monitors if m["focused"]), None)
    if monitor is None:
        return ""
    # By name: named workspaces have no id in activeWorkspace (Hyprland 0.57). The lowest focus
    # history id is the window focused last.
    windows = [c for c in request("clients")
               if c["workspace"]["name"] == monitor["activeWorkspace"]["name"] and c["class"] not in POPUPS]
    if not windows:
        return ""
    return min(windows, key=lambda c: c["focusHistoryID"])["title"]


def media_title():
    try:
        with open(MEDIA_TITLE) as f:
            return f.read().strip()
    except OSError:
        return ""


def main():
    signal.signal(signal.SIGPIPE, signal.SIG_DFL)
    events = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
    events.connect(os.path.join(HYPR, ".socket2.sock"))
    last = None
    buffer = b""
    while True:
        text = title()
        media = normalize(media_title())
        if media and media in normalize(text):
            text = ""
        if text != last:
            print(json.dumps({"text": text, "tooltip": text}), flush=True)
            last = text
        # Wait for a relevant event, or a second for the media title to change
        while select.select([events], [], [], 1.0)[0]:
            chunk = events.recv(65536)
            if not chunk:
                return 1
            buffer += chunk
            *lines, buffer = buffer.split(b"\n")
            if any(line.startswith(EVENTS) for line in lines):
                break


if __name__ == "__main__":
    sys.exit(main())
