local mainMod = "SUPER"
local launchPrefix = "uwsm app -- " -- if you are not using UWSM, make this empty (e.g. "")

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
hl.bind(mainMod .. " + Escape",      hl.dsp.exec_cmd("hyprctl kill"))
hl.bind(mainMod .. " + Q",           hl.dsp.window.close())
hl.bind(mainMod .. " + ALT + Space", hl.dsp.window.float({ action = "toggle" }))
hl.bind(mainMod .. " + D",           hl.dsp.window.fullscreen({ mode = 1 }))
hl.bind(mainMod .. " + F",           hl.dsp.window.fullscreen())
hl.bind(mainMod .. " + J",           hl.dsp.layout("togglesplit"))

-- Change focus
hl.bind(mainMod .. " + Left",  hl.dsp.focus({ direction = "left" }))
hl.bind(mainMod .. " + Right", hl.dsp.focus({ direction = "right" }))
hl.bind(mainMod .. " + Up",    hl.dsp.focus({ direction = "up" }))
hl.bind(mainMod .. " + Down",  hl.dsp.focus({ direction = "down" }))
hl.bind("ALT + Tab",           hl.dsp.window.cycle_next())

-- Alt + h/j/k/l like in tmux: moves between tmux panes and Hyprland windows (zsh/bin/hypr-nav)
local nav = os.getenv("HOME") .. "/bin/hypr-nav "
hl.bind("ALT + H", hl.dsp.exec_cmd(nav .. "left"))
hl.bind("ALT + J", hl.dsp.exec_cmd(nav .. "down"))
hl.bind("ALT + K", hl.dsp.exec_cmd(nav .. "up"))
hl.bind("ALT + L", hl.dsp.exec_cmd(nav .. "right"))
hl.bind(mainMod .. " + Tab",   hl.dsp.exec_cmd("walker -m windows"))

-- Move active window around workspaces & monitors
hl.bind(mainMod .. " + SHIFT + Up",                   hl.dsp.window.move({ direction = "u" }))
hl.bind(mainMod .. " + SHIFT + Right",                hl.dsp.window.move({ direction = "r" }))
hl.bind(mainMod .. " + SHIFT + Left",                 hl.dsp.window.move({ direction = "l" }))
hl.bind(mainMod .. " + SHIFT + Down",                 hl.dsp.window.move({ direction = "d" }))
hl.bind("ALT + SHIFT + H",                            hl.dsp.window.move({ direction = "l" }))
hl.bind("ALT + SHIFT + J",                            hl.dsp.window.move({ direction = "d" }))
hl.bind("ALT + SHIFT + K",                            hl.dsp.window.move({ direction = "u" }))
hl.bind("ALT + SHIFT + L",                            hl.dsp.window.move({ direction = "r" }))
hl.bind(mainMod .. " + SHIFT + " .. digitCode(1),     hl.dsp.window.move({ monitor = MONITOR1 }))
hl.bind(mainMod .. " + SHIFT + " .. digitCode(2),     hl.dsp.window.move({ monitor = MONITOR2 }))
hl.bind(mainMod .. " + SHIFT + " .. digitCode(3),     hl.dsp.window.move({ monitor = MONITOR3 }))
hl.bind(mainMod .. " + SHIFT + mouse_up",             hl.dsp.window.move({ monitor   = "-1" }))
hl.bind(mainMod .. " + SHIFT + mouse_down",           hl.dsp.window.move({ monitor   = "+1" }))
hl.bind(mainMod .. " + CONTROL + SHIFT + Right",      hl.dsp.window.move({ workspace = "m+1" }))
hl.bind(mainMod .. " + CONTROL + SHIFT + Left",       hl.dsp.window.move({ workspace = "m-1" }))
hl.bind(mainMod .. " + CONTROL + SHIFT + mouse_up",   hl.dsp.window.move({ workspace = "m-1" }))
hl.bind(mainMod .. " + CONTROL + SHIFT + mouse_down", hl.dsp.window.move({ workspace = "m+1" }))
for i = 1, NUM_WPM do
    local key = i % 10
    hl.bind(mainMod .. " + SHIFT + CONTROL + " .. digitCode(key), hl.dsp.window.move({ workspace = "m~" .. i }))
