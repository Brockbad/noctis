import os
import sys

BASE = os.path.dirname(os.path.abspath(__file__))
if BASE not in sys.path:
    sys.path.insert(0, BASE)

from core import ev

ev.boot(bytes.fromhex("7a6198b1434b059e8ecfb8c28d01c7e0"))


def open_one(path):
    with open(path, "rb") as fh:
        raw = fh.read()
    data = ev.unseal(raw)
    if not data:
        return None
    name = path[:-4] if path.endswith(".nxs") else path + ".open"
    root = os.path.dirname(name)
    if root:
        os.makedirs(root, exist_ok=True)
    with open(name, "wb") as fh:
        fh.write(data)
    return name


def main(argv):
    if not argv:
        print("usage: python unpack.py <file.nxs | folder> ...")
        return 1

    targets = []
    for item in argv:
        if os.path.isdir(item):
            for name in sorted(os.listdir(item)):
                if name.endswith(".nxs"):
                    targets.append(os.path.join(item, name))
        else:
            targets.append(item)

    ok = 0
    bad = 0
    for path in targets:
        try:
            done = open_one(path)
        except Exception:
            done = None
        if done:
            ok += 1
            print("ok  %s -> %s" % (os.path.basename(path), os.path.basename(done)))
        else:
            bad += 1
            print("bad %s" % os.path.basename(path))

    print("decrypted %d / %d" % (ok, len(targets)))
    return 0 if bad == 0 else 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
