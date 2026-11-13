-- Look "neon": glowing borders with a rotating gradient, bold colors, wobbly windows.
-- The rotating border makes Hyprland redraw all the time, which costs some GPU and power.

hl.config({
    general = {
        gaps_in = 6,
        gaps_out = 14,
        border_size = 3,
        col = {
            active_border = { colors = { DRACULA_PINK, DRACULA_CYAN, DRACULA_PURPLE, DRACULA_PINK }, angle = 0 },
            inactive_border = "rgba(44475a88)",
        },
    },
    decoration = {
        rounding = 10,
        active_opacity = 0.95,
        inactive_opacity = 0.88,
        blur = { variant = "kawase", size = 4, passes = 2 },
        shadow = { enabled = false },
        glow = { enabled = true, range = 14, render_power = 3, color = "rgba(ff79c6aa)", color_inactive = "rgba(00000000)" },
        wobble = { enabled = true },
    },
})

hl.animation({ leaf = "borderangle", enabled = true, speed = 60, bezier = "linear", style = "loop" })
