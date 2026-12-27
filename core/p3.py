import os
import subprocess
import time

from . import ev, m7


def _snap(cid, dst):
    try:
        p = subprocess.run(
            [ev.s("x1"), ev.s("x2"), str(cid), dst],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            timeout=m7.TMO,
        )
    except Exception:
        return False
    try:
        return p.returncode == 0 and os.path.getsize(dst) > 1024
    except Exception:
        return False


def _drop(path):
    try:
        if os.path.exists(path) and os.path.getsize(path) < 1024:
            os.remove(path)
    except Exception:
        pass


def seq(label, cid, hud, count=None):
    goal = count or m7.CAP
    place = os.path.join(m7.shots(), label)
    try:
        os.makedirs(place, exist_ok=True)
    except Exception:
        pass

    got = []
    tries = 0
    limit = max(m7.TRY, goal * 2)

    hud.bar(0, goal, label)
    while len(got) < goal and tries < limit:
        tries += 1
        path = os.path.join(place, "%s_%02d_%d.jpg" % (label, len(got) + 1, int(time.time() * 1000)))
        if _snap(cid, path):
            got.append(path)
        else:
            _drop(path)
        hud.bar(len(got), goal, label)
        time.sleep(m7.GAP)

    if got:
        hud.done_stage("%s · %d/%d" % (label, len(got), goal))
    else:
        hud.fail("%s · optics offline" % label)

    return got
