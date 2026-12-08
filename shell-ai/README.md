# shell-ai

AI for the zsh: explain the command line (`Ctrl+.`), explain history entries (`Ctrl+R`), grey AI
autosuggestions, a chooser for providers and models (`Ctrl+,`) and an [opencode](https://opencode.ai)
wrapper. It is not tied to one backend: a provider module per server type does the talking, and the
rest only knows providers, features and models.

A Stow package of the dotfiles (`bin/` ends up in `~/bin`, `.zsh/ai.zsh` is loaded by `zsh/.zshrc`).
Integrations live in their own packages: the starship module `custom.ai`, the tmux segment
(`zsh/bin/tmux-ai-status`) and the Waybar pill (`waybar/.config/waybar/scripts/ai.sh`) all call
`ai active`. For the keys see the [Local AI Cheatsheet](../docs/cheatsheets/ai.md).

| File | Role |
|---|---|
| `bin/ai` | Shell helpers: `active`, `explain`, `complete`, `bubble` (the card renderer) |
| `bin/ai-chooser` | fzf menu and commands: providers, per-feature providers, models, servers, opencode config |
| `bin/ai-lib.sh` | Core, sourced by both: provider config, state, features, cloud gate, module dispatch |
| `bin/ai-providers/<type>.sh` | One module per provider type: `ollama`, `openai` |
| `.zsh/ai.zsh` | `OLLAMA_HOST`, opencode wrapper, `Ctrl+,` / `Ctrl+.` / `Ctrl+O` widgets, autosuggest strategy |

## Providers

Without any config a local Ollama is detected (the `ollama` program is installed, or WSL, where Ollama
runs on the Windows host) and offered as the provider `ollama`. Without Ollama and without config every
feature stays off quietly, and `Ctrl+,` says how to add one.

More providers go into `~/.config/ai/providers.local.json`: a per-machine file that is never committed,
because it holds endpoints and the names of key variables:

```json
{
  "my-server": {
    "type": "openai",
    "url": "https://ai.example.com/v1",
    "model": "my-model",
    "key_env": "MY_SERVER_KEY",
    "trust": "trusted"
  }
}
```

- `type` is `ollama` or `openai` (any OpenAI-compatible `/chat/completions` server: OpenAI, OpenRouter,
  LM Studio, vLLM, llama.cpp, ...). An entry named `ollama` replaces the detected one, e.g. to point at
  an Ollama on another machine (that one cannot be started or stopped from here).
- `key_env` names an environment variable (for example exported in `~/.zshrc.local`); the key itself is
  never written to a file and goes to curl through a header file on a pipe, never on the command line.
- `trust` is `local`, `trusted` or `cloud` (default: `local` for Ollama, `cloud` otherwise).
- `model` is the default model; picking one in `Ctrl+,` (★) overrides it (`~/.local/state/ai/model.NAME`).
- Optional: `extra_body` is merged into every chat request. For opencode, `name`, `timeout` and a
  `models` block (limits, capabilities) are copied into its provider.
- A plain `http://` URL to another host is flagged: prompts and the key would cross the network
  unencrypted. A key variable that is not set in the shell is flagged too, and the provider is skipped
  without any request.

### Features

The active provider (`~/.local/state/ai/active`) serves every feature: `opencode`, `explain` (`Ctrl+.`),
`history` (`Ctrl+R` preview) and `autosuggest`. Each feature can also have a provider of its own:
`Ctrl+,` → "AI per feature", or `ai-chooser use [FEATURE [PROVIDER|follow]]` (`follow` = the active
provider again; stored in `~/.local/state/ai/features`).

**Cloud confirmation:** a `cloud` provider serves `explain`, `history` and `autosuggest` only after you
confirmed it for that feature, because they send command lines, history and working directories. The
question comes when you pick it for a feature or make it the active provider; if you decline, the shell
features stay on their previous provider. Answers are kept in `~/.local/state/ai/ack`. opencode needs no
confirmation. Autosuggestions fire after every pause in typing, so a remote provider receives your
command lines all the time: keep `autosuggest` on a local provider when that is not wanted.

### Models and opencode

`Ctrl+,` lists the models of the active provider. What it offers depends on the module: for Ollama it
starts and stops the server and switches models on and off (one at a time, kept loaded until switched
off: `keep_alive: -1`, override with `AI_CHOOSER_KEEP_ALIVE`); an OpenAI-compatible server lists the
models it offers (`GET /models`, needs the key). "★ Set as default model" makes a model the provider's
default and the provider the active one. The shell features of Ollama use the model that is loaded right
now (they never load one); other providers use their default.

The tracked `~/.config/opencode/opencode.json` holds no provider and no model. `ai-chooser` generates
`~/.local/state/ai/opencode.json` (mode 600) with every provider and, as the model, the default of the
provider that serves opencode; the `opencode` wrapper passes it as `OPENCODE_CONFIG` on top of the repo
config. Before every start the wrapper runs `ai-chooser opencode-prep`: it starts Ollama if opencode uses
it, regenerates the config and preloads the model in the background.

- **Autodiscovery (Ollama):** every installed model that can call tools is listed. Its context limit is
  the `num_ctx` baked into the model, else `AI_OLLAMA_CONTEXT` (default 32768, Ollama's VRAM-based
  default on a 24 GB GPU), never more than the model supports; the output limit is 16384 or half the
  context. opencode talks to Ollama's `/v1` API, which cannot pass `num_ctx`, so bake it into the model
  (`ollama create <tag>` from a Modelfile `FROM <tag>` + `PARAMETER num_ctx N`). A stopped Ollama keeps
  the models from the last run.
- Without a default model the loaded model is used if opencode can use it; else pick one in opencode
  (`/models`).
- The key is referenced as `{env:NAME}`. The opencode background service does not inherit your shell's
  key variable, and the wrapper deliberately does not copy it there (the service would store it): set it
  with `opencode service set env NAME VALUE` if opencode cannot see the key. The wrapper does sync
  `OLLAMA_HOST` (the WSL host IP changes after reboots), `OPENCODE_ENABLE_EXA` (web search through Exa,
  no API key; queries leave the machine) and `OPENCODE_CONFIG`.

## Ollama

On native Linux Ollama runs locally (systemd service `ollama`, `localhost:11434`); under WSL it runs on
the Windows host (exposed to the network). `ai.zsh` exports `OLLAMA_HOST`: `127.0.0.1` on native Linux,
the WSL2 NAT default gateway under WSL. The ollama CLI reads it too, so `ollama` in WSL talks to the
Windows host.

`ai-chooser up` / `down` drive the systemd service on Linux (polkit asks for the password on a terminal;
menu callbacks pass `--no-ask-password` so they never block; without a service it runs `ollama serve`),
and `ollama.exe serve` on Windows (not the tray app, which does not start its server through WSL interop).

## In the shell

- **Ctrl+R preview** — `ai explain` streams an explanation of the focused command into a rounded,
  colored box (cached in `~/.cache/dotfiles/ai-explain`). The preview sits below the list and takes the
  space left after `FZF_HISTORY_LIST_ROWS` list rows (default 10), but never more than half of the screen
  (and at least 8 rows); the card is drawn exactly that tall and as wide as the pane.
- **Ctrl+.** — explains the current command line: a spinner runs behind the cursor while the answer
  streams uncolored below the prompt (`zle -M` prints escape codes raw), then the colored box is printed
  into the scrollback; any key cancels. Without a model it says so behind the cursor.
- **Autosuggestions** — `ZSH_AUTOSUGGEST_STRATEGY=(history ai)`: when history has no match, the model
  completes the line from this session's recent commands (debounced, async, cancelled on the next key).
- **Your shortcuts** — `ai.zsh` writes your aliases and the functions from `~/.zsh/` / `~/.zshrc*` to
  `~/.cache/dotfiles/ai-context/` (once after the first prompt, and before every `Ctrl+.`). `ai` looks up
  the first word of every command in a pipeline/list there, plus `git` aliases from `.gitconfig`, and
  hands the definitions to the model. The card shows them as `↳ alias lg → lazygit`. Typing only a
  directory name is understood as zsh `AUTO_CD` (`cd`), together with a short listing of the directory.
- **Model in the prompt, tmux and Waybar** — `ai active` prints the model the active provider uses.
  Inside tmux the starship prompt hides it and the Claude usage; the tmux status bar shows them instead.
  On Hyprland the Waybar pill shows them, and prompt and tmux leave them out.
- **Settings** (e.g. in `~/.zshrc.local`): `AI_LANG` (explanation language, default English); answer size:
  short commands get up to 5 parts / 300 tokens, "big" ones (several lines, more than 120 characters, or
  3+ pipes) up to 14 parts / 1000 tokens: `AI_PARTS_SHORT`, `AI_PARTS_LONG`, `AI_TOKENS_SHORT`,
  `AI_TOKENS_LONG`, `AI_LONG_CHARS`.
- A provider that does not answer is remembered as down for 5 s (`~/.cache/dotfiles/ai-down`), so a
  dead host does not cost a timeout on every prompt and keystroke.

### Ctrl+, key path

Terminals do not send distinct sequences for `Ctrl+,` / `Ctrl+.`, and Windows Terminal uses `Ctrl+,` for
*Settings*. Both use the same path (`Ctrl+.` sends `\e[46;5u`):

1. **Windows Terminal** ([`windows-terminal/settings.json`](../windows-terminal/settings.json), action
   `User.sendInput.AiChooser`) and **Ghostty** (keybind) send CSI-u `\e[44;5u`.
2. **tmux** parses it as `C-,` and would only pass `,` to the pane, so it re-sends the full sequence
   (`send-keys`).
3. **zsh**: `ai.zsh` binds `\e[44;5u` to a zle widget that runs `ai-chooser` inline (like `Ctrl+T`).

## Adding a provider type

Write `bin/ai-providers/<type>.sh` with functions named `<type>_<op>` and use `"type": "<type>"` in
`providers.local.json`. The interface is documented at the top of `bin/ai-lib.sh`. Required: `_init`
(defaults, no network), `_active` (hot path: the model the shell features use, short timeouts) and
`_generate` (JSON lines with a `response` field). Everything else is optional, and `ai-chooser` only
offers what a module defines: `_models`, `_loaded`, `_load` / `_unload`, `_running` / `_up` / `_down`,
`_tools`, `_info`, `_help`, `_label`, `_offers` and `_opencode` (its block in the generated opencode
config). Register the new file for linting like the others (see `ai/rules/shell-standards.md`).
