-- Animations (https://wiki.hypr.land/Configuring/Advanced-and-Cool/Animations/): springy windows,
-- sliding workspaces, layers (bar, launcher, notifications) fade and slide in.

hl.curve("easeOutQuint",   { type = "bezier", points = { {0.23, 1},    {0.32, 1}    } })
hl.curve("easeInOutCubic", { type = "bezier", points = { {0.65, 0.05}, {0.36, 1}    } })
hl.curve("linear",         { type = "bezier", points = { {0, 0},       {1, 1}       } })
hl.curve("quick",          { type = "bezier", points = { {0.15, 0},    {0.1, 1}     } })
hl.curve("overshoot",      { type = "bezier", points = { {0.5, 0.9},   {0.1, 1.1}   } })

hl.curve("easy",           { type = "spring", mass = 1, stiffness = 500, dampening = 35 })
hl.curve("rubber",         { type = "spring", mass = 1, stiffness = 200, dampening = 15 })

hl.animation({ leaf = "global",              enabled = true, speed = 4, bezier = "easeOutQuint" })
hl.animation({ leaf = "windowsIn",           enabled = true, speed = 4, spring = "rubber", style = "popin 70%" })
hl.animation({ leaf = "windowsOut",          enabled = true, speed = 3, bezier = "easeInOutCubic", style = "popin 80%" })
hl.animation({ leaf = "windowsMove",         enabled = true, speed = 4, spring = "easy",   style = "slide" })
hl.animation({ leaf = "border",              enabled = true, speed = 6, bezier = "easeOutQuint" })
hl.animation({ leaf = "fade",                enabled = true, speed = 4, bezier = "quick" })
hl.animation({ leaf = "layersIn",            enabled = true, speed = 4, bezier = "overshoot", style = "slide" })
hl.animation({ leaf = "layersOut",           enabled = true, speed = 3, bezier = "easeInOutCubic", style = "fade" })
hl.animation({ leaf = "workspaces",          enabled = true, speed = 5, bezier = "overshoot", style = "slidefade 20%" })
hl.animation({ leaf = "specialWorkspaceIn",  enabled = true, speed = 3, bezier = "overshoot", style = "slide top" })
hl.animation({ leaf = "specialWorkspaceOut", enabled = true, speed = 3, bezier = "quick",     style = "slide top" })
