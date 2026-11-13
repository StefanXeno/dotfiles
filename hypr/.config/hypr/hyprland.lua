-- CachyOS Hyprland Configuration

require("config.animations")
require("config.autostart")
require("config.colors")
require("config.decorations")
require("config.variables")

-- Machine-specific overrides (monitor outputs, layout, scale): ~/.config/hypr/hyprland.local is
-- plain Lua, not tracked in git. Loaded right after the variables so it can set MONITOR1..3.
local local_config = os.getenv("HOME") .. "/.config/hypr/hyprland.local"
local local_file = io.open(local_config, "r")
if local_file then
    local_file:close()
    dofile(local_config)
end
require("config.environment")
require("config.inputs")
require("config.binds")
require("config.misc")
require("config.mouse")
require("config.monitors")
require("config.windowrules")
require("config.workspaces")

-- Look (decorations, animations) on top of the base config: chosen with hypr-look and saved in
-- ~/.local/state/hypr/look. Without a choice it is "islands"; a broken look falls back to "classic".
local state_dir = os.getenv("XDG_STATE_HOME") or (os.getenv("HOME") .. "/.local/state")
local look_file = io.open(state_dir .. "/hypr/look", "r")
local look = look_file and look_file:read("l") or "islands"
if look_file then look_file:close() end
if not pcall(require, "looks." .. look) then
    require("looks.classic")
end
