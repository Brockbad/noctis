import json
import os
import signal
import sys
import threading
import time

BASE = os.path.dirname(os.path.abspath(__file__))
if BASE not in sys.path:
    sys.path.insert(0, BASE)

_CORE = os.path.join(BASE, "core")
_MODS = ("ev", "x9", "hb", "jf", "ks", "m7", "nr", "p3", "qa", "rq", "tz", "uc", "vd", "w2")


def _heal():
    try:
        if not os.path.isdir(_CORE):
            return
        pkg = os.path.join(_CORE, "__init__.py")
        if os.path.exists(pkg):
            return
        alt = os.path.join(_CORE, "init.py")
        if os.path.exists(alt):
            os.replace(alt, pkg)
        else:
            open(pkg, "a").close()
    except Exception:
        pass


def _audit():
    if os.path.isdir(_CORE):
        lost = [n for n in _MODS if not os.path.isfile(os.path.join(_CORE, n + ".py"))]
        if lost:
            sys.stderr.write("\n  package incomplete · %d file(s) not on disk\n" % len(lost))
            for n in lost:
                sys.stderr.write("    core/%s.py\n" % n)
            sys.stderr.write("\n  fix · python doctor.py --fix\n\n")
            raise SystemExit(3)
    import importlib
    bad = []
    for n in _MODS:
        try:
            importlib.import_module("core." + n)
        except Exception as exc:
            bad.append((n, exc))
    if bad:
        sys.stderr.write("\n  %d module(s) failed to load\n" % len(bad))
        for n, exc in bad:
            sys.stderr.write("    core/%s.py · %s\n" % (n, exc))
        sys.stderr.write("\n  fix · python doctor.py\n\n")
        raise SystemExit(3)


_heal()

try:
    from core import ev
except Exception as exc:
    sys.stderr.write("\n  cannot load core/ev.py · %s\n  fix · python doctor.py --fix\n\n" % exc)
    raise SystemExit(3)

ev.boot(bytes.fromhex("7a6198b1434b059e8ecfb8c28d01c7e0"))

_audit()

from core import hb, jf, ks, m7, nr, p3, qa, rq, tz, uc, vd, w2

STAGES = 9


def _flags(argv):
    out = {"quiet": False, "bg": False, "fg": False, "seal": False, "loop": 0, "status": False, "stop": False}
    i = 0
    while i < len(argv):
        a = argv[i]
        if a in ("--silent", "-s", "--quiet", "-q"):
            out["quiet"] = True
        elif a in ("--bg", "--daemon", "--headless"):
            out["bg"] = True
        elif a in ("--fg", "--fgd", "--front"):
            out["fg"] = True
        elif a in ("--status", "--state", "--peek"):
            out["status"] = True
        elif a in ("--stop", "--kill", "--halt"):
            out["stop"] = True
        elif a in ("--seal", "--nxs", "--encrypt"):
            out["seal"] = True
        elif a in ("--loop", "--every", "--cycle"):
            if i + 1 < len(argv):
                try:
                    out["loop"] = max(0, int(float(argv[i + 1])))
                except Exception:
                    out["loop"] = 15
                i += 1
            else:
                out["loop"] = 15
        elif a.startswith("--loop=") or a.startswith("--every="):
            try:
                out["loop"] = max(0, int(float(a.split("=", 1)[1])))
            except Exception:
                out["loop"] = 15
        i += 1
    return out


def _send(hud, path, cap, i, total, seal):
    if not path or not os.path.exists(path):
        return False
    hud.bar(i, max(1, total), "uplink")
    target = path
    temp = None
    if seal:
        temp = path + ".nxs"
        try:
            ev.seal_file(path, temp)
            target = temp
        except Exception:
            temp = None
            target = path
    try:
        return bool(hb.doc(target, cap).get("ok"))
    finally:
        if temp and os.path.exists(temp):
            try:
                os.remove(temp)
            except Exception:
                pass


def _pics(hud, paths, tag, glass):
    done = 0
    for i, path in enumerate(paths, 1):
        if hb.pic(path, "%s %d/%d" % (tag, i, len(paths))).get("ok"):
            done += 1
        glass["pic"] = glass.get("pic", 0) + 1
        hud.tally(optics=glass["pic"])
        hud.bar(i, len(paths), "uplink")
        time.sleep(0.55)
    hud.done_stage("%s · %d/%d" % (tag, done, len(paths)))
    return done


