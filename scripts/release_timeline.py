#!/usr/bin/env python3
"""Writes the releases of the last 30 days into profile/README.md, newest day first.

    python3 scripts/release_timeline.py            update the file
    python3 scripts/release_timeline.py --print    only print the section

Needs the GitHub CLI (`gh`), logged in or with GH_TOKEN set. Every public repository of the
organization is included automatically; days without a release are left out.
"""

import json
import subprocess
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

ORG = "viberfasend"
DAYS = 30
ZONE = ZoneInfo("Europe/Berlin")
README = Path(__file__).resolve().parent.parent / "profile" / "README.md"
START = "<!-- releases:start (written by scripts/release_timeline.py, don't edit) -->"
END = "<!-- releases:end -->"

# Only names that differ from the capitalized repository name.
NAMES = {"clubpub": "ClubPub", "clubpub-web": "ClubPub Web", "ferrico_dot_app": "Ferrico"}

QUERY = """
query($org: String!, $endCursor: String) {
  organization(login: $org) {
    repositories(first: 50, privacy: PUBLIC, after: $endCursor) {
      pageInfo { hasNextPage endCursor }
      nodes {
        name
        releases(first: 50, orderBy: {field: CREATED_AT, direction: DESC}) {
          nodes { tagName url publishedAt isDraft isPrerelease }
        }
      }
    }
  }
}
"""


def fetch():
    out = subprocess.run(
        ["gh", "api", "graphql", "--paginate", "--slurp", "-f", f"query={QUERY}", "-f", f"org={ORG}"],
        check=True, capture_output=True, text=True,
    ).stdout
    return [
        {"repo": repo["name"], **release}
        for page in json.loads(out)
        for repo in page["data"]["organization"]["repositories"]["nodes"]
        for release in repo["releases"]["nodes"]
    ]


def render(releases, now):
    """The Markdown table: one row per day, one entry per project, newest first."""
    since = now - timedelta(days=DAYS)
    recent = []
    for release in releases:
        if release["isDraft"] or not release["publishedAt"]:
            continue
        published = datetime.fromisoformat(release["publishedAt"].replace("Z", "+00:00"))
        if since <= published <= now:
            recent.append((published, release))
    if not recent:
        return f"No releases in the last {DAYS} days."
    recent.sort(key=lambda item: item[0], reverse=True)

    days = {}
    for published, release in recent:
        day = published.astimezone(ZONE).date()
        link = f"[{release['tagName'].removeprefix('v')}]({release['url']})"
        if release["isPrerelease"]:
            link += " (pre-release)"
        days.setdefault(day, {}).setdefault(release["repo"], []).append(link)

    rows = ["| Date | Releases |", "| --- | --- |"]
    for day, projects in days.items():
        entries = [
            f"**{NAMES.get(repo, repo.capitalize())}** {', '.join(links)}"
            for repo, links in projects.items()
        ]
        rows.append(f"| {day.day} {day:%b %Y} | {' · '.join(entries)} |")
    return "\n".join(rows)


def replace_section(text, section):
    if text.count(START) != 1 or text.count(END) != 1 or text.index(START) > text.index(END):
        raise SystemExit(f"{README} needs exactly one releases:start and one releases:end marker.")
    before, rest = text.split(START)
    after = rest.split(END)[1]
    return f"{before}{START}\n\n{section}\n\n{END}{after}"


def main():
    section = render(fetch(), datetime.now(timezone.utc))
    if "--print" in sys.argv[1:]:
        print(section)
    else:
        README.write_text(replace_section(README.read_text("utf-8"), section), "utf-8")


if __name__ == "__main__":
    main()
