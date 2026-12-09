# EAC boot (anti-cheat games)

Games with Easy Anti-Cheat Linux v2 (Fortnite) only start in the CachyOS EAC boot: the
`linux-cachyos-eac` kernel, started by the CachyOS-signed systemd-boot with Secure Boot on. The
system side is set up once with `sudo eac-setup` and checked with `sudo eac-status`, which must
end with `All checks passed` in the EAC boot (CachyOS wiki: Easy Anti-Cheat). Limine stays the
default boot manager; its own menu entry for the EAC kernel boots, but fails the EAC checks.

## What the dotfiles add

| Part | File | Behaviour |
|---|---|---|
| Power menu | `zsh/bin/hypr-power` | Normal boot: "Reboot to EAC". EAC boot: Reboot starts the EAC boot again, "Reboot to normal" leaves it |
| Bar indicator | `waybar/.config/waybar/modules.jsonc` (`custom/eac`) | Green gamepad with "EAC" while the EAC kernel runs, hidden otherwise |
| No VRR | `hypr/.config/hypr/config/misc.lua` | `vrr = 0` in the EAC boot (Fortnite flickered heavily with VRR on NVIDIA), `vrr = 3` otherwise |
| No password | `docs/system/50-eac-boot.rules` (template, not stowed) | polkit lets wheel users run exactly `pkexec /usr/bin/eac-setup boot` without a password |

The EAC boot is detected by the kernel name: `/proc/sys/kernel/osrelease` ends in `-eac`.

Only the power menu keeps you in the EAC boot. `eac-setup boot` sets the firmware's `BootNext`,
which lasts one boot, so `reboot` in a terminal or any other restart returns to Limine and the
normal kernel.

## Installing the polkit rule

Without it, polkit asks for the password on every reboot into the EAC boot (`BootNext` needs
root). The rule lives under `/etc`, outside the reach of Stow, so it is installed by hand:

```sh
sudo install -m 644 ~/dotfiles/docs/system/50-eac-boot.rules /etc/polkit-1/rules.d/
```

polkit reads new rules at once. Any other `eac-setup` call (enrolling keys, installing packages)
still asks for the password. Remove it with `sudo rm /etc/polkit-1/rules.d/50-eac-boot.rules`.

## Keep in mind

- Re-run `sudo eac-setup` after changing kernel options or after a firmware update or reset (it can
  delete the "CachyOS EAC" firmware entry).
- Never sign the EAC kernel or the CachyOS-signed systemd-boot with sbctl, and never restore the
  factory Secure Boot keys: both break the EAC boot.
- DKMS modules do not load in the EAC boot (`module.sig_enforce=1`); NVIDIA comes from
  `linux-cachyos-eac-nvidia-open`.
