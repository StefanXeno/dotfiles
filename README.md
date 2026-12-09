# dotfiles

Personal dotfiles managed with [GNU Stow](https://www.gnu.org/software/stow/).
Built for Ubuntu (WSL2 + native) and Arch / CachyOS, themed with Dracula. 🧛

I vibe coded my dotfiles. Let's see if this was a good idea... - StefanXeno

## 🛠️ Stack

| Tool | Purpose |
|---|---|
| [GNU Stow](https://www.gnu.org/software/stow/) | Symlink management |
| [Oh My Zsh](https://ohmyz.sh/) | Zsh framework |
| [Starship](https://starship.rs/) | Shell prompt |
| [mise](https://mise.jdx.dev/) | Tool version management |
| [tmux](https://github.com/tmux/tmux) + [TPM](https://github.com/tmux-plugins/tpm) | Terminal multiplexer |
| [fzf](https://github.com/junegunn/fzf) | Fuzzy finder |

## 📁 Structure

```
dotfiles/
├── AGENTS.md                   # Project rules for AI coding tools (opencode, Claude Code)
├── CLAUDE.md                   # Imports AGENTS.md for Claude Code
├── opencode.json               # Makes opencode load ai/rules/*.md in this repo
├── ai/
│   ├── rules/*.md              # Source of the path-scoped project rules (edit these)
│   ├── global/AGENTS.md        # Source of the personal rules for every project (edit this)
│   ├── skills/                 # Skills for all AI tools (add-global-rule, hypr-rice), linked to ~/.claude/skills
│   ├── link-skills             # Symlinks ai/skills/* into ~/.claude/skills (install.sh, make stow)
│   └── sync                    # Generates the per-tool copies; `--check` fails on drift
├── claude/
│   └── .claude/CLAUDE.md       # GENERATED -> ~/.claude/CLAUDE.md (personal rules)
├── git/
│   ├── .gitconfig              # Public-safe base config (SSH signing, aliases)
│   └── .config/git/ignore      # Global ignores (local AI agent settings and notes)
├── zsh/
│   ├── .zshrc                  # Shell orchestrator — sources ~/.zsh/*.zsh modules
│   ├── bin/
│   │   ├── cs-parse-cheatsheets.awk  # Markdown table parser for cs / Ctrl+H
│   │   ├── notify-send               # WSL/Linux notify-send shim (on PATH via ~/bin)
│   │   ├── claude-usage              # Claude 5h rate-limit usage for the starship prompt
│   │   ├── tmux-ai-status            # Claude usage + active AI model as tmux status segments
│   │   ├── hypr-*, hyprlock-media    # Hyprland helpers: tmux-aware focus, looks, power menu, autologin lock
│   │   └── wt-settings               # Sync Windows Terminal settings.json (push/pull)
│   └── .zsh/
│       ├── options.zsh         # History, shell options, environment
│       ├── fzf.zsh             # fzf defaults and key-binding options
│       ├── aliases.zsh         # Aliases and kubectl wrapper (`k`)
│       ├── tmux.zsh            # tmux helpers: ta, tn, tl
│       ├── cheatsheets.zsh     # cs / cso / Ctrl+H cheatsheet search
│       ├── completions.zsh     # Lazy-loaded tool completions
│       └── k9s-functions.zsh   # Custom k9s helper functions
├── shell-ai/                   # AI layer for the shell (see shell-ai/README.md)
│   ├── bin/
│   │   ├── ai                  # explain / autocomplete helpers (Ctrl+R, Ctrl+.)
│   │   ├── ai-chooser          # Provider, per-feature and model menu (Ctrl+,)
│   │   └── ai-lib.sh           # Provider config and state, shared by ai and ai-chooser (sourced)
│   └── .zsh/
│       └── ai.zsh              # Ollama host, opencode wrapper, Ctrl+, / Ctrl+. widgets, AI autosuggest
├── tmux/
│   └── .tmux.conf
├── nvim/
│   └── .config/nvim/           # init.lua, lua/config + lua/plugins, lazy-lock.json (VS Code-like: LSP, telescope, neo-tree)
├── opencode/
│   └── .config/opencode/       # opencode.json, AGENTS.md, global-rules.md (generated)
│       └── memory/             # Private opencode memory — gitignored, created by install.sh
├── lazygit/
│   └── .config/lazygit/        # config.yml (delta as diff pager)
├── hypr/ waybar/ ghostty/ ...  # Desktop packages (Hyprland, bar, terminal, launcher, themes), only
│                               # stowed where Hyprland is installed: DESKTOP_STOW_PACKAGES in install.sh
├── .pre-commit-config.yaml     # gitleaks + shellcheck + shfmt hooks (make hooks / make lint)
├── .editorconfig               # Indentation + shfmt options
├── Makefile                    # help, hooks, lint, fmt, secrets, stow, test
├── renovate.json               # Version bump PRs for mise pins, Actions, install.sh refs
├── docs/
│   ├── cheatsheets/            # Commands & aliases only (used by cs / Ctrl+H)
│   │   ├── tmux.md
│   │   ├── zsh-fzf.md
│   │   ├── ai.md               # Local AI: Ctrl+, / Ctrl+. / Ctrl+O, ai-chooser, opencode
│   │   ├── windows-terminal.md # Windows Terminal shortcuts, wt-settings
│   │   ├── hyprland.md         # Hyprland keys, mouse, compose key, bar (CachyOS desktop)
│   │   └── git.md
│   ├── tmux.md                 # Full tmux key binding reference
│   ├── zsh.md                  # Plugins, fzf bindings, shell options
│   ├── git.md                  # SSH signing setup, defaults, private config
│   ├── eac.md                  # EAC boot for anti-cheat games (power menu, bar, VRR, polkit)
│   └── system/                 # Files for /etc, installed by hand (polkit rule)
├── windows-terminal/
│   └── settings.json           # Windows Terminal config (synced via wt-settings, not stowed)
├── starship/
│   └── .config/
│       └── starship.toml
├── mise/
│   └── .config/
│       └── mise/
│           └── config.toml
├── test/                       # Docker-based test environment
│   ├── Dockerfile
│   ├── docker-compose.yml
│   └── run.sh
└── install.sh                  # Idempotent install script
```

Each top-level directory is a **Stow package** and can be installed independently:

```bash
stow --no-folding -t "$HOME" zsh     # install only zsh config
stow -D -t "$HOME" zsh               # remove only zsh config
```

## 📖 Cheatsheets

Quick command reference (searchable via `cs` / `Ctrl+H`):

- [tmux](docs/cheatsheets/tmux.md) — shell commands
- [zsh](docs/cheatsheets/zsh-fzf.md) — aliases and helpers
- [git](docs/cheatsheets/git.md) — aliases and signing commands
- [Hyprland](docs/cheatsheets/hyprland.md) — keys, mouse, compose key and bar on the CachyOS desktop

Detailed guides:

- [tmux keys & plugins](docs/tmux.md)
- [zsh & fzf](docs/zsh.md)
- [shell-ai: AI in the shell](shell-ai/README.md)
- [git setup](docs/git.md)
- [Desktop design system](docs/design.md) — colors, fonts, shapes and motion of the Hyprland desktop
- [EAC boot](docs/eac.md) — anti-cheat games (Fortnite) on CachyOS: power menu, bar indicator, polkit rule

## 🚀 Fresh Machine Setup

```bash
git clone git@github.com:StefanXeno/dotfiles.git ~/dotfiles
bash ~/dotfiles/install.sh
```

The install script handles:
- APT packages (`zsh`, `tmux`, `stow`, `bat`, `fd-find`, ...)
- Oh My Zsh + custom plugins
- Stow symlinks for all packages
- mise + all tools from `config.toml`
- Starship
- TPM (Tmux Plugin Manager)
- Local config templates

After install:

```bash
# 1. Fill in machine-specific git identity
vim ~/.gitconfig.local

# 2. Fill in private shell config
vim ~/.zshrc.local

# 3. Generate a signing key for this machine (see SSH Signing below)

# 4. Start a new shell session
exec zsh

# 5. Open tmux — plugins are pre-installed by install.sh (prefix + U to update)
tmux
```

Cheatsheets (`cs` / `Ctrl+H`) read from `docs/cheatsheets/` in the dotfiles clone.
`install.sh` sets `DOTFILES_DIR` in `~/.zshrc.local`; override if your clone lives elsewhere.

## 🔐 Private / Machine-Specific Config

Sensitive and machine-specific configuration is **never committed**.
`install.sh` creates templates for the local override files: `~/.gitconfig.local`, `~/.zshrc.local`,
`~/.tmux.local` (weather location of the tmux theme) and, with Hyprland, `~/.config/hypr/hyprland.local`
(monitor layout). Optional: `~/.config/hypr/weather.local` (one line, the place for the lock screen
weather) and `~/.config/ai/providers.local.json` (AI providers, see [shell-ai/README.md](shell-ai/README.md)).

### `~/.gitconfig.local`
```ini
[user]
    name       = Your Name
    email      = your@email.com
    signingkey = ~/.ssh/id_ed25519_signing_MACHINENAME.pub

[author]
    name  = Your Name
    email = your@email.com
```

### `~/.zshrc.local`
```zsh
# Work aliases, API keys, proxy settings, etc.
# export WORK_API_KEY=""
# alias vpn="sudo openconnect vpn.company.com"
```

## 🔑 SSH Signing Setup

Commits are signed with SSH keys. Each machine gets its own signing key
so you can see in the git log where a commit was made from.

```bash
# Generate a signing key for this machine
ssh-keygen -t ed25519 \
  -C "username@machinename" \
  -f ~/.ssh/id_ed25519_signing_MACHINENAME

# Add to allowed_signers
echo "your@email.com $(cat ~/.ssh/id_ed25519_signing_MACHINENAME.pub)" \
  >> ~/.ssh/allowed_signers

# Add the public key to GitHub:
# Settings → SSH and GPG keys → New signing key
```

Verify signing works:
```bash
git commit --allow-empty -m "test: verify SSH signing"
git log --show-signature -1
```

## 🤖 AI coding rules

One source feeds Claude Code and opencode:

| Edit | Generated (`make rules`) | Used by |
|---|---|---|
| `ai/rules/*.md` | `.claude/rules/*.md` | project rules; opencode loads `ai/rules/*.md` via `opencode.json` |
| `ai/global/AGENTS.md` | `~/.claude/CLAUDE.md`, `~/.config/opencode/global-rules.md` (Stow) | personal rules in every project |
| `AGENTS.md` (hand-written) | – | opencode and Claude Code (`CLAUDE.md` imports it) |
| `ai/skills/*/SKILL.md` | linked into `~/.claude/skills/` (`ai/link-skills`) | skills for both tools; `add-global-rule` extends the personal rules, `hypr-rice` styles the desktop |

A pre-commit hook regenerates the copies (the commit fails once if files changed) and CI runs `ai/sync --check`.

## 🧪 Testing

A Docker-based test environment is included so you can test changes
before applying them to a real machine:

```bash
# Full end-to-end test
./test/run.sh install

# Drop into zsh after successful install
./test/run.sh shell

# Debug with bash
./test/run.sh bash

# Force rebuild without cache
./test/run.sh rebuild

# Nuke everything and start fresh
./test/run.sh reset
```

## 📦 Adding a New Tool

```bash
# 1. Create a stow package directory
mkdir -p ~/dotfiles/newtool

# 2. Move the config file into the package
mv ~/.newtoolrc ~/dotfiles/newtool/.newtoolrc

# 3. Create the symlink via stow
cd ~/dotfiles && stow --no-folding -t "$HOME" newtool

# 4. Commit
git add . && git commit -m "feat: add newtool config"
```

## 🔄 Updating

```bash
cd ~/dotfiles
git pull
# Re-stow if new files were added
stow --no-folding -t "$HOME" zsh   # example
```

### Updating pinned mise tools

Infrastructure and daily-driver tools are **pinned** in `mise/.config/mise/config.toml`.
Misc tools (`jqp`, `dotenvx`, `qdns`, `s3cmd`, `pipx`) stay on `latest`.
[Renovate](https://docs.renovatebot.com/) (`renovate.json`) opens PRs for mise pins, GitHub Actions
and the `# renovate:`-marked refs in `install.sh` — it needs the Renovate GitHub App on the repo.

```bash
# See available versions for a tool
mise ls-remote terraform

# Bump the pin in config.toml, then install
mise install

# Upgrade only the "latest" tools
mise upgrade jqp dotenvx qdns pipx
```

### Updating pinned OMZ custom plugins

Custom plugins are **pinned** in `install.sh` → `OMZ_CUSTOM_PLUGIN_REFS` and cloned during install.

```bash
# Bump the pin in install.sh, then re-run install (or git -C the plugin dir checkout)
bash ~/dotfiles/install.sh
```

### Updating pinned Oh My Zsh core

OMZ itself is **pinned** in `install.sh` → `OMZ_REF` (commit SHA on `ohmyzsh/ohmyzsh`).

```bash
# Bump OMZ_REF in install.sh, remove ~/.oh-my-zsh, then re-run install
rm -rf ~/.oh-my-zsh
bash ~/dotfiles/install.sh
```

### Updating pinned TPM plugins

tmux plugins are **pinned** in `install.sh` → `TPM_PLUGIN_REFS` and cloned during install.

```bash
# Bump the pin in install.sh, then re-run install (or clone manually)
bash ~/dotfiles/install.sh

# Or update to latest inside tmux (does not change install.sh pins)
# prefix + U
```

### Repo checks and git hooks

```bash
make hooks     # install the pre-commit (staged) and pre-push (unpushed commits) gitleaks hooks
make lint      # shellcheck + shfmt + gitleaks on every file
make fmt       # format shell scripts (options come from .editorconfig)
make secrets   # gitleaks over the full history and the working tree
```

`install.sh` runs `pre-commit install` automatically. The hooks use the tools pinned in
`mise/.config/mise/config.toml`, so run them from a shell where mise is activated.
