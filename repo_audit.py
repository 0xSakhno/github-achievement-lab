"""Validate GitHub REST repository snapshots and summarize maintenance work."""

import argparse
from collections.abc import Mapping
import html
import json
from pathlib import Path
import sys

STAR_MILESTONES = (16, 128, 512, 4096)


def analyze(snapshot, owner=None):
    """Accept an API array or gh --paginate --slurp pages, without mutating input.

    Star milestones are community-reported event thresholds, not proof of an
    achievement. Ownership alone does not establish who created a repository.
    """
    if not isinstance(snapshot, list):
        raise ValueError("snapshot must be a JSON array of repositories or pages")
    records = []
    for item in snapshot:
        records.extend(item if isinstance(item, list) else [item])
    repositories = []
    seen = set()
    for index, repo in enumerate(records, 1):
        if not isinstance(repo, Mapping):
            raise ValueError(f"repository {index} must be an object")
        name = repo.get("full_name")
        if (not isinstance(name, str) or name.count("/") != 1
                or not all(name.split("/"))):
            raise ValueError(f"repository {index} needs an owner/name full_name")
        stars = repo.get("stargazers_count")
        if type(stars) is not int or stars < 0:
            raise ValueError(f"{name}: stargazers_count must be a nonnegative integer")
        for field in ("fork", "archived", "private"):
            if type(repo.get(field)) is not bool:
                raise ValueError(f"{name}: {field} must be a boolean")
        description = repo.get("description")
        if description is not None and not isinstance(description, str):
            raise ValueError(f"{name}: description must be text or null")
        key = name.casefold()
        if key in seen:
            raise ValueError(f"duplicate repository: {name}")
        seen.add(key)
        if owner and name.split("/")[0].casefold() != owner.casefold():
            continue
        next_milestone = next((n for n in STAR_MILESTONES if n > stars), None)
        findings = []
        if not description or not description.strip():
            findings.append("missing-description")
        if repo["archived"]:
            findings.append("archived")
        repositories.append({
            "full_name": name,
            "stars": stars,
            "fork": repo["fork"],
            "private": repo["private"],
            "archived": repo["archived"],
            "findings": findings,
            "next_star_milestone": next_milestone,
            "stars_needed": None if next_milestone is None else next_milestone - stars,
        })
    repositories.sort(key=lambda repo: (-repo["stars"], repo["full_name"].casefold()))
    return {"repository_count": len(repositories), "repositories": repositories}


def markdown(report):
    """Render a local report; escape table and HTML metacharacters in names."""
    lines = ["# Repository maintenance report", "",
             "Star milestones are community-reported; this is not badge confirmation.",
             "Private repository names may appear below. Review before sharing.", "",
             "| Repository | Stars | Next milestone | Needed | Findings |",
             "| --- | ---: | ---: | ---: | --- |"]
    for repo in report["repositories"]:
        name = html.escape(repo["full_name"]).replace("|", "&#124;")
        name = name.replace("\n", " ").replace("\r", " ").replace("`", "&#96;")
        status = repo["findings"] + (["fork"] if repo["fork"] else [])
        status += ["private"] if repo["private"] else []
        milestone = repo["next_star_milestone"]
        needed = repo["stars_needed"]
        lines.append(f"| {name} | {repo['stars']} | "
                     f"{milestone if milestone is not None else '—'} | "
                     f"{needed if needed is not None else '—'} | {', '.join(status) or '—'} |")
    return "\n".join(lines) + "\n"


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("snapshot", help="JSON snapshot path, or - for stdin")
    parser.add_argument("--owner", help="filter by case-insensitive repository owner")
    parser.add_argument("--format", choices=("json", "markdown"), default="markdown")
    args = parser.parse_args(argv)
    try:
        source = sys.stdin.read() if args.snapshot == "-" else Path(args.snapshot).read_text(encoding="utf-8")
        report = analyze(json.loads(source), args.owner)
    except (OSError, ValueError) as error:
        print(f"repo-audit: {error}", file=sys.stderr)
        return 2
    print(json.dumps(report, indent=2, ensure_ascii=False)
          if args.format == "json" else markdown(report), end="\n" if args.format == "json" else "")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
