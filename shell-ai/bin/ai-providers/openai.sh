# shellcheck shell=bash
# Provider module "openai" (see the interface in ai-lib.sh): any server with an OpenAI-compatible
# /chat/completions API (OpenAI, OpenRouter, LM Studio, vLLM, llama.cpp server, ...). "url" is the base
# URL including the version path (https://ai.example.com/v1). The model is the default picked in the
# menu, else "model" from providers.local.json. The key is sent through a curl header file on a pipe,
# never on the command line (visible in ps).

openai_init() {
    [[ -n "$P_URL" ]] || {
        echo "ai: provider '$P_NAME' has no url" >&2
        return 1
    }
    # The model picked in the menu wins over "model" from the config (already in P_MODEL). Read
    # directly, not through ai_default_model: this runs on every keystroke of the autosuggest.
    local m=""
    [[ -r "$AI_STATE_DIR/model.$P_NAME" ]] && read -r m <"$AI_STATE_DIR/model.$P_NAME"
    [[ -z "$m" ]] || P_MODEL="$m"
}

# curl with the provider's key (if any) as a header from a pipe.
_openai_curl() {
    local key
    key="$(ai_key)"
    if [[ -n "$key" ]]; then
        curl -H @<(printf 'Authorization: Bearer %s\n' "$key") "$@"
    else
        curl "$@"
    fi
}

# No probe: a request that fails sets the down flag (see generate in ai). A missing key would only
# produce a 401 for every keystroke, so do not ask at all.
openai_active() {
    [[ -n "$P_MODEL" ]] || return 1
    ai_key_missing && return 1
    printf '%s\t-1\n' "$P_MODEL"
}

openai_generate() {
    local model="$1" stream="$3" body
    body="$(jq -nc --arg m "$model" --argjson s "$stream" --arg sys "$4" --arg p "$5" \
        --argjson o "${6:-"{}"}" --argjson x "$P_EXTRA" '
        {model: $m, stream: $s, messages: [{role: "system", content: $sys}, {role: "user", content: $p}]}
        + ({temperature: $o.temperature, max_tokens: $o.max_tokens, stop: $o.stop}
           | with_entries(select(.value != null)))
        + $x')" || return 1
    _openai_curl -sN --connect-timeout 3 -m 120 -H 'Content-Type: application/json' \
        "$P_URL/chat/completions" -d "$body" \
        | if [[ "$stream" == true ]]; then
            jq --unbuffered -Rc 'select(startswith("data:")) | ltrimstr("data:") | ltrimstr(" ")
                | select(. != "[DONE]") | fromjson?
                | {response: (.choices[0].delta.content // "")}'
        else
            jq -c '{response: (.choices[0].message.content // "")}'
        fi
}

# The models the server offers (GET /models); size unknown.
openai_models() {
    ai_key_missing && return 1
    _openai_curl -s --connect-timeout 3 -m 10 "$P_URL/models" | jq -r '.data[].id | "\(.)\t0"' | sort
}

openai_info() {
    printf '%s\n────────────────────────────\nProvider:  %s (%s)\n' "$1" "$P_NAME" "$P_URL"
    [[ "$(ai_default_model "$P_NAME")" == "$1" ]] && printf '\n★ default model\n'
    return 0
}

# opencode provider block from providers.local.json; the key is referenced as {env:NAME}, never
# written into the file.
openai_opencode() {
    jq -n --arg id "$P_NAME" --arg model "$P_MODEL" --arg url "$P_URL" --arg keyenv "$P_KEY_ENV" \
        --slurpfile cfg "$AI_CONFIG_FILE" '
        $cfg[0][$id] as $c
        | {npm: "@ai-sdk/openai-compatible",
           name: ($c.name // $id),
           options: ({baseURL: $url}
               + (if $keyenv != "" then {apiKey: ("{env:" + $keyenv + "}")} else {} end)
               + (if $c.timeout then {timeout: $c.timeout} else {} end)),
           models: ((if $model != "" then {($model): {name: $model}} else {} end) * ($c.models // {}))}'
}
