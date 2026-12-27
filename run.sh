#!/bin/sh
cd "$(dirname "$0")" || exit 1
python doctor.py --fix --quiet
rc=$?
if [ "$rc" -ge 2 ]; then
  python doctor.py --fix
  echo "fix the problems above, then run this again"
  exit "$rc"
fi
exec python main.py "$@"
