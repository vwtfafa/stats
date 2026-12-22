# GitHub Analytics Dashboard

A GitHub Pages dashboard for **vwtfafa**. It collects repository traffic and daily snapshots for repository growth, coding activity, releases, and language usage.

## Tracked metrics

- Traffic: views, unique views, clones, unique cloners (GitHub's rolling 14-day API window)
- Repository growth: stars, forks, watchers, open issues
- Coding: daily commit count per repository
- Releases: release count and total asset downloads
- Community and CI: contributors, recent workflow runs, successful/failed runs, and cumulative runtime
- Languages: bytes per language, aggregated across repositories
- Repository metadata: size, default branch, archived status, creation/update timestamps
- Dashboard: 7/30/90/365-day traffic and star history, repository leaderboard, language breakdown, private/public aggregate totals

Daily snapshots are retained for 400 days. Historical data starts when the collector is first enabled; GitHub does not provide historical star/fork/language snapshots retroactively.

## Setup

1. Create a fine-grained personal access token at https://github.com/settings/personal-access-tokens/new.
2. Select all repositories you want to measure (or all repositories).
3. Grant the following permissions:
   - **Administration: Read-only** (required for repository traffic endpoints)
   - **Contents: Read-only** (commits and releases)
   - **Issues: Read-only** (issue metadata)
   - **Actions: Read-only** (workflow-run statistics)
   - **Metadata: Read-only** (repository metadata; usually enabled automatically)
4. In this repository, open **Settings → Secrets and variables → Actions → New repository secret** and add:
   - Name: `GH_TRAFFIC_TOKEN`
   - Secret: your token.
5. Run **Actions → Collect GitHub traffic → Run workflow** once.
6. Enable Pages under **Settings → Pages** and publish from `main`, folder `/ (root)`.

The workflow runs daily at 04:23 UTC.

## Privacy and interpretation

- Public repository names and their metrics are shown individually.
- Private repository names and URLs are never written to `data/traffic.json`; their values are included only in aggregate totals.
- Do not publish this repository if you do not want aggregate private-repository statistics to be public.
- The token is stored as an Actions secret and is never committed.
- GitHub's traffic API exposes only a rolling 14-day window. Daily snapshots preserve the history collected from the first run onward.
- Unique views/cloners are summed per repository; the same person visiting multiple repositories can be counted more than once.
- GitHub's `open_issues_count` includes open pull requests as well as issues.
- Commit counts are daily API snapshots; very large repositories may be subject to API pagination limits.
- Release downloads count assets attached to releases, not source archive downloads.

