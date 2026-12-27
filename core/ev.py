import hashlib
import os

from . import x9

_A = bytes.fromhex("2eb280d058802fbd865357805d604063")

_M = None
_Q = {}


def boot(z):
    global _M
    if _M is None:
        _M = hashlib.sha256(_A + x9.B + bytes(z)).digest()
    return _M


def _m():
    if _M is None:
        raise RuntimeError("ev/0")
    return _M


def _k(seed, n):
    return hashlib.shake_256(seed).digest(n)


def _r(data, seed):
    if not data:
        return b""
    k = _k(seed, len(data))
    return (int.from_bytes(data, "big") ^ int.from_bytes(k, "big")).to_bytes(len(data), "big")


def s(ref):
    if ref in _Q:
        return _Q[ref]
    raw = bytes.fromhex(x9.D[ref])
    nonce, body, mac = raw[:8], raw[8:-4], raw[-4:]
    key = _m()
    tag = ref.encode()
    out = ""
    if hashlib.sha256(key + tag + nonce + body).digest()[:4] == mac:
        out = _r(body, hashlib.sha256(key + tag + nonce).digest()).decode("utf-8", "replace")
    _Q[ref] = out
    return out


def _mk(data, nonce):
    step = 1 << 20
    head = hashlib.sha256(_m() + nonce).digest()
    out = bytearray()
    for i in range(0, len(data), step):
        out += _r(data[i:i + step], hashlib.sha256(head + (i // step).to_bytes(8, "big")).digest())
    return bytes(out)


def _tag(nonce, body):
    return hashlib.sha256(_m() + nonce + body).digest()[:8]


def seal(data):
    nonce = os.urandom(8)
    body = _mk(bytes(data), nonce)
    return x9.MG + nonce + body + _tag(nonce, body)


def unseal(raw):
    if len(raw) < 24 or raw[:4] != x9.MG:
        return b""
    nonce, body, mac = raw[4:12], raw[12:-8], raw[-8:]
    if _tag(nonce, body) != mac:
        return b""
    return _mk(body, nonce)


def seal_file(src, dst):
    nonce = os.urandom(8)
    head = hashlib.sha256(_m() + nonce).digest()
    acc = hashlib.sha256(_m() + nonce)
    step = 1 << 20
    idx = 0
    with open(src, "rb") as fi, open(dst, "wb") as fo:
        fo.write(x9.MG + nonce)
        while True:
            buf = fi.read(step)
            if not buf:
                break
            enc = _r(buf, hashlib.sha256(head + idx.to_bytes(8, "big")).digest())
            fo.write(enc)
            acc.update(enc)
            idx += 1
        fo.write(acc.digest()[:8])
    return dst
