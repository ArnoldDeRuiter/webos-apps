#!/usr/bin/env python3
"""Rebuild repo.json, the list Homebrew Channel reads, from the latest release of every app in apps.json.

Needs the GitHub CLI (gh). Prints what changed. An app that cannot be read keeps its previous entry.
"""
import hashlib
import json
import subprocess
import sys
from pathlib import Path

OWNER = "ArnoldDeRuiter"
HERE = Path(__file__).resolve().parent
LIST = HERE / "repo.json"


def gh(*args):
    return subprocess.run(["gh", *args], check=True, capture_output=True, timeout=120).stdout


def asset(repo, tag, name):
    return gh("release", "download", tag, "--repo", f"{OWNER}/{repo}", "--pattern", name, "--output", "-")


def from_package(repo, tag, ipk):
    """Entry for a release without a repo.json: the details come from the app's own appinfo.json."""
    app = json.loads(gh("api", "-H", "Accept: application/vnd.github.raw", f"repos/{OWNER}/{repo}/contents/appinfo.json"))
    icon = f"https://raw.githubusercontent.com/{OWNER}/{repo}/HEAD/{app['icon']}"
    return {
        "id": app["id"],
        "title": app["title"],
        "iconUri": icon,
        "manifest": {
            "id": app["id"],
            "version": tag.removeprefix("v"),
            "type": app["type"],
            "title": app["title"],
            "appDescription": app.get("appDescription", app["title"]),
            "iconUri": icon,
            "sourceUrl": f"https://github.com/{OWNER}/{repo}",
            "rootRequired": False,
            "ipkUrl": f"https://github.com/{OWNER}/{repo}/releases/download/{tag}/{ipk}",
            "ipkHash": {"sha256": hashlib.sha256(asset(repo, tag, ipk)).hexdigest()},
        },
    }


def latest(app):
    repo = app["repo"]
    release = json.loads(gh("release", "view", "--repo", f"{OWNER}/{repo}", "--json", "tagName,assets"))
    tag, names = release["tagName"], [item["name"] for item in release["assets"]]
    ipk = next(name for name in names if name.endswith(".ipk"))
    if "repo.json" in names:
        entry = json.loads(asset(repo, tag, "repo.json"))["packages"][0]
    else:
        entry = from_package(repo, tag, ipk)
    manifest = entry["manifest"]
    if manifest["ipkHash"]["sha256"] != hashlib.sha256(asset(repo, tag, ipk)).hexdigest():
        raise ValueError(f"checksum of {ipk} does not match its repo.json")
    if "title" in app:
        entry["title"] = manifest["title"] = app["title"]
    if "description" in app:
        manifest["appDescription"] = app["description"]
    return entry


def main():
    apps = json.loads((HERE / "apps.json").read_text())
    before = {}
    if LIST.exists():
        before = {p["manifest"]["sourceUrl"].rsplit("/", 1)[-1]: p for p in json.loads(LIST.read_text())["packages"]}
    packages, failed = [], False
    for app in apps:
        repo, old = app["repo"], before.get(app["repo"])
        try:
            new = latest(app)
            new["manifest"]["sourceUrl"] = f"https://github.com/{OWNER}/{repo}"
        except Exception as error:
            detail = getattr(error, "stderr", b"") or str(error).encode()
            print(f"{repo}: not read, {'kept as it was' if old else 'LEFT OUT'} ({detail.decode().strip()})", file=sys.stderr)
            failed |= not app.get("private")
            new = old
        if new is None:
            continue
        if new != old:
            print(f"{repo}: {old['manifest']['version'] if old else 'new'} -> {new['manifest']['version']}")
        packages.append(new)
    paging = {"page": 1, "count": len(packages), "maxPage": 1, "itemsTotal": len(packages)}
    LIST.write_text(json.dumps({"paging": paging, "packages": packages}, indent=4) + "\n")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
