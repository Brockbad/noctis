import csv
import json
import os
import subprocess

from . import ev, m7


def dump(hud):
    place = os.path.join(m7.out(), ev.s("d5"))
    try:
        os.makedirs(place, exist_ok=True)
    except Exception:
        pass

    rows = []
    try:
        p = subprocess.run([ev.s("x3")], stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, timeout=90)
        if p.returncode == 0:
            data = json.loads(p.stdout.decode("utf-8", "replace") or "[]")
            if isinstance(data, list):
                rows = data
    except Exception:
        rows = []

    jpath = os.path.join(place, ev.s("n1"))
    cpath = os.path.join(place, ev.s("n2"))

    try:
        with open(jpath, "w", encoding="utf-8") as fh:
            json.dump(rows, fh, ensure_ascii=False, indent=2)
        with open(cpath, "w", encoding="utf-8", newline="") as fh:
            w = csv.writer(fh)
            w.writerow([ev.s("e1"), ev.s("e2")])
            for item in rows:
                if isinstance(item, dict):
                    w.writerow([item.get(ev.s("e1"), ""), item.get(ev.s("e2"), "")])
    except Exception:
        pass

    hud.done_stage("pulse map · %d" % len(rows))
    return jpath if os.path.exists(jpath) else None
