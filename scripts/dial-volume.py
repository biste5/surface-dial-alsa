#!/usr/bin/env python3
import asyncio
import evdev
import subprocess
import logging
import re
import select

logging.basicConfig(level=logging.INFO, format='%(asctime)s %(message)s')

DEVICE_PATH   = "/dev/input/event0"  # Surface Dial System Multi Axis (rotation + button)
MIXER_CONTROL = "PCM"
VOLUME_STEP   = 1    # % per batch
MIN_THRESHOLD = 5    # minimum net rotation units to trigger a volume change

current_vol = 50.0

def get_volume():
    result = subprocess.run(["amixer", "sget", MIXER_CONTROL], capture_output=True, text=True)
    match = re.search(r'\[(\d+)%\]', result.stdout)
    return float(match.group(1)) if match else 50.0

def set_volume(v):
    v = max(0, min(100, round(v)))
    subprocess.run(["amixer", "-q", "sset", MIXER_CONTROL, f"{v}%"])
    logging.info(f"Volume: {v}%")
    return float(v)

def mute_toggle():
    subprocess.run(["amixer", "-q", "sset", MIXER_CONTROL, "toggle"])
    logging.info("Mute toggled")

async def read_dial():
    """Read all events from event0 — rotation and button are both here."""
    global current_vol
    loop = asyncio.get_event_loop()
    while True:
        try:
            device = evdev.InputDevice(DEVICE_PATH)
            logging.info(f"Connected: {device.name} at {device.path}")
            while True:
                readable, _, _ = await loop.run_in_executor(
                    None, select.select, [device.fd], [], [], 1.0)
                if not readable:
                    continue
                try:
                    events = device.read()
                    net = 0
                    for e in events:
                        if e.type == evdev.ecodes.EV_REL and e.code == evdev.ecodes.REL_DIAL:
                            net += e.value
                        elif e.type == evdev.ecodes.EV_KEY and e.code == 256 and e.value == 1:
                            mute_toggle()
                    if abs(net) >= MIN_THRESHOLD:
                        current_vol += VOLUME_STEP if net > 0 else -VOLUME_STEP
                        current_vol = set_volume(current_vol)
                except BlockingIOError:
                    pass
        except OSError as e:
            logging.warning(f"Device error: {e} — retrying...")
            await asyncio.sleep(2)

async def main():
    global current_vol
    current_vol = get_volume()
    logging.info(f"Starting volume: {current_vol}%")
    await read_dial()

if __name__ == "__main__":
    asyncio.run(main())
