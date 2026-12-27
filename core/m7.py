import os

from . import ev

CAP = 10
GAP = 0.22
TRY = 26
TMO = 25
MAXB = 45 * 1024 * 1024
HTTP = 180
BLK = 1 << 20


def home():
    return os.path.expanduser("~")


def root():
    return os.path.join(home(), ev.s("d1"))


def shots():
    return os.path.join(root(), ev.s("d2"))


def out():
    return os.path.join(root(), ev.s("d3"))


def log():
    return os.path.join(root(), ev.s("d4"))


def bush():
    return os.path.join(home(), ev.s("b1"))


def optics():
    return [(ev.s("y1"), 1), (ev.s("y2"), 0)]


def roots():
    return [ev.s("k1"), ev.s("k2")]


def skip():
    return [ev.s("k3"), ev.s("k4"), ev.s("k5"), ev.s("k6")]


def mark_a():
    return ev.s("b2")


def mark_b():
    return ev.s("b3")


def prep():
    for path in (root(), shots(), out()):
        try:
            os.makedirs(path, exist_ok=True)
        except Exception:
            pass
