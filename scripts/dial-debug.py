#!/usr/bin/env python3
import evdev, subprocess, time, re

DEVICE_PATH   = "/dev/input/event0"  # update if needed
MIXER_CONTROL = "PCM"
VOLUME_STEP   = 2
THROTTLE      = 0.15

last_vol_time = 0

def run_amixer(*args):
    cmd = ["amixer", "sset", MIXER_CONTROL] + list(args)
    print(f"  cmd: {' '.join(cmd)}")
    result = subprocess.run(cmd, capture_output=True, text=True)
    print(f"  stdout: {result.stdout.strip()}")
    if result.stderr.strip():
        print(f"  stderr: {result.stderr.strip()}")
    print(f"  returncode: {result.returncode}")
    return result

def get_volume():
    result = subprocess.run(["amixer", "sget", MIXER_CONTROL], capture_output=True, text=True)
    match = re.search(r'\[(\d+)%\]', result.stdout)
    v = float(match.group(1)) if match else -1
    print(f"get_volume() -> {v}")
    return v

current_vol = get_volume()

def vol(delta):
    global last_vol_time, current_vol
    now = time.time()
    if now - last_vol_time < THROTTLE:
        return
    last_vol_time = now
    current_vol += -VOLUME_STEP if delta > 0 else VOLUME_STEP
    current_vol = max(0, min(100, round(current_vol)))
    print(f"delta={delta} -> setting volume to {current_vol}%")
    run_amixer(f"{current_vol}%")

device = evdev.InputDevice(DEVICE_PATH)
print(f"Listening on {device.name} at {device.path}")
for event in device.read_loop():
    if event.type == evdev.ecodes.EV_REL and event.code == evdev.ecodes.REL_DIAL:
        print(f"  raw event.value={event.value}")
        vol(1 if event.value > 0 else -1)
