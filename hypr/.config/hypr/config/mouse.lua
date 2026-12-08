-- Mouse utilities: replacements for PowerToys Find My Mouse and cursor wrap. Both stay out of
-- the way while the focused window is really fullscreen (games): shaking the mouse to aim or
-- tapping Ctrl to crouch must not enlarge the cursor.

-- The fullscreen state is a bit mask: 1 maximized, 2 fullscreen; a maximized window does not count
local function in_fullscreen()
    local win = hl.get_active_window()
    return win ~= nil and (tonumber(win.fullscreen) or 0) >= 2
end

-----------------------
---- FIND MY MOUSE ----
-----------------------

-- hypr-dynamic-cursors (https://github.com/VirtCode/hypr-dynamic-cursors), loaded by
-- `hyprpm reload` in autostart.lua. Shake the mouse or tap Ctrl twice to enlarge the cursor.
-- Guarded, because the plugin is not loaded yet when Hyprland parses the config the first time.
if hl.plugin.dynamic_cursors then
    -- X11 apps (Steam, games) draw their cursor themselves as a small image, which got pixelated
    -- when enlarged. While enlarged they get the theme's arrow, drawn sharp at the large size.
    hl.config({ plugin = { dynamic_cursors = {
        mode = "none",
        shake = { enabled = not in_fullscreen() },
        hyprcursor = { fallback = "left_ptr" },
    } } })

    -- The plugin has no fullscreen exception for shaking: switch it off while a fullscreen window
    -- has the focus. Checked a moment after the event, once the new state is in place.
    local shake_on = not in_fullscreen()
    local function update_shake()
        hl.timer(function()
            local want = not in_fullscreen()
            if want ~= shake_on then
                shake_on = want
                hl.config({ plugin = { dynamic_cursors = { shake = { enabled = want } } } })
            end
        end, { timeout = 50, type = "oneshot" })
    end
    for _, event in ipairs({ "window.active", "window.fullscreen", "window.close", "workspace.active", "monitor.focused" }) do
        hl.on(event, update_shake)
    end

    local DOUBLE_TAP_MS = 300
    local armed = false
    local tap = 0 -- counts taps, so the timer of an older tap cannot disarm a newer one

    hl.bind("CONTROL + Control_L", function()
        if in_fullscreen() then
            armed = false
            return
        end
        if armed then
            armed = false
            hl.dispatch(hl.plugin.dynamic_cursors.dsp_magnify({ duration = 1000, size = 4.0 }))
            return
        end
        armed = true
        tap = tap + 1
        local this_tap = tap
        hl.timer(function()
            if tap == this_tap then armed = false end
        end, { timeout = DOUBLE_TAP_MS, type = "oneshot" })
    end, { release = true, non_consuming = true, description = "Mouse: Find the mouse (tap Ctrl twice, or shake it)" })
end

---------------------
---- CURSOR WRAP ----
---------------------

-- Leaving the monitor layout on one side brings the cursor back on the opposite side.
-- Paused while the focused window is really fullscreen (games), not while it is only maximized. Vertical wrap also triggers at the top
-- edge, where Waybar is: set WRAP_VERTICAL = false if that gets in the way.
local WRAP_HORIZONTAL = true
local WRAP_VERTICAL = true
-- There is no Lua event for pointer motion, so a timer checks the cursor. It runs every frame
-- (16 ms) only near an edge; farther away it waits as long as a fast flick (WRAP_SPEED px/ms)
-- needs to reach the nearest wrapping edge, up to WRAP_MAX_MS.
local WRAP_MIN_MS = 16
local WRAP_MAX_MS = 160
local WRAP_SPEED = 20

-- Outer bounds and monitor rectangles in layout coordinates (scaled, rotated). Computed when the
-- monitor layout changes instead of on every check.
local layout

local function update_layout()
    local rects = {}
    local min_x, min_y, max_x, max_y = math.huge, math.huge, -math.huge, -math.huge
    for _, m in ipairs(hl.get_monitors()) do
        local w, h = m.width / m.scale, m.height / m.scale
        if m.transform % 2 == 1 then w, h = h, w end
        rects[#rects + 1] = { x = m.x, y = m.y, w = w, h = h }
        min_x, min_y = math.min(min_x, m.x), math.min(min_y, m.y)
        max_x, max_y = math.max(max_x, m.x + w), math.max(max_y, m.y + h)
    end
    layout = { rects = rects, min_x = min_x, min_y = min_y, max_x = max_x, max_y = max_y }
end

local function on_a_monitor(x, y)
    for _, r in ipairs(layout.rects) do
        if x >= r.x and x < r.x + r.w and y >= r.y and y < r.y + r.h then return true end
    end
    return false
end

local function wrap_cursor()
    local pos = hl.get_cursor_pos()
    if not pos or not layout or #layout.rects == 0 then return WRAP_MAX_MS end
    local b, x, y = layout, pos.x, pos.y
    local nx, ny, dist = x, y, math.huge
    if WRAP_HORIZONTAL then
        if x <= b.min_x then nx = b.max_x - 2 elseif x >= b.max_x - 1 then nx = b.min_x + 1 end
        dist = math.min(dist, x - b.min_x, b.max_x - 1 - x)
    end
    if WRAP_VERTICAL then
        if y <= b.min_y then ny = b.max_y - 2 elseif y >= b.max_y - 1 then ny = b.min_y + 1 end
        dist = math.min(dist, y - b.min_y, b.max_y - 1 - y)
    end
    -- Only warp to a point that is really on a monitor (layouts are not always rectangular), and
    -- not while the focused window is fullscreen (games)
    if (nx ~= x or ny ~= y) and on_a_monitor(nx, ny) and not in_fullscreen() then
        hl.dispatch(hl.dsp.cursor.move({ x = nx, y = ny }))
    end
    return math.floor(math.max(WRAP_MIN_MS, math.min(WRAP_MAX_MS, dist / WRAP_SPEED)))
end

update_layout()
for _, event in ipairs({ "monitor.added", "monitor.removed", "monitor.layout_changed" }) do
    hl.on(event, update_layout)
end

local wrap_timer
wrap_timer = hl.timer(function()
    wrap_timer:set_timeout(wrap_cursor())
end, { timeout = WRAP_MIN_MS, type = "repeat" })
