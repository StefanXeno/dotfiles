# Local AI Cheatsheet

One AI provider serves every request (opencode and the shell helpers), or each feature gets its own: a local Ollama (detected without config; on the Windows host under WSL) with the model that is switched on, or an OpenAI-compatible server from `~/.config/ai/providers.local.json`. Nothing loads a model by itself except the menu and `opencode`. Details: [shell-ai/README.md](../../shell-ai/README.md).

## Shortcuts

| Action | Keys | What it does |
|---|---|---|
| AI chooser | `Ctrl+,` | Open the chooser: pick the AI provider (per feature, too), its default model, switch Ollama models on/off |
| Explain command | `Ctrl+.` | Explain the current command line in a colored box that stays in the scrollback (any key cancels while it is generating) |
| Start opencode | `Ctrl+O` | Open opencode in the current directory (a half-typed line comes back afterwards) |
| Explain history entry | `Ctrl+R` | The history preview explains the focused command when a model is on |
| Scroll history preview | `Shift+↑` / `Shift+↓` | Scroll the explanation in the `Ctrl+R` preview (`Ctrl+/` toggles it) |
| Accept AI suggestion | `→` / `End` | Accept the grey autosuggestion (history first, then the local AI completes the line) |

## AI chooser (Ctrl+,)

| Action | Keys | What it does |
|---|---|---|
| Model options | `Enter` | Open the options of the focused model (default model, start opencode; for Ollama also on/off, restart, keep-alive) |
| Quick on/off | `Ctrl+O` | Switch the focused model on or off without opening its options (Ollama) |
| Run option | `Enter` | Inside the model options: run the focused option (fzf shows a spinner while it loads) |
| Back / close | `Esc` | Leave the model options, or close the menu |
| Filter | type | Fuzzy-filter models or options |

## Commands

| Command | What it does |
|---|---|
| `ai-chooser` | Open the AI chooser (same as `Ctrl+,`) |
| `ai-chooser provider` | List the providers, `●` = active |
| `ai-chooser provider NAME` | Make NAME the active provider (a cloud provider asks before it serves the shell features) |
| `ai-chooser use` | List the provider of each feature: opencode, explain, history, autosuggest |
| `ai-chooser use FEATURE PROVIDER` | Give one feature its own provider (`follow` = the active one again) |
| `ai-chooser status` | List the models of the active provider, `●` = loaded, `★` = default |
| `ai-chooser load MODEL` | Load MODEL (unloads all others) and keep it on until switched off |
| `ai-chooser unload` | Unload all models and free the (V)RAM |
| `ai-chooser up` | Start Ollama (systemd service, or on Windows under WSL) if it is not reachable |
| `ai-chooser down` | Stop Ollama |
| `ai-chooser default MODEL` | Make MODEL the default of the active provider (opencode uses it) and reload opencode |
| `ai-chooser -p NAME ...` | Run a command for provider NAME instead of the active one (e.g. `ai-chooser -p ollama status`) |
| `ai active` | Print the model of the active provider (the loaded one for Ollama) |
| `ai explain CMD` | Explain a shell command with the active model |
| `opencode` | Start opencode; starts Ollama if opencode uses it, refreshes the discovered models and preloads the default model |
| `opencode run "PROMPT"` | One-shot prompt without the TUI |
| `opencode service get` | Show the env of the opencode background service (Ollama host, web search) |
| `opencode reload` | Reload the opencode config in the background service |
| `claude-automode add SECTION "TEXT"` | Add a Claude Code auto mode rule (`soft_deny`, `hard_deny`, `allow`, `environment`) to `~/.claude/settings.json`, with a backup |
| `claude-automode remove SECTION "TEXT"` | Remove one custom auto mode rule (exact text) from `~/.claude/settings.json`, with a backup |
| `claude-automode list` | List the custom Claude Code auto mode rules |
