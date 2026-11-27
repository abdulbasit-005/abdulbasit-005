#!/usr/bin/env python3
"""Fetch live GitHub data for the profile cards and save it to data/github.json.

Uses only the standard library. Set GITHUB_TOKEN to raise the API rate limit
(the GitHub Action does this automatically).
"""
import json
import os
import re
import urllib.request
from datetime import datetime, timezone

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def get(url, accept="application/json"):
    headers = {"User-Agent": "profile-readme-builder", "Accept": accept}
    token = os.environ.get("GITHUB_TOKEN")
    if token and "api.github.com" in url:
        headers["Authorization"] = f"Bearer {token}"
    with urllib.request.urlopen(urllib.request.Request(url, headers=headers), timeout=30) as r:
        return r.read().decode("utf-8")


def contribution_days(user):
    """Daily counts for the last year, read from the public contributions calendar."""
    page = get(f"https://github.com/users/{user}/contributions", accept="text/html")
    tips = {m.group(1): m.group(2) for m in re.finditer(r'for="(contribution-day-component-[\d-]+)"[^>]*>([^<]*)', page)}
    days = []
    for td in re.finditer(r"<td[^>]*data-date[^>]*>", page):
        tag = td.group(0)
        date = re.search(r'data-date="([\d-]+)"', tag)
        cid = re.search(r'id="(contribution-day-component-[\d-]+)"', tag)
        if not date or not cid:
            continue
        n = re.match(r"\s*(\d[\d,]*)", tips.get(cid.group(1), ""))
        days.append({"date": date.group(1), "count": int(n.group(1).replace(",", "")) if n else 0})
    if len(days) < 300:
        raise SystemExit(f"Contribution calendar looks wrong ({len(days)} days); GitHub may have changed its markup.")
    return sorted(days, key=lambda d: d["date"])


def main():
    profile = json.load(open(os.path.join(ROOT, "profile.json"), encoding="utf-8"))
    user = profile["username"]
    account = json.loads(get(f"https://api.github.com/users/{user}"))
    repos = json.loads(get(f"https://api.github.com/users/{user}/repos?per_page=100&type=owner"))
    own = [r for r in repos if not r["fork"]]
    data = {
        "fetched_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "public_repos": account["public_repos"],
        "followers": account["followers"],
        "stars": sum(r["stargazers_count"] for r in own),
        "days": contribution_days(user),
    }
    os.makedirs(os.path.join(ROOT, "data"), exist_ok=True)
    with open(os.path.join(ROOT, "data", "github.json"), "w", encoding="utf-8") as f:
        json.dump(data, f, indent=1)
    total = sum(d["count"] for d in data["days"])
    print(f"Saved {len(data['days'])} days, {total} contributions, {data['public_repos']} public repos.")


if __name__ == "__main__":
    main()
