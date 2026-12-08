# shellcheck shell=bash
# Provider module "ollama" (see the interface in ai-lib.sh): a local Ollama on native Linux (usually
# the systemd service "ollama") or the one on the Windows host under WSL, or any Ollama given by "url".
# Models are loaded on demand from the menu; the shell features use whichever model is loaded.

# -1 = stay loaded until switched off in the menu (also accepts durations like "30m").
AI_CHOOSER_KEEP_ALIVE="${AI_CHOOSER_KEEP_ALIVE:--1}"
# Context opencode assumes for a model without a baked-in num_ctx: Ollama's VRAM-based default
# (32768 on a 24 GB GPU). A higher value than Ollama really uses means silent truncation.
AI_OLLAMA_CONTEXT="${AI_OLLAMA_CONTEXT:-32768}"

ollama_init() {
    [[ -n "$P_TRUST" ]] || P_TRUST=local
    [[ -z "$P_URL" ]] || return 0
    # Normally exported by ai.zsh. WSL2 NAT mode: the Windows host is the default gateway (changes
    # after reboots); native Linux: Ollama runs locally.
    if [[ -z "${OLLAMA_HOST:-}" ]]; then
        if grep -qi microsoft /proc/version 2>/dev/null; then
            OLLAMA_HOST="$(ip route show default 2>/dev/null | awk '{print $3; exit}')"
        else
            OLLAMA_HOST=127.0.0.1
        fi
    fi
    P_URL="${OLLAMA_URL:-http://${OLLAMA_HOST}:11434}"
}

# True when the provider is the detected Ollama on this machine (or the Windows host), not one at
# another "url".
_ollama_is_local() {
    [[ "$P_URL" == "http://${OLLAMA_HOST:-}:11434" || "$P_URL" == "${OLLAMA_URL:-}" ]]
}

# Only the local Ollama can be started and stopped from here.
ollama_offers() {
    case "$1" in
        up | down) _ollama_is_local ;;
        *) return 0 ;;
    esac
}

# Where the detected Ollama runs: Windows (WSL with interop) or Linux.
ollama_host_os() {
    if command -v powershell.exe >/dev/null; then echo Windows; else echo Linux; fi
}

ollama_label() {
    if _ollama_is_local; then
        printf 'Ollama (%s)' "$(ollama_host_os)"
    else
        printf 'Ollama (%s)' "$P_NAME"
    fi
}

# The loaded model and the keep_alive that preserves its current lifetime: every request resets
# keep_alive, so pass the remaining time back instead of the 5m default.
ollama_active() {
    local ps name expires now
    if ! ps="$(curl -s --connect-timeout 0.15 -m 0.5 "$P_URL/api/ps")"; then
        ai_mark_down
        return 1
    fi
    ai_clear_down
    name="$(jq -r '.models[0].name // empty' <<<"$ps" 2>/dev/null)"
    [[ -n "$name" ]] || return 1
    expires="$(jq -r '.models[0].expires_at' <<<"$ps")"
    if ((${expires:0:4} > 2100)); then
        printf '%s\t-1\n' "$name"
    else
        printf -v now '%(%s)T' -1
        expires="$(date -d "$expires" +%s 2>/dev/null || echo "$now")"
        printf '%s\t%s\n' "$name" "$((expires > now ? expires - now : 1))"
    fi
}

ollama_generate() {
    jq -nc --arg m "$1" --argjson k "$2" --argjson s "$3" --arg sys "$4" --arg p "$5" \
        --argjson o "${6:-"{}"}" '
        {model: $m, keep_alive: $k, stream: $s, think: false, system: $sys, prompt: $p,
         options: ({temperature: $o.temperature, num_predict: $o.max_tokens, stop: $o.stop}
                   | with_entries(select(.value != null)))}' \
        | curl -sN -m 120 "$P_URL/api/generate" -d @-
}

ollama_running() {
    curl -s -m 2 "$P_URL/api/version" >/dev/null
}

ollama_models() {
    curl -s -m 5 "$P_URL/api/tags" | jq -r '.models[] | "\(.name)\t\(.size)"' | sort
}

ollama_loaded() {
    curl -s -m 5 "$P_URL/api/ps" | jq -r '.models[].name'
}

ollama_tools() {
    curl -s -m 5 "$P_URL/api/tags" \
        | jq -e --arg n "$1" '.models[] | select(.name == $n) | (.capabilities // ["tools"]) | index("tools")' >/dev/null
}

_ollama_win_ps() {
    powershell.exe -NoProfile -NonInteractive -Command "$1" >/dev/null 2>&1
}

# True when Ollama is installed as a systemd system service (the distro packages ship one).
_ollama_has_service() {
    command -v systemctl >/dev/null && systemctl cat ollama.service >/dev/null 2>&1
}

