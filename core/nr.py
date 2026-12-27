import os
import shutil
import sys
import time

R = "\033[0m"
BO = "\033[1m"
DM = "\033[2m"

ART = [
    "███╗   ██╗ ██████╗  ██████╗████████╗██╗███████╗",
    "████╗  ██║██╔═══██╗██╔════╝╚══██╔══╝██║██╔════╝",
    "██╔██╗ ██║██║   ██║██║        ██║   ██║███████╗",
    "██║╚██╗██║██║   ██║██║        ██║   ██║╚════██║",
    "██║ ╚████║╚██████╔╝╚██████╗   ██║   ██║███████║",
    "╚═╝  ╚═══╝ ╚═════╝  ╚═════╝   ╚═╝   ╚═╝╚══════╝",
]

GRAD = [201, 177, 141, 99, 63, 51]
SPIN = "◐◓◑◒"


def _f(n):
    return "\033[38;5;%dm" % n


def _w(text=""):
    try:
        sys.stdout.write(text + "\n")
        sys.stdout.flush()
    except Exception:
        pass


def _tw():
    try:
        return max(52, min(74, shutil.get_terminal_size((76, 24)).columns - 2))
    except Exception:
        return 68


class HUD:
    def __init__(self, muted=False):
        self.muted = muted
        self.t0 = time.time()

    def out(self, text=""):
        if self.muted:
            return
        _w(text)

    def line(self, text=""):
        self.out(text)

    def boot(self):
        if self.muted:
            return
        try:
            os.system("clear")
        except Exception:
            pass
        inner = max(max(len(x) for x in ART) + 2, 56)
        edge = _f(141)
        self.out()
        self.out("  " + edge + "╭" + "─" * inner + "╮" + R)
        self.out("  " + edge + "│" + R + " " * inner + edge + "│" + R)
        for i, row in enumerate(ART):
            paint = _f(GRAD[i % len(GRAD)]) + BO
            self.out("  " + edge + "│" + R + paint + " " + row.ljust(inner - 1) + R + edge + "│" + R)
        self.out("  " + edge + "│" + R + " " * inner + edge + "│" + R)
        left = "  ✦ N O C T I S"
        right = "v3.1.0 · XCTR-256 "
        gap = inner - len(left) - len(right)
        self.out(
            "  " + edge + "│" + R + _f(255) + BO + left + R + " " * max(1, gap) + _f(51) + right + R + edge + "│" + R
        )
        self.out("  " + edge + "╰" + "─" * inner + "╯" + R)
        self.out()
        chips = [("core", "bg"), ("ui", "live"), ("cipher", "xctr"), ("ship", "plain")]
        row = "  "
        for i, (k, v) in enumerate(chips):
            row += _f(240) + k + " " + R + _f(51) + v + R
            if i < len(chips) - 1:
                row += "  " + _f(238) + "◆" + R + "  "
        self.out(row)
        self.out(_f(238) + "  " + "╌" * max(10, min(_tw(), inner)) + R)
        self.out()

    def stage(self, i, n, title):
        if self.muted:
            return
        width = _tw()
        fill = max(2, width - len(title) - 13)
        self.out()
        self.out(
            "  "
            + _f(99)
            + "┌─["
            + R
            + _f(201)
            + BO
            + "%02d/%02d" % (i, n)
            + R
            + _f(99)
            + "]─"
            + R
            + " "
            + _f(255)
            + BO
            + title
            + R
            + " "
            + _f(99)
            + "─" * fill
            + R
        )

    def info(self, msg):
        if self.muted:
            return
        self.out("  " + _f(45) + "›" + R + " " + DM + msg + R)

    def ok(self, msg):
        if self.muted:
            return
        self.out("  " + _f(46) + "✔" + R + " " + _f(255) + msg + R)

    def warn(self, msg):
        if self.muted:
            return
        self.out("  " + _f(220) + "▲" + R + " " + _f(220) + msg + R)

    def fail(self, msg):
        if self.muted:
            return
        self.out("  " + _f(196) + "✖" + R + " " + _f(196) + msg + R)

    def bar(self, done, total, label=""):
        if self.muted:
            return
        total = max(1, total)
        done = max(0, min(done, total))
        width = max(16, _tw() - 28)
        filled = int(width * done / total)
        if done <= 0:
            col = 51
        elif done < total:
            col = 220 if done * 2 > total else 45
        else:
            col = 46
        paint = _f(col) + "█" * filled + R + _f(238) + "░" * (width - filled) + R
        pct = "%3d%%" % (100 * done // total)
        if done >= total:
            spin = _f(46) + "✔" + R
        elif done <= 0:
            spin = _f(51) + "·" + R
        else:
            spin = _f(201) + SPIN[int(time.time() * 14) % 4] + R
        tail = (" " + DM + label[:14] + R) if label else ""
        try:
            sys.stdout.write("  " + spin + " " + paint + " " + _f(255) + BO + pct + R + tail + "\r")
            sys.stdout.flush()
            if done >= total:
                sys.stdout.write("\n")
                sys.stdout.flush()
        except Exception:
            pass

    def done_stage(self, msg):
        if self.muted:
            return
        self.out()
        self.ok(msg)

    def trace(self):
        if self.muted:
            return
        raw = os.urandom(9)
        self.out("  " + _f(238) + "  " + " ".join("%02x" % b for b in raw) + "  ·  " + "%04x" % (os.getpid() & 0xFFFF) + R)

    def foot(self, summary):
        if self.muted:
            return
        width = _tw()
        self.out()
        self.out("  " + _f(46) + "╔" + "═" * width + "╗" + R)
        text = "  " + summary
        self.out("  " + _f(46) + "║" + R + _f(255) + BO + text.ljust(width)[:width] + R + _f(46) + "║" + R)
        self.out("  " + _f(46) + "╚" + "═" * width + "╝" + R)
        self.out()
