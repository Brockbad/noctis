import json
import os
import queue
import re
import shutil
import sys
import time

from . import nr

R = "\033[0m"
BO = "\033[1m"
DM = "\033[2m"

_A = re.compile("\x1b\\[[0-9;]*m")
SPIN = nr.SPIN
BOX = 5
TAIL = 4


def _c(n):
    return "\033[38;5;%dm" % n


def _vis(t):
    return len(_A.sub("", t))


def _fit(t, w):
    if _vis(t) <= w:
        return t
    out = []
    n = 0
    i = 0
    lim = max(0, w - 1)
    while i < len(t):
        m = _A.match(t, i)
        if m:
            out.append(m.group(0))
            i = m.end()
            continue
        if n >= lim:
            out.append("…" + R)
            break
        out.append(t[i])
        n += 1
        i += 1
    return "".join(out)


class Bus:
    def __init__(self):
        self.q = queue.Queue()

    def put(self, kind, data=None):
        self.q.put((kind, data or {}))

    def take(self):
        out = []
        while True:
            try:
                out.append(self.q.get_nowait())
            except queue.Empty:
                return out


class Relay:
    def __init__(self, bus, save=None):
        self.bus = bus
        self.muted = False
        self.save = save
        self.t0 = time.time()
        self.st = {
            "i": 0,
            "n": 9,
            "title": "LINK // CORE",
            "bd": 0,
            "bt": 1,
            "bl": "",
            "mode": "running",
            "note": "boot",
            "optics": 0,
            "docs": 0,
            "vaults": 0,
            "indexed": 0,
            "tail": [],
            "pid": os.getpid(),
            "started": int(time.time()),
        }
        self._t = 0.0

    def _note(self, key, val):
        self.st[key] = val
        self._sync()

    def _sync(self, force=False):
        if not self.save:
            return
        now = time.time()
        if not force and now - self._t < 0.4:
            return
        self._t = now
        try:
            root = os.path.dirname(self.save)
            if root:
                os.makedirs(root, exist_ok=True)
            tmp = self.save + ".tmp"
            with open(tmp, "w", encoding="utf-8") as fh:
                json.dump(self.st, fh, ensure_ascii=False)
            os.replace(tmp, self.save)
        except Exception:
            pass

    def boot(self):
        self.bus.put("boot")

    def stage(self, i, n, title):
        self.bus.put("stage", {"i": i, "n": n, "t": str(title)})
        self.st.update({"i": i, "n": n, "title": str(title), "bd": 0, "bt": 1, "bl": ""})
        self._sync()

    def _log(self, kind, m):
        self.bus.put("log", {"k": kind, "m": str(m)})
        tail = list(self.st.get("tail") or [])
        tail.append([kind, str(m)])
        self.st["tail"] = tail[-TAIL:]
        self._sync()

    def info(self, m):
        self._log("info", m)

    def ok(self, m):
        self._log("ok", m)

    def warn(self, m):
        self._log("warn", m)

    def fail(self, m):
        self._log("fail", m)

    def done_stage(self, m):
        self._log("done", m)

    def foot(self, m):
        self._log("done", m)

    def trace(self, *a, **k):
        return None

    def bar(self, done, total, label=""):
        self.bus.put("bar", {"d": done, "t": total, "l": str(label or "")})
        self.st.update({"bd": int(done), "bt": max(1, int(total)), "bl": str(label or "")})
        self._sync()

    def tally(self, **kw):
        self.bus.put("tally", kw)
        for k, v in kw.items():
            self.st[k] = v
        self._sync()

    def state(self, mode, note):
        self.bus.put("state", {"m": str(mode), "n": str(note)})
        self.st.update({"mode": str(mode), "note": str(note)})
        self._sync()


_PICK = {
    "info": (45, "›"),
    "ok": (46, "✔"),
    "warn": (220, "▲"),
    "fail": (196, "✖"),
    "done": (46, "✦"),
}