_ollama_wait_up() {
    local _
    for _ in {1..30}; do
        ollama_running && return 0
        sleep 1
    done
    echo "ai: Ollama still unreachable at $P_URL after 30 s" >&2
    return 1
}

# Native Linux: start the system service (polkit asks for the password on a terminal; the menu has
# none, so it fails there unless polkit allows it), or "ollama serve" as this user without a service.
# Windows: start the server directly instead of the tray app, which does not bring up its server when
# it is launched through WSL interop. Per-user and machine-wide installs are both found.
ollama_up() {
    ollama_running && return 0
    if [[ "$(ollama_host_os)" == Linux ]]; then
        # Without a terminal (menu callbacks) fail right away instead of waiting for a password.
        local ask=()
        [[ -t 0 && -t 2 ]] || ask=(--no-ask-password)
        if _ollama_has_service; then
            echo "Starting the Ollama service ..." >&2
            systemctl start "${ask[@]}" ollama.service || {
                echo "ai: could not start ollama.service — start it: sudo systemctl enable --now ollama" >&2
                return 1
            }
        elif command -v ollama >/dev/null; then
            echo "Starting ollama serve ..." >&2
            nohup ollama serve >/dev/null 2>&1 &
            disown
        else
            echo "ai: Ollama unreachable at $P_URL and not installed" >&2
            return 1
        fi
    else
        # shellcheck disable=SC2016 # the variables are expanded by PowerShell, not bash
        local find='$p = @("$env:LOCALAPPDATA\Programs\Ollama\ollama.exe", "$env:ProgramFiles\Ollama\ollama.exe") | Where-Object { Test-Path $_ } | Select-Object -First 1; if (-not $p) { exit 1 }; '
        _ollama_win_ps "$find"'exit 0' || {
            echo "ai: Ollama is not installed on Windows (no ollama.exe in %LOCALAPPDATA%\\Programs\\Ollama or %ProgramFiles%\\Ollama)" >&2
            return 1
        }
        echo "Starting Ollama on Windows ..." >&2
        # shellcheck disable=SC2016 # same here
        _ollama_win_ps "$find"'Start-Process -FilePath $p -ArgumentList serve -WindowStyle Hidden'
    fi
    _ollama_wait_up
}

ollama_down() {
    if [[ "$(ollama_host_os)" == Windows ]]; then
        _ollama_win_ps "Stop-Process -Name 'ollama app','ollama' -ErrorAction SilentlyContinue"
        return
    fi
    local ask=()
    [[ -t 0 && -t 2 ]] || ask=(--no-ask-password)
    if _ollama_has_service && systemctl is-active --quiet ollama.service; then
        systemctl stop "${ask[@]}" ollama.service || {
            echo "ai: could not stop ollama.service — stop it: sudo systemctl stop ollama" >&2
            return 1
        }
    else
        # Only the server started by ollama_up, not "ollama pull" or "ollama run" clients.
        pkill -u "$USER" -f '^(\S*/)?ollama serve$' || true
    fi
}

# keep_alive: 0 unloads immediately, -1 keeps the model loaded, "30m" sets a timeout. An empty prompt
# only loads the model (or just updates keep_alive if already loaded). Fails when Ollama is
# unreachable or answers with an error; AI_ERROR then holds the reason (for example a missing runner
# or too little memory) so the menu can show it.
_ollama_keep_alive() {
    local resp
    AI_ERROR=""
    resp="$(curl -s -m 600 "$P_URL/api/generate" -d "$(jq -nc --arg m "$1" --arg k "$2" \
        '{model: $m, keep_alive: ($k | tonumber? // $k)}')")" || {
        AI_ERROR="Ollama unreachable"
        return 1
    }
    AI_ERROR="$(jq -r '.error // empty' <<<"$resp" 2>/dev/null)"
    [[ -z "$AI_ERROR" ]]
}

# One loaded model at a time: local VRAM rarely fits two.
ollama_load() {
    local target="${1:?model name required}" keep="${2:-$AI_CHOOSER_KEEP_ALIVE}" model
    while IFS= read -r model; do
        [[ -n "$model" && "$model" != "$target" ]] && _ollama_keep_alive "$model" 0
    done < <(ollama_loaded)
    _ollama_keep_alive "$target" "$keep"
}

ollama_unload() {
    local model
    if [[ -n "${1:-}" ]]; then
        _ollama_keep_alive "$1" 0
        return
    fi
    while IFS= read -r model; do
        [[ -n "$model" ]] && _ollama_keep_alive "$model" 0
    done < <(ollama_loaded)
}

