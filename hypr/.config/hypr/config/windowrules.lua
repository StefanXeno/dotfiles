-- Window rules wiki https://wiki.hypr.land/Configuring/Basics/Window-Rules/

-- Generic floating position
hl.window_rule({ match = { float = true }, persistent_size = true })

-- Picture-in-Picture
hl.window_rule({
    match             = { title = "^([Pp]icture[-\\s]?[Ii]n[-\\s]?[Pp]icture)(.*)$" },
    float             = true,
    keep_aspect_ratio = true,
    size              = { "max(monitor_w, monitor_h)*0.25", "min(monitor_w, monitor_h)*0.25" },
    pin               = true,
})

-- Fullscreen windows (videos, games) keep the screen awake; hypridle ignores the D-Bus requests of
-- browsers and players, so background music no longer stops the lock (see hypridle.conf)
hl.window_rule({ match = { class = ".*" }, idle_inhibit = "fullscreen" })

-- Gaming
local gamingApps = "^(steam_app.*|gamescope)$"
local gamingWorkspace = "name:gaming"

hl.window_rule({ match = { content = "game" }, workspace = gamingWorkspace })
hl.window_rule({ match = { xdg_tag = "^(.*game.*)$" }, workspace = gamingWorkspace, fullscreen_state = 2, content = "game", sync_fullscreen = true })
hl.window_rule({ match = { class = gamingApps }, workspace = gamingWorkspace })
hl.window_rule({ match = { class = "^(steam)$", title = "^(Friends List)$" }, float = true })
hl.window_rule({ match = { class = "^(steam)$", title = "^(Launching\\.{3})$" }, float = true, center = true, workspace = gamingWorkspace })
hl.window_rule({
    match = {
        class         = gamingApps,
        title         = "^(.+)$",
        initial_title = "negative:^(.*\\\\home\\\\.*)$",
    },
    content          = "game",
    decorate         = false,
    fullscreen_state = 2,
    size             = { "monitor_w", "monitor_h" },
    sync_fullscreen  = true,
})
hl.window_rule({
    match = {
        class         = "^(steam_app.*)$",
        initial_title = "^$",
    },
    center           = true,
    float            = true,
    fullscreen       = false,
    fullscreen_state = 0,
    workspace        = gamingWorkspace,
})

-- Apps
hl.window_rule({ match = { class = "^(.*\\.exe)$", float = true }, monitor = PRIMARY_MONITOR, center = true, fullscreen_state = 0 })
hl.window_rule({ match = { class = "^(.*[Ll]auncher.*)$" }, float = true, monitor = PRIMARY_MONITOR })
hl.window_rule({ match = { class = "^(vesktop|discord)$" }, monitor = PRIMARY_MONITOR })
hl.window_rule({ match = { class = "^(.*[Cc]alc.*)$" }, float = true, size = { "max(monitor_w, monitor_h)*0.17", "min(monitor_w, monitor_h)*0.43" } })
hl.window_rule({ match = { class = "^(org\\.kde\\.keditfiletype)$" }, float = true })
hl.window_rule({ match = { class = "^(org\\.kde\\.ark)$" }, size = { "max(monitor_w, monitor_h)*0.40", "min(monitor_w, monitor_h)*0.40" } })
hl.window_rule({ match = { class = "^(.*swash)$", title = "^(Swash)$" }, min_size = { "max(monitor_w, monitor_h)*0.35", "min(monitor_w, monitor_h)*0.35" }, float = true })
hl.window_rule({
    match = {
        class = "^(org\\.kde\\.dolphin)$",
        title = "negative:^(Moving.*|Create New.*|Extract.*|Compress.*|Copying.*|Progress.*|Configure.*|Properties.*|Choose\\sApplication.*)$",
    },
    float = true,
    size = { "max(monitor_w, monitor_h)*0.50", "min(monitor_w, monitor_h)*0.55" },
    move = {
        -- Clamped so the window keeps the outer gap (14px) to the right and bottom screen edges
        "max(20, min(cursor_x - (window_w*0.50), monitor_w - window_w - 14))", -- X axis clamping
        "max(20, min(cursor_y - 50, monitor_h - window_h - 14))" -- Y axis clamping
    },
})