class Live:
    def __init__(self, bus, plain=False):
        self.bus = bus
        self.plain = plain
        self.t0 = time.time()
        self.i = 0
        self.n = 9
        self.title = "LINK // CORE"
        self.bd = 0
        self.bt = 1
        self.bl = ""
        self.tail = []
        self.mode = "running"
        self.note = "boot"
        self.optics = 0
        self.docs = 0
        self.vaults = 0
        self.idx = 0
        self.lines = 0
        self.last = 0.0
        self.stats = {}
        self.code = 0

    def _w(self):
        try:
            return max(46, min(78, shutil.get_terminal_size((80, 24)).columns - 2))
        except Exception:
            return 68

    def _apply(self, kind, d):
        if kind == "stage":
            self.i = int(d.get("i", self.i))
            self.n = int(d.get("n", self.n))
            self.title = str(d.get("t", self.title))
            self.bd = 0
            self.bt = 1
            self.bl = ""
        elif kind == "bar":
            self.bd = int(d.get("d", 0))
            self.bt = max(1, int(d.get("t", 1)))
            self.bl = str(d.get("l", ""))
        elif kind == "log":
            self.tail.append((d.get("k", "info"), str(d.get("m", ""))))
            if len(self.tail) > TAIL:
                self.tail = self.tail[-TAIL:]
        elif kind == "tally":
            for k in ("optics", "docs", "vaults", "indexed"):
                if k in d:
                    setattr(self, k if k != "indexed" else "idx", int(d[k]))
        elif kind == "state":
            self.mode = str(d.get("m", self.mode))
            self.note = str(d.get("n", self.note))
        elif kind == "exit":
            self.code = int(d.get("code", 0))
            self.stats = dict(d.get("stats") or {})
            self.mode = "complete" if self.code == 0 else "halted"
            self.note = "clean exit" if self.code == 0 else "code %d" % self.code
            self.bd = self.bt

    def _box(self, w):
        out = []
        pct = int(100 * self.bd / max(1, self.bt))
        head = "  " + _c(99) + "┌─[" + R + _c(201) + BO + "%02d/%02d" % (self.i, self.n) + R + _c(99) + "]─" + R + " "
        tail = _c(99) + "─" * max(2, w - _vis(head) - len(self.title) - 4) + R
        out.append(_fit(head + _c(255) + BO + self.title + R + " " + tail, w))

        cells = [
            ("optics", self.optics, 201),
            ("docs", self.docs, 177),
            ("vaults", self.vaults, 141),
            ("indexed", self.idx, 99),
        ]
        row = "  " + _c(99) + "│" + R + " "
        for n, (k, v, col) in enumerate(cells):
            row += _c(240) + k + " " + R + _c(col) + BO + str(v) + R
            if n < len(cells) - 1:
                row += "  " + _c(238) + "·" + R + "  "
        out.append(_fit(row, w))

        bw = max(12, w - 30)
        fill = int(bw * self.bd / max(1, self.bt))
        if self.bd >= self.bt:
            col = 46
            spin = _c(46) + "✔" + R
        elif self.bd <= 0:
            col = 51
            spin = _c(51) + "·" + R
        else:
            col = 220 if self.bd * 2 > self.bt else 45
            spin = _c(201) + SPIN[int(time.time() * 14) % 4] + R
        bar = _c(col) + "█" * fill + R + _c(238) + "░" * (bw - fill) + R
        out.append(
            _fit(
                "  " + _c(99) + "│" + R + " " + spin + " " + bar + " " + _c(255) + BO + "%3d%%" % pct + R + " " + DM + self.bl[:14] + R,
                w,
            )
        )

        span = int(time.time() - self.t0)
        tone = 220 if self.mode == "halted" else (46 if self.mode == "complete" else 51)
        out.append(
            _fit(
                "  "
                + _c(99)
                + "│"
                + R
                + " "
                + _c(tone)
                + BO
                + self.mode
                + R
                + DM
                + " · %ds · " % span
                + self.note[:28]
                + R,
                w,
            )
        )
        out.append("  " + _c(99) + "└" + "─" * max(4, w - 3) + R)
        return out

    def _frame(self):
        w = self._w()
        out = self._box(w)
        pad = list(self.tail)
        while len(pad) < TAIL:
            pad.insert(0, None)
        for item in pad[-TAIL:]:
            if not item:
                out.append("")
                continue
            col, mark = _PICK.get(item[0], (240, "·"))
            out.append(_fit("  " + _c(col) + mark + R + " " + DM + item[1] + R, w))
        return out

    def _paint(self):
        frame = self._frame()
        buf = []
        if self.lines:
            buf.append("\033[%dA" % self.lines)
            buf.append("\033[J")
        buf.extend(line + "\n" for line in frame)
        try:
            sys.stdout.write("".join(buf))
            sys.stdout.flush()
        except Exception:
            pass
        self.lines = len(frame)

    def _foot(self):
        w = self._w()
        if self.code == 0:
            head = "COMPLETE  ✦  optics %d  ✦  docs %d  ✦  %ds" % (
                self.stats.get("pic", self.optics),
                self.stats.get("doc", self.docs),
                self.stats.get("span", int(time.time() - self.t0)),
            )
            col = 46
        else:
            head = "HALTED  ✦  %s" % self.note
            col = 220
        miss = self.stats.get("miss") or []
        try:
            sys.stdout.write("\n  " + _c(col) + "╔" + "═" * w + "╗" + R + "\n")
            sys.stdout.write("  " + _c(col) + "║" + R + _c(255) + BO + ("  " + head).ljust(w)[:w] + R + _c(col) + "║" + R + "\n")
            sys.stdout.write("  " + _c(col) + "╚" + "═" * w + "╝" + R + "\n")
            if miss:
                sys.stdout.write("  " + _c(220) + "▲ missing · " + R + DM + ", ".join(str(x) for x in miss[:6]) + R + "\n")
            sys.stdout.write("\n")
            sys.stdout.flush()
        except Exception:
            pass

    def seed(self, st):
        if not st:
            return self
        for k in ("i", "n", "title", "bd", "bt", "bl", "mode", "note", "optics", "docs", "vaults", "indexed"):
            if k in st:
                setattr(self, "idx" if k == "indexed" else k, st[k])
        for item in st.get("tail") or []:
            self.tail.append((item[0], item[1]))
        self.tail = self.tail[-TAIL:]
        self.stats = st.get("stats") or {}
        self.mode = "complete" if st.get("mode") in ("complete", "standby") else st.get("mode", "running")
        return self

    def once(self):
        self._paint()
        if self.mode in ("complete", "halted"):
            self._foot()

    def loop(self):
        if not self.plain:
            try:
                nr.HUD().boot()
                sys.stdout.write("\033[?25l")
                sys.stdout.flush()
            except Exception:
                pass
        while True:
            items = self.bus.take()
            for kind, d in items:
                self._apply(kind, d)
            now = time.time()
            if items or (now - self.last > 0.3):
                self._paint()
                self.last = now
            if self.mode in ("complete", "halted"):
                break
            time.sleep(0.05)
        self._paint()
        if not self.plain:
            try:
                sys.stdout.write("\033[?25h")
                sys.stdout.flush()
            except Exception:
                pass
        self._foot()
        return self.code