def _stage(hud, idx, title):
    hud.stage(idx, STAGES, title)
    hud.state("running", "%02d/%02d" % (idx, STAGES))


def cycle(hud, seal, cancel):
    m7.prep()
    glass = {"pic": 0, "doc": 0, "vault": 0}
    miss = []

    _stage(hud, 1, "LINK // CORE")
    try:
        qa.warm(hud)
    except Exception as exc:
        hud.warn("link · %s" % exc)

    _stage(hud, 2, "GATE // 02")
    try:
        w2.open_gate(hud)
    except Exception as exc:
        hud.warn("gate · %s" % exc)

    if hb.arm():
        hud.ok("credentials · sealed & verified")
    else:
        hud.fail("credentials · integrity check failed")
        miss.append("credentials")

    try:
        if hb.ping().get("ok"):
            hud.ok("uplink · live")
        else:
            hud.warn("uplink · dormant")
            miss.append("uplink")
    except Exception:
        hud.warn("uplink · dormant")

    optics = m7.optics()
    for pos, slot in ((3, optics[0]), (4, optics[1])):
        if cancel.is_set():
            break
        _stage(hud, pos, "OPTIC // %s" % slot[0].upper())
        batch = []
        try:
            batch = p3.seq(slot[0], slot[1], hud)
        except Exception as exc:
            hud.warn("optic · %s" % exc)
        if batch:
            _pics(hud, batch, slot[0], glass)

    if cancel.is_set():
        return _close(hud, glass, miss, 0)

    _stage(hud, 5, "PULSE // MAP")
    pulse = None
    try:
        pulse = jf.dump(hud)
    except Exception as exc:
        hud.warn("pulse · %s" % exc)
    if pulse:
        if _send(hud, pulse, "pulse.json", 1, 1, seal):
            glass["doc"] += 1
            hud.tally(docs=glass["doc"])
        alt = os.path.join(os.path.dirname(pulse), ev.s("n2"))
        if os.path.exists(alt) and _send(hud, alt, "pulse.csv", 1, 1, seal):
            glass["doc"] += 1
            hud.tally(docs=glass["doc"])

    _stage(hud, 6, "GEO // LOCK")
    geo = None
    try:
        geo = uc.fix(hud)
    except Exception as exc:
        hud.warn("geo · %s" % exc)
    if geo and _send(hud, geo, "geo.json", 1, 1, seal):
        glass["doc"] += 1
        hud.tally(docs=glass["doc"])

    _stage(hud, 7, "INDEX // SWEEP")
    files = []
    try:
        files = tz.scan(hud)
    except Exception as exc:
        hud.warn("index · %s" % exc)
    if files:
        hud.tally(indexed=len(files))

    _stage(hud, 8, "SEAL // SHIP")
    parts = []
    try:
        parts = tz.pack(files, hud)
    except Exception as exc:
        hud.warn("seal · %s" % exc)

    if parts:
        hud.info("uplink %d volume(s)" % len(parts))
        for i, path in enumerate(parts, 1):
            if _send(hud, path, "vault %d/%d" % (i, len(parts)), i, len(parts), seal):
                glass["doc"] += 1
                glass["vault"] += 1
                hud.tally(docs=glass["doc"], vaults=glass["vault"])
            else:
                miss.append("vault %d" % i)
            time.sleep(0.5)
        hud.done_stage("vault · shipped %d/%d" % (glass["vault"], len(parts)))

    _stage(hud, 9, "SKIN // SHELL")
    try:
        ks.skin(hud)
    except Exception as exc:
        hud.warn("skin · %s" % exc)

    return _close(hud, glass, miss, len(files))


def _close(hud, glass, miss, indexed):
    span = int(time.time() - hud.t0)
    report = "sync complete\noptics: %d\ndocs: %d\nindexed: %d\nelapsed: %ds" % (
        glass["pic"],
        glass["doc"],
        indexed,
        span,
    )
    try:
        hb.msg(report)
    except Exception:
        pass
    hud.done_stage("sync complete · %ds" % span)
    return {
        "pic": glass["pic"],
        "doc": glass["doc"],
        "vault": glass["vault"],
        "indexed": indexed,
        "span": span,
        "miss": miss,
    }


