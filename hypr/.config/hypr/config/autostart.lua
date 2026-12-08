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
-- With autologin it starts only once hyprlock is up, so the desktop never shows without the lock.
local function start_visible_shell()
    -- hyprlock hides the cursor on the lock screen itself from here on
    local f = io.open(started_marker, "w")
    if f then f:close() end
    hl.config({ cursor = { invisible = false } })
    -- Wallpaper daemon (animated changes, remembers the wallpaper per monitor)
    hl.exec_cmd("awww-daemon")
    -- Waybar and wallpaper for the chosen look (zsh/bin/hypr-look in the dotfiles)
    hl.exec_cmd(os.getenv("HOME") .. "/bin/hypr-look start")
    -- Waypaper slideshow: --restore starts waypaperd when the slideshow is enabled in waypaper
    -- (interval and monitors come from ~/.config/waypaper/config.ini)
    hl.exec_cmd("waypaper --restore")
    -- Load the hyprpm plugins (hypr-dynamic-cursors, see mouse.lua); rebuilds them after a
    -- Hyprland update (zsh/bin/hyprpm-sync in the dotfiles)
    hl.exec_cmd(os.getenv("HOME") .. "/bin/hyprpm-sync")
end

-- Autologin: zsh/bin/hypr-autolock starts hyprlock and touches this marker once it runs; without
-- hyprlock it ends the session. The shell starts only after the marker shows up (fail closed).
local lock_ready = (os.getenv("XDG_RUNTIME_DIR") or "/tmp") .. "/hypr-lock-ready-"
    .. (os.getenv("HYPRLAND_INSTANCE_SIGNATURE") or "none")
local LOCK_POLL_MS = 250
local LOCK_POLL_TRIES = 40 -- 10 s; hypr-autolock decides after 1 s

local function start_shell_when_locked(tries)
    local f = io.open(lock_ready, "r")
    if f then
        f:close()
        start_visible_shell()
    elseif tries > 0 then
        hl.timer(function() start_shell_when_locked(tries - 1) end, { timeout = LOCK_POLL_MS, type = "oneshot" })
    end
end

-- A monitor that comes back (link drop, replug) starts without the night light color. Registered
-- on every config load, unlike the start handler below, so it survives reloads.
hl.on("monitor.added", function()
    hl.timer(function() hl.exec_cmd(os.getenv("HOME") .. "/bin/hypr-nightlight reapply") end,
        { timeout = 1000, type = "oneshot" })
end)

hl.on("hyprland.start", function ()
    local autologin = autologin_enabled()
    local autolock = os.getenv("HOME") .. "/bin/hypr-autolock"
    local autolock_file = autologin and io.open(autolock, "r")
    if autolock_file then
        autolock_file:close()
        hl.exec_cmd(autolock)
    elseif autologin then
        -- Script not stowed yet (make stow): lock directly, the shell starts after a fixed delay
        hl.exec_cmd("hyprlock --immediate-render --grace 0")
    end
    hl.exec_cmd("dbus-update-activation-environment --systemd --all")
    -- walker needs its backend (elephant) first; service mode makes walker open instantly.
    -- elephant runs as a user unit (walker package) so systemd restarts it after a crash.
    hl.exec_cmd("systemctl --user start elephant.service")
    -- CPU and GPU history, so the Waybar detail cards open with a full graph
    hl.exec_cmd("systemctl --user start waybar-stats.service")
    hl.exec_cmd("walker --gapplication-service")
    hl.exec_cmd("swaync")
    hl.exec_cmd("swayosd-server")
    hl.exec_cmd("hyprsunset")
    hl.exec_cmd("hypridle")
    -- GPU Screen Recorder in the background; it starts the replay buffer itself (setting
    -- "turn on at system startup"). Keys in binds.lua.
    hl.exec_cmd("gsr-ui launch-hide")
    -- Clipboard history starts empty in every session and is wiped on every lock (hypridle.conf):
    -- copied passwords do not stay in ~/.cache/cliphist. hypr-clipboard store also leaves out
    -- copies from password managers (zsh/bin/hypr-clipboard)
    hl.exec_cmd("sh -c 'cliphist wipe; exec wl-paste --watch \"$HOME/bin/hypr-clipboard\" store'")
    if autolock_file then
        start_shell_when_locked(LOCK_POLL_TRIES)
    elseif autologin then
        hl.timer(start_visible_shell, { timeout = 1500, type = "oneshot" })
    else
        start_visible_shell()
    end
end)
