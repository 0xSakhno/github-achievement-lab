# GitHub Achievement Lab

A small, dependency-free Python toolkit for turning GitHub repository snapshots
into an actionable maintenance report. Development uses meaningful pull requests.

Requires Python 3.10 or later. No third-party packages, network calls, or tokens
are used by the analyzer.

## Use

Export public repositories with an authenticated GitHub CLI, then inspect locally:

```sh
mkdir -p local-audits
gh api --paginate --slurp 'users/OWNER/repos?per_page=100' > local-audits/repos.json
python3 repo_audit.py local-audits/repos.json --owner OWNER
python3 repo_audit.py local-audits/repos.json --format json > local-audits/report.json
```

Replace OWNER with a GitHub login. Both a single REST array and paginated arrays
from `--slurp` are supported. Use `-` to read JSON from stdin. Invalid input exits
with status 2 and an explanation on stderr; successful reports exit with 0.

For private repositories, export `user/repos?affiliation=owner&per_page=100`
instead. These snapshots and reports can contain private repository names:
keep them in the ignored `local-audits/` directory and review before sharing.

The report identifies missing descriptions, archived repositories, forks, and
private visibility. Repositories are sorted by stars, then name. Community
star milestones are 16, 128, 512, and 4096; reaching one does not prove badge
eligibility, repository creation history, or an award from GitHub.

## Verify

```sh
python3 -m unittest discover -s tests -v
```

Tests cover threshold boundaries, paginated exports, filtering, malformed data,
duplicate records, CLI failures, and Markdown escaping.

## Contribute

Report a reproducible problem with a sanitized example. Keep private metadata
and credentials out of Issues and PRs. Genuine joint work may use GitHub's
`Co-authored-by` trailer with the contributor's consent and verified identity;
never add someone who did not contribute. No explicit license is granted yet.

Achievement event evidence is distinct from confirmed profile badges. GitHub
awards achievements automatically; this project cannot grant them.
