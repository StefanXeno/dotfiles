-- Look "prism" (the standard look): opaque Dracula windows with a purple-pink-cyan gradient border,
-- medium rounding, a soft purple glow around the focused window (dark shadow on the others) and
-- light dimming (GTK already fades inactive header bars, so a
-- strong dim made their titles hard to read). Keeps the springy animations of animations.lua.
-- Tokens and the reasoning behind them: docs/design.md.

hl.config({
    general = {
        gaps_in = 6,
        gaps_out = 14,
        border_size = 2,
        col = {
            active_border = {
                colors = { DRACULA_PURPLE, DRACULA_PINK, DRACULA_CYAN },
                angle = 45,
            },
            inactive_border = "rgba(44475aff)",
        },
    },
    decoration = {
        rounding = 10,
        active_opacity = 1,
        inactive_opacity = 1,
        dim_inactive = true,
        dim_strength = 0.06,
        shadow = { enabled = true, range = 20, render_power = 3, color = "rgba(bd93f95a)", color_inactive = "rgba(00000044)" },
        wobble = { enabled = false },
    },
})
