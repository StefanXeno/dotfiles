# Hyprland Cheatsheet

**Super** is the Windows key. Keys are defined in `hypr/.config/hypr/config/binds.lua` and `mouse.lua`;
`Super` + `F1` (or `Super` + `/`) shows every active key on screen, with search.

## Apps and launcher

| Action | Keys | What it does |
|---|---|---|
| Launcher | `Super` + `Space` | walker: apps, calculator, files, web search |
| Emoji picker | `Super` + `.` | walker with emoji and symbols |
| Window switcher | `Super` + `Tab` | walker with all open windows |
| Terminal | `Super` + `Enter` or `Ctrl` + `Alt` + `T` | Open Ghostty |
| Browser | `Super` + `W` | Open Firefox |
| File manager | `Super` + `E` | Open Dolphin |
| Calculator | `Super` + `C` | Open the GNOME calculator |
| Text editor | `Super` + `T` | Open the GNOME text editor |
| Task manager | `Ctrl` + `Shift` + `Esc` | btop in a terminal |
| Lock screen | `Super` + `L` | hyprlock; also locks itself after 10 minutes idle |
| All shortcuts | `Super` + `F1` or `Super` + `/` | Overview of every key binding, read from the running Hyprland; type to search, `Esc` closes |

## Windows

| Action | Keys | What it does |
|---|---|---|
| Close window | `Super` + `Q` | Close the focused window (`Ctrl` + `Q` stays the app's own quit) |
| Kill a frozen app | `Super` + `Esc` | Then click the window to kill it |
| Move focus (tmux- and Neovim-aware) | `Alt` + `h`/`j`/`k`/`l` | Next Neovim split in that direction, then the next tmux pane, otherwise the next window |
| Move focus | `Super` + arrow keys | Focus the window in that direction |
| Move window | `Alt` + `Shift` + `h`/`j`/`k`/`l` or `Super` + `Shift` + arrows | Swap the window with its neighbor in that direction |
| Cycle windows | `Alt` + `Tab` | Focus the next window |
| Fullscreen | `Super` + `F` | Real fullscreen (games, videos) |
| Maximize | `Super` + `D` | Fill the screen, bar stays visible |
| Float / tile | `Super` + `Alt` + `Space` | Toggle between floating and tiled |
| Split direction | `Super` + `J` | Switch the split of the current pair between side by side and stacked |
| Drag window | `Super` + left mouse button | Move the window with the mouse |
| Resize window | `Super` + right mouse button | Resize the window with the mouse |

## Super + A prefix (like tmux Ctrl + A)

| Action | Keys | What it does |
|---|---|---|
| Resize mode | `Super` + `A`, then `r` | `h`/`j`/`k`/`l` or arrows resize the window; `Esc` or `Enter` leaves |
| Zoom | `Super` + `A`, then `z` | Maximize the window with the bar visible (toggle) |
| Power menu | `Super` + `A`, then `p` | Lock, log out, suspend, reboot, switch between the normal and the EAC boot (anti-cheat games; in the EAC boot, Reboot stays in it) or shut down |
| Switch look | `Super` + `A`, then `t` | Pick a desktop look (only prism for now); the lock screen uses its wallpaper |
| Wallpaper | `Super` + `A`, then `w` | Pick a wallpaper in waypaper, also a different one per monitor; its slideshow (waypaperd, started at login) changes it on a timer; the images live only locally in `~/.config/hypr/wallpapers` |
| VPN | `Super` + `A`, then `v` | Pick a WireGuard tunnel to connect or disconnect |
| Night light | `Super` + `A`, then `n` | Warmer colors on or off until the next switch time of the schedule (on at 20:30, off at 7:00) |
| Autostart | `Super` + `A`, then `s` | Pick apps that start with the session (marked with a check); a pick switches one on or off |
| Default apps | `Super` + `A`, then `d` | Pick the app that opens a kind of file: browser, file manager, PDF, images, videos, music, text, archives, mail |
| Workspace 1–9 | `Super` + `A`, then `1`–`9` | Jump to that workspace |
| Leave the prefix | `Esc` | Back to normal keys without doing anything |

## Workspaces and monitors

| Action | Keys | What it does |
|---|---|---|
| Workspace 1–3 of this monitor | `Super` + `1`–`3` | Also `Super` + `Ctrl` + `1`–`3`; on the right monitor these are its workspaces |
| Workspace 1–3 (any monitor) | `Super` + `Alt` + `1`–`3` | Jump to workspace 1–3 wherever it is |
| Next / previous workspace | `Super` + `Ctrl` + `→` / `←` | Also `Super` + mouse wheel |
| Next empty workspace | `Super` + `Ctrl` + `↓` | Open an empty workspace on this monitor |
| Window to workspace | `Super` + `Shift` + `1`–`3` | Move the focused window to that workspace of this monitor and follow it (also with `Ctrl`) |
| Window to workspace, stay | `Super` + `Shift` + `Alt` + `1`–`3` | Move the window without following it |
| Focus the other monitor | `Super` + arrow keys | Focus moves across the monitor edge |
| Window to the other monitor | `Super` + `Shift` + mouse wheel | Or `Super` + `Shift` + arrows across the edge |
| Scratchpad | `Super` + `S` | Show or hide the scratchpad workspace |
| Window to scratchpad | `Super` + `Shift` + `S` | Park the window in the scratchpad |

## Screenshots, clipboard, small tools

| Action | Keys | What it does |
|---|---|---|
| Screenshot of an area | `Print` | Freezes the screen, then select an area; hovered tooltips and menus stay in the image. Clipboard and `~/Pictures/Screenshots` |
| Screenshot of the screen | `Super` + `Print` | All screens; clipboard and `~/Pictures/Screenshots` |
| Delayed screenshot | `Shift` + `Print` | Select an area, then it is captured 3 s later (time to hover something) |
| Save gameplay clip | `Alt` + `F10` | GPU Screen Recorder keeps the last 60 s of the focused monitor; saves them to `~/Videos` (a folder per game). `Alt` + `Shift` + `F10` switches the replay buffer on or off |
| Record | `Alt` + `F9` | Start or stop a normal recording |
| Recorder overlay | `Alt` + `Z` | GPU Screen Recorder's settings: length, quality, audio, folder, streaming |
| Clipboard history | `Super` + `V` | Pick an older clipboard entry in walker; emptied at login and on every lock. Copies from password managers (secret hint or focused Bitwarden/KeePassXC window) are never stored |
| Forget the clipboard | `Super` + `Shift` + `V` | Empty the clipboard and the whole history, for example after pasting a password from the browser |
| Color picker | `Super` + `P` | Click a pixel; the color code goes to the clipboard |
| Screen zoom | `Super` + `+` / `-` | Magnify around the cursor |
| Find the mouse | Shake the mouse or tap `Ctrl` twice | The cursor gets big for a moment; off while a fullscreen app (game) has focus |
| Cursor wrap | Push the cursor past a screen edge | It comes back on the opposite side (`WRAP_VERTICAL` in `mouse.lua`) |

## Typing special characters (compose key)

| Action | Keys | What it does |
|---|---|---|
| Umlauts | `Caps Lock`, `"`, `a` | ä (also ö, ü, Ä, Ö, Ü) |
| Sharp s | `Caps Lock`, `s`, `s` | ß |
| Euro | `Caps Lock`, `=`, `e` | € |
| Emoji by name | `Caps Lock`, `Caps Lock`, name | For example `winking` gives 😉 (WinCompose names, `~/.XCompose`) |

## Bar and notifications

| Action | Keys | What it does |
|---|---|---|
| Keep awake | Click the coffee cup in Waybar | Full green cup: no lock and no screen off while it is on |
| Network | Click the traffic in Waybar | The bar shows download (cyan) and upload (pink) in Mbit/s; the card adds graphs of the last minute, address, gateway, totals since boot and the VPN state |
| Night light | Click the sun/moon in Waybar | Orange moon: warmer colors are on. Click switches until the next switch time of the schedule |
| Notification center | Click the bell in Waybar | History, Clear All, do-not-disturb |
| Do not disturb | Right-click the bell | Toggle do-not-disturb |
| Volume | Media keys or click the volume in Waybar | Click opens the audio panel (output device, volume, one slider per app, microphone; click an icon to mute), scrolling changes the volume. The media keys show a popup |
| System details | Click CPU, RAM or GPU in Waybar | A card with per-core load, temperatures, clock, history and top processes (RAM: memory, swap and top processes; GPU: load, VRAM, power, fan). Click again, Escape or click elsewhere to close |
| VPN | Click the shield in Waybar | Click lists the WireGuard tunnels, a click on one connects or disconnects it; right-click switches on/off at once; green while connected |
| Calendar | Click the clock in Waybar | Opens a calendar with week numbers, click again, Escape or click outside to close; arrows or scrolling change the month, a click on the month goes back to today |
| Media | Click the track in Waybar | Click play/pause, right-click next, middle-click previous, scroll seeks |
| Power | Click the power button in Waybar | Lock, log out, suspend, reboot, switch between the normal and the EAC boot (anti-cheat games; in the EAC boot, Reboot stays in it) or shut down |

## Commands

| Task | Command | What it does |
|---|---|---|
| Reload the config | `hyprctl reload` | Usually not needed: Hyprland reloads when a config file is saved |
| Show all keys | `hyprctl binds` | List every active key binding (on screen: `Super` + `F1`) |
| Night light | `hypr-nightlight toggle` | Also `on` / `off`; holds until the next scheduled change (warmer from 20:30, schedule in `hyprsunset.conf`) |
| Show monitors | `hyprctl monitors` | Output names for the monitor rules in `~/.config/hypr/hyprland.local` |
| Config errors | `hyprctl configerrors` | Show what is wrong in the config |
| Evaluate Lua | `hyprctl repl 'return hl.get_cursor_pos().x'` | Run Lua in the running Hyprland |
| Rebuild plugins | `hyprpm update` | After a Hyprland update (also offered automatically at login) |
| Re-stow dotfiles | `cd ~/dotfiles && make stow` | Link new files from the repo |
| Restart the bar | `hypr-look prism` | Reapply the look: restarts Waybar and sets its wallpaper |
