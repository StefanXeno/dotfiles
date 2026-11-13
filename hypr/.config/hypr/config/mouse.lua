-- Mouse utilities: replacements for PowerToys Find My Mouse and cursor wrap

-----------------------
---- FIND MY MOUSE ----
-----------------------

-- hypr-dynamic-cursors (https://github.com/VirtCode/hypr-dynamic-cursors), loaded by
-- `hyprpm reload` in autostart.lua. Shake the mouse or tap Ctrl twice to enlarge the cursor.
-- Guarded, because the plugin is not loaded yet when Hyprland parses the config the first time.
if hl.plugin.dynamic_cursors then
    hl.config({ plugin = { dynamic_cursors = { mode = "none", shake = { enabled = true } } } })

    local DOUBLE_TAP_MS = 300
    local armed = false
    local tap = 0 -- counts taps, so the timer of an older tap cannot disarm a newer one

    hl.bind("CONTROL + Control_L", function()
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
    end, { release = true, non_consuming = true })
end

---------------------
---- CURSOR WRAP ----
---------------------

-- Leaving the monitor layout on one side brings the cursor back on the opposite side.
-- Paused while the focused window is fullscreen (games). Vertical wrap also triggers at the top
-- edge, where Waybar is: set WRAP_VERTICAL = false if that gets in the way.
local WRAP_HORIZONTAL = true
local WRAP_VERTICAL = true
local WRAP_INTERVAL_MS = 16

-- Size of a monitor in layout coordinates (scaled, rotated).
local function logical_size(m)
    local w, h = m.width / m.scale, m.height / m.scale
    if m.transform % 2 == 1 then w, h = h, w end
    return w, h
end

local function on_a_monitor(x, y, monitors)
    for _, m in ipairs(monitors) do
        local w, h = logical_size(m)
        if x >= m.x and x < m.x + w and y >= m.y and y < m.y + h then return true end
    end
    return false
end

local function wrap_cursor()
    local win = hl.get_active_window()
    if win and win.fullscreen and win.fullscreen ~= 0 then return end
    local pos = hl.get_cursor_pos()
    if not pos then return end

    local monitors = hl.get_monitors()
    local min_x, min_y, max_x, max_y = math.huge, math.huge, -math.huge, -math.huge
    for _, m in ipairs(monitors) do
        local w, h = logical_size(m)
        min_x, min_y = math.min(min_x, m.x), math.min(min_y, m.y)
        max_x, max_y = math.max(max_x, m.x + w), math.max(max_y, m.y + h)
    end

    local x, y = pos.x, pos.y
    if WRAP_HORIZONTAL then
        if x <= min_x then x = max_x - 2 elseif x >= max_x - 1 then x = min_x + 1 end
    end
    if WRAP_VERTICAL then
        if y <= min_y then y = max_y - 2 elseif y >= max_y - 1 then y = min_y + 1 end
    end
    -- Only warp to a point that is really on a monitor (layouts are not always rectangular).
    if (x ~= pos.x or y ~= pos.y) and on_a_monitor(x, y, monitors) then
        hl.dispatch(hl.dsp.cursor.move({ x = x, y = y }))
    end
end

hl.timer(wrap_cursor, { timeout = WRAP_INTERVAL_MS, type = "repeat" })
