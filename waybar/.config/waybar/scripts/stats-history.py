#!/usr/bin/python3
"""Background history for the CPU, GPU and network cards of the Waybar pills (scripts/panel.py).

Samples the total CPU load, the GPU load and the network traffic once a second and keeps the last
minute, so a card opens with a full graph instead of starting empty. Writes
$XDG_RUNTIME_DIR/waybar-stats.json (tmpfs, gone after logout) once a second:

    {"time": <unix seconds>, "cpu": [<load %>, ...], "gpu": [<load %>, ...],
     "rx": [<bytes/s down>, ...], "tx": [<bytes/s up>, ...]}

Runs as the user unit waybar-stats.service (started by the Hyprland autostart). Cheap on purpose:
/proc/stat for the CPU and one long-running "nvidia-smi -lms" for the GPU instead of starting
nvidia-smi every second. Without nvidia-smi, or once it ends, the GPU list stays empty.
"""
import ctypes
import glob
import json
import os
import selectors
import signal
import shutil
import subprocess
import time

SAMPLES = 60  # the cards draw the last minute
OUT = os.path.join(os.environ.get("XDG_RUNTIME_DIR", "/tmp"), "waybar-stats.json")


def cpu_times():
    with open("/proc/stat") as f:
        values = [int(v) for v in f.readline().split()[1:]]
    idle = values[3] + values[4]
    return sum(values) - idle, sum(values)


def net_bytes():
    """{interface: (received, sent)} bytes since boot of the physical interfaces that are up; a VPN
    tunnel's traffic also passes one of them, so it is not counted twice (same as panel.py)."""
    devices = {}
    for dev in glob.glob("/sys/class/net/*"):
        try:
            if not os.path.exists(dev + "/device") or open(dev + "/operstate").read().strip() != "up":
                continue
            devices[os.path.basename(dev)] = (int(open(dev + "/statistics/rx_bytes").read()),
                                              int(open(dev + "/statistics/tx_bytes").read()))
        except (OSError, ValueError):
            continue
    return devices


def net_delta(last, now):
    """(received, sent) bytes between two net_bytes() samples. Only interfaces up in both count:
    one that just came up would add all its bytes since boot as one sample. max(0, ...): counters
    start over when an interface goes down and up again."""
    rx = sum(max(0, now[d][0] - last[d][0]) for d in now if d in last)
    tx = sum(max(0, now[d][1] - last[d][1]) for d in now if d in last)
    return rx, tx


def _die_with_parent():
    """In the child: get SIGTERM when this script ends, however it ends (prctl PR_SET_PDEATHSIG)."""
    ctypes.CDLL(None, use_errno=True).prctl(1, signal.SIGTERM)


def start_gpu():
    if not shutil.which("nvidia-smi"):
        return None
    return subprocess.Popen(
        ["nvidia-smi", "--query-gpu=utilization.gpu", "--format=csv,noheader,nounits", "-lms", "1000"],
        stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True, bufsize=1, preexec_fn=_die_with_parent)


def write(cpu, gpu, rx, tx):
    tmp = OUT + ".tmp"
    with open(tmp, "w") as f:
        json.dump({"time": time.time(), "cpu": cpu, "gpu": gpu, "rx": rx, "tx": tx}, f)
    os.replace(tmp, OUT)  # readers never see a half-written file


def main():
    cpu, gpu, rx, tx = [], [], [], []
    gpu_proc = start_gpu()
    selector = selectors.DefaultSelector()
    if gpu_proc:
        selector.register(gpu_proc.stdout, selectors.EVENT_READ)
    gpu_now = None  # latest GPU value, taken over once per tick
    last, last_net = cpu_times(), net_bytes()
    tick = time.monotonic()
    while True:
        tick += 1.0
        # Read GPU lines as they come until the next tick (fixed one-second steps)
        while (wait := tick - time.monotonic()) > 0:
            if not selector.get_map():
                time.sleep(wait)
                break
            for _key, _mask in selector.select(timeout=wait):
                line = gpu_proc.stdout.readline()
                if not line:  # nvidia-smi ended (driver update, ...): go on with the CPU only
                    selector.unregister(gpu_proc.stdout)
                    # Drop its last value and history, else the card shows a flat line of an old load
                    gpu_now, gpu = None, []
                    break
                try:
                    gpu_now = float(line.strip())
                except ValueError:
                    pass
        now = cpu_times()
        busy, total = now[0] - last[0], now[1] - last[1]
        last = now
        if total > 0:
            cpu = (cpu + [100 * busy / total])[-SAMPLES:]
        if gpu_now is not None:
            gpu = (gpu + [gpu_now])[-SAMPLES:]
        net = net_bytes()
        down, up = net_delta(last_net, net)
        rx = (rx + [down])[-SAMPLES:]
        tx = (tx + [up])[-SAMPLES:]
        last_net = net
        write(cpu, gpu, rx, tx)


if __name__ == "__main__":
    main()
