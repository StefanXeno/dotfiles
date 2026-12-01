#!/usr/bin/env bash
# Waybar GPU module (NVIDIA): temperature, load and VRAM used of the total ("50°C 23% 20.8/24G"), exact
# numbers in the tooltip. Class "critical" from 83 °C on, like the CPU module from 85 °C (the
# NVIDIA cards start to throttle a few degrees above).
set -uo pipefail

IFS=', ' read -r temp load used total < <(nvidia-smi --query-gpu=temperature.gpu,utilization.gpu,memory.used,memory.total \
    --format=csv,noheader,nounits 2>/dev/null) || exit 0
# Units dimmed in pango markup, like in the other pills (docs/design.md)
awk -v t="$temp" -v l="$load" -v u="$used" -v m="$total" -v U="<span alpha='60%' weight='normal'>" -v E="</span>" 'BEGIN {
    printf "{\"text\": \"%.0f%s°C%s %d%s%%%s %.1f%s/%.0fG%s\", \"tooltip\": \"GPU temperature, load and VRAM (%.1f / %.1f GiB), click for details\", \"class\": \"%s\"}\n",
        t, U, E, l, U, E, u / 1024, U, m / 1024, E, u / 1024, m / 1024, (t >= 83 ? "critical" : "normal")
}'
