#!/usr/bin/env python3
"""Print the newest crash reports that macOS wrote for Python, short enough for
a CI log: the reason, and the C functions of every thread (the crashed one
first).  The reports are JSON files (*.ips) with a line of JSON before them.

    python3 tools/mac_crash.py [FOLDER]       # default: ~/Library/Logs/DiagnosticReports
"""
import glob
import json
import os
import sys
import time

FRAMES = 30                                   # of the crashed thread; half as many of the others


def show(path):
    with open(path, encoding="utf-8", errors="replace") as f:
        head, _, body = f.read().partition("\n")
    d = json.loads(body); img = d.get("usedImages") or []
    print(f"== {os.path.basename(path)}: {json.loads(head).get('app_name', '')}, {d.get('osVersion', {}).get('train', '')}, "
          f"{d.get('modelCode', '')}")
    print("   ", json.dumps(d.get("exception")), json.dumps(d.get("termination")))
    for a in (d.get("asi") or {}).items():
        print("   ", *a)
    bad = d.get("faultingThread", 0); th = list(enumerate(d.get("threads") or []))
    for k, t in sorted(th, key=lambda x: x[0] != bad):
        print(f"   thread {k}{' CRASHED' if k == bad else ''} {t.get('name') or t.get('queue') or ''}")
        for fr in (t.get("frames") or [])[:FRAMES if k == bad else FRAMES // 2]:
            i = fr.get("imageIndex", -1); lib = img[i].get("name", "?") if 0 <= i < len(img) else "?"
            print(f"      {lib:32s} {fr.get('symbol') or hex(fr.get('imageOffset', 0))} + {fr.get('symbolLocation', 0)}")


def main(argv):
    folder = argv[0] if argv else os.path.expanduser("~/Library/Logs/DiagnosticReports")
    files = []
    for _ in range(1 if argv else 6):          # macOS writes the report some seconds after the crash
        files = sorted(glob.glob(os.path.join(folder, "*ython*.ips")), key=os.path.getmtime)[-3:]
        if files:
            break
        time.sleep(5)
    if not files:
        print(f"no crash report of Python in {folder}")
    for p in reversed(files):
        try:
            show(p)
        except (ValueError, OSError, AttributeError, TypeError) as e:
            print(f"!! {p}: {type(e).__name__}: {e}")
            with open(p, encoding="utf-8", errors="replace") as f:
                print(f.read()[:6000])
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
