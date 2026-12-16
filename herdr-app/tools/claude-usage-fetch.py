#!/usr/bin/env python3
"""Fetches the Claude plan limits for Herdr's claude-usage sidebar mod.

Reads Claude Code's own OAuth access token from the macOS keychain, asks Anthropic's usage
endpoint (the one behind /usage) and saves the limits to
~/.config/herdr-app/data/claude-usage/usage.json. The token is only ever sent to
api.anthropic.com and is never written or printed. An expired token is left alone: Claude
Code renews it the next time it runs, and renewing it here could sign Claude Code out.
"""
import json
import os
import subprocess
import sys
import time
import urllib.request
from datetime import datetime

URL = "https://api.anthropic.com/api/oauth/usage"


def millis(iso):
    try:
        return int(datetime.fromisoformat(iso).timestamp() * 1000)
    except Exception:
        return None


def row(limit):
    kind = limit.get("kind")
    if kind == "session":
        key, label = "five_hour", "Session"
    elif kind == "weekly_all":
        key, label = "seven_day", "Week"
    else:
        model = ((limit.get("scope") or {}).get("model") or {}).get("display_name")
        name = model or limit.get("scope_key") or kind or "Limit"
        key, label = "scoped:%s" % (limit.get("scope_key") or name).lower(), name
    pct = limit.get("percent_precise")
    if not isinstance(pct, (int, float)):
        pct = limit.get("percent")
    if not isinstance(pct, (int, float)):
        return None
    return {"key": key, "label": label, "pct": pct, "resets": millis(limit.get("resets_at"))}


def main():
    found = subprocess.run(["security", "find-generic-password", "-s", "Claude Code-credentials", "-w"],
                           capture_output=True, text=True, timeout=20)
    if found.returncode != 0:
        return 2
    oauth = json.loads(found.stdout).get("claudeAiOauth") or {}
    token = oauth.get("accessToken")
    if not token or oauth.get("expiresAt", 0) / 1000 < time.time() + 30:
        return 3
    request = urllib.request.Request(URL, headers={
        "Authorization": "Bearer " + token,
        "anthropic-beta": "oauth-2025-04-20",
        "User-Agent": "herdr-claude-usage",
    })
    with urllib.request.urlopen(request, timeout=15) as response:
        data = json.load(response)
    rows = [r for r in (row(l) for l in data.get("limits") or []) if r]
    if not rows:
        return 4
    home = os.environ.get("HERDR_APP_HOME") or os.path.expanduser("~/.config/herdr-app")
    folder = os.path.join(home, "data", "claude-usage")
    os.makedirs(folder, exist_ok=True)
    path = os.path.join(folder, "usage.json")
    tmp = "%s.%d.tmp" % (path, os.getpid())
    with open(tmp, "w") as f:
        json.dump({"at": int(time.time() * 1000), "limits": rows}, f)
    os.replace(tmp, path)
    return 0


try:
    sys.exit(main())
except Exception as error:
    print(type(error).__name__, file=sys.stderr)  # never the message: it could quote the request
    sys.exit(1)
