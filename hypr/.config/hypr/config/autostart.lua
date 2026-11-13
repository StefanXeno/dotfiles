-- Auto-start config
-- if you dont use UWSM add your auto start programs here, otherwise use XDG autostart https://wiki.archlinux.org/title/XDG_Autostart

-- Autologin (greetd starts a session as this user, set up by atlas-setup): lock the session at
-- once, so hyprlock is the login screen. Without autologin nothing changes.
local function autologin_enabled()
    local f = io.open("/etc/greetd/config.toml", "r")
    if not f then return false end
    local config = f:read("a")
    f:close()
    return config:find('user%s*=%s*"' .. (os.getenv("USER") or "") .. '"') ~= nil
end

-- What can be seen: wallpaper, Waybar, and hyprpm-sync (opens a terminal after Hyprland updates).
-- With autologin it starts only after hyprlock is up, so the desktop never shows before the lock.
local function start_visible_shell()
    hl.exec_cmd("hyprpaper")
    -- Waybar and wallpaper for the chosen look (zsh/bin/hypr-look in the dotfiles)
    hl.exec_cmd(os.getenv("HOME") .. "/bin/hypr-look start")
    -- Load the hyprpm plugins (hypr-dynamic-cursors, see mouse.lua); rebuilds them after a
    -- Hyprland update (zsh/bin/hyprpm-sync in the dotfiles)
    hl.exec_cmd(os.getenv("HOME") .. "/bin/hyprpm-sync")
end

local LOCK_FIRST_DELAY_MS = 1500

hl.on("hyprland.start", function ()
    local autologin = autologin_enabled()
    if autologin then
        -- Draw at once: no waiting for resources, no fade-in, no grace period
        hl.exec_cmd("hyprlock --immediate-render --no-fade-in --grace 0")
    end
    hl.exec_cmd("dbus-update-activation-environment --systemd --all")
    -- walker needs its backend (elephant) first; service mode makes walker open instantly
    hl.exec_cmd("elephant")
    hl.exec_cmd("walker --gapplication-service")
    hl.exec_cmd("swaync")
    hl.exec_cmd("hypridle")
    hl.exec_cmd("wl-paste --watch cliphist store")
    hl.exec_cmd("xhost +SI:localuser:root")
    if autologin then
        hl.timer(start_visible_shell, { timeout = LOCK_FIRST_DELAY_MS, type = "oneshot" })
    else
        start_visible_shell()
    end
end)
