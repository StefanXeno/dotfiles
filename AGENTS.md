# dotfiles

Public GNU Stow dotfiles for Ubuntu (native and WSL2) and Arch / CachyOS: zsh + oh-my-zsh, tmux, starship, mise,
git, Neovim, lazygit, opencode, a Hyprland desktop, plus a local AI layer (Ollama on localhost on native
Linux, on the Windows host under WSL).

## Layout
- Top-level directories are Stow packages mirroring `~/...`, listed in `install.sh`:
  `STOW_PACKAGES` everywhere, `DESKTOP_STOW_PACKAGES` (hypr, waybar, ghostty, walker, swaync,
  themes, ...) only where Hyprland is installed. Stow with `stow --no-folding -d ~/dotfiles -t ~ <package>`;
  new files or packages need a re-stow (`make stow`).
- Not stowed: `docs/`, `test/`, `ai/`, `install.sh`, `windows-terminal/` (synced with
  `zsh/bin/wt-settings`) and the tooling files in the root.
- `zsh/bin/*` ends up in `~/bin`; `zsh/.zsh/*.zsh` are the modules `zsh/.zshrc` loads.

## Commands
- `make lint` (shellcheck, shfmt, gitleaks on every file), `make secrets`, `make rules`,
  `make test` (Docker end-to-end install, see `./test/run.sh help`), `make hooks`.

## Rules
- Detailed, path-scoped rules are in `ai/rules/*.md`. opencode loads them through
  `opencode.json`; Claude Code and Cursor use generated copies in `.claude/rules/` and
  `.cursor/rules/`. Personal rules for every project: `ai/global/AGENTS.md`.
- Edit the sources, then run `make rules`. Never edit generated files; a pre-commit hook and CI
  fail when they drift.

## Always
- Never commit secrets or private data (`*.local`, `.env`, `.ssh`, the opencode memory in
  `opencode/.config/opencode/memory/`, wallpapers in `hypr/.config/hypr/wallpapers/`). `make secrets`
  must stay clean.
- Bash scripts pass `shellcheck -x` and `shfmt`. Pin tool versions (mise, refs in `install.sh`).
  Comments in English. Keep diffs minimal and match the surrounding style.
