# dotfiles

Public GNU Stow dotfiles for Ubuntu (native and WSL2) and Arch / CachyOS: zsh + oh-my-zsh, tmux, starship, mise,
git, Neovim, lazygit, opencode, a Hyprland desktop, plus a provider-agnostic AI layer for the shell
(`shell-ai/`: local Ollama, on the Windows host under WSL, or any OpenAI-compatible server).

## Layout
- Top-level directories are Stow packages mirroring `~/...`, listed in `install.sh`:
  `STOW_PACKAGES` everywhere, `DESKTOP_STOW_PACKAGES` (hypr, waybar, ghostty, walker, swaync,
  themes, ...) only where Hyprland is installed. Stow with `stow --no-folding -d ~/dotfiles -t ~ <package>`;
  new files or packages need a re-stow (`make stow`).
- Not stowed: `docs/`, `test/`, `ai/`, `install.sh`, `windows-terminal/` (synced with
  `zsh/bin/wt-settings`) and the tooling files in the root.
- `zsh/bin/*` and `shell-ai/bin/*` end up in `~/bin`; `zsh/.zsh/*.zsh` and `shell-ai/.zsh/ai.zsh` are the
  modules `zsh/.zshrc` loads.

## Commands
- `make lint` (shellcheck, shfmt, gitleaks on every file), `make secrets`, `make rules`,
  `make test` (Docker end-to-end install, see `./test/run.sh help`), `make hooks`.

## Rules
- Detailed, path-scoped rules are in `ai/rules/*.md`. opencode loads them through
  `opencode.json`; Claude Code uses generated copies in `.claude/rules/`. Personal rules for
  every project: `ai/global/AGENTS.md`.
- Edit the sources, then run `make rules`. Never edit generated files; a pre-commit hook and CI
  fail when they drift.

## Always
- Never commit secrets or private data (`*.local`, `.env`, `.ssh`, the opencode memory in
  `opencode/.config/opencode/memory/`, wallpapers in `hypr/.config/hypr/wallpapers/`). `make secrets`
  must stay clean.
- Bash scripts pass `shellcheck -x` and `shfmt`. Pin tool versions (mise, refs in `install.sh`).
  Comments in English. Keep diffs minimal and match the surrounding style.
