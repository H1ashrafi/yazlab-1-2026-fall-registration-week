#!/bin/sh
DIZIN="$(cd "$(dirname "$0")" && pwd)"
if python3 -c "" >/dev/null 2>&1; then
    exec python3 "$DIZIN/sunucu.py" "$@"
fi
exec python "$DIZIN/sunucu.py" "$@"
