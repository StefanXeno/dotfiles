---
description: Stow package layout, secrets policy, and dotfiles repo structure
---
<!-- Generated from ai/rules/dotfiles-architecture.md by ai/sync - edit the source, not this file. -->

# Dotfiles Architecture

## Stow packages

- Top-level dirs (`git/`, `zsh/`, `shell-ai/`, `tmux/`, `starship/`, `mise/`, `nvim/`, `opencode/`, `lazygit/`, `claude/`) are **Stow packages** — mirror `~/$path` inside each package.
- Desktop packages (`hypr/`, `waybar/`, `ghostty/`, `walker/`, `swaync/`, `gtk/`, `qt6ct/`, `uwsm/`, `xcompose/`) are listed in `DESKTOP_STOW_PACKAGES` and only stowed where Hyprland is installed (not on WSL). The Hyprland config is Lua (`hyprland.lua` + `config/*.lua`), based on the CachyOS defaults. The desktop theme is Dracula everywhere; GTK settings that live in dconf are set by `configure_desktop_theme` in `install.sh`.
- New packages: add dir + entry in `STOW_PACKAGES` (or `DESKTOP_STOW_PACKAGES`) in `install.sh`.
- Always stow with: `stow --no-folding -d "$DOTFILES_DIR" -t "$HOME" <package>` (`--no-folding` is required for shared `~/.config/`).

## Not stowed

These live only in the repo clone (stow only ever runs on the package directories): `docs/`, `test/`, `ai/`, `install.sh`, `README.md`, `.github/`, `windows-terminal/` (synced with `zsh/bin/wt-settings`), and the tooling files in the root (`Makefile`, `.pre-commit-config.yaml`, `.editorconfig`, `renovate.json`, `AGENTS.md`, `CLAUDE.md`, `opencode.json`).

`docs/cheatsheets/` is **not** symlinked — `cs` / `Ctrl+H` need `DOTFILES_DIR` (default `~/dotfiles`, set in `~/.zshrc.local` by `install.sh`).

## Secrets and local overrides

Never commit: `*.local`, `.env`, `.shellsecrets`, anything under `.ssh/`.

| Public (repo) | Private (per machine) |
|---|---|
| `git/.gitconfig` | `~/.gitconfig.local` |
| `zsh/.zshrc` + modules | `~/.zshrc.local` |
| `hypr/.config/hypr/` | `~/.config/hypr/hyprland.local` (Lua: monitor outputs, layout, scale) |
| `zsh/bin/hypr-look` (look → wallpaper file name) | `~/.config/hypr/wallpapers/` (the images; gitignored, never commit wallpapers) |
| `opencode/.config/opencode/` (config, rules) | `opencode/.config/opencode/memory/` (gitignored; `install.sh` creates it empty, the Docker test never copies it) |

## After changes

- Config edits via symlinks: `git pull` + `exec zsh` is usually enough.
- Re-stow only when **new files** or **new packages** are added (`make stow` stows every package in `STOW_PACKAGES`, plus `DESKTOP_STOW_PACKAGES` where Hyprland is installed).
- Re-run `install.sh` only for pinned tooling (OMZ, TPM, mise, APT) — not for normal config edits.
