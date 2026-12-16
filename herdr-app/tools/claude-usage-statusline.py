#!/usr/bin/env python3
"""Claude Code status line command that feeds Herdr's claude-usage sidebar mod.

Reads the status line JSON on stdin and saves the plan limits it carries to
~/.config/herdr-app/data/claude-usage/usage.json, between the fuller readings that
claude-usage-fetch.py takes every few minutes. Prints nothing, so the status line stays empty.
"""
import json
import os
import sys
import time

LABELS = {"five_hour": "Session", "seven_day": "Week"}
ORDER = ["five_hour", "seven_day"]


def label(key):
    if key in LABELS:
        return LABELS[key]
    # A per-model weekly window, e.g. "seven_day_opus".
    return key.replace("seven_day_", "").replace("five_hour_", "").replace("_", " ").title()


def main():
    try:
        data = json.load(sys.stdin)
    except Exception:
        return
    limits = data.get("rate_limits")
    if not isinstance(limits, dict):
        return  # absent before the first reply of a session, and without a subscription
    rows = []
    keys = [k for k in ORDER if k in limits] + sorted(k for k in limits if k not in ORDER)
    for key in keys:
        window = limits[key]
        if not isinstance(window, dict) or "limit_usd" in window:
            continue
        pct = window.get("used_percentage")
        if not isinstance(pct, (int, float)):
            continue
        resets = window.get("resets_at")
        rows.append({"key": key, "label": label(key), "pct": pct,
                     "resets": int(resets * 1000) if isinstance(resets, (int, float)) else None})
    if not rows:
        return
    home = os.environ.get("HERDR_APP_HOME") or os.path.expanduser("~/.config/herdr-app")
    folder = os.path.join(home, "data", "claude-usage")
    os.makedirs(folder, exist_ok=True)
    path = os.path.join(folder, "usage.json")
    # Keep the rows only claude-usage-fetch.py knows (the per-model weekly limit) and
    # refresh the ones the status line carries.
    try:
        with open(path) as f:
            kept = json.load(f).get("limits") or []
    except Exception:
        kept = []
    fresh = {r["key"]: r for r in rows}
    merged = [fresh.pop(r["key"], r) for r in kept] + list(fresh.values())
    tmp = "%s.%d.tmp" % (path, os.getpid())
    with open(tmp, "w") as f:
        json.dump({"at": int(time.time() * 1000), "limits": merged}, f)
    os.replace(tmp, path)

main()
