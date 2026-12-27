import json
import os
import shutil
import subprocess
import sys

BASE = os.path.dirname(os.path.abspath(__file__))
CORE = os.path.join(BASE, "core")

SEED = "7a6198b1434b059e8ecfb8c28d01c7e0"

MODS = ("ev", "x9", "hb", "jf", "ks", "m7", "nr", "p3", "qa", "rq", "tz", "uc", "vd", "w2")

INV = {
    "main.py": 9000,
    "unpack.py": 900,
    "core/__init__.py": 0,
    "core/ev.py": 1500,
    "core/x9.py": 5000,
    "core/hb.py": 3500,
    "core/jf.py": 900,
    "core/ks.py": 800,
    "core/m7.py": 600,
    "core/nr.py": 4000,
    "core/p3.py": 1000,
    "core/qa.py": 1000,
    "core/rq.py": 9000,
    "core/tz.py": 2200,
    "core/uc.py": 1000,
    "core/vd.py": 500,
    "core/w2.py": 500,
}

CHILD = """
import importlib, json, sys
sys.path.insert(0, sys.argv[1])
out = {}
mods = %r
try:
    from core import ev
    ev.boot(bytes.fromhex(%r))
    out["__boot__"] = "ok"
except Exception as exc:
    out["__boot__"] = "%%s: %%s" %% (type(exc).__name__, exc)
for m in mods:
    try:
        importlib.import_module("core." + m)
    except Exception as exc:
        out[m] = "%%s: %%s" %% (type(exc).__name__, exc)
print(json.dumps(out))
"""


OUT = []


def _line(kind, text):
    mark = {"ok": "  ok   ", "warn": "  warn ", "bad": "  bad  ", "fix": "  fix  "}.get(kind, "       ")
    OUT.append("%s%s" % (mark, text))


def _raw(text=""):
    OUT.append(text)


def _flush():
    sys.stdout.write("\n".join(OUT) + "\n")
    sys.stdout.flush()


def files():
    gone = []
    thin = []
    for rel, low in sorted(INV.items()):
        path = os.path.join(BASE, rel.replace("/", os.sep))
        if not os.path.isfile(path):
            gone.append(rel)
            continue
        try:
            size = os.path.getsize(path)
        except OSError:
            gone.append(rel)
            continue
        if size < low:
            thin.append((rel, size, low))
    return gone, thin


def stray():
    out = []
    if not os.path.isdir(CORE):
        return out
    want = set(INV)
    for name in sorted(os.listdir(CORE)):
        rel = "core/" + name
        if name in ("__pycache__",):
            out.append((rel, "cache"))
        elif rel not in want:
            out.append((rel, "extra"))
    return out


def heal():
    acted = []
    if not os.path.isdir(CORE):
        return acted
    pkg = os.path.join(CORE, "__init__.py")
    if not os.path.exists(pkg):
        alt = os.path.join(CORE, "init.py")
        try:
            if os.path.exists(alt):
                os.replace(alt, pkg)
                acted.append("renamed core/init.py -> core/__init__.py")
            else:
                open(pkg, "a").close()
                acted.append("created core/__init__.py")
        except OSError as exc:
            acted.append("could not create core/__init__.py (%s)" % exc)
    cache = os.path.join(CORE, "__pycache__")
    if os.path.isdir(cache):
        try:
            shutil.rmtree(cache)
            acted.append("cleared core/__pycache__")
        except OSError:
            pass
    top = os.path.join(BASE, "__pycache__")
    if os.path.isdir(top):
        try:
            shutil.rmtree(top)
            acted.append("cleared __pycache__")
        except OSError:
            pass
    return acted


def imports():
    try:
        proc = subprocess.run(
            [sys.executable, "-c", CHILD % (list(MODS), SEED), BASE],
            cwd=BASE if os.path.isdir(BASE) else (os.path.dirname(BASE) or None),
            capture_output=True,
            text=True,
            timeout=120,
        )
    except Exception as exc:
        return {"__boot__": "%s: %s" % (type(exc).__name__, exc)}
    raw = (proc.stdout or "").strip().splitlines()
    for line in reversed(raw):
        line = line.strip()
        if line.startswith("{"):
            try:
                return json.loads(line)
            except ValueError:
                continue
    tail = (proc.stderr or "").strip().splitlines()
    return {"__boot__": tail[-1] if tail else "no output from import test"}


def deps():
    names = ("termux-camera-photo", "termux-contact-list", "termux-location", "termux-battery-status")
    lost = [n for n in names if not shutil.which(n)]
    return lost


def main(argv):
    fix = ("--fix" in argv) or ("-f" in argv)
    quiet = ("--quiet" in argv) or ("-q" in argv)
    code = 0

    _raw("")
    _raw("  NOCTIS · doctor")
    _raw("  path   %s" % BASE)
    _raw("  python %s" % sys.version.split()[0])
    _raw("")

    if sys.version_info < (3, 8):
        _line("bad", "python %s is too old · need 3.8+" % sys.version.split()[0])
        return 2

    if not os.path.isdir(CORE):
        _line("warn", "no core/ directory · single-file build, skipping file checks")
        res = imports()
        if res.get("__boot__") != "ok":
            _line("bad", "boot failed · %s" % res.get("__boot__"))
            return 2
        _line("ok", "package loads clean")
        return 0

    if fix:
        for note in heal():
            _line("fix", note)

    gone, thin = files()
    if gone:
        code = 2
        _line("bad", "%d file(s) missing" % len(gone))
        for rel in gone:
            _line("", "   " + rel)
        _line("", "   re-extract the archive over this folder, then rerun doctor")
    else:
        _line("ok", "all %d files present" % len(INV))

    if thin:
        code = code or 1
        for rel, size, low in thin:
            _line("warn", "%s is %d bytes · expected at least %d (truncated copy?)" % (rel, size, low))

    for rel, kind in stray():
        if kind == "cache":
            _line("warn", "%s present · run with --fix to clear" % rel)
        else:
            _line("warn", "%s not part of the package" % rel)

    res = imports()
    if res.get("__boot__") != "ok":
        code = 2
        _line("bad", "boot failed · %s" % res.get("__boot__"))
    else:
        _line("ok", "boot ok")
        bad = [(k, v) for k, v in res.items() if k != "__boot__"]
        if bad:
            code = 2
            for k, v in sorted(bad):
                _line("bad", "core/%s.py · %s" % (k, v))
        else:
            _line("ok", "all %d modules load clean" % len(MODS))

    lost = deps()
    if lost:
        _line("warn", "termux-api tools missing: %s" % ", ".join(lost))
        _line("", "   pkg install termux-api · then install Termux:API app from F-Droid")
    else:
        _line("ok", "termux-api tools found")

    _raw("")
    if code == 0:
        _raw("  ready · python main.py")
    elif code == 1:
        _raw("  usable with warnings · python main.py")
    else:
        _raw("  not ready · fix the red lines above")
    _raw("")
    return code


if __name__ == "__main__":
    try:
        rc = main(sys.argv[1:])
    except KeyboardInterrupt:
        sys.exit(130)
    if not (("-q" in sys.argv[1:]) or ("--quiet" in sys.argv[1:])) or rc >= 1:
        _flush()
    sys.exit(rc)
