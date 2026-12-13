#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Prepare the GitHub Pages flasher site.

GitHub release downloads lack CORS headers, so the browser flasher cannot fetch
them directly. This script downloads the full-flash images of all releases into
<site>/firmware/<tag>/ and writes <site>/releases.json. CI can override the
rolling release with its build artifacts.
"""
import argparse
import json
import os
import re
import shutil
import urllib.request
from pathlib import Path

REPO = "esp-ebus/esp-ebus-firmware"
FULLFLASH = re.compile(r"^firmware-fullflash-HW_v5\.x(-internal)?(?:-[0-9a-f]{6})?\.bin$")


def api(url):
    req = urllib.request.Request(url, headers={"Accept": "application/vnd.github+json"})
    token = os.environ.get("GH_TOKEN") or os.environ.get("GITHUB_TOKEN")
    if token:
        req.add_header("Authorization", f"Bearer {token}")
    return req


def fetch_releases():
    releases, page = [], 1
    while True:
        url = f"https://api.github.com/repos/{REPO}/releases?per_page=100&page={page}"
        with urllib.request.urlopen(api(url)) as r:
            chunk = json.load(r)
        if not chunk:
            return releases
        releases += chunk
        page += 1


def builds_from(names):
    builds = {}
    for name in names:
        m = FULLFLASH.match(name)
        if m:
            builds["internal" if m.group(1) else "standard"] = name
    return builds


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--site", required=True, type=Path)
    ap.add_argument("--artifacts", type=Path, help="CI artifact dir of the current commit")
    ap.add_argument("--sha", help="short commit sha used for firmware/<sha>/")
    args = ap.parse_args()
    if bool(args.artifacts) != bool(args.sha):
        ap.error("--artifacts and --sha must be provided together")

    out = []
    for rel in fetch_releases():
        if rel.get("draft") or (args.artifacts and rel["tag_name"] == "rolling-release"):
            continue
        tag = rel["tag_name"]
        builds = {}
        for variant, name in builds_from(a["name"] for a in rel["assets"]).items():
            asset = next(a for a in rel["assets"] if a["name"] == name)
            dest = args.site / "firmware" / tag / name
            dest.parent.mkdir(parents=True, exist_ok=True)
            with urllib.request.urlopen(api(asset["browser_download_url"])) as r, open(dest, "wb") as f:
                shutil.copyfileobj(r, f)
            builds[variant] = {"name": name, "path": f"firmware/{tag}/{name}"}
        if builds:
            out.append({"name": rel.get("name") or tag, "tag": tag,
                        "date": rel.get("published_at"), "prerelease": rel["prerelease"],
                        "builds": builds})

    if args.artifacts and args.sha:
        names = [p.name for p in args.artifacts.iterdir()]
        builds = {v: {"name": n, "path": f"firmware/{args.sha}/{n}"}
                  for v, n in builds_from(names).items()}
        if not builds:
            raise SystemExit(f"No full-flash images found in {args.artifacts}")
        dest = args.site / "firmware" / args.sha
        dest.mkdir(parents=True, exist_ok=True)
        for build in builds.values():
            shutil.copyfile(args.artifacts / build["name"], dest / build["name"])
        out.insert(0, {"name": f"rolling build {args.sha}", "tag": "rolling-release",
                       "date": None, "prerelease": True, "builds": builds})

    args.site.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(Path(__file__).resolve().parents[1] / "index.html", args.site / "index.html")
    (args.site / "releases.json").write_text(json.dumps({"releases": out}, indent=1))
    print(f"wrote {len(out)} releases")


if __name__ == "__main__":
    main()
