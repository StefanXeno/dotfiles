# Desktop design system

The Hyprland desktop follows one set of tokens across the compositor, the bar, overlays and both
GUI toolkits. The standard look is **prism** (`hypr-look prism`); the other looks (islands,
classic, glass, neon) only change Hyprland and Waybar and share everything below except the bar.

When a value changes here, change it in every file listed in its row.

## Color

Dracula (https://draculatheme.com/contribute). The palette lives in
`hypr/.config/hypr/config/colors.lua` and `waybar/.config/waybar/colors.css`.

| Role | Value | Used for |
|---|---|---|
| Background | `#282a36` | Windows, bar pills, notifications, launcher, GTK and Qt window content |
| Header bar | `#21222c` | GTK header bars (from the Dracula GTK theme) |
| Surface | `#44475a` | Inactive workspace buttons, sliders, hover, inactive window border |
| Text | `#f8f8f2` | All text |
| Dim text | text at 60 % | Secondary text: paused track, inactive network, VPN off. Keeps at least 4.3:1 on surfaces |
| Accent | `#bd93f9` (purple) | Focus: active workspace, clock, selection, notification frame |
| Border gradient | purple → pink `#ff79c6` → cyan `#8be9fd`, 45° | Border of the focused window only |
| Status | green `#50fa7b`, orange `#ffb86c`, red `#ff5555` | Running / connected, warning, critical or failed |
| Claude | `#d97757` | Claude usage pill, as in the tmux status bar |

Every bar module keeps its own icon color (CPU orange, RAM yellow, GPU green, volume cyan, VPN
green, ...); their detail cards (`scripts/panel.py`) use the same color. Values stay in the text color and only turn red when something runs hot.

Qt apps use Kvantum `Dracula-Solid` with two local changes: the window and base color is the
Dracula background (the theme ships a darker `#1e1f29`), and the focus frame is a solid line
instead of dashes, as in `gtk/.config/gtk-4.0/gtk.css`.

## Typography

| Role | Font | Size | Files |
|---|---|---|---|
| Interface (GTK, Qt, KDE, swaync, walker, lock screen, Discord) | Mona Sans | 11 pt | `vesktop/.../midnight-dracula.theme.css`, `fontconfig`, `gtk-3.0`/`gtk-4.0` `settings.ini`, `xsettingsd.conf`, `qt5ct`, `qt6ct`, `kdeglobals`, `install.sh` (gsettings), `swaync/style.css`, `hyprlock.conf` |
| Code (Ghostty, Neovim, Discord code blocks, fixed-width UI text) | Monaspace Neon (`MonaspiceNe Nerd Font`) | 15 px in Ghostty, 11 pt elsewhere | `ghostty/config.ghostty`, `midnight-dracula.theme.css`, `fontconfig`, `qt5ct`, `qt6ct`, `kdeglobals`, `install.sh` |
| Italics in the terminal (comments) | Monaspace Radon (`MonaspiceRn Nerd Font`) | as code | `ghostty/config.ghostty` |
| Bar pills, OSD | Monaspace Neon Propo, bold | 13 px | `waybar/looks/prism.css`, `swayosd/style.css` |
| Bar free text (window title, track) | Mona Sans, regular, tabular digits | 13 px | `waybar/looks/prism.css` |

Packages (Arch): `ttf-mona-sans`, `otf-monaspace-nerd`. The old pair (Inter, JetBrains Mono)
stays installed: fontconfig falls back to it, and the older looks still use JetBrains Mono in
the bar.

## Shape and space

| Token | Value | Where |
|---|---|---|
| Outer radius | 10 px | Windows (`looks/prism.lua`), bar pills, notifications, launcher, calendar popup, lock screen input and cover |
| Inner radius | 6 px | Elements inside a rounded surface: workspace buttons, launcher items and search, calendar days |
| Gaps | 6 px inside, 14 px outside | Between windows and to the screen edges; floating Dolphin keeps the outer gap |
| Border | 2 px | Focused window: gradient; other windows: surface color |
| Shadow | soft (range 18, black at 47 %) | Windows and popup cards; none under the bar islands (with the bar blur it made their bottom edge look heavier) |
| Opacity | Every window opaque, Ghostty included (`background-opacity = 1`) | Blur only shows behind layers (bar, launcher, notifications) |
| Dimming | 6 % on inactive windows | Light on purpose: GTK already fades inactive header bars |

The volume OSD (swayosd) stays a capsule (fully round): it is a transient indicator, not a surface.

## Bar layout (prism)

The bar is split into sections, one island each: work (workspaces, window title, media), the
clock, system (AI usage, CPU, RAM, GPU) and controls (keep awake, night light, volume, VPN, network,
tray, notifications, power). Segments inside an island have the inner radius and a short 1 px line at
25 % text color between them (`waybar/looks/prism.{jsonc,css}`).

Only clickable segments light up on hover (surface color): workspaces, track, clock, CPU, RAM,
GPU, keep awake, night light, volume, VPN, notifications, power. Read-only ones (window title, AI usage,
network) never do, so the hover tells what reacts to a click. A new clickable module needs its
hover rule in `prism.css`; the tooltip says what the click does.

A click on CPU, RAM, GPU or the volume opens a detail card under the pill
(`waybar/scripts/panel.py`), the clock opens the calendar (`calendar.py`). The key overview (`keys.py`, `Super` + `F1`) is the
same kind of card in the middle of the monitor. All of them use
`waybar/scripts/popup.py`: one transparent window over the monitor that draws the card (frame of a
focused window: 2 px gradient, 10 px radius, soft shadow) and closes on a click outside, Escape or
a second click on the pill. One popup at a time; data is read once a second only while it is open, except the CPU and
GPU load graphs: `waybar-stats.service` (`scripts/stats-history.py`) keeps their last minute in
`$XDG_RUNTIME_DIR/waybar-stats.json`, so the graphs open full.
A click on an empty part of the bar does not close it (the bar is a separate layer).

## Motion

Springy and a little playful (`hypr/.config/hypr/config/animations.lua`): windows pop in on a
spring, layers and workspaces slide in with a slight overshoot. prism keeps these unchanged; the
other looks override some of them.

## Checking a change

Look at every kind of window after a change, not only the terminal: Ghostty, a GTK 4 app
(GNOME Text Editor, pavucontrol), a GTK 3 app (waypaper), a Qt app (Dolphin), Firefox, notifications
(`notify-send test`), the launcher, the calendar popup and the lock screen.
