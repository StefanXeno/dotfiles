#!/usr/bin/env bash
# Waybar AI modules, the same two parts as the tmux status bar (zsh/bin/tmux-ai-status):
#
#   ai.sh claude   Claude Code 5-hour usage and time to the reset ("48% 1h27m", zsh/bin/claude-usage)
#   ai.sh model    the model the active AI provider uses right now (shell-ai/bin/ai)
#
# A part that does not exist prints empty text, so Waybar hides its pill.
set -uo pipefail

# $1 icon, $2 icon color, $3 text, $4 tooltip, $5 CSS class; no text gives an empty module (no lone
# icon). Only the icon carries the color, the value stays in the text color like CPU, RAM and GPU.
json() {
    local text=""
    [[ -n "$3" ]] && text="<span color='$2'>$1</span> $3"
    # jq escapes quotes and backslashes in the values
    jq -cn --arg text "$text" --arg tooltip "$4" --arg class "${5:-}" '{$text, $tooltip, $class}'
}

case "${1:-}" in
    claude)
        # Tells the prompt and tmux that the bar shows the usage (zsh/bin/waybar-shows)
        touch "${XDG_RUNTIME_DIR:-/tmp}/waybar-claude-usage"
        usage="$("$HOME/bin/claude-usage" show 2>/dev/null)"
        # From 80 % on the pill fills in with Claude's orange (looks/prism.css)
        percent="${usage%%%*}"
        class="" color="#d97757"
        # On the filled pill the icon takes the background color, like the text
        [[ "$percent" =~ ^[0-9]+$ ]] && (( percent >= 80 )) && class="high" color="#282a36"
        # Units dimmed like in the other pills: "48% 1h27m"
        u="<span alpha='60%' weight='normal'>" e="</span>"
        dim="${usage//%/${u}%${e}}"
        dim="$(sed -E "s#([0-9])([hm])#\\1${u}\\2${e}#g" <<<"$dim")"
        json "✻" "$color" "$dim" "Claude Code: 5-hour usage, time until it resets" "$class"
        ;;
    model)
        touch "${XDG_RUNTIME_DIR:-/tmp}/waybar-ai-model"
        model="$("$HOME/bin/ai" active 2>/dev/null)"
        json "󰧑" "#bd93f9" "$model" "AI model of the active provider (Ctrl+, to change)"
        ;;
    *)
        echo "usage: ai.sh claude|model" >&2
        exit 2
        ;;
esac
