#!/usr/bin/env bash
# ============================================================
# Dotfiles Install Script
# Supports: Ubuntu 22.04+ (native & WSL2), Arch Linux / CachyOS
# Usage:    bash ~/dotfiles/install.sh
# ============================================================

set -euo pipefail
IFS=$'\n\t'
# Predictable permissions: `docker exec` in rootless Docker starts with umask 0000, which makes
# everything we create world-writable (oh-my-zsh then refuses to load its completions).
umask 022
export PATH="$HOME/.local/bin:$PATH"

# ---------- Constants ----------

DOTFILES_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
BACKUP_DIR="$HOME/.dotfiles_backup_$(date +%Y%m%d_%H%M%S)"

# OMZ custom plugins to clone (name → git URL)
declare -A OMZ_CUSTOM_PLUGINS=(
    ["zsh-autosuggestions"]="https://github.com/zsh-users/zsh-autosuggestions"
    ["zsh-syntax-highlighting"]="https://github.com/zsh-users/zsh-syntax-highlighting"
)

# Pin plugin versions for reproducible installs (empty = latest)
declare -A OMZ_CUSTOM_PLUGIN_REFS=(
    # renovate: datasource=github-tags depName=zsh-users/zsh-autosuggestions
    ["zsh-autosuggestions"]="v0.7.1"
    # renovate: datasource=github-tags depName=zsh-users/zsh-syntax-highlighting
    ["zsh-syntax-highlighting"]="0.8.0"
)

# Pin OMZ core for reproducible installs (ohmyzsh/ohmyzsh commit SHA, bumped by Renovate)
OMZ_REF="677a4592b18c08ddea737f8aca70bac0e9fc9313"

# TPM plugins (directory name under ~/.tmux/plugins/ → git URL)
declare -A TPM_PLUGINS=(
    ["tpm"]="https://github.com/tmux-plugins/tpm"
    ["tmux-sensible"]="https://github.com/tmux-plugins/tmux-sensible"
    ["tmux-yank"]="https://github.com/tmux-plugins/tmux-yank"
    ["tmux-notify"]="https://github.com/rickstaa/tmux-notify"
    ["tmux"]="https://github.com/dracula/tmux"
)

# Pin TPM plugin versions (empty = latest)
declare -A TPM_PLUGIN_REFS=(
    # renovate: datasource=github-tags depName=tmux-plugins/tpm
    ["tpm"]="v3.1.0"
    # renovate: datasource=github-tags depName=tmux-plugins/tmux-sensible
    ["tmux-sensible"]="v3.0.0"
    # renovate: datasource=github-tags depName=tmux-plugins/tmux-yank
    ["tmux-yank"]="v2.3.0"
    # renovate: datasource=github-tags depName=rickstaa/tmux-notify
    ["tmux-notify"]="v1.6.0"
    # renovate: datasource=github-tags depName=dracula/tmux
    ["tmux"]="v3.3.1"
)

# Stow packages to install (= top-level directories in this repo)
STOW_PACKAGES=(git zsh shell-ai tmux starship mise nvim opencode lazygit claude btop fastfetch)
# Desktop packages, stowed only where Hyprland is installed (not on WSL or servers)
DESKTOP_STOW_PACKAGES=(hypr waybar ghostty walker swaync gtk qt6ct qt5ct kvantum kde fontconfig swayosd cava vesktop uwsm xcompose)

MISE_CORE_TOOLS=(
    fzf    # Used in .zshrc for Ctrl+R / Ctrl+T / Alt+C key bindings
    direnv # Used in .zshrc: eval "$(direnv hook zsh)"
    usage  # Required by mise for shell completions
)

# ---------- Helpers ----------

log() { echo -e "\033[0;32m[✓]\033[0m $*"; }
warn() { echo -e "\033[0;33m[!]\033[0m $*"; }
err() {
    echo -e "\033[0;31m[✗]\033[0m $*" >&2
    exit 1
}
info() { echo -e "\033[0;34m[→]\033[0m $*"; }
section() { echo -e "\n\033[1;35m══ $* ══\033[0m"; }

