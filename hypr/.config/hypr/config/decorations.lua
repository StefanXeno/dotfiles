-- Decorations every look shares: grabbing and resizing at the border, group colors, and the blur
-- behind layers (bar, launcher, notifications) and popups. Windows themselves are opaque.
-- Gaps, border colors, rounding, opacity, dimming and shadow belong to the look
-- (looks/<look>.lua, standard prism); the tokens are in docs/design.md.

hl.config({
    general = {
        extend_border_grab_area = 10,
        resize_on_border = true,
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
        rounding_power = 2.5,
        -- Fullscreen windows (games, videos) stay fully opaque whatever the look sets
        fullscreen_opacity = 1,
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
    },
})
