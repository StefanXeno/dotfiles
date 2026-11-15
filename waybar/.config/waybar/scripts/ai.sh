#!/usr/bin/env bash
# Waybar AI modules, the same two parts as the tmux status bar (zsh/bin/tmux-ai-status):
#
#   ai.sh claude   Claude Code 5-hour usage and time to the reset ("48% 1h27m", zsh/bin/claude-usage)
#   ai.sh model    the local Ollama model that is loaded right now (zsh/bin/ollama-ai)
#
# A part that does not exist prints empty text, so Waybar hides its pill.
set -uo pipefail

# $1 icon, $2 text, $3 tooltip; no text gives an empty module (no lone icon)
json() {
    local text=""
    [[ -n "$2" ]] && text="$1 $2"
    printf '{"text": "%s", "tooltip": "%s"}\n' "$text" "$3"
}

case "${1:-}" in
    claude)
        # Tells the prompt and tmux that the bar shows the usage (zsh/bin/waybar-shows)
        touch "${XDG_RUNTIME_DIR:-/tmp}/waybar-claude-usage"
        usage="$("$HOME/bin/claude-usage" show 2>/dev/null)"
        json "✻" "$usage" "Claude Code: 5-hour usage, time until it resets"
        ;;
    model)
        touch "${XDG_RUNTIME_DIR:-/tmp}/waybar-ai-model"
        model="$("$HOME/bin/ollama-ai" active 2>/dev/null)"
        json "󰧑" "${model//\"/}" "Local AI model loaded in Ollama"
        ;;
    *)
        echo "usage: ai.sh claude|model" >&2
        exit 2
        ;;
esac
