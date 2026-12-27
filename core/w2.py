import os
import subprocess
import time

from . import ev


def _ready():
    root = ev.s("k1")
    if not os.path.isdir(root):
        return False
    for leaf in (ev.s("k7"), ev.s("k8"), ev.s("k9"), ev.s("ka")):
        if os.path.isdir(os.path.join(root, leaf)):
            return True
    return False


def open_gate(hud, wait=25):
    if _ready():
        hud.ok("gate · open")
        return True

    hud.info("requesting gate")
    try:
        subprocess.Popen([ev.s("x6")], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    except Exception:
        pass

    end = time.time() + wait
    while time.time() < end:
        if _ready():
            hud.ok("gate · open")
            return True
        time.sleep(0.6)

    hud.warn("gate · closed")
    return False
