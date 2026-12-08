local mainMod = "SUPER"
local launchPrefix = "uwsm app -- " -- if you are not using UWSM, make this empty (e.g. "")

-- Every bind has a description "Section: what it does". The key overview (Super + F1,
-- waybar/scripts/keys.py) groups the binds by section; a bind without one shows up under "Other".

-- AZERTY fix: the number-row keys emit symbols (& é " ' ...) without Shift, so
-- binding to the digit characters fails. Bind by physical keycode instead.
-- Digit d -> evdev keycode: 1..9 => 10..18, 0 => 19
local function digitCode(d)
    return "code:" .. (d == 0 and 19 or (9 + d))
end

---------------------------
---- WINDOW MANAGEMENT ----
---------------------------

-- Window manipulation
hl.bind(mainMod .. " + Escape",      hl.dsp.exec_cmd("hyprctl kill"),                 { description = "Windows: Kill a frozen app (then click it)" })
hl.bind(mainMod .. " + Q",           hl.dsp.window.close(),                           { description = "Windows: Close window" })
hl.bind(mainMod .. " + ALT + Space", hl.dsp.window.float({ action = "toggle" }),      { description = "Windows: Float / tile" })
hl.bind(mainMod .. " + D",           hl.dsp.window.fullscreen({ mode = 1 }),          { description = "Windows: Maximize (bar stays visible)" })
hl.bind(mainMod .. " + F",           hl.dsp.window.fullscreen(),                      { description = "Windows: Fullscreen" })
hl.bind(mainMod .. " + J",           hl.dsp.layout("togglesplit"),                    { description = "Windows: Switch split direction" })

-- Change focus
hl.bind(mainMod .. " + Left",  hl.dsp.focus({ direction = "left" }),  { description = "Focus: Window in that direction" })
hl.bind(mainMod .. " + Right", hl.dsp.focus({ direction = "right" }), { description = "Focus: Window in that direction" })
hl.bind(mainMod .. " + Up",    hl.dsp.focus({ direction = "up" }),    { description = "Focus: Window in that direction" })
hl.bind(mainMod .. " + Down",  hl.dsp.focus({ direction = "down" }),  { description = "Focus: Window in that direction" })
hl.bind("ALT + Tab",           hl.dsp.window.cycle_next(),            { description = "Focus: Next window" })

-- Alt + h/j/k/l like in tmux: moves between tmux panes and Hyprland windows (zsh/bin/hypr-nav)
local nav = os.getenv("HOME") .. "/bin/hypr-nav "
hl.bind("ALT + H", hl.dsp.exec_cmd(nav .. "left"),  { description = "Focus: Neovim split, tmux pane or window in that direction" })
hl.bind("ALT + J", hl.dsp.exec_cmd(nav .. "down"),  { description = "Focus: Neovim split, tmux pane or window in that direction" })
hl.bind("ALT + K", hl.dsp.exec_cmd(nav .. "up"),    { description = "Focus: Neovim split, tmux pane or window in that direction" })
hl.bind("ALT + L", hl.dsp.exec_cmd(nav .. "right"), { description = "Focus: Neovim split, tmux pane or window in that direction" })
hl.bind(mainMod .. " + Tab",   hl.dsp.exec_cmd("walker -m windows"), { description = "Focus: Pick a window in walker" })

-- Move active window around workspaces & monitors
hl.bind(mainMod .. " + SHIFT + Up",                   hl.dsp.window.move({ direction = "u" }), { description = "Move windows: Swap with the neighbor" })
hl.bind(mainMod .. " + SHIFT + Right",                hl.dsp.window.move({ direction = "r" }), { description = "Move windows: Swap with the neighbor" })
hl.bind(mainMod .. " + SHIFT + Left",                 hl.dsp.window.move({ direction = "l" }), { description = "Move windows: Swap with the neighbor" })
hl.bind(mainMod .. " + SHIFT + Down",                 hl.dsp.window.move({ direction = "d" }), { description = "Move windows: Swap with the neighbor" })
hl.bind("ALT + SHIFT + H",                            hl.dsp.window.move({ direction = "l" }), { description = "Move windows: Swap with the neighbor" })
hl.bind("ALT + SHIFT + J",                            hl.dsp.window.move({ direction = "d" }), { description = "Move windows: Swap with the neighbor" })
hl.bind("ALT + SHIFT + K",                            hl.dsp.window.move({ direction = "u" }), { description = "Move windows: Swap with the neighbor" })
hl.bind("ALT + SHIFT + L",                            hl.dsp.window.move({ direction = "r" }), { description = "Move windows: Swap with the neighbor" })
hl.bind(mainMod .. " + SHIFT + mouse_up",             hl.dsp.window.move({ monitor   = "-1" }), { description = "Move windows: To the other monitor" })
hl.bind(mainMod .. " + SHIFT + mouse_down",           hl.dsp.window.move({ monitor   = "+1" }), { description = "Move windows: To the other monitor" })
hl.bind(mainMod .. " + CONTROL + SHIFT + Right",      hl.dsp.window.move({ workspace = "m+1" }), { description = "Move windows: To the next / previous workspace" })
hl.bind(mainMod .. " + CONTROL + SHIFT + Left",       hl.dsp.window.move({ workspace = "m-1" }), { description = "Move windows: To the next / previous workspace" })
hl.bind(mainMod .. " + CONTROL + SHIFT + mouse_up",   hl.dsp.window.move({ workspace = "m-1" }), { description = "Move windows: To the next / previous workspace" })
hl.bind(mainMod .. " + CONTROL + SHIFT + mouse_down", hl.dsp.window.move({ workspace = "m+1" }), { description = "Move windows: To the next / previous workspace" })
-- Super + Shift + number moves the window to that workspace of this monitor and follows it
-- (Super + Shift + Ctrl + number does the same); with Alt it stays behind
for i = 1, NUM_WPM do
    local key = i % 10
    hl.bind(mainMod .. " + SHIFT + " .. digitCode(key),           hl.dsp.window.move({ workspace = "m~" .. i }), { description = "Move windows: To workspace N of this monitor" })
    hl.bind(mainMod .. " + SHIFT + CONTROL + " .. digitCode(key), hl.dsp.window.move({ workspace = "m~" .. i }), { description = "Move windows: To workspace N of this monitor" })
    hl.bind(mainMod .. " + SHIFT + ALT + " .. digitCode(key),     hl.dsp.window.move({ workspace = "m~" .. i, follow = false }), { description = "Move windows: To workspace N, stay here" })
end

-- Move & Resize with mouse
hl.bind(mainMod .. " + mouse:272", hl.dsp.window.drag(),   { description = "Mouse: Drag window" })
hl.bind(mainMod .. " + mouse:273", hl.dsp.window.resize(), { description = "Mouse: Resize window" })

-- Zoom
local function zoomfunction(value)
    local zoomvalue = hl.get_config("cursor:zoom_factor")
    if (zoomvalue + value) > 3.0 then
        hl.config({ cursor = { zoom_factor = 3.0 } })
    elseif (zoomvalue + value) < 1.0 then
        hl.config({ cursor = { zoom_factor = 1.0 } })
    else
        hl.config({ cursor = { zoom_factor = zoomvalue + value } })
    end
end
hl.bind(mainMod .. " + Minus", function() zoomfunction(-0.3) end, { repeating = true, description = "Tools: Screen zoom out" })
hl.bind(mainMod .. " + Plus", function() zoomfunction(0.3) end, { repeating = true, description = "Tools: Screen zoom in" })

--# Zoom with keypad
hl.bind(mainMod .. " + code:82", function() zoomfunction(-0.3) end, { repeating = true, description = "Tools: Screen zoom out" })
hl.bind(mainMod .. " + code:86", function() zoomfunction(0.3) end, { repeating = true, description = "Tools: Screen zoom in" })


------------------
---- LAUNCHER ----
------------------

hl.bind(mainMod .. " + Return",     hl.dsp.exec_cmd(launchPrefix .. TERMINAL),             { description = "Apps: Terminal" })
hl.bind("CONTROL + ALT + T",        hl.dsp.exec_cmd(launchPrefix .. TERMINAL),             { description = "Apps: Terminal" })
hl.bind(mainMod .. " + E",          hl.dsp.exec_cmd(launchPrefix .. FILE_MANAGER),         { description = "Apps: File manager" })
hl.bind(mainMod .. " + T",          hl.dsp.exec_cmd(launchPrefix .. EDITOR),               { description = "Apps: Text editor" })
hl.bind(mainMod .. " + C",          hl.dsp.exec_cmd(launchPrefix .. CALCULATOR),           { description = "Apps: Calculator" })
hl.bind("XF86Calculator",           hl.dsp.exec_cmd(launchPrefix .. CALCULATOR),           { description = "Apps: Calculator" })
hl.bind(mainMod .. " + W",          hl.dsp.exec_cmd(launchPrefix .. BROWSER),              { description = "Apps: Browser" })
hl.bind("CONTROL + SHIFT + Escape", hl.dsp.exec_cmd(launchPrefix .. TERMINAL .. " -e btop"), { description = "Apps: Task manager (btop)" })
hl.bind(mainMod .. " + Space",      hl.dsp.exec_cmd("walker"),                             { description = "Apps: Launcher" })
hl.bind(mainMod .. " + period",     hl.dsp.exec_cmd("walker -m symbols"),                  { description = "Apps: Emoji and symbols" })
hl.bind(mainMod .. " + L",          hl.dsp.exec_cmd("hyprlock"),                           { description = "Apps: Lock screen" })
-- Overview of every bind, grouped by the descriptions above (waybar/scripts/keys.py)
local keys = os.getenv("HOME") .. "/.config/waybar/scripts/keys.py"
hl.bind(mainMod .. " + F1",         hl.dsp.exec_cmd(keys),                                 { description = "Apps: Show all shortcuts" })
hl.bind(mainMod .. " + slash",      hl.dsp.exec_cmd(keys),                                 { description = "Apps: Show all shortcuts" })

---------------------------
---- HARDWARE CONTROLS ----
---------------------------

-- Audio: swayosd changes the volume and shows a popup (swayosd/.config/swayosd in the dotfiles)
hl.bind("XF86AudioRaiseVolume", hl.dsp.exec_cmd("swayosd-client --output-volume raise"),      { locked = true, repeating = true, description = "Media: Volume up" })
hl.bind("XF86AudioLowerVolume", hl.dsp.exec_cmd("swayosd-client --output-volume lower"),      { locked = true, repeating = true, description = "Media: Volume down" })
hl.bind("XF86AudioMute",        hl.dsp.exec_cmd("swayosd-client --output-volume mute-toggle"), { locked = true, description = "Media: Mute" })
hl.bind("XF86AudioMicMute",     hl.dsp.exec_cmd("swayosd-client --input-volume mute-toggle"),  { locked = true, description = "Media: Mute the microphone" })

-- Media
hl.bind("XF86AudioPlay",  hl.dsp.exec_cmd("playerctl play-pause"), { locked = true, description = "Media: Play / pause" })
hl.bind("XF86AudioPause", hl.dsp.exec_cmd("playerctl play-pause"), { locked = true, description = "Media: Play / pause" })
hl.bind("XF86AudioNext",  hl.dsp.exec_cmd("playerctl next"),       { locked = true, description = "Media: Next track" })
hl.bind("XF86AudioPrev",  hl.dsp.exec_cmd("playerctl previous"),   { locked = true, description = "Media: Previous track" })

-------------------
---- UTILITIES ----
-------------------

-- Screen Capture
hl.bind(mainMod .. " + P",     hl.dsp.exec_cmd("hyprpicker -a -n"), { description = "Tools: Color picker (to the clipboard)" })
-- hypr-shot freezes the screen before the selection, so hovered tooltips and menus stay visible
local shot = os.getenv("HOME") .. "/bin/hypr-shot "
hl.bind("Print",               hl.dsp.exec_cmd(shot .. "region"),   { description = "Tools: Screenshot of an area" })
hl.bind(mainMod .. " + Print", hl.dsp.exec_cmd(shot .. "screen"),   { description = "Tools: Screenshot of all screens" })
hl.bind("SHIFT + Print",       hl.dsp.exec_cmd(shot .. "delay 3"),  { description = "Tools: Screenshot of an area after 3 s" })

-- Gameplay clips with GPU Screen Recorder (gsr-ui, started in autostart.lua), keys as in
-- ShadowPlay. Hyprland handles the keys: gsr-ui's own hotkeys grab every keyboard and are off
-- in its settings (~/.config/gpu-screen-recorder/config_ui, main.hotkeys_enable_option).
local gsr = "gsr-ui-cli "
hl.bind("ALT + Z",           hl.dsp.exec_cmd(gsr .. "toggle-show"),   { description = "Tools: Recorder overlay (replay, recording, settings)" })
hl.bind("ALT + F10",         hl.dsp.exec_cmd(gsr .. "replay-save"),   { description = "Tools: Save the replay (last seconds of gameplay)" })
hl.bind("ALT + SHIFT + F10", hl.dsp.exec_cmd(gsr .. "toggle-replay"), { description = "Tools: Replay buffer on / off" })
hl.bind("ALT + F9",          hl.dsp.exec_cmd(gsr .. "toggle-record"), { description = "Tools: Start / stop recording" })

-- Clipboard history (cliphist, filled by autostart.lua) in walker; Shift empties clipboard and
-- history, for example after pasting a password (zsh/bin/hypr-clipboard)
local clipboard = os.getenv("HOME") .. "/bin/hypr-clipboard "
hl.bind(mainMod .. " + V",         hl.dsp.exec_cmd(clipboard .. "pick"),   { description = "Tools: Clipboard history" })
hl.bind(mainMod .. " + SHIFT + V", hl.dsp.exec_cmd(clipboard .. "forget"), { description = "Tools: Forget clipboard and history" })

-------------------------------
---- WORKSPACES & MONITORS ----
-------------------------------

-- Focus on workspace number
-- Relative: workspace N of the focused monitor (Super + Ctrl + number does the same)
for i = 1, NUM_WPM do
    local key = i % 10
    hl.bind(mainMod .. " + " .. digitCode(key),             hl.dsp.focus({ workspace = "m~" .. i }), { description = "Workspaces: Workspace N of this monitor" })
    hl.bind(mainMod .. " + CONTROL + " .. digitCode(key), hl.dsp.focus({ workspace = "m~" .. i }), { description = "Workspaces: Workspace N of this monitor" })
end
-- Absolute
for i = 1, NUM_WPM do
    local key = i % 10
    hl.bind(mainMod .. " + ALT + " .. digitCode(key), hl.dsp.focus({ workspace = i }), { description = "Workspaces: Workspace N (any monitor)" })
end

-- Move to adjacent workspaces and next empty on a given monitor
hl.bind(mainMod .. " + CONTROL + Right",       hl.dsp.focus({ workspace = "m+1" }),    { description = "Workspaces: Next / previous workspace" })
hl.bind(mainMod .. " + CONTROL + Left",        hl.dsp.focus({ workspace = "m-1" }),    { description = "Workspaces: Next / previous workspace" })
hl.bind(mainMod .. " + CONTROL + Down",        hl.dsp.focus({ workspace = "emptym" }), { description = "Workspaces: Next empty workspace" })

-- Scroll through existing workspaces & monitors
-- Scrolling down goes to the next workspace, up to the previous one, with or without Ctrl (like
-- moving a window with Super + Ctrl + Shift + scroll)
hl.bind(mainMod .. " + mouse_down",           hl.dsp.focus({ workspace = "m+1" }), { description = "Workspaces: Next / previous workspace" })
hl.bind(mainMod .. " + mouse_up",             hl.dsp.focus({ workspace = "m-1" }), { description = "Workspaces: Next / previous workspace" })
hl.bind(mainMod .. " + CONTROL + mouse_up",   hl.dsp.focus({ workspace = "m-1" }), { description = "Workspaces: Next / previous workspace" })
hl.bind(mainMod .. " + CONTROL + mouse_down", hl.dsp.focus({ workspace = "m+1" }), { description = "Workspaces: Next / previous workspace" })

-- Special workspace (scratchpad)
hl.bind(mainMod .. " + SHIFT + S", hl.dsp.window.move({ workspace = "special" }), { description = "Workspaces: Park window in the scratchpad" })
hl.bind(mainMod .. " + S",         hl.dsp.workspace.toggle_special(),             { description = "Workspaces: Show / hide the scratchpad" })

---------------------------------
---- SUPER + A: TMUX-LIKE PREFIX ----
---------------------------------

-- Like tmux's Ctrl + A: press Super + A, then one key. Esc or any unbound key leaves without doing anything.
--   r: resize mode (h/j/k/l or arrows, Esc or Enter leaves)   z: zoom (fullscreen with bar)
--   t: pick a look (zsh/bin/hypr-look)   p: power menu (zsh/bin/hypr-power)   1-9: workspace 1-9
--   n: night light on/off (zsh/bin/hypr-nightlight)
local function then_reset(dispatcher)
    return function()
        hl.dispatch(dispatcher)
        hl.dispatch(hl.dsp.submap("reset"))
    end
end

hl.define_submap("prefix", function()
    hl.bind("R",      hl.dsp.submap("resize"),                                                                       { description = "Super + A: Resize mode" })
    hl.bind("Z",      then_reset(hl.dsp.window.fullscreen({ mode = 1 })),                                            { description = "Super + A: Zoom (maximize with bar)" })
    hl.bind("T",      then_reset(hl.dsp.exec_cmd(os.getenv("HOME") .. "/bin/hypr-look")),                           { description = "Super + A: Pick a look" })
    hl.bind("P",      then_reset(hl.dsp.exec_cmd(os.getenv("HOME") .. "/bin/hypr-power")),                          { description = "Super + A: Power menu" })
    hl.bind("W",      then_reset(hl.dsp.exec_cmd("waypaper --folder ~/.config/hypr/wallpapers --backend awww")),    { description = "Super + A: Wallpaper" })
    hl.bind("V",      then_reset(hl.dsp.exec_cmd(os.getenv("HOME") .. "/.config/waybar/scripts/vpn.sh menu")),      { description = "Super + A: VPN tunnel" })
    hl.bind("N",      then_reset(hl.dsp.exec_cmd(os.getenv("HOME") .. "/bin/hypr-nightlight toggle")),              { description = "Super + A: Night light on / off" })
    hl.bind("S",      then_reset(hl.dsp.exec_cmd(os.getenv("HOME") .. "/bin/hypr-apps autostart")),                 { description = "Super + A: Autostart apps" })
    hl.bind("D",      then_reset(hl.dsp.exec_cmd(os.getenv("HOME") .. "/bin/hypr-apps defaults")),                  { description = "Super + A: Default apps per file type" })
    for i = 1, 9 do
        hl.bind(digitCode(i), then_reset(hl.dsp.focus({ workspace = i })),                                          { description = "Super + A: Workspace N" })
    end
    hl.bind("Escape", hl.dsp.submap("reset"),                                                                        { description = "Super + A: Leave the prefix" })
    -- Any other key leaves too: in the prefix every normal bind is off, so a typo there left all
    -- shortcuts dead until Escape
    hl.bind("catchall", hl.dsp.submap("reset"),                                                                      { description = "Super + A: Any other key leaves the prefix" })
end)

hl.define_submap("resize", function()
    local step = 40
    for _, key in ipairs({ { "H", -step, 0 }, { "Left", -step, 0 }, { "L", step, 0 }, { "Right", step, 0 },
                           { "K", 0, -step }, { "Up", 0, -step }, { "J", 0, step }, { "Down", 0, step } }) do
        hl.bind(key[1], hl.dsp.window.resize({ x = key[2], y = key[3], relative = true }), { repeating = true, description = "Resize mode: Resize the window" })
    end
    hl.bind("Escape", hl.dsp.submap("reset"), { description = "Resize mode: Leave" })
    hl.bind("Return", hl.dsp.submap("reset"), { description = "Resize mode: Leave" })
end)

hl.bind(mainMod .. " + A", hl.dsp.submap("prefix"), { description = "Super + A: Start the prefix (then one key)" })
