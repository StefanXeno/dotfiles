#!/usr/bin/env bash
# Waybar GPU module (NVIDIA): the load ("23%"), and the temperature in front only from 83 °C on
# ("85°C 23%", class "critical"; the cards start to throttle a few degrees above, the CPU module
# uses 85 °C). Temperature and VRAM always in the tooltip; VRAM in detail in the GPU card.
set -uo pipefail

IFS=', ' read -r temp load used total < <(nvidia-smi --query-gpu=temperature.gpu,utilization.gpu,memory.used,memory.total \
    --format=csv,noheader,nounits 2>/dev/null) || exit 0
# Units dimmed in pango markup, like in the other pills (docs/design.md)
awk -v t="$temp" -v l="$load" -v u="$used" -v m="$total" -v U="<span alpha='60%' weight='normal'>" -v E="</span>" 'BEGIN {
    hot = t >= 83
    text = sprintf("%d%s%%%s", l, U, E)
    if (hot) text = sprintf("%.0f%s°C%s %s", t, U, E, text)
    printf "{\"text\": \"%s\", \"tooltip\": \"GPU %.0f°C, load %d%%, VRAM %.1f / %.1f GiB, click for details\", \"class\": \"%s\"}\n",
        text, t, l, u / 1024, m / 1024, (hot ? "critical" : "normal")
}'
