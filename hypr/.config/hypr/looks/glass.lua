-- Look "glass": frosted, very transparent windows with thin light borders and calm animations.

hl.config({
    general = {
        gaps_in = 8,
        gaps_out = 20,
        border_size = 1,
        col = {
            active_border = { colors = { "rgba(f8f8f2aa)", "rgba(bd93f966)" }, angle = 90 },
            inactive_border = "rgba(f8f8f222)",
        },
    },
    decoration = {
        rounding = 18,
        active_opacity = 0.82,
        inactive_opacity = 0.7,
        dim_inactive = false,
        blur = { variant = "frost", size = 10, passes = 4, vibrancy = 0.3, noise = 0.03 },
        shadow = { enabled = true, range = 30, render_power = 2, color = "rgba(00000055)", color_inactive = "rgba(00000033)" },
        wobble = { enabled = false },
    },
})

hl.animation({ leaf = "windowsIn",  enabled = true, speed = 5, bezier = "easeOutQuint", style = "popin 90%" })
hl.animation({ leaf = "workspaces", enabled = true, speed = 6, bezier = "easeOutQuint", style = "slidefade 10%" })
