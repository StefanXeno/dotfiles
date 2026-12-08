#!/usr/bin/env bash
# WireGuard tunnels from NetworkManager, for Waybar and the keyboard:
#
#   vpn.sh status   Waybar module (runs on): only the icon, green while a tunnel is up (its name
#                   in the tooltip), dim while none is; a notification when a tunnel goes up or
#                   down, also on its own
#   vpn.sh toggle   right click: with one tunnel switch it on/off, with several open the menu
#                   (a left click opens the tunnel list, scripts/panel.py vpn)
#   vpn.sh menu     right click / Super + A, then v: pick a tunnel in walker to switch it
#
# nmcli needs no sudo: NetworkManager lets the logged-in user control connections.
set -uo pipefail

ICON="󰖂"
RUNTIME="${XDG_RUNTIME_DIR:-/tmp}"

# nmcli -t escapes ":" and "\" in values with a backslash: TYPE first, so the name is the rest of
# the line after the first ":", then unescaped
wireguard_names() { awk '/^wireguard:/ { sub(/^wireguard:/, ""); print }' | sed -E 's/\\(.)/\1/g'; }
tunnels() { nmcli -t -f TYPE,NAME connection show | wireguard_names; }
active() { nmcli -t -f TYPE,NAME connection show --active | wireguard_names; }

# Waybar line; jq escapes tunnel names with quotes or backslashes
module() { jq -cn --arg text "$ICON" --arg tooltip "$1" --arg class "$2" '{$text, $tooltip, $class}'; }

switch() {
    local name="$1"
    if active | grep -qxF "$name"; then
        nmcli connection down "$name" >/dev/null
    else
        nmcli connection up "$name" >/dev/null || notify-send -a VPN -u critical "VPN" "Could not connect $name"
    fi
}

cmd_status() {
    local up last lock_fd
    # Waybar runs this once per bar: only the instance holding the lock sends notifications
    exec {lock_fd}>"$RUNTIME/waybar-vpn.lock"
    # No notification for the state at start (Waybar restart), only for changes
    last="$(active | paste -sd ' ')"
    while true; do
        up="$(active | paste -sd ' ')"
        if [[ -n "$up" ]]; then
            module "VPN connected: $up"$'\n'"Click: tunnels, right click: off" up
        else
            module "VPN off"$'\n'"Click: tunnels, right click: on" down
        fi
        if [[ "$up" != "$last" ]] && flock -n "$lock_fd"; then
            if [[ -n "$up" ]]; then
                notify-send -a VPN "VPN connected" "$up"
            elif [[ -n "$last" ]]; then
                notify-send -a VPN "VPN disconnected" "$last"
            fi
        fi
        last="$up"
        sleep 2
    done
}

cmd_menu() {
    local list name line
    list="$(tunnels)"
    [[ -n "$list" ]] || { notify-send -a VPN "VPN" "No WireGuard connection in NetworkManager"; exit 0; }
    line="$(while read -r name; do
        if active | grep -qxF "$name"; then echo "● $name (connected)"; else echo "○ $name"; fi
    done <<<"$list" | walker --dmenu --placeholder "VPN: switch a tunnel")" || exit 0
    name="${line#? }"
    name="${name% (connected)}"
    [[ -n "$name" ]] && switch "$name"
}

cmd_toggle() {
    local list
    list="$(tunnels)"
    if [[ "$(wc -l <<<"$list")" -eq 1 && -n "$list" ]]; then
        switch "$list"
    else
        cmd_menu
    fi
}

case "${1:-}" in
    status) cmd_status ;;
    toggle) cmd_toggle ;;
    menu) cmd_menu ;;
    *)
        echo "usage: vpn.sh status|toggle|menu" >&2
        exit 2
        ;;
esac
