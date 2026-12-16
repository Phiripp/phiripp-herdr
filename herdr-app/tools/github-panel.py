#!/usr/bin/env python3
"""GitHub readings for Herdr's github-panel sidebar mod, through the gh CLI. Prints JSON.

  github-panel.py prs          the signed-in user's open pull requests, with checks and
                               unresolved review threads, and the local clone of each repo
  github-panel.py ci <folder>  the latest workflow runs of the repository <folder> is in
Reads only.
"""
import json
import os
import re
import subprocess
import sys

QUERY = """
query {
  search(query: "is:pr is:open author:@me archived:false sort:updated-desc", type: ISSUE, first: 30) {
    nodes { ... on PullRequest {
      number title url isDraft updatedAt headRefName reviewDecision
      repository { nameWithOwner }
      comments { totalCount }
      commits(last: 1) { nodes { commit { statusCheckRollup { state } } } }
      reviewThreads(first: 60) { nodes { isResolved isOutdated
        comments(first: 1) { nodes { author { login } body path url line originalLine } } } }
    } }
  }
}
"""


def run(argv, cwd=None, timeout=25):
    try:
        r = subprocess.run(argv, capture_output=True, text=True, timeout=timeout, cwd=cwd)
        return r.returncode, r.stdout, r.stderr
    except Exception as error:
        return 1, "", type(error).__name__


def slug(url):
    m = re.search(r"github\.com[:/]([^/\s]+/[^/\s]+?)(?:\.git)?/?$", url.strip())
    return m.group(1).lower() if m else None


def clones():
    """owner/name -> folder, for the repositories cloned under ~/Desktop (four levels)."""
    root = os.path.expanduser("~/Desktop")
    code, out, _ = run(["find", root, "-maxdepth", "4", "-name", ".git", "-not", "-path", "*/node_modules/*"], timeout=15)
    found = {}
    for git in out.splitlines():
        folder = os.path.dirname(git)
        code, url, _ = run(["git", "-C", folder, "remote", "get-url", "origin"], timeout=5)
        name = slug(url) if code == 0 else None
        if name and name not in found:
            found[name] = folder
    return found


def prs():
    code, out, err = run(["gh", "api", "graphql", "-f", "query=" + QUERY])
    if code != 0:
        return {"error": (err.strip().splitlines() or ["gh failed"])[-1][:200]}
    local = clones()
    items = []
    for n in json.loads(out)["data"]["search"]["nodes"]:
        if not n:
            continue
        threads = [t for t in n["reviewThreads"]["nodes"] if not t["isResolved"]]
        notes = []
        for t in threads:
            c = (t["comments"]["nodes"] or [{}])[0]
            notes.append({"author": (c.get("author") or {}).get("login") or "?", "path": c.get("path"),
                          "line": c.get("line") or c.get("originalLine"), "url": c.get("url"),
                          "body": " ".join((c.get("body") or "").split())[:600], "outdated": t["isOutdated"]})
        roll = ((n["commits"]["nodes"] or [{}])[0].get("commit") or {}).get("statusCheckRollup") or {}
        repo = n["repository"]["nameWithOwner"]
        items.append({"repo": repo, "number": n["number"], "title": n["title"], "url": n["url"], "draft": n["isDraft"],
                      "updated": n["updatedAt"], "branch": n["headRefName"], "review": n["reviewDecision"],
                      "checks": roll.get("state"), "unresolved": len(threads), "threads": notes,
                      "comments": n["comments"]["totalCount"], "folder": local.get(repo.lower())})
    return {"prs": items}


def ci(folder):
    code, top, _ = run(["git", "-C", folder, "rev-parse", "--show-toplevel"], timeout=5)
    if code != 0:
        return {"repo": None}
    top = top.strip()
    code, url, _ = run(["git", "-C", top, "remote", "get-url", "origin"], timeout=5)
    name = slug(url) if code == 0 else None
    if not name:
        return {"repo": None}
    _, branch, _ = run(["git", "-C", top, "branch", "--show-current"], timeout=5)
    fields = "databaseId,displayTitle,workflowName,status,conclusion,headBranch,event,createdAt,url"
    code, out, err = run(["gh", "run", "list", "-R", name, "--limit", "20", "--json", fields])
    if code != 0:
        return {"repo": name, "folder": top, "error": (err.strip().splitlines() or ["gh failed"])[-1][:200]}
    return {"repo": name, "folder": top, "branch": branch.strip(), "runs": json.loads(out)}


if len(sys.argv) > 2 and sys.argv[1] == "ci":
    print(json.dumps(ci(sys.argv[2])))
else:
    print(json.dumps(prs()))
