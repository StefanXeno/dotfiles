#!/usr/bin/env bash
# Waybar AI modules, the same two parts as the tmux status bar (zsh/bin/tmux-ai-status):
#
#   ai.sh claude   Claude Code 5-hour usage and time to the reset ("48% 1h27m", zsh/bin/claude-usage)
#   ai.sh model    the local Ollama model that is loaded right now (zsh/bin/ollama-ai)
#
# A part that does not exist prints empty text, so Waybar hides its pill.
set -uo pipefail

# $1 icon, $2 text, $3 tooltip, $4 CSS class; no text gives an empty module (no lone icon)
json() {
    local text=""
    [[ -n "$2" ]] && text="$1 $2"
    printf '{"text": "%s", "tooltip": "%s", "class": "%s"}\n' "$text" "$3" "${4:-}"
}

case "${1:-}" in
    claude)
        # Tells the prompt and tmux that the bar shows the usage (zsh/bin/waybar-shows)
        touch "${XDG_RUNTIME_DIR:-/tmp}/waybar-claude-usage"
        usage="$("$HOME/bin/claude-usage" show 2>/dev/null)"
        # From 80 % on the pill fills in with Claude's orange (looks/islands.css, looks/prism.css)
        percent="${usage%%%*}"
        class=""
        [[ "$percent" =~ ^[0-9]+$ ]] && (( percent >= 80 )) && class="high"
        json "✻" "$usage" "Claude Code: 5-hour usage, time until it resets" "$class"
        ;;
    model)
        touch "${XDG_RUNTIME_DIR:-/tmp}/waybar-ai-model"
        model="$("$HOME/bin/ollama-ai" active 2>/dev/null)"
        model="${model//\"/}"
        # VRAM the model takes, from Ollama's API; "(70% GPU)" when part of it runs on the CPU
        vram="$(curl -fsS --max-time 2 "http://${OLLAMA_HOST:-127.0.0.1}:11434/api/ps" 2>/dev/null | jq -r --arg m "$model" '
            .models[] | select(.name == $m) | (.size_vram / 1073741824 * 10 | round / 10 | tostring) + "G"
            + (if .size_vram < .size then " (\(.size_vram * 100 / .size | floor)% GPU)" else "" end)' 2>/dev/null)"
        json "󰧑" "${model}${vram:+ $vram}" "Local AI model loaded in Ollama and the VRAM it takes"
        ;;
    *)
        echo "usage: ai.sh claude|model" >&2
        exit 2
        ;;
esac