is_wsl() { grep -qi microsoft /proc/version 2>/dev/null; }
# Detect if running inside a Docker container.
# Docker always creates this file in the root filesystem.
is_docker() { [[ -f /.dockerenv ]]; }
command_exists() { command -v "$1" &>/dev/null; }

# Backup a file/dir if it exists and is not already a symlink into this repo. Foreign symlinks
# count too (e.g. nwg-look links ~/.config/gtk-4.0/gtk.css to the theme), stow refuses them.
# Preserves paths relative to $HOME so e.g. ~/.config/mise/config.toml does not
# collide with another file named config.toml from a different directory.
backup_if_exists() {
    local target="$1" rel backup_dest
    if [[ -L "$target" && "$(readlink -f "$target")" == "$DOTFILES_DIR"/* ]]; then
        return
    fi
    if [[ -e "$target" || -L "$target" ]]; then
        if [[ "$target" == "$HOME"/* ]]; then
            rel="${target#"$HOME"/}"
        else
            # Fallback for targets outside $HOME (should not happen via stow)
            rel="${target#/}"
        fi
        backup_dest="$BACKUP_DIR/$rel"
        mkdir -p "$(dirname "$backup_dest")"
        warn "Backing up: $target → $backup_dest"
        cp -a "$target" "$backup_dest"
        rm -rf "$target"
    fi
}

# Backup all files that a stow package would try to create symlinks for.
# This prevents stow from failing with "existing target" errors.
backup_stow_conflicts() {
    local package="$1"
    local package_dir="$DOTFILES_DIR/$package"

    # Find all files (not dirs) in the package and calculate their target paths
    while IFS= read -r src_file; do
        local rel_path="${src_file#"$package_dir/"}"
        local target="$HOME/$rel_path"
        # Stow's default ignore list: these never become links, so there is nothing to back up.
        case "$rel_path" in
            README.* | LICENSE.* | COPYING) continue ;;
        esac
        backup_if_exists "$target"
    done < <(find "$package_dir" -type f)
}

# ---------- 1. System Packages ----------

install_system_packages() {
    if command_exists pacman; then
        install_pacman_packages
    elif command_exists apt-get; then
        install_apt_packages
    else
        err "Neither pacman nor apt-get found — unsupported distro."
    fi
}

install_apt_packages() {
    section "APT Packages"

    sudo apt-get update -qq

    local packages=(
        git
        curl
        wget
        stow
        zsh
        tmux
        fd-find          # 'fd' file finder (available as 'fdfind' on Ubuntu)
        bat              # Better 'cat' (available as 'batcat' on Ubuntu)
        tree             # Directory tree viewer (used in fzf preview)
        xclip            # Clipboard tool (for non-WSL systems)
        python3-venv     # Required by mise pipx backends (azure-cli, pipx tool)
        python3-pygments # Syntax highlighting for the OMZ colorize plugin
        source-highlight # Syntax highlighting for 'less' (LESSOPEN)
        sl               # Important. Very important.
        unzip
        build-essential
    )

    sudo apt-get install -y "${packages[@]}"
    log "APT packages installed."
}

# Same tools as install_apt_packages, with Arch package names.
install_pacman_packages() {
    section "pacman Packages"

    local packages=(
        git
        curl
        wget
        stow
        zsh
        tmux
        fd
        bat
        tree             # Directory tree viewer (used in fzf preview)
        wl-clipboard     # Clipboard tool (Wayland)
        python           # Includes venv, required by mise pipx backends
        python-pygments  # Syntax highlighting for the OMZ colorize plugin
        source-highlight # Syntax highlighting for 'less' (LESSOPEN)
        sl               # Important. Very important.
        unzip
        base-devel
        starship # Packaged on Arch, so install_starship skips the curl installer
    )

    sudo pacman -S --needed --noconfirm "${packages[@]}"
    log "pacman packages installed."
}

# ---------- 2. Oh-My-Zsh ----------

install_omz() {
    section "Oh-My-Zsh"

    if [[ -d "$HOME/.oh-my-zsh/.git" ]]; then
        if [[ "$(git -C "$HOME/.oh-my-zsh" rev-parse HEAD 2>/dev/null)" == "$OMZ_REF" ]]; then
            log "Oh-My-Zsh already at the pinned ref — skipping."
            return
        fi
        info "Updating Oh-My-Zsh to the pinned ref ${OMZ_REF}..."
        git -C "$HOME/.oh-my-zsh" fetch --quiet --depth 1 origin "$OMZ_REF" \
            || err "Failed to fetch oh-my-zsh at ref: ${OMZ_REF}"
        git -C "$HOME/.oh-my-zsh" checkout --quiet FETCH_HEAD
        log "Oh-My-Zsh updated."
        return
    fi
    if [[ -d "$HOME/.oh-my-zsh" ]]; then
        log "Oh-My-Zsh already installed (not a git checkout) — skipping."
        return
    fi

    info "Installing Oh-My-Zsh (ref: ${OMZ_REF})..."

    local omz_dir="$HOME/.oh-my-zsh"
    local omz_url="https://github.com/ohmyzsh/ohmyzsh.git"

    # Pin via shallow fetch — the upstream install.sh only accepts branch/tag names
    # in BRANCH, not arbitrary commit SHAs.
    git init "$omz_dir"
    git -C "$omz_dir" remote add origin "$omz_url"
    if ! git -C "$omz_dir" fetch --depth 1 origin "$OMZ_REF"; then
        err "Failed to fetch oh-my-zsh at ref: ${OMZ_REF}"
    fi
    git -C "$omz_dir" checkout --quiet FETCH_HEAD

    if [[ -d "$omz_dir" ]]; then
        log "Oh-My-Zsh installed."
    else
        err "Oh-My-Zsh directory not found after install — something went wrong."
    fi
}

# ---------- 3. OMZ Custom Plugins ----------

install_omz_plugins() {
    section "OMZ Custom Plugins"

    local custom_plugins_dir="${ZSH_CUSTOM:-$HOME/.oh-my-zsh/custom}/plugins"
    mkdir -p "$custom_plugins_dir"

    for plugin_name in "${!OMZ_CUSTOM_PLUGINS[@]}"; do
        local plugin_url="${OMZ_CUSTOM_PLUGINS[$plugin_name]}"
        local plugin_dir="$custom_plugins_dir/$plugin_name"

        local plugin_ref="${OMZ_CUSTOM_PLUGIN_REFS[$plugin_name]:-}"

        if [[ -d "$plugin_dir" ]]; then
            info "Plugin '$plugin_name' already installed — updating..."
            if [[ -n "$plugin_ref" ]]; then
                # The shallow clone only knows the tag it was cloned at: fetch the pinned one.
                git -C "$plugin_dir" fetch --quiet --depth 1 origin tag "$plugin_ref"
                git -C "$plugin_dir" checkout --quiet "$plugin_ref"
            else
                git -C "$plugin_dir" pull --quiet
            fi
        else
            info "Installing plugin: $plugin_name"
            if [[ -n "$plugin_ref" ]]; then
                git clone --depth=1 --branch "$plugin_ref" "$plugin_url" "$plugin_dir"
            else
                git clone --depth=1 "$plugin_url" "$plugin_dir"
            fi
        fi
    done

    log "OMZ custom plugins ready."
}

# ---------- 4. mise ----------

install_mise() {
    section "mise"

    # ── Install mise binary ──────────────────────────────────────────────────
    if command_exists mise; then
        log "mise already installed — skipping."
    else
        info "Installing mise..."
        curl -fsSL https://mise.run | sh
        log "mise installed."
    fi

    # ── Core tools — fatal if any of these fail ──────────────────────────────
    # These are required for the shell to function (fzf key bindings, direnv hook, etc.)
    info "Installing core tools..."
    for tool in "${MISE_CORE_TOOLS[@]}"; do
        info "  → $tool"
        if ! mise install "$tool"; then
            err "Failed to install core tool: $tool — cannot continue."
        fi
    done
    log "Core tools installed."

    # ── All remaining tools — non-fatal ──────────────────────────────────────
    # Runs 'mise install' for everything defined in config.toml.
    # Individual failures (e.g. azure-cli) are logged but don't stop the install.
    info "Installing all remaining tools..."
    if mise install 2>/tmp/mise_install.err; then
        log "All tools installed."
    else
        warn "Some tools failed to install — this is non-fatal."
        warn "Failed output:"
        # Indent the mise error output for readability
        sed 's/^/    /' /tmp/mise_install.err | grep -i "error" || true
        warn "Re-run manually later: mise install <toolname>"
    fi
}

# ---------- 5. Starship ----------

install_starship() {
    section "Starship"

    if command_exists starship; then
        log "Starship already installed — skipping."
        return
    fi

    info "Installing Starship..."
    curl -fsSL https://starship.rs/install.sh | sh -s -- --yes
    log "Starship installed."
}

# ---------- 6. TPM (Tmux Plugin Manager) ----------

install_tpm() {
    section "TPM (Tmux Plugin Manager)"

    local plugins_dir="$HOME/.tmux/plugins"
    mkdir -p "$plugins_dir"

    for plugin_name in "${!TPM_PLUGINS[@]}"; do
        local plugin_url="${TPM_PLUGINS[$plugin_name]}"
        local plugin_dir="$plugins_dir/$plugin_name"
        local plugin_ref="${TPM_PLUGIN_REFS[$plugin_name]:-}"

        if [[ -d "$plugin_dir" ]]; then
            info "TPM plugin '$plugin_name' already installed — updating..."
            if [[ -n "$plugin_ref" ]]; then
                # The shallow clone only knows the tag it was cloned at: fetch the pinned one.
                git -C "$plugin_dir" fetch --quiet --depth 1 origin tag "$plugin_ref"
                git -C "$plugin_dir" checkout --quiet "$plugin_ref"
            else
                git -C "$plugin_dir" pull --quiet
            fi
        else
            info "Installing TPM plugin: $plugin_name"
            if [[ -n "$plugin_ref" ]]; then
                git clone --depth=1 --branch "$plugin_ref" "$plugin_url" "$plugin_dir"
            else
                git clone --depth=1 "$plugin_url" "$plugin_dir"
            fi
        fi
    done

    log "TPM and plugins ready (pinned in install.sh → TPM_PLUGIN_REFS)."
    info "In tmux: prefix + U updates plugins to latest; bump pins in install.sh for reproducible installs."
}

# ---------- 6b. WSL Windows Toast Notifications ----------

install_wsl_notify() {
    if ! is_wsl; then
        return
    fi

    section "WSL Notifications (wsl-notify-send)"

    local dest="$HOME/bin/wsl-notify-send.exe"
    local version="v0.1.871612270"
    local arch zip_url tmp_zip answer

    if [[ -x "$dest" ]]; then
        log "wsl-notify-send.exe already installed — skipping."
        return
    fi

    # Docker CI and non-interactive shells cannot prompt — skip quietly
    if is_docker || [[ ! -t 0 ]]; then
        info "Non-interactive install — skipping optional wsl-notify-send."
        info "Re-run install.sh in an interactive WSL session to opt in."
        return
    fi

    echo ""
    echo "  wsl-notify-send is an optional Windows .exe that lets tools like"
    echo "  tmux-notify show native Windows toast notifications from WSL."
    echo "  The ~/bin/notify-send wrapper uses it when present."
    echo ""
    warn "  On managed PCs, Group Policy / AppLocker may block unknown executables."
    warn "  If blocked, Windows often reports this as 'Invalid argument' from WSL."
    echo ""
    read -r -p "  Install wsl-notify-send.exe to ~/bin/? [y/N] " answer
    if [[ ! "$answer" =~ ^[Yy]([Ee][Ss])?$ ]]; then
        info "Skipped wsl-notify-send (install anytime by re-running install.sh)."
        return
    fi

    case "$(uname -m)" in
        x86_64) arch="amd64" ;;
        i686 | i386) arch="386" ;;
        *)
            warn "No wsl-notify-send build for $(uname -m) — install manually if needed."
            return
            ;;
    esac

    zip_url="https://github.com/stuartleeks/wsl-notify-send/releases/download/${version}/wsl-notify-send_windows_${arch}.zip"
    tmp_zip="$(mktemp)"

    info "Downloading wsl-notify-send ${version} (${arch})..."
    if ! curl -fsSL "$zip_url" -o "$tmp_zip"; then
        warn "Failed to download wsl-notify-send — tmux-notify toasts will not work on WSL."
        warn "Manual install: https://github.com/stuartleeks/wsl-notify-send/releases"
        rm -f "$tmp_zip"
        return
    fi

    unzip -qo "$tmp_zip" -d "$HOME/bin"
    rm -f "$tmp_zip"
    chmod +x "$dest"

    log "wsl-notify-send installed to ~/bin/"
    info "Test: notify-send \"Hello\" \"from WSL\""
}

# ---------- 6c. Windows Terminal Settings ----------

# Not stowed: Windows Terminal cannot rely on a symlink into WSL at startup,
# so the repo copy is pushed (with a backup of the live file) via wt-settings.
install_windows_terminal() {
    if ! is_wsl || is_docker; then
        return
    fi

    section "Windows Terminal Settings"

    local wt_settings="$DOTFILES_DIR/zsh/bin/wt-settings"

    if "$wt_settings" status >/dev/null 2>&1; then
        log "Windows Terminal settings already in sync — skipping."
        return
    fi

    if ! "$wt_settings" push; then
        warn "Could not sync Windows Terminal settings — run 'wt-settings push' manually."
    fi
}

# ---------- 6d. Git hooks ----------

# pre-commit + pre-push hooks (gitleaks, shellcheck, shfmt) — see .pre-commit-config.yaml.
# Needs the mise tools, so it runs after install_mise.
install_git_hooks() {
    if is_docker || [[ ! -d "$DOTFILES_DIR/.git" ]]; then
        return
    fi

    section "Git Hooks"

    if ! command_exists pre-commit; then
        warn "pre-commit not found — run 'mise install' and then 'make hooks'."
        return
    fi

    (cd "$DOTFILES_DIR" && pre-commit install) || warn "Could not install git hooks — run 'make hooks' manually."
}

# ---------- 7. Stow Dotfiles ----------

stow_dotfiles() {
    section "Stow Dotfiles"

    mkdir -p "$HOME/bin"

    # Private opencode memory: gitignored, so it does not exist on a fresh clone.
    local memory_file="$DOTFILES_DIR/opencode/.config/opencode/memory/memory.md"
    if [[ ! -f "$memory_file" ]]; then
        mkdir -p "${memory_file%/*}"
        printf '# Memory\n\n' >"$memory_file"
        log "Created empty opencode memory (local only, gitignored)."
    fi

    local bin_script
    for bin_script in zsh/bin/{notify-send,wt-settings,claude-usage,claude-automode,tmux-ai-status,hypr-nav,hyprpm-sync,hypr-look,hypr-power,hypr-autolock,hypr-apps,hypr-clipboard,hypr-nightlight,hypr-shot,hyprlock-media,spotify-start,waybar-shows} shell-ai/bin/{ai,ai-chooser}; do
        # Only when needed: chmod fails with EPERM on files we do not own (rootless Docker maps
        # the host user to root, so the repo mount is not owned by the container user).
        if [[ -f "$DOTFILES_DIR/$bin_script" && ! -x "$DOTFILES_DIR/$bin_script" ]]; then
            chmod +x "$DOTFILES_DIR/$bin_script"
        fi
    done

    local -a packages=("${STOW_PACKAGES[@]}")
    if command_exists Hyprland; then
        packages+=("${DESKTOP_STOW_PACKAGES[@]}")
    fi

    # Links left behind by files that moved or were renamed in the repo (stow only manages
    # files that still exist). Only dangling links that point into this repo are removed.
    find "$HOME/bin" "$HOME/.zsh" -maxdepth 1 -xtype l -lname "*${DOTFILES_DIR##*/}/*" -delete 2>/dev/null || true

    for package in "${packages[@]}"; do
        info "Stowing: $package"

        # Back up any conflicting files before stowing
        backup_stow_conflicts "$package"

        # --no-folding: always symlink individual files, never entire directories.
        #               Critical for ~/.config/ since other apps also write there.
        # -d: source directory (our dotfiles repo)
        # -t: target directory (home directory)
        stow --no-folding -d "$DOTFILES_DIR" -t "$HOME" "$package"

        log "Stowed: $package"
    done

    if [[ -d "$BACKUP_DIR" ]]; then
        warn "Some files were backed up to: $BACKUP_DIR"
        warn "Review them and delete the backup dir when you're done."
    fi
}

# ---------- 7b. AI Skills ----------

# Skills live in ai/skills/ and are linked into ~/.claude/skills/ (Claude Code and opencode
# both read it). Needs no mise tool, so it can run right after stow.
link_ai_skills() {
    section "AI Skills"
    "$DOTFILES_DIR/ai/link-skills"
}

# ---------- 7b2. Desktop theme ----------

# GTK apps read the theme from dconf (gsettings), which stow cannot manage. The theme packages
# (Dracula GTK and icons) come from atlas-setup; the Bibata-Modern-Ice cursor (with its hyprcursor
# files) lives in ~/.local/share/icons, installed by hand. Only where Hyprland is installed.
configure_desktop_theme() {
    if ! command_exists Hyprland || ! command_exists gsettings; then
        return
    fi
    section "Desktop Theme"
    local key value
    for key in gtk-theme:Dracula icon-theme:Dracula cursor-theme:Bibata-Modern-Ice color-scheme:prefer-dark \
        "font-name:Mona Sans 11" "document-font-name:Mona Sans 11" "monospace-font-name:MonaspiceNe Nerd Font 11"; do
        value="${key#*:}"
        key="${key%%:*}"
        gsettings set org.gnome.desktop.interface "$key" "$value"
    done
    log "GTK theme and icons set to Dracula, cursor to Bibata-Modern-Ice, interface font to Mona Sans."
}

# Firefox opens links and local HTML files (xdg-open, other apps). Chrome registers itself for
# text/html, so the defaults are set explicitly; ~/.config/mimeapps.list is not stowed because apps
# rewrite it. Only on the Hyprland desktop.
configure_default_apps() {
    if ! command_exists Hyprland || ! command_exists xdg-mime || ! command_exists firefox; then
        return
    fi
    section "Default Apps"
    # Refuses while $BROWSER is set (uwsm/env sets it to firefox already)
    xdg-settings set default-web-browser firefox.desktop 2>/dev/null || true
    xdg-mime default firefox.desktop text/html application/xhtml+xml x-scheme-handler/http \
        x-scheme-handler/https x-scheme-handler/about x-scheme-handler/unknown
    log "Firefox is the default browser."
}

# ---------- 7c. Claude Code statusLine ----------

# `claude-usage record` is the statusLine command that feeds the 5-hour usage shown in the prompt
# and the tmux status bar. ~/.claude/settings.json stays a local file (Claude Code stores hooks,
# env and permissions there), so the entry is merged in instead of stowed. Needs jq (mise), so it
# runs after install_mise. An existing statusLine is left alone.
configure_claude_statusline() {
    section "Claude Code statusLine"

    local settings="$HOME/.claude/settings.json" tmp
    if ! command_exists jq; then
        warn "jq not found — skipping the Claude Code statusLine."
        return
    fi
    mkdir -p "${settings%/*}"
    [[ -f "$settings" ]] || echo '{}' >"$settings"

    if jq -e 'has("statusLine")' "$settings" >/dev/null 2>&1; then
        log "Claude Code statusLine already configured — skipping."
        return
    fi

    tmp="$(mktemp "$settings.XXXXXX")"
    if jq '. + {statusLine: {type: "command", command: "claude-usage record"}}' "$settings" >"$tmp"; then
        mv "$tmp" "$settings"
        log "Added the claude-usage statusLine to $settings"
    else
        rm -f "$tmp"
        warn "Could not update $settings — add the statusLine manually."
    fi
}

# ---------- 8. Create Local Template Files ----------

create_local_templates() {
    section "Local Config Templates"

    # .zshrc.local — private shell config
    if [[ ! -f "$HOME/.zshrc.local" ]]; then
        info "Creating ~/.zshrc.local template..."
        cat >"$HOME/.zshrc.local" <<'EOF'
# ~/.zshrc.local
# Machine-specific and private shell config.
# This file is NOT tracked in git.

# --- Identity ---
# export WORK_EMAIL="you@company.com"

# --- Work aliases ---
# alias vpn="sudo openconnect vpn.company.com"

# --- API Keys / Secrets ---
# export SOME_API_KEY=""

# --- Proxy (if needed) ---
# export HTTP_PROXY=""
# export HTTPS_PROXY=""
# export NO_PROXY="localhost,127.0.0.1"
EOF
        cat >>"$HOME/.zshrc.local" <<EOF

# --- Dotfiles path (for cs / Ctrl+H cheatsheet search) ---
export DOTFILES_DIR="$DOTFILES_DIR"
EOF
        log "Created ${HOME}/.zshrc.local"
    else
        if ! grep -qE '^export DOTFILES_DIR=' "$HOME/.zshrc.local" 2>/dev/null; then
            info "Adding DOTFILES_DIR to ~/.zshrc.local..."
            cat >>"$HOME/.zshrc.local" <<EOF

# --- Dotfiles path (for cs / Ctrl+H cheatsheet search) ---
export DOTFILES_DIR="$DOTFILES_DIR"
EOF
            log "Updated ${HOME}/.zshrc.local with DOTFILES_DIR"
        else
            log "${HOME}/.zshrc.local already exists — skipping."
        fi
    fi

    # .gitconfig.local — private git config
    if [[ ! -f "$HOME/.gitconfig.local" ]]; then
        info "Creating ~/.gitconfig.local template..."
        cat >"$HOME/.gitconfig.local" <<'EOF'
# ~/.gitconfig.local
# Machine-specific git config.
# This file is NOT tracked in git.
#
# REQUIRED: Fill in your details before committing anything!

[user]
    name  = Stefan
    email = your@email.com
    # Path to the PUBLIC KEY (.pub) of this machine's signing key.
    # See README.md for how to generate a per-machine SSH signing key.
    signingkey = ~/.ssh/id_ed25519_signing_MACHINENAME.pub
EOF
        log "Created ${HOME}/.gitconfig.local"
    else
        log "${HOME}/.gitconfig.local already exists — skipping."
    fi

    # .tmux.local — private tmux settings (weather location of the Dracula theme)
    if [[ ! -f "$HOME/.tmux.local" ]]; then
        cat >"$HOME/.tmux.local" <<'EOF'
# ~/.tmux.local
# Machine-specific tmux config, sourced by ~/.tmux.conf before the plugins load.
# This file is NOT tracked in git.

# set -g @dracula-fixed-location "Berlin"
EOF
        log "Created ${HOME}/.tmux.local"
    fi

    # ~/.ssh/allowed_signers — required for local signature verification
    if [[ ! -f "$HOME/.ssh/allowed_signers" ]]; then
        mkdir -p "$HOME/.ssh"
        chmod 700 "$HOME/.ssh"
        touch "$HOME/.ssh/allowed_signers"
        chmod 600 "$HOME/.ssh/allowed_signers"
        info "Created ~/.ssh/allowed_signers (empty — add your public keys here)"
        info "Format: 'your@email.com ssh-ed25519 AAAA... key-comment'"
    fi

    # ~/.config/hypr/hyprland.local — machine-specific monitor layout (only with Hyprland)
    if command_exists Hyprland && [[ ! -f "$HOME/.config/hypr/hyprland.local" ]]; then
        mkdir -p "$HOME/.config/hypr"
        cat >"$HOME/.config/hypr/hyprland.local" <<'EOF'
-- ~/.config/hypr/hyprland.local
-- Machine-specific Hyprland config (Lua), loaded right after config/variables.lua.
-- This file is NOT tracked in git. Output names: hyprctl monitors
-- Without a rule here every output uses "preferred" mode and scale "auto"; outputs that report
-- no physical size (for example in a VM) end up at scale 2.

-- MONITOR1 = "DP-1"
-- hl.monitor({ output = "DP-1", mode = "3440x1440@144", position = "0x0", scale = "1" })
EOF
        info "Created ~/.config/hypr/hyprland.local template (monitor layout)"
    fi
}

# ---------- 9. Default Shell ----------

set_default_shell() {
    section "Default Shell"

    # 'chsh' doesn't make sense in a Docker container:
    #   1. The shell change wouldn't persist after 'docker exec' ends anyway
    #   2. chsh requires PAM, which isn't fully set up in containers
    # Instead, we just verify zsh is installed and tell the user.
    if is_docker; then
        if command_exists zsh; then
            log "Running in Docker — skipping chsh."
            info "To get a zsh session, run: ./test/run.sh shell"
        else
            err "zsh not found — something went wrong with the package install."
        fi
        return
    fi

    local zsh_path
    zsh_path="$(which zsh)"

    if [[ "$SHELL" == "$zsh_path" ]]; then
        log "zsh is already the default shell."
        return
    fi

    info "Setting zsh as default shell..."
    if ! grep -q "$zsh_path" /etc/shells; then
        echo "$zsh_path" | sudo tee -a /etc/shells
    fi
    # sudo: no second password prompt (sudo is still cached from the package step), and it works
    # without a terminal.
    sudo chsh -s "$zsh_path" "$USER"
    log "Default shell set to zsh. Takes effect on next login."
}

# ---------- Main ----------

main() {
    echo ""
    echo "╔══════════════════════════════════════╗"
    echo "║      Dotfiles Install Script         ║"
    if is_docker; then
        echo "║      Environment: Docker             ║"
    elif is_wsl; then
        echo "║      Environment: WSL2               ║"
    else
        echo "║      Environment: Native Linux       ║"
    fi
    echo "╚══════════════════════════════════════╝"
    echo ""

    install_system_packages
    install_omz
    install_omz_plugins

    # stow_dotfiles MUST come before install_mise!
    # mise needs ~/.config/mise/config.toml to know which tools to install.
    # That file only exists after stow creates the symlink.
    stow_dotfiles
    link_ai_skills
    configure_desktop_theme
    configure_default_apps

    # Now mise can find its config and install all tools (including fzf)
    install_mise
    configure_claude_statusline
    install_starship
    install_tpm
    install_wsl_notify
    install_windows_terminal
    install_git_hooks

    create_local_templates
    set_default_shell

    echo ""
    echo "╔══════════════════════════════════════╗"
    echo "║        Install complete! 🎉          ║"
    echo "╚══════════════════════════════════════╝"
    echo ""
    echo "Next steps:"
    echo "  1. Fill in ~/.gitconfig.local (email + signing key path)"
    echo "  2. Fill in ~/.zshrc.local (secrets, work aliases, etc.)"
    echo "  3. Generate a signing key: see README.md"
    echo "  4. Start a new shell session: exec zsh"
    echo "  5. Open tmux — plugins are pre-installed by install.sh"
    echo ""
}

main "$@"
