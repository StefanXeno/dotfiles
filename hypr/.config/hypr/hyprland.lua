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
