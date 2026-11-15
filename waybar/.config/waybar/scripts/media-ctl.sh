#!/usr/bin/env bash
# Click actions of the media pill: send a playerctl command (play-pause, next, ...) to the player
# the pill shows (written by media.py), not to whichever player playerctl would pick.
player="$(cat "${XDG_RUNTIME_DIR:-/tmp}/waybar-media-player" 2>/dev/null)"
exec playerctl ${player:+--player "$player"} "$@"
