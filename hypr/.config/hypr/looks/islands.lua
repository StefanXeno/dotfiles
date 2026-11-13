-- Look "islands" (the standard look): opaque windows, big rounding and deep shadows, tight gaps.

hl.config({
    general = {
        gaps_in = 6,
        gaps_out = 14,
        border_size = 2,
        col = {
            active_border = DRACULA_PURPLE,
            inactive_border = "rgba(44475aff)",
        },
    },
    decoration = {
        rounding = 20,
        active_opacity = 1,
        inactive_opacity = 1,
        dim_inactive = true,
        dim_strength = 0.12,
        shadow = { enabled = true, range = 40, render_power = 2, color = "rgba(000000aa)", color_inactive = "rgba(00000066)" },
        wobble = { enabled = false },
    },
})

hl.animation({ leaf = "windowsIn",  enabled = true, speed = 5, spring = "easy", style = "slide" })
hl.animation({ leaf = "workspaces", enabled = true, speed = 5, bezier = "easeOutQuint", style = "slide" })
