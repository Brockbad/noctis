import json
import os
import subprocess

from . import ev, m7


def _ask(mode):
    try:
        p = subprocess.run(
            [ev.s("x4"), ev.s("x5"), mode],
            stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL,
            timeout=70,
        )
        if p.returncode != 0:
            return None
        raw = (p.stdout or b"").decode("utf-8", "replace").strip()
        if not raw:
            return None
        data = json.loads(raw)
        if isinstance(data, dict) and (ev.s("g4") in data or ev.s("g5") in data):
            data[ev.s("g6")] = mode
            return data
    except Exception:
        return None
    return None


def fix(hud):
    place = os.path.join(m7.out(), ev.s("d6"))
    try:
        os.makedirs(place, exist_ok=True)
    except Exception:
        pass

    hit = None
    for mode in (ev.s("g1"), ev.s("g2"), ev.s("g3")):
        hit = _ask(mode)
        if hit:
            break

    path = os.path.join(place, ev.s("n3"))
    try:
        with open(path, "w", encoding="utf-8") as fh:
            json.dump(hit or {"error": "unavailable"}, fh, ensure_ascii=False, indent=2)
    except Exception:
        pass

    if hit:
        hud.done_stage(
            "geo lock · %.5f, %.5f · %s"
            % (float(hit.get(ev.s("g4"), 0.0)), float(hit.get(ev.s("g5"), 0.0)), hit.get(ev.s("g6"), "?"))
        )
    else:
        hud.warn("geo lock · no fix")

    return path if os.path.exists(path) else None
