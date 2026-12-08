# Desktop design system

The Hyprland desktop follows one set of tokens across the compositor, the bar, overlays and both
GUI toolkits. The look is **prism** (`hypr-look prism`). A new look would only change Hyprland and
Waybar (`hypr/looks/<look>.lua`, `waybar/looks/<look>.{jsonc,css}`) and share everything below
except the bar.

When a value changes here, change it in every file listed in its row.

## Color

Dracula (https://draculatheme.com/contribute). The palette lives in
`hypr/.config/hypr/config/colors.lua` and `waybar/.config/waybar/colors.css`.

| Role | Value | Used for |
|---|---|---|
| Background | `#282a36` | Windows, bar pills, notifications, launcher, GTK and Qt window content |
| Header bar | `#21222c` | GTK header bars (from the Dracula GTK theme) |
| Surface | `#44475a` | Sliders, hover, inactive window border |
| Text | `#f8f8f2` | All text |
| Dim text | text at 60 % | Secondary text: paused track, inactive network, VPN off. Keeps at least 4.3:1 on surfaces |
| Accent | `#bd93f9` (purple) | Focus: selection, workspace shown on the other monitor, glow of the focused window and of cards, the time-left line of notifications |
| Border gradient | purple → pink `#ff79c6` → cyan `#8be9fd`, 45° | Border of the focused window, of popup cards, notifications, the notification center (`swaync/style.css`) and the launcher (`walker/.../themes/dracula/style.css`); fill of the active workspace and the clock (the bar's only two filled accents) |
| Status | green `#50fa7b`, orange `#ffb86c`, red `#ff5555` | Running / connected, warning, critical or failed |
| Claude | `#d97757` | Claude usage pill, as in the tmux status bar |

Every bar module keeps its own icon color (CPU orange, RAM yellow, GPU green, volume cyan, VPN
green, headset cyan, tray cyan, notification bell purple, both pink while something waits, ...); their detail cards (`scripts/panel.py`) use the same color. Values (volume and the unread count included) stay in the text color and only turn red when something runs hot.

Qt apps use Kvantum `Dracula-Solid` with two local changes: the window and base color is the
Dracula background (the theme ships a darker `#1e1f29`), and the focus frame is a solid line
instead of dashes, as in `gtk/.config/gtk-4.0/gtk.css`.

One cursor everywhere: Bibata-Modern-Ice (white, rounded), 24 px. Hyprland reads it as hyprcursor
theme, X11 apps and Steam games as XCursor theme (`uwsm/.config/uwsm/env`), GTK from its settings
files, xsettingsd and gsettings (`install.sh`); `gtk/.icons/default` is the fallback for apps that
ignore all of these. A theme without hyprcursor files (Dracula-cursors) made Hyprland fall back to
another one, so windows and X11 apps showed two different cursors.

## Typography

| Role | Font | Size | Files |
|---|---|---|---|
| Interface (GTK, Qt, KDE, swaync, walker, lock screen, Discord) | Mona Sans | 11 pt | `vesktop/.../midnight-dracula.theme.css`, `fontconfig`, `gtk-3.0`/`gtk-4.0` `settings.ini`, `xsettingsd.conf`, `qt5ct`, `qt6ct`, `kdeglobals`, `install.sh` (gsettings), `swaync/style.css`, `hyprlock.conf` |
| Code (Ghostty, Neovim, Discord code blocks, fixed-width UI text) | Monaspace Neon (`MonaspiceNe Nerd Font`) | 15 px in Ghostty, 11 pt elsewhere | `ghostty/config.ghostty`, `midnight-dracula.theme.css`, `fontconfig`, `qt5ct`, `qt6ct`, `kdeglobals`, `install.sh` |
| Italics in the terminal (comments) | Monaspace Radon (`MonaspiceRn Nerd Font`) | as code | `ghostty/config.ghostty` |
| Bar segments, OSD | Monaspace Neon Propo, bold | 13 px | `waybar/looks/prism.css`, `swayosd/style.css` |
| Bar free text (window title, track) | Mona Sans, regular, tabular digits | 13 px | `waybar/looks/prism.css` |

Packages (Arch): `ttf-mona-sans`, `otf-monaspace-nerd`. The old pair (Inter, JetBrains Mono)
stays installed: fontconfig falls back to it.

## Shape and space

| Token | Value | Where |
|---|---|---|
| Outer radius | 10 px | Windows (`looks/prism.lua`), the bar, notifications, launcher, calendar popup, lock screen input and cover |
| Inner radius | 6 px | Elements inside a rounded surface: bar segments, workspace buttons, the clock, launcher items and search, calendar days |
| Gaps | 6 px inside, 14 px outside | Between windows and to the screen edges |
| Border | 2 px | Focused window: gradient; other windows: surface color |
| Shadow | Focused window: purple glow (range 20, `#bd93f9` at 35 %); other windows black at 27 %; popup cards, notifications, the notification center and the launcher the same purple glow (critical notifications in red) | None under the bar (with the bar blur it made its bottom edge look heavier) |
| Opacity | Every window opaque, Ghostty included (`background-opacity = 1`) | Blur only shows behind layers (bar, notifications); the launcher is opaque like the popup cards |
| Dimming | 6 % on inactive windows | Light on purpose: GTK already fades inactive header bars |

The volume OSD (swayosd) stays a capsule (fully round): it is a transient indicator, not a surface.

## Bar layout (prism)

One floating bar (`waybar/looks/prism.{jsonc,css}`), 38 px high and 8 px from the top of the
screen, so windows start the 14 px outer gap below it, as at the sides. It has the outer radius
and a 1 px edge in
Dracula's comment blue at 50 %, so its outline shows on dark wallpapers too. Dense on purpose:
segments have 4 px padding on each side (8 px between neighbours), and on the right a thin line in
the same blue, 16 px high, parts the sections with 8 px on each side. AI usage, CPU, RAM, GPU and
network color only their icons; the values stay in the text color and their units (`%`, `°C`,
`Mbit/s`, `h`/`m`) are dimmed to 60 % at normal weight in the modules' pango markup, so the
numbers stand out. From left to right it goes from where you are to what you
can switch, with power at the edge:

- left, work: workspaces (only the active one filled, with the gradient), window title, media
  (long free text needs the room)
- center: the clock, a gradient pill
- right, monitor: AI usage (local model name, Claude usage), CPU, RAM and GPU load, network (link
  icon, next to it upload above download in Mbit/s in small type, `scripts/net.py`): values to
  read, the hardware ones open a detail card. CPU and GPU show their temperature only when it is
  critical (85 / 83 °C), in red; the tooltip always has it
- right, controls: VPN (icon only, green while a tunnel is up), volume, headset battery (only with a
  wireless headset, red at 20 % and below, with a critical notification at 20 and 10 %), keep awake
  (coffee cup), night light
- right, session: EAC (green gamepad with "EAC", only in the EAC boot of anti-cheat games),
  tray (one pill with the number of tray apps, on the primary monitor only),
  notifications (the unread count next to the bell, none while 0), power

Only clickable segments light up on hover (surface color): workspaces, track, clock, CPU, RAM,
GPU, network, keep awake, night light, volume, VPN, tray, notifications, power. Read-only ones (window
title, AI usage, EAC) never do, so the hover tells what reacts to a click. A new clickable module needs its
hover rule in `prism.css`; the tooltip says what the click does.

A click on CPU, RAM, GPU, the network or the volume opens a detail card under the pill
(`waybar/scripts/panel.py`), a click on the VPN the list of WireGuard tunnels to switch, on the
media the player card (cover, seek bar, transport buttons with the play button in the clock's
gradient, the player's own volume, the list of players to switch), on the tray the tray card. The
clock opens the calendar (`calendar.py`). The key overview (`keys.py`, `Super` + `F1`) is the
same kind of card in the middle of the monitor. All of them use
`waybar/scripts/popup.py`: one transparent window over the monitor that draws the card (frame of a
focused window: 2 px gradient, 10 px radius, soft purple glow) and closes on a click outside, Escape or
a second click on the pill. One popup at a time; data is read once a second only while it is open, except the CPU,
GPU and network graphs: `waybar-stats.service` (`scripts/stats-history.py`) keeps their last minute in
`$XDG_RUNTIME_DIR/waybar-stats.json`, so the graphs open full.
A click on an empty part of the bar does not close it (the bar is a separate layer).

## Notifications (swaync)

420 px wide, top right under the bar. Each notification and the notification center wear the
popup card frame (gradient border, purple glow; red for critical ones), drawn as two background
layers because GTK cannot round a border-image. The age next to the title is small and dim. A thin
purple line along the bottom edge runs out with the timeout (6 s, low 4 s); critical ones stay
until closed and have none. swaync has no app name label and no timer that CSS can see: the line is
a CSS animation and runs out early after a hover.

## Tray

No row of app icons in the bar: their colors and styles never matched the bar's glyphs. One pill
(`scripts/tray.py`) shows the tray icon and the number of tray apps; a click opens the tray card
with each app's own icon, its name and where it is (its workspace, or the background). A click on
an app runs its tray action (usually: show the window), a right click opens its tray menu inline in
the card. `tray.py` is also the StatusNotifierWatcher apps register with, which Waybar's own tray
module would otherwise provide.

The pill shows only on the primary monitor. `hyprland.lua` writes
`PRIMARY_MONITOR` (from `hyprland.local`) to `$XDG_RUNTIME_DIR/hypr-primary-monitor`; `hypr-look`
then starts one bar on that output and one on every other output with the overrides of
`looks/<look>.secondary.jsonc` (prism: the session section without the tray). Without a primary
monitor, or while it is not connected, every monitor gets the plain look with the tray pill.

## Motion

Springy and a little playful (`hypr/.config/hypr/config/animations.lua`): windows pop in on a
spring, layers and workspaces slide in with a slight overshoot. prism keeps these unchanged.

## Checking a change

Look at every kind of window after a change, not only the terminal: Ghostty, a GTK 4 app
(GNOME Text Editor, pavucontrol), a GTK 3 app (waypaper), a Qt app (Dolphin), Firefox, notifications
(`notify-send test`), the launcher, the calendar popup and the lock screen.