end
for i = 1, NUM_WPM do
    local key = i % 10
    hl.bind(mainMod .. " + SHIFT + ALT + " .. digitCode(key), hl.dsp.window.move({ workspace = "m~" .. i, follow = false }))
end

-- Move & Resize with mouse
hl.bind(mainMod .. " + mouse:272", hl.dsp.window.drag())
hl.bind(mainMod .. " + mouse:273", hl.dsp.window.resize())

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
hl.bind(mainMod .. " + Minus", function() zoomfunction(-0.3) end, { repeating = true})
hl.bind(mainMod .. " + Plus", function() zoomfunction(0.3) end, { repeating = true })

--# Zoom with keypad
hl.bind(mainMod .. " + code:82", function() zoomfunction(-0.3) end, { repeating = true })
hl.bind(mainMod .. " + code:86", function() zoomfunction(0.3) end, { repeating = true })


------------------
---- LAUNCHER ----
------------------

hl.bind(mainMod .. " + Return",     hl.dsp.exec_cmd(launchPrefix .. TERMINAL))
hl.bind("CONTROL + ALT + T",        hl.dsp.exec_cmd(launchPrefix .. TERMINAL))
hl.bind(mainMod .. " + E",          hl.dsp.exec_cmd(launchPrefix .. FILE_MANAGER))
hl.bind(mainMod .. " + T",          hl.dsp.exec_cmd(launchPrefix .. EDITOR))
hl.bind(mainMod .. " + C",          hl.dsp.exec_cmd(launchPrefix .. CALCULATOR))
hl.bind("XF86Calculator",           hl.dsp.exec_cmd(launchPrefix .. CALCULATOR))
hl.bind(mainMod .. " + W",          hl.dsp.exec_cmd(launchPrefix .. BROWSER))
hl.bind("CONTROL + SHIFT + Escape", hl.dsp.exec_cmd(launchPrefix .. TERMINAL .. " -e btop"))
hl.bind(mainMod .. " + Space",      hl.dsp.exec_cmd("walker"))
hl.bind(mainMod .. " + period",     hl.dsp.exec_cmd("walker -m symbols"))
hl.bind(mainMod .. " + L",          hl.dsp.exec_cmd("hyprlock"))

---------------------------
---- HARDWARE CONTROLS ----
---------------------------

-- Audio: swayosd changes the volume and shows a popup (swayosd/.config/swayosd in the dotfiles)
hl.bind("XF86AudioRaiseVolume", hl.dsp.exec_cmd("swayosd-client --output-volume raise"),      { locked = true, repeating = true })
hl.bind("XF86AudioLowerVolume", hl.dsp.exec_cmd("swayosd-client --output-volume lower"),      { locked = true, repeating = true })
hl.bind("XF86AudioMute",        hl.dsp.exec_cmd("swayosd-client --output-volume mute-toggle"), { locked = true })
hl.bind("XF86AudioMicMute",     hl.dsp.exec_cmd("swayosd-client --input-volume mute-toggle"),  { locked = true })

-- Media
hl.bind("XF86AudioPlay",  hl.dsp.exec_cmd("playerctl play-pause"), { locked = true })
hl.bind("XF86AudioPause", hl.dsp.exec_cmd("playerctl play-pause"), { locked = true })
hl.bind("XF86AudioNext",  hl.dsp.exec_cmd("playerctl next"),       { locked = true })
hl.bind("XF86AudioPrev",  hl.dsp.exec_cmd("playerctl previous"),   { locked = true })

-------------------
---- UTILITIES ----
-------------------

-- Screen Capture
hl.bind(mainMod .. " + P",     hl.dsp.exec_cmd("hyprpicker -a -n"))
-- hypr-shot freezes the screen before the selection, so hovered tooltips and menus stay visible
local shot = os.getenv("HOME") .. "/bin/hypr-shot "
hl.bind("Print",               hl.dsp.exec_cmd(shot .. "region"))
hl.bind(mainMod .. " + Print", hl.dsp.exec_cmd(shot .. "screen"))
hl.bind("SHIFT + Print",       hl.dsp.exec_cmd(shot .. "delay 3"))

-- Clipboard history (cliphist, filled by autostart.lua) in walker; Shift empties clipboard and
-- history, for example after pasting a password (zsh/bin/hypr-clipboard)
local clipboard = os.getenv("HOME") .. "/bin/hypr-clipboard "
hl.bind(mainMod .. " + V",         hl.dsp.exec_cmd(clipboard .. "pick"))
hl.bind(mainMod .. " + SHIFT + V", hl.dsp.exec_cmd(clipboard .. "forget"))

