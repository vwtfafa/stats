# GitHub Traffic Dashboard

A small GitHub Pages dashboard that aggregates repository views and clone activity for **vwtfafa**.

## Setup

1. Create a fine-grained personal access token at https://github.com/settings/personal-access-tokens/new.
2. Select **All repositories** (or all repositories you want to measure).
3. Grant **Administration: Read-only** on the selected repositories. The traffic endpoints require access to repository traffic data.
4. In this repository, open **Settings → Secrets and variables → Actions → New repository secret** and add:
   - Name: `GH_TRAFFIC_TOKEN`
   - Secret: the token you just created.
5. Run **Actions → Collect GitHub traffic → Run workflow** once.
6. Enable Pages under **Settings → Pages** and publish from the `main` branch, folder `/ (root)`.

## Privacy

- Public repository names and their traffic are shown individually.
- Private repository traffic is included only in aggregate totals. Private repository names and URLs are never written to `data/traffic.json`.
- Do not publish this repository if you do not want the aggregate private-repository traffic to be public.
- The fine-grained token is stored as an Actions secret and is never committed.

## Important limits

GitHub's traffic API exposes only a rolling 14-day window. This workflow stores each daily snapshot so the dashboard can build a longer history from the day collection starts. It cannot recover traffic from before the first collector run. Unique views/cloners are summed per repository; the same person visiting multiple repositories can be counted more than once.
