#!/usr/bin/env bash
# Waybar GPU module (NVIDIA): temperature, load and VRAM used of the total ("50°C 23% 20.8/24G"), exact
# numbers in the tooltip. Class "critical" from 83 °C on, like the CPU module from 85 °C (the
# NVIDIA cards start to throttle a few degrees above).
set -uo pipefail

IFS=', ' read -r temp load used total < <(nvidia-smi --query-gpu=temperature.gpu,utilization.gpu,memory.used,memory.total \
    --format=csv,noheader,nounits 2>/dev/null) || exit 0
awk -v t="$temp" -v l="$load" -v u="$used" -v m="$total" 'BEGIN {
    printf "{\"text\": \"%.0f°C %d%% %.1f/%.0fG\", \"tooltip\": \"GPU temperature, load and VRAM (%.1f / %.1f GiB), click for details\", \"class\": \"%s\"}\n",
        t, l, u / 1024, m / 1024, u / 1024, m / 1024, (t >= 83 ? "critical" : "normal")
}'
