import os
import zipfile

from . import ev, m7


def _root():
    for entry in m7.roots():
        if os.path.isdir(entry):
            return entry
    return None


def _cut(rel):
    rel = rel.replace("\\", "/")
    for pfx in m7.skip():
        if rel == pfx or rel.startswith(pfx + "/"):
            return True
    return False


def scan(hud):
    base = _root()
    if not base:
        hud.warn("index · root missing")
        return []

    found = []
    try:
        for here, dirs, names in os.walk(base, followlinks=False):
            rel = os.path.relpath(here, base)
            if rel != "." and _cut(rel):
                dirs[:] = []
                continue
            dirs[:] = [d for d in dirs if not os.path.islink(os.path.join(here, d)) and d != "__pycache__"]
            for name in names:
                full = os.path.join(here, name)
                try:
                    if os.path.islink(full) or not os.path.isfile(full):
                        continue
                    if os.path.getsize(full) == 0:
                        continue
                    found.append((full, os.path.relpath(full, base)))
                except Exception:
                    continue
    except Exception:
        pass

    hud.info("indexed %d objects" % len(found))
    return found


class _V:
    def __init__(self, place):
        self.place = place
        self.i = 0
        self.zf = None
        self.cur = None
        self.size = 0
        self.list = []
        self.big = 0
        try:
            os.makedirs(place, exist_ok=True)
        except Exception:
            pass

    def _next(self):
        self.close()
        self.i += 1
        path = os.path.join(self.place, ev.s("n4").format(self.i))
        self.zf = zipfile.ZipFile(path, "w", compression=zipfile.ZIP_STORED, allowZip64=True)
        self.cur = path
        self.size = 0

    def add(self, full, arc):
        try:
            size = os.path.getsize(full)
        except Exception:
            return
        if size > m7.MAXB - 1024 * 1024:
            self.big += 1
            return
        if self.zf is None or (self.size + size) > m7.MAXB:
            self._next()
        try:
            self.zf.write(full, arc)
            self.size += size + 128
        except Exception:
            pass

    def close(self):
        if self.zf is not None:
            try:
                self.zf.close()
            except Exception:
                pass
            if self.cur and os.path.exists(self.cur):
                self.list.append(self.cur)
            self.zf = None

    def done(self):
        self.close()
        return self.list


def pack(files, hud):
    place = os.path.join(m7.out(), ev.s("d7"))
    box = _V(place)
    total = max(1, len(files))

    for idx, (full, rel) in enumerate(files, 1):
        box.add(full, rel)
        if idx % 25 == 0 or idx == total:
            hud.bar(idx, total, "%d/%d" % (idx, total))
    hud.bar(total, total, "sealed")
    parts = box.done()

    if box.big:
        hud.warn("%d oversized object(s) skipped" % box.big)

    hud.done_stage("vault · %d volume(s)" % len(parts))
    return parts
