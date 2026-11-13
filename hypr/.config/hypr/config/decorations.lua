-- Look and feel: Dracula with the full set of effects (blur, shadows, glow, wobbly windows).
-- Fullscreen windows (games) stay fully opaque.

hl.config({
    general = {
        gaps_in = 6,
        gaps_out = 14,
        border_size = 3,
        extend_border_grab_area = 10,
        resize_on_border = true,
        col = {
            active_border = {
                colors = { DRACULA_PURPLE, DRACULA_PINK, DRACULA_CYAN },
                angle = 45,
            },
            inactive_border = "rgba(44475a99)",
        },
    },
    group = {
        col = {
            border_active = DRACULA_PINK,
            border_inactive = DRACULA_CURRENT_LINE,
            border_locked_active = DRACULA_ORANGE,
            border_locked_inactive = DRACULA_CURRENT_LINE,
        },
        groupbar = {
            col = {
                active = DRACULA_PURPLE,
                inactive = DRACULA_CURRENT_LINE,
                locked_active = DRACULA_ORANGE,
                locked_inactive = DRACULA_CURRENT_LINE,
            },
        },
    },
    decoration = {
        rounding = 14,
        rounding_power = 2.5,
        active_opacity = 0.92,
        inactive_opacity = 0.82,
        fullscreen_opacity = 1,
        dim_inactive = true,
        dim_strength = 0.08,
        dim_special = 0.4,
        blur = {
            enabled = true,
            variant = "acrylic",
            size = 8,
            passes = 4,
            vibrancy = 0.25,
            noise = 0.02,
            popups = true,
            special = true,
        },
        shadow = {
            enabled = true,
            range = 24,
            render_power = 3,
            color = "rgba(bd93f955)",
            color_inactive = "rgba(00000066)",
        },
        wobble = {
            enabled = true,
        },
    },
})
