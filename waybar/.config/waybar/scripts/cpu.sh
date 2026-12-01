#!/usr/bin/env bash
# Waybar CPU module: the load ("19%"), and the temperature in front only from 85 °C on, when it
# matters ("87°C 19%", class "critical"). Both numbers always in the tooltip.
# Temperature from AMD's k10temp ("Tctl"): the hwmon number changes between boots, the PCI path
# does not. Load is measured over half a second from /proc/stat. Units in pango markup, dimmed like
# in the other pills (docs/design.md).
set -uo pipefail

read_stat() { awk '/^cpu / { idle = $5 + $6; total = 0; for (i = 2; i <= NF; i++) total += $i; print idle, total }' /proc/stat; }

read -r idle1 total1 < <(read_stat)
sleep 0.5
read -r idle2 total2 < <(read_stat)
load=$(( (100 * ((total2 - total1) - (idle2 - idle1))) / ((total2 - total1) > 0 ? (total2 - total1) : 1) ))

U="<span alpha='60%' weight='normal'>" E="</span>"
temp_file=$(echo /sys/devices/pci0000:00/0000:00:18.3/hwmon/hwmon*/temp1_input)
if [[ -r "$temp_file" ]]; then
    temp=$(( $(<"$temp_file") / 1000 ))
    class=$([[ $temp -ge 85 ]] && echo critical || echo normal)
    if [[ $class == critical ]]; then
        printf '{"text": "%s%s°C%s %s%s%%%s", "tooltip": "CPU %s°C, load %s%%, click for details", "class": "critical"}\n' "$temp" "$U" "$E" "$load" "$U" "$E" "$temp" "$load"
    else
        printf '{"text": "%s%s%%%s", "tooltip": "CPU %s°C, load %s%%, click for details", "class": "normal"}\n' "$load" "$U" "$E" "$temp" "$load"
    fi
else
    printf '{"text": "%s%s%%%s", "tooltip": "CPU load, click for details", "class": "normal"}\n' "$load" "$U" "$E"
fi