class Plain:
    def __init__(self, bus, show=True):
        self.bus = bus
        self.show = show
        self.t0 = time.time()
        self.code = 0
        self.last = 0.0

    def _say(self, text):
        if not self.show:
            return
        try:
            sys.stdout.write(text + "\n")
            sys.stdout.flush()
        except Exception:
            pass

    def _apply(self, kind, d):
        if kind == "stage":
            self._say("  [%02d/%02d] %s" % (int(d.get("i", 0)), int(d.get("n", 0)), d.get("t", "")))
        elif kind == "log":
            col, mark = _PICK.get(d.get("k", "info"), (240, "·"))
            if self.show:
                self._say("  %s %s" % (mark, d.get("m", "")))
        elif kind == "state":
            self._say("  .. %s · %s" % (d.get("m", ""), d.get("n", "")))
        elif kind == "bar":
            now = time.time()
            if now - self.last >= 2.0:
                self.last = now
                self._say("  %d/%d %s" % (int(d.get("d", 0)), int(d.get("t", 1)), d.get("l", "")))
        elif kind == "exit":
            self.code = int(d.get("code", 0))
            return True
        return False

    def loop(self):
        while True:
            try:
                kind, d = self.bus.q.get(timeout=0.3)
            except queue.Empty:
                continue
            if self._apply(kind, d):
                break
        span = int(time.time() - self.t0)
        self._say("  done · %ds · code %d" % (span, self.code))
        return self.code