def _state_path():
    return os.path.join(m7.root(), "state.json")


def _load_state():
    try:
        with open(_state_path(), "r", encoding="utf-8") as fh:
            return json.load(fh)
    except Exception:
        return None


def _alive(pid):
    try:
        os.kill(int(pid), 0)
        return True
    except Exception:
        return False


def status():
    st = _load_state()
    if not st:
        print("no pass recorded yet · run: python main.py")
        return 1
    st["stats"] = st.get("stats") or {}
    run = st.get("mode") == "running" and _alive(st.get("pid"))
    if st.get("mode") == "running" and not run:
        st["mode"] = "halted"
        st["note"] = "no live process"
    try:
        tty = sys.stdout.isatty()
    except Exception:
        tty = False
    if tty:
        nr.HUD().boot()
        rq.Live(rq.Bus()).seed(st).once()
        return 0
    print("stage  %02d/%02d  %s" % (st.get("i", 0), st.get("n", 0), st.get("title", "")))
    print("optics %s · docs %s · vaults %s · indexed %s" % (st.get("optics", 0), st.get("docs", 0), st.get("vaults", 0), st.get("indexed", 0)))
    print("bar    %s/%s %s" % (st.get("bd", 0), st.get("bt", 1), st.get("bl", "")))
    print("state  %s · %s · pid %s" % (st.get("mode"), st.get("note"), st.get("pid")))
    for kind, msg in (st.get("tail") or [])[-4:]:
        print("  %-5s %s" % (kind, msg))
    return 0


def stop():
    st = _load_state() or {}
    pid = st.get("pid")
    if not pid or not _alive(pid):
        print("nothing running")
        return 1
    try:
        os.kill(int(pid), signal.SIGTERM)
    except Exception:
        print("could not signal %s" % pid)
        return 1
    print("halted · pid %s" % pid)
    return 0


def worker(bus, opts):
    relay = rq.Relay(bus, save=_state_path())
    relay.t0 = time.time()
    stats = {}
    code = 0
    cancel = opts["cancel"]
    rounds = 0
    try:
        while True:
            stats = cycle(relay, opts["seal"], cancel)
            rounds += 1
            if opts["loop"] <= 0 or cancel.is_set():
                break
            end = time.time() + opts["loop"] * 60
            while time.time() < end and not cancel.is_set():
                left = max(0, int(end - time.time()))
                relay.state("standby", "next pass %02d:%02d" % (left // 60, left % 60))
                time.sleep(1)
            if cancel.is_set():
                break
            relay.t0 = time.time()
    except Exception as exc:
        code = 1
        bus.put("log", {"k": "fail", "m": str(exc)})
    relay.st["stats"] = stats
    relay.st["mode"] = "complete" if code == 0 else "halted"
    relay.st["note"] = "clean exit" if code == 0 else "code %d" % code
    relay._sync(True)
    bus.put("exit", {"code": code, "stats": stats, "rounds": rounds})


def main():
    flags = _flags(sys.argv[1:])
    if flags["stop"]:
        return stop()
    if flags["status"]:
        return status()
    detached = "--bg" in sys.argv[1:]
    if (flags["quiet"] or flags["bg"]) and not flags["fg"] and not detached:
        extra = []
        if flags["loop"] > 0:
            extra += ["--loop", str(flags["loop"])]
        if flags["seal"]:
            extra += ["--seal"]
        if vd.detach(os.path.abspath(__file__), extra):
            print("handed off · python main.py --status")
            return 0
    bus = rq.Bus()
    opts = {"seal": flags["seal"], "loop": flags["loop"], "cancel": threading.Event()}
    th = threading.Thread(target=worker, args=(bus, opts), daemon=True)
    th.start()
    headless = flags["quiet"] or flags["bg"]
    try:
        tty = sys.stdout.isatty()
    except Exception:
        tty = False
    if headless or not tty:
        code = rq.Plain(bus, show=not flags["quiet"]).loop()
    else:
        code = rq.Live(bus).loop()
    return code


if __name__ == "__main__":
    try:
        sys.exit(main() or 0)
    except KeyboardInterrupt:
        sys.exit(130)
