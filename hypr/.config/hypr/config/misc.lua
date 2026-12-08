-- The CachyOS EAC kernel (anti-cheat games, started from the power menu) runs without VRR:
-- Fortnite flickered heavily with VRR on the NVIDIA card. The normal boot keeps it.
local osrelease = io.open("/proc/sys/kernel/osrelease", "r")
local eac_boot = osrelease ~= nil and osrelease:read("*l"):match("%-eac$") ~= nil
if osrelease then osrelease:close() end

hl.config({
    dwindle = {
        preserve_split = true,
    },
    ecosystem = {
        no_update_news = true,
        no_donation_nag = true,
    },
    misc = {
        col = {
            splash = DRACULA_PURPLE,
        },
        middle_click_paste = false,
        -- First frames before the wallpaper and the lock screen: black like the end of the boot
        -- splash, instead of Hyprland's own wallpaper and splash text, so hyprlock fades in from it
        disable_hyprland_logo = true,
        disable_splash_rendering = true,
        background_color = "rgb(000000)",
        enable_swallow = true,
        swallow_regex = "(kitty|ghostty|[Kk]onsole|Alacritty|gnome-terminal|xfce[0-9]?-terminal)",
        vrr = eac_boot and 0 or 3,
    },
    render = {
        direct_scanout = 2,
        -- Use the option below if you find games constantly black screening for a couple seconds whenever direct scanout enables/disables
        -- non_shader_cm = 0,
    },
    xwayland = {
        force_zero_scaling = true
    },
})
