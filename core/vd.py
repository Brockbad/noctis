import os
import subprocess

from . import m7


def _log():
    path = m7.log()
    try:
        os.makedirs(os.path.dirname(path), exist_ok=True)
    except Exception:
        pass
    return path


def detach(script, extra=None):
    try:
        fh = open(_log(), "ab")
    except Exception:
        fh = open(os.devnull, "ab")

    try:
        subprocess.Popen(
            [os.environ.get("PYTHON", "python3"), script, "--bg"] + list(extra or []),
            stdin=subprocess.DEVNULL,
            stdout=fh,
            stderr=fh,
            close_fds=True,
            start_new_session=True,
            cwd=os.path.dirname(script) or None,
        )
        return True
    except Exception:
        return False
