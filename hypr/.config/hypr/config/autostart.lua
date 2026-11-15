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

-- With autologin the cursor stays hidden until the lock screen is up, so it does not pop up on
-- the black screen. It is hidden while the config is parsed (before the first frame), but only
-- until this Hyprland instance has started the shell: config reloads later must not hide it.
local started_marker = (os.getenv("XDG_RUNTIME_DIR") or "/tmp") .. "/hypr-shell-started-"
    .. (os.getenv("HYPRLAND_INSTANCE_SIGNATURE") or "none")
local marker_file = io.open(started_marker, "r")
if marker_file then
    marker_file:close()
elseif autologin_enabled() then
    hl.config({ cursor = { invisible = true } })
end

-- What can be seen: wallpaper, Waybar, and hyprpm-sync (opens a terminal after Hyprland updates).
-- With autologin it starts only after hyprlock is up, so the desktop never shows before the lock.
local function start_visible_shell()
    -- hyprlock hides the cursor on the lock screen itself from here on
    local f = io.open(started_marker, "w")
    if f then f:close() end
    hl.config({ cursor = { invisible = false } })
    -- Wallpaper daemon (animated changes, remembers the wallpaper per monitor)
    hl.exec_cmd("awww-daemon")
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
        -- Draw at once (no waiting for resources, no grace period) and fade in from black
        hl.exec_cmd("hyprlock --immediate-render --grace 0")
    end
    hl.exec_cmd("dbus-update-activation-environment --systemd --all")
    -- walker needs its backend (elephant) first; service mode makes walker open instantly
    hl.exec_cmd("elephant")
    hl.exec_cmd("walker --gapplication-service")
    hl.exec_cmd("swaync")
    hl.exec_cmd("swayosd-server")
    hl.exec_cmd("hyprsunset")
    hl.exec_cmd("hypridle")
    hl.exec_cmd("wl-paste --watch cliphist store")
    hl.exec_cmd("xhost +SI:localuser:root")
    if autologin then
        hl.timer(start_visible_shell, { timeout = LOCK_FIRST_DELAY_MS, type = "oneshot" })
    else
        start_visible_shell()
    end
end)