-------------------------------
---- WORKSPACES & MONITORS ----
-------------------------------

-- Focus on monitors
hl.bind(mainMod .. " + " .. digitCode(1), hl.dsp.focus({ monitor = MONITOR1 }))
hl.bind(mainMod .. " + " .. digitCode(2), hl.dsp.focus({ monitor = MONITOR2 }))
hl.bind(mainMod .. " + " .. digitCode(3), hl.dsp.focus({ monitor = MONITOR3 }))

-- Focus on workspace number
-- Absolute
for i = 1, NUM_WPM do
    local key = i % 10
    hl.bind(mainMod .. " + ALT + " .. digitCode(key), hl.dsp.focus({ workspace = i }))
end
-- Relative
for i = 1, NUM_WPM do
    local key = i % 10
    hl.bind(mainMod .. " + CONTROL + " .. digitCode(key), hl.dsp.focus({ workspace = "m~" .. i }))
end

-- Move to adjacent workspaces and next empty on a given monitor
hl.bind(mainMod .. " + CONTROL + Right",       hl.dsp.focus({ workspace = "m+1" }))
hl.bind(mainMod .. " + CONTROL + Left",        hl.dsp.focus({ workspace = "m-1" }))
hl.bind(mainMod .. " + CONTROL + Down",        hl.dsp.focus({ workspace = "emptym" }))

-- Scroll through existing workspaces & monitors
hl.bind(mainMod .. " + mouse_down",           hl.dsp.focus({ workspace = "m-1" }))
hl.bind(mainMod .. " + mouse_up",             hl.dsp.focus({ workspace = "m+1" }))
hl.bind(mainMod .. " + CONTROL + mouse_up",   hl.dsp.focus({ workspace = "m-1" }))
hl.bind(mainMod .. " + CONTROL + mouse_down", hl.dsp.focus({ workspace = "m+1" }))

-- Special workspace (scratchpad)
hl.bind(mainMod .. " + SHIFT + S", hl.dsp.window.move({ workspace = "special" }))
hl.bind(mainMod .. " + S",         hl.dsp.workspace.toggle_special())

---------------------------------
---- SUPER + A: TMUX-LIKE PREFIX ----
---------------------------------

-- Like tmux's Ctrl + A: press Super + A, then one key. Esc leaves without doing anything.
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
    hl.bind("R",      hl.dsp.submap("resize"))
    hl.bind("Z",      then_reset(hl.dsp.window.fullscreen({ mode = 1 })))
    hl.bind("T",      then_reset(hl.dsp.exec_cmd(os.getenv("HOME") .. "/bin/hypr-look")))
    hl.bind("P",      then_reset(hl.dsp.exec_cmd(os.getenv("HOME") .. "/bin/hypr-power")))
    hl.bind("W",      then_reset(hl.dsp.exec_cmd("waypaper --folder ~/.config/hypr/wallpapers --backend awww")))
    hl.bind("V",      then_reset(hl.dsp.exec_cmd(os.getenv("HOME") .. "/.config/waybar/scripts/vpn.sh menu")))
    hl.bind("N",      then_reset(hl.dsp.exec_cmd(os.getenv("HOME") .. "/bin/hypr-nightlight toggle")))
    for i = 1, 9 do
        hl.bind(digitCode(i), then_reset(hl.dsp.focus({ workspace = i })))
    end
    hl.bind("Escape", hl.dsp.submap("reset"))
end)

hl.define_submap("resize", function()
    local step = 40
    for _, key in ipairs({ { "H", -step, 0 }, { "Left", -step, 0 }, { "L", step, 0 }, { "Right", step, 0 },
                           { "K", 0, -step }, { "Up", 0, -step }, { "J", 0, step }, { "Down", 0, step } }) do
        hl.bind(key[1], hl.dsp.window.resize({ x = key[2], y = key[3], relative = true }), { repeating = true })
    end
    hl.bind("Escape", hl.dsp.submap("reset"))
    hl.bind("Return", hl.dsp.submap("reset"))
end)

hl.bind(mainMod .. " + A", hl.dsp.submap("prefix"))
