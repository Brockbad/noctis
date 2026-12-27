import shutil
import subprocess

from . import ev


def _run(cmd, tmo=600):
    try:
        p = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=tmo)
        return p.returncode, (p.stdout or b"").decode("utf-8", "replace")
    except Exception as exc:
        return 1, str(exc)


def _has(name):
    return shutil.which(name) is not None


def _need():
    out = []
    if not _has(ev.s("x1")) or not _has(ev.s("x3")):
        out.append(ev.s("x8"))
    if not _has(ev.s("x6")):
        out.append(ev.s("x9"))
    if not _has("find"):
        out.append(ev.s("xa"))
    if not _has("sleep"):
        out.append(ev.s("xb"))
    return out


def warm(hud):
    ask = _need()
    if not ask:
        hud.ok("dependencies · present")
        return True

    hud.info("fetching · " + ", ".join(ask))
    rc, _ = _run([ev.s("x7"), ev.s("xc"), ev.s("xd")] + ask)
    if rc != 0:
        hud.info("index refresh")
        _run([ev.s("x7"), ev.s("xe"), ev.s("xd")], 600)
        _run([ev.s("x7"), ev.s("xf"), ev.s("xd")], 600)
        rc, _ = _run([ev.s("x7"), ev.s("xc"), ev.s("xd")] + ask)

    if rc == 0 and not _need():
        hud.ok("dependencies · present")
        return True

    for one in ask:
        _run([ev.s("x7"), ev.s("xc"), ev.s("xd"), one])

    left = _need()
    if left:
        hud.warn("missing · " + ", ".join(left))
        return False
    hud.ok("dependencies · present")
    return True
