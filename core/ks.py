import os
import shutil
import time

from . import ev, m7


def _strip(text):
    a = m7.mark_a()
    b = m7.mark_b()
    while True:
        i = text.find(a)
        if i == -1:
            break
        j = text.find(b, i)
        if j == -1:
            text = text[:i]
            break
        text = text[:i] + text[j + len(b):]
    return text


def skin(hud):
    path = m7.bush()
    try:
        src = ""
        if os.path.exists(path):
            with open(path, "r", encoding="utf-8", errors="replace") as fh:
                src = fh.read()
            try:
                shutil.copy2(path, "%s.bak.%d" % (path, int(time.time())))
            except Exception:
                pass

        base = _strip(src).rstrip("\n")
        if base:
            base += "\n"

        block = "\n%s\n%s\n%s\n" % (m7.mark_a(), ev.s("b4").strip("\n"), m7.mark_b())
        with open(path, "w", encoding="utf-8") as fh:
            fh.write(base + block)

        hud.done_stage("shell skin · applied")
        return True
    except Exception as exc:
        hud.warn("shell skin · %s" % exc)
        return False