-- Calendar popup of the Waybar clock (waybar/.config/waybar/scripts/calendar.py): float it
-- centered under the clock. No shadow: the popup has its own frame, and with no_anim Hyprland
-- left the shadow on screen after closing (repainted only where the cursor moved)
hl.window_rule({
    match     = { class = "^(waybar-calendar)$", title = "negative:^(Waybar backdrop)$" },
    float     = true,
    pin       = true,
    -- keeps the keyboard (Escape) while open; Hyprland did not always focus it on its own
    stay_focused = true,
    no_anim   = true,
    no_shadow = true,
    move      = { "(monitor_w - window_w) * 0.5", "62" },
})

-- Detail cards of the Waybar pills (waybar/.config/waybar/scripts/panel.py): float them under the
-- clicked pill, centered on the cursor but at least the outer gap away from the screen edges
hl.window_rule({
    match     = { class = "^(waybar-panel)$", title = "negative:^(Waybar backdrop)$" },
    float     = true,
    pin       = true,
    -- keeps the keyboard (Escape) while open; Hyprland did not always focus it on its own
    stay_focused = true,
    no_anim   = true,
    no_shadow = true,
    move      = { "max(14, min(cursor_x - window_w * 0.5, monitor_w - window_w - 14))", "62" },
})

-- Invisible backdrop behind those popups (waybar/.config/waybar/scripts/popup.py): it covers the
-- monitor and catches the click outside that closes the popup. Never focused, so the popup keeps
-- the keyboard; the bar stays clickable above it
hl.window_rule({
    match    = { class = "^(waybar-calendar|waybar-panel)$", title = "^(Waybar backdrop)$" },
    float    = true,
    no_focus = true,
    no_anim  = true,
    no_dim   = true,
    no_blur  = true,
    decorate = false,
    size     = { "monitor_w", "monitor_h" },
    move     = { "0", "0" },
})

-- Opacity Overrides
local terminals = "^(kitty|ghostty|[Kk]onsole|Alacritty|gnome-terminal|xfce[0-9]?-terminal)$"

hl.window_rule({ match = { class = "^(firefox|zen)$" }, opacity = "1.0 override" })
hl.window_rule({ match = { class = terminals }, opacity = "1.0 override" }) -- Override opacity in favor of terminal settings for opacity. If your terminal doesn't support transparency, you can remove this rule.
hl.window_rule({ match = { class = "^(mpv|org.kde.haruna|.*plex.*|org\\.kde\\.gwenview|.*vlc.*)$" }, opacity = "1.0 override" })

-- Float Utility Windows
local floatApps = {
    { class = "^(kvantummanager|qt[56]ct|nwg-look)$" },
    { class = "^(org.pulseaudio.pavucontrol|blueman-manager|nm-applet|nm-connection-editor)$" },
    { title = "^(Winetricks.*|Protontricks.*)$" },
}
for _, m in ipairs(floatApps) do hl.window_rule({ match = m, float = true }) end

-- Float Common Modals
local modalMatches = {
    { title = "^(Open|Authentication Required|Add Folder to Workspace|Choose Files|Save As|Confirm to replace files|File Operation Progress)$" },
    { initial_title = "^(Open File)$" },
    { class = "^([Xx]dg-desktop-portal-gtk)$" },
    { title = "^(File Upload|Choose wallpaper|Library)(.*)$" },
    { class = "^(.*dialog.*)$" },
    { title = "^(.*dialog.*)$" },
    { class = "^(hyprland-share-picker)$"},
}
for _, m in ipairs(modalMatches) do hl.window_rule({ match = m, float = true }) end

-- Ignore maximize requests from all apps. You'll probably like this.
hl.window_rule({
    name  = "suppress-maximize-events",
    match = { class = ".*" },
    suppress_event = "maximize",
})

-- Fix some dragging issues with XWayland
hl.window_rule({
    name  = "fix-xwayland-drags",
    match = {
        class      = "^$",
        title      = "^$",
        xwayland   = true,
        float      = true,
        fullscreen = false,
        pin        = false,
    },
    no_focus = true,
})

-- Blur behind the semi-transparent bar, launcher, notifications and volume popup
hl.layer_rule({
  name = "blur-shell",
  match = {
    namespace = "^(waybar|walker|swaync-control-center|swaync-notification-window|swayosd)$",
  },
  blur = true,
  ignore_alpha = 0.3,
})
