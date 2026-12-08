# zsh & fzf

For commands and aliases, see [zsh Cheatsheet](cheatsheets/zsh-fzf.md), [Local AI Cheatsheet](cheatsheets/ai.md) and [Windows Terminal Cheatsheet](cheatsheets/windows-terminal.md).

## Oh My Zsh Plugins

| Plugin | What it does |
|---|---|
| `zsh-autosuggestions` | Fish-like gray suggestions from history — accept with `→` |
| `zsh-syntax-highlighting` | Colors valid/invalid commands as you type |
| `sudo` | Press `Esc` twice to prepend `sudo` to the last command |
| `colored-man-pages` | Syntax-colored man pages |

Custom plugins (`zsh-autosuggestions`, `zsh-syntax-highlighting`) are pinned in `install.sh`.
Update them by bumping `OMZ_CUSTOM_PLUGIN_REFS` and re-running `install.sh`.

## Shell Options (from `options.zsh`)

| Behavior | How |
|---|---|
| `cd` without typing `cd` | `AUTO_CD` — type a directory path and Enter |
| Duplicate history entries | Ignored (`HIST_IGNORE_ALL_DUPS`) |
| History size | 50,000 entries |
| Syntax-colored `less` | Automatic via `source-highlight` |

## fzf Key Bindings

| Keys | Action |
|---|---|
| `Ctrl+R` | Search command history (preview explains the command when a local AI is on) |
| `Ctrl+T` | Fuzzy-find files (multi-select with `Tab`) |
| `Ctrl+K` | fzf kubeconfig picker via `kxd` (replaces default kill-line) |
| `Alt+C` | Fuzzy-find directories and `cd` into selection |
| `Ctrl+H` | Search dotfiles cheatsheets (`cs`) |

### Inside any fzf prompt

| Keys | Action |
|---|---|
| `Ctrl+/` | Toggle preview window |
| `Enter` | Confirm selection |
| `Esc` | Cancel |

### Ctrl+R (history)

- Preview shows the full command below the prompt
- Dracula-themed UI with `📖 Commands:` prompt

### Ctrl+T (files)

- Multi-select with `Tab`
- Preview: `tree` for directories, `bat` for files
- Respects `.gitignore` via `fd`

### Ctrl+K (kubeconfig)

- fzf picker over `kxd file list` (Dracula theme via `FZF_DEFAULT_OPTS`)
- Preview: `kubectl config get-contexts` for the highlighted file (local; no API call)
- Selecting a file runs `kxd <name>` so `KUBECONFIG` updates in the current shell
- Default matcher: `.conf,config.` (override in `~/.zshrc.local`)
- Selection persists via `~/.kxd` and is re-applied on every new shell
- Note: `kxd f s` still uses kxd's own promptui UI — Ctrl+K is the fzf path

### Alt+C (directories)

- Preview shows `tree` of selected directory

### Ctrl+H (cheatsheets)

- Structured search: `git: Aliases - git st`
- Preview shows the command on top and a longer description below
- Override path with `DOTFILES_DIR`

## Local AI

The AI layer (`Ctrl+,` chooser, `Ctrl+.` and `Ctrl+R` explanations, AI autosuggestions, the opencode
wrapper) is its own package: see [shell-ai/README.md](../shell-ai/README.md) for providers, models,
opencode and the key path, and the [Local AI Cheatsheet](cheatsheets/ai.md) for the keys.

## Windows Terminal settings

`windows-terminal/settings.json` is the source of truth, but it is **not stowed** — Windows Terminal starts
before WSL is guaranteed to be reachable, so a symlink into WSL is fragile. `wt-settings` syncs it instead
(`install.sh` runs `push` on WSL).

Only the settings shared by all machines are synced. The profile list (WSL distros, store apps, their GUIDs)
and `defaultProfile` differ per PC, so the repo file has neither and `push` / `pull` leave them alone on each
side. Shared profile settings (font, padding, scrollbar, ...) belong in `profiles.defaults`; a setting in a
profile of the profile list still wins on that PC. `status` and `diff` compare only the shared part, ignoring
formatting and the order of `actions`, `keybindings` and `schemes`.

| Command | Action |
|---|---|
| `wt-settings` | Check whether live settings and repo match |
| `wt-settings diff` | Show what differs (live → repo) |
| `wt-settings push` | Repo → Windows, keeping its profile list and default profile (live file is backed up next to it) |
| `wt-settings pull` | Windows → repo — run after changing settings in the Settings UI, then commit |

## Local Overrides

Machine-specific config goes in `~/.zshrc.local` (not tracked in git):

```zsh
# Work aliases, API keys, proxy settings, etc.
```
