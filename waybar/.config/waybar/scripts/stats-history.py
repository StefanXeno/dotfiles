#!/usr/bin/python3
"""Background history for the CPU and GPU cards of the Waybar pills (scripts/panel.py).

Samples the total CPU load and the GPU load once a second and keeps the last minute, so a card
opens with a full graph instead of starting empty. Writes $XDG_RUNTIME_DIR/waybar-stats.json
(tmpfs, gone after logout) once a second:

    {"time": <unix seconds>, "cpu": [<load %>, ...], "gpu": [<load %>, ...]}

Runs as the user unit waybar-stats.service (started by the Hyprland autostart). Cheap on purpose:
/proc/stat for the CPU and one long-running "nvidia-smi -lms" for the GPU instead of starting
nvidia-smi every second. Without nvidia-smi the GPU list stays empty.
"""
import ctypes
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


def _die_with_parent():
    """In the child: get SIGTERM when this script ends, however it ends (prctl PR_SET_PDEATHSIG)."""
    ctypes.CDLL(None, use_errno=True).prctl(1, signal.SIGTERM)


def start_gpu():
    if not shutil.which("nvidia-smi"):
        return None
    return subprocess.Popen(
        ["nvidia-smi", "--query-gpu=utilization.gpu", "--format=csv,noheader,nounits", "-lms", "1000"],
        stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True, bufsize=1, preexec_fn=_die_with_parent)


def write(cpu, gpu):
    tmp = OUT + ".tmp"
    with open(tmp, "w") as f:
        json.dump({"time": time.time(), "cpu": cpu, "gpu": gpu}, f)
    os.replace(tmp, OUT)  # readers never see a half-written file


def main():
    cpu, gpu = [], []
    gpu_proc = start_gpu()
    selector = selectors.DefaultSelector()
    if gpu_proc:
        selector.register(gpu_proc.stdout, selectors.EVENT_READ)
    gpu_now = None  # latest GPU value, taken over once per tick
    last = cpu_times()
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
        write(cpu, gpu)


if __name__ == "__main__":
    main()
