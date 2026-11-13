-- Auto-start config
-- if you dont use UWSM add your auto start programs here, otherwise use XDG autostart https://wiki.archlinux.org/title/XDG_Autostart

hl.on("hyprland.start", function ()
    hl.exec_cmd("dbus-update-activation-environment --systemd --all")
    -- Load the hyprpm plugins (hypr-dynamic-cursors, see mouse.lua); rebuilds them after a
    -- Hyprland update (zsh/bin/hyprpm-sync in the dotfiles)
    hl.exec_cmd(os.getenv("HOME") .. "/bin/hyprpm-sync")
    hl.exec_cmd("hyprpaper")
    -- Waybar and wallpaper for the chosen look (zsh/bin/hypr-look in the dotfiles)
    hl.exec_cmd(os.getenv("HOME") .. "/bin/hypr-look start")
    -- walker needs its backend (elephant) first; service mode makes walker open instantly
    hl.exec_cmd("elephant")
    hl.exec_cmd("walker --gapplication-service")
    hl.exec_cmd("swaync")
    hl.exec_cmd("hypridle")
    hl.exec_cmd("wl-paste --watch cliphist store")
    hl.exec_cmd("xhost +SI:localuser:root")
end)
