---
description: Local AI layer (ai, ai-chooser, Ctrl+R / Ctrl+. widgets, tmux and prompt segments) - conventions and pitfalls
paths:
  - "shell-ai/**"
  - "zsh/bin/tmux-ai-status"
  - "zsh/bin/claude-*"
  - "opencode/**"
  - "zsh/.zsh/fzf.zsh"
  - "starship/**"
  - "tmux/**"
---
<!-- Generated from ai/rules/local-ai.md by ai/sync - edit the source, not this file. -->

# Local AI Layer

- **Provider modules.** `shell-ai/` is provider-agnostic: `ai-lib.sh` (core) knows providers, features,
  state and the cloud gate; everything server-specific lives in `shell-ai/bin/ai-providers/<type>.sh` as
  `<type>_<op>` functions (interface at the top of `ai-lib.sh`). `ai` and `ai-chooser` call modules only
  through `ai_call` / `ai_can`, never with a type check (`[[ $P_TYPE == ollama ]]`); the menu offers only
  what the module defines. No provider is built in except a *detected* Ollama (`ai_ollama_detected`);
  with neither Ollama nor config everything stays off quietly.
- **Degrade silently.** No provider, no Ollama, no loaded model, no `jq`, no `ip`, no opencode, no Claude
  cache: nothing may print errors or stall the prompt. Anything that runs per prompt, status refresh or
  keystroke must go through `active_model` in `ai` (`ai_down_recent`, then `<type>_active`): modules use a
  0.15 s connect timeout there and `ai_mark_down` remembers a dead provider for 5 s
  (`~/.cache/dotfiles/ai-down`), because a Windows host that drops packets costs the full timeout on
  every call. Do not add bare `curl` calls to the hot paths.
- **Providers stay private.** `~/.config/ai/providers.local.json` (endpoints, key variable names) is per
  machine and outside the repo: no hostname, URL, model name or key of a real server in code, docs, tests
  or commit messages (examples use `ai.example.com`). Keys are only ever referenced by variable name
  (`key_env`, `{env:NAME}` in the generated opencode config) and sent to curl through a header file on a
  pipe, never on the command line. `ai-lib.sh` is sourced by both scripts; `ai_active` runs on every
  keystroke and must stay free of subprocesses for the default case. Do not write `a | grep -q` under
  `pipefail` (SIGPIPE counts as failure): read the list into a variable first.
- **Cloud gate.** A `trust: cloud` provider serves the shell features (`explain`, `history`, `autosuggest`)
  only after `ai_acked`; `ai` maps each command to its feature and gets `BLOCKED` from
  `ai_load_for` (exit 2). New code that sends shell content to a provider must go through
  `ai_load_for FEATURE`, never `ai_load` directly. A provider with an unset `key_env` is skipped without a request.
- **opencode wrapper:** it runs `ai-chooser opencode-prep`, which starts the server only when opencode's
  provider has one (`ai_can up`: the local Ollama, never one at another `url`), regenerates
  `~/.local/state/ai/opencode.json` (all providers, Ollama models discovered) and preloads the model.
  The tracked `opencode.json` holds no provider and no model. `ai-chooser up` reports when Ollama is not
  installed on Windows instead of waiting 30 s. On native Linux `up`/`down` drive the `ollama` systemd
  service (polkit; menu callbacks pass `--no-ask-password` so they never block).
- **Shell state is invisible to bash scripts.** `ai.zsh` writes aliases and own functions to
  `~/.cache/dotfiles/ai-context/`; `ai` reads them to explain `ll`, `lg`, `k`, ...
- **mise tools are on PATH only after `mise activate`** (end of `.zshrc`). Never guard a definition with
  `command -v tool` at load time; define a function that checks when it is called.
- **zle widgets** print above the prompt with `zle -I`, the output, then `zle -R`. `zle reset-prompt`
  moves the cursor up by the prompt height first and overwrites the last output rows. Background jobs
  started from a hook need `setopt localoptions nomonitor`, otherwise `[1] 12345` shows up.
- **tmux:** status additions go after the TPM `run` line (the theme builds `status-right` then).
  `run-shell` expands formats itself, so write `##(cmd)` for a literal `#(cmd)`. New scripts in `zsh/bin`
  need a re-stow before `~/bin/<name>` exists. `tmux-ai-status` prints nothing when there is nothing to show.
- **Prompt:** the starship modules `custom.claude` / `custom.ai` use `when = '[ -z "${TMUX:-}" ]'`; inside
  tmux the status bar shows the same values.
- **Context size of local models:** Ollama picks a VRAM-based default `num_ctx` (32768 on a 24 GB
  GPU), and opencode talks to the OpenAI-compatible `/v1` API, which cannot pass `num_ctx`. Bake it into
  the model instead (`ollama create <tag>` from a Modelfile `FROM <tag>` + `PARAMETER num_ctx N`):
  `ollama_opencode` reads it from `/api/show` and sets `limit.context` to exactly that value (else
  `AI_OLLAMA_CONTEXT`). A higher limit means no auto-compaction and silent truncation (`truncated = 1`
  in the Ollama journal). `ollama pull` of the tag resets `num_ctx`;
  re-run the create afterwards. Pick N so the model stays 100% on the GPU (`ollama ps`).
- **Answer cache:** everything the answer depends on belongs into the cache key; bump `PROMPT_VERSION` in
  `ai` when the prompt or the output format changes.
- **Card renderer:** it reads the whole answer first (columns are aligned across rows), moves `⚠` lines below
  the summary and drops "this is safe" warnings; width is counted in terminal columns (`text_width`).
- **fzf preview:** the size comes from `FZF_LINES` / `FZF_PREVIEW_LINES` (already without margin and border);
  `refresh-preview` on `resize` re-renders it after a tmux split.