ollama_help() {
    case "$1" in
        unload) printf '⏹ Unload all models\n\nFrees all (V)RAM.\nOllama itself keeps running.\n' ;;
        down)
            if [[ "$(ollama_host_os)" == Linux ]]; then
                printf '⏻ Stop Ollama\n\nStops the Ollama server (systemd service "ollama" if installed).\nStopping the service needs root (polkit).\nStart it again from this menu or via "opencode".\n'
            else
                printf '⏻ Stop Ollama\n\nStops the Ollama server (and the tray app, if running) on Windows.\nStart it again from this menu or via "opencode".\n'
            fi
            ;;
        up)
            if [[ "$(ollama_host_os)" == Linux ]]; then
                printf '▶ Start Ollama\n\nStarts the systemd service "ollama" (or "ollama serve" without one).\nThe service needs root: if it fails here, run\n  sudo systemctl enable --now ollama\nReachable at %s\n' "$P_URL"
            else
                printf '▶ Start Ollama\n\nStarts "ollama.exe serve" hidden on Windows (no tray app).\nReachable at %s\n' "$P_URL"
            fi
            ;;
    esac
}

# Preview: live status and details of one model.
ollama_info() {
    local tags ps
    tags="$(curl -s -m 5 "$P_URL/api/tags")"
    ps="$(curl -s -m 5 "$P_URL/api/ps")"
    jq -nr --arg n "$1" --arg def "$(ai_default_model "$P_NAME")" --argjson tags "${tags:-"{}"}" \
        --argjson ps "${ps:-"{}"}" '
        def gb: (. / 1e9 * 10 | round / 10 | tostring) + " GB";
        ($tags.models // [] | map(select(.name == $n)) | first) as $m
        | ($ps.models // [] | map(select(.name == $n)) | first) as $p
        | ($m.capabilities // []) as $caps
        | [
            $n,
            "────────────────────────────",
            (if $p then
                "Status:        ● ON  (" + ($p.size_vram | gb) + " VRAM)",
                "Stays on:      " + (if ($p.expires_at[0:4] | tonumber) > 2100 then "until switched off"
                                     else "until " + $p.expires_at[11:16] + " (then unloads automatically)" end)
             else "Status:        ○ OFF" end),
            "",
            "Parameter:     " + ($m.details.parameter_size // "?"),
            "Quantization:  " + ($m.details.quantization_level // "?"),
            "Size:          " + (($m.size // 0) | gb),
            "Capabilities:  " + ($caps | join(", ")),
            "",
            "opencode:      " + (if ($caps | index("tools")) then "✓ usable (tool calling)" else "✗ no tool calling" end),
            (if $def == $n then "               ★ default model" else empty end)
          ] | .[]'
}

# opencode provider block with every installed model that can call tools (autodiscovery). The context
# limit is the num_ctx baked into the model if there is one, else AI_OLLAMA_CONTEXT, never more than
# the model supports. "models" from providers.local.json win over what was discovered.
ollama_opencode() {
    local tags name show models="{}" base
    tags="$(curl -s -m 5 "$P_URL/api/tags")" || return 1
    jq -e '.models' <<<"$tags" >/dev/null 2>&1 || return 1
    while IFS= read -r name; do
        show="$(curl -s -m 5 "$P_URL/api/show" -d "$(jq -nc --arg m "$name" '{model: $m}')")" || continue
        models="$(jq -c --arg n "$name" --argjson def "$AI_OLLAMA_CONTEXT" --argjson s "${show:-"{}"}" '
            ($s.parameters // "" | capture("(?m)^num_ctx\\s+(?<n>[0-9]+)")?.n | tonumber?) as $baked
            | ([$s.model_info // {} | to_entries[] | select(.key | endswith(".context_length")) | .value] | first) as $max
            | (($baked // $def) | if $max and . > $max then $max else . end) as $ctx
            | . + {($n): {name: $n, limit: {context: $ctx, output: ([16384, ($ctx / 2 | floor)] | min)}}}' \
            <<<"$models")"
    done < <(jq -r '.models[] | select((.capabilities // ["tools"]) | index("tools")) | .name' <<<"$tags")
    # The URL follows OLLAMA_HOST through the opencode service env (the WSL host IP changes).
    base="$P_URL/v1"
    [[ "$P_URL" == "http://${OLLAMA_HOST:-}:11434" ]] && base="http://{env:OLLAMA_HOST}:11434/v1"
    jq -n --arg base "$base" --argjson m "$models" --arg n "$P_NAME" --slurpfile cfg <(cat "$AI_CONFIG_FILE" 2>/dev/null || echo '{}') '
        ($cfg[0][$n] // {}) as $c
        | {npm: "@ai-sdk/openai-compatible", name: ($c.name // "Ollama"),
           options: {baseURL: $base, timeout: ($c.timeout // 600000)},
           models: ($m * ($c.models // {}))}'
}
