---
name: hypr-rice
description: Change and check the look of the Hyprland desktop in the dotfiles repo (Hyprland Lua config, hypr-look looks, Waybar, swaync, walker, Ghostty, hyprlock, GTK/Qt/KDE theming, fonts, colors, radii, animations) and test visual changes on the live desktop. Use for ricing, theming, "make the desktop nicer", bar or window styling, or any screenshot-based check of the desktop.
---

# Hyprland ricing

The repo is `${DOTFILES_DIR:-$HOME/dotfiles}` (`$REPO` below). It is public: no private data.

## Source of truth

- `$REPO/docs/design.md` holds every design token (colors, fonts, radii, gaps, shadow, motion) and
  the files that set each one. Change a token there and in every file its row lists, in one change.
- The look switcher `zsh/bin/hypr-look` combines `hypr/.config/hypr/looks/<look>.lua` with
  `waybar/.config/waybar/looks/<look>.{jsonc,css}` and a wallpaper. The standard look is named in
  `hyprland.lua` and `hypr-look`. Each look's Waybar CSS stands alone and imports only
  `colors.css`: importing another look and overriding it made the selectors fight over
  specificity, and hover and state colors (`.high`, `.critical`) silently got lost.
- Direction and taste are the user's call. For a visual decision, show options (the `playground`
  skill, rendered mocks) and let the user pick; use the `frontend-design` skill to critique.

## Hyprland Lua config: traps

- Binds and rules use the Lua API: `hl.bind(keys, hl.dsp.exec_cmd(cmd))`, `hl.window_rule({...})`.
  `hyprctl dispatch` takes Lua, not the old syntax:
  `hyprctl dispatch 'hl.dsp.focus({ workspace = "5" })'`,
  `hyprctl dispatch 'hl.dsp.window.close({ window = "address:0x..." })'`.
- `exec_cmd` runs with Hyprland's PATH: no `~/bin`, no mise tools. Call scripts by full path
  (`os.getenv("HOME") .. "/bin/<script>"`), as the existing binds do. A bind that "does nothing" is
  usually this.
- After every reload run `hyprctl configerrors`; empty output means clean.
- Hyprland reloads by itself when a config file changes. pre-commit stashes unstaged files during a
  commit, so `hyprland.lua` vanishes for a moment and Hyprland can show a stale
  "cannot open hyprland.lua". Stage all Hyprland changes of a commit together, and if the banner
  appears, `hyprctl reload` clears it.
- Waybar does not reload by itself: `hypr-look <look>` restarts it. swaync: `swaync-client -rs`.
  walker loads its theme at start (it runs as a service). Ghostty: new windows, or `Ctrl+Shift+,`.
- New files need a re-stow: `stow --no-folding -d "$REPO" -t ~ <package>`.

## Waybar: clickable vs read-only

- Before calling bar work done, list every module of the look with its click actions (`on-click*`,
  `on-scroll*`, plus built-in ones: workspaces, idle_inhibitor, tray) and check the CSS against it:
  every clickable segment has a hover rule, no read-only one has. The tooltip of a clickable
  module says what the click does.
- Custom modules carry their hover state on the box around the label (`box:hover > #custom-x`);
  built-in modules on themselves (`#pulseaudio:hover`).
- Hover changes `background-color` only when a segment also uses a background image (a gradient
  fill like prism's clock and active workspace, or separator lines drawn as an image).
- Waybar's image module does not hide without an image: its box stays and gets the class `empty`.
  A group box stays visible when all its children are hidden.

## Popups (calendar, detail cards)

- `waybar/scripts/popup.py` is the one way to build a popup: a single transparent window over the
  monitor that draws the card itself (cairo frame) and closes on a click outside. `popup.claim()`
  keeps one popup open at a time across all scripts.
- Do not go back to two windows (card plus backdrop): with `no_focus` Hyprland lets clicks pass
  through the backdrop, with `stay_focused` on the card it keeps the pointer there, so clicks
  outside are lost and hypr-shot cannot select. Do not close on focus loss either: the user's
  pointer moves focus, so the popup vanished when the mouse left it.
- Nested GTK boxes with CSS radii and padding did not line up at the corners; draw frames with
  cairo (concentric rounded rectangles).
- A transparent window clears itself with `OPERATOR_SOURCE`: wrap that in `cr.save()` /
  `cr.restore()`. GTK hands the same cairo context on to the children; left on SOURCE, every
  half-transparent fill (shadow, highlight, chart area) punched a see-through hole and corners
  broke. Symptoms looked like partial-redraw bugs and two workarounds only hid it: look for the
  cause before patching symptoms.
- Finding other popups (`popup.claim`) reads `/proc/<pid>/cmdline` and only matches a Python
  interpreter running the script. `pgrep -f <path>` also matched a shell (and would match an
  editor) with the path in its command line and killed it.
- Render a card without touching the desktop: put `popup.build_card(content)` into a
  `Gtk.OffscreenWindow`, iterate the main loop, save `get_pixbuf()`. It shows the first frame
  only; anything that changes over time still needs a live check.

## Testing on the live desktop

The user works and plays on this desktop while you test. Their focus and windows come first.

- **Ask before** anything that changes the desktop: reloads, Waybar restarts, switching workspaces,
  opening or closing windows, opening a browser, `gsettings`. Say what happens and how long; batch
  it into one block so the user can step aside once.
- **Free without asking**: reading configs, headless rendering, screenshots of what is already on
  screen.
- Open test windows on a spare workspace of a monitor the user is not using. Right after the
  launch, record each new window's **address** from `hyprctl clients -j`.
- **Close only by address**, after checking it is one you opened (launch time, workspace, title).
  Never close or kill by class, title or process name: the class `com.mitchellh.ghostty` also
  matches the terminal you run in, and closing it ends your own session.
- Focus follows test windows, so the user's typing can land in them. Keep the block short, never
  touch a window with unsaved changes, and give the focus back to the user's workspace at the end.
- Do not test the lock screen yourself: it locks the user out. Ask them to look at it.
- You cannot move or click the mouse. Hover, click-outside and drag behavior are the user's to
  test: say exactly what to try, and do not call it working before they confirm.

## Looking at the result

- Screenshots: `grim -o <output> file.png` (outputs: `hyprctl monitors -j`),
  `grim -g "x,y WxH" file.png` (note the `x` between width and height). Then read the image.
- Pixel color: `grim -g "x,y 1x1" -t ppm - | tail -c 3 | od -An -tx1`.
- HTML mocks and playgrounds render without touching the desktop:
  `firefox --headless --no-remote --profile "$(mktemp -d)" --window-size=1600,1000 --screenshot out.png file:///path.html`.
  Font family names inside an HTML `style="..."` attribute need single quotes.
- Check every kind of window, not only the terminal: the list in `docs/design.md` ("Checking a
  change") covers GTK 4, GTK 3, Qt, Ghostty, Firefox, notifications, launcher and popups.
- Font family names are what `fc-list : family` prints (Nerd Fonts are renamed, for example
  `MonaspiceNe Nerd Font`, `AtkynsonMono Nerd Font`).

## Vendored themes

Kvantum `Dracula-Solid`, the Vesktop theme and similar files come from upstream. Mark every local
change with a comment that says what differs from upstream and why.
