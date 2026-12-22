#!/usr/bin/env python3
"""Collect GitHub traffic snapshots. Private repository names are never written to public JSON."""
import json, os, urllib.request, urllib.error
from datetime import datetime, timezone, timedelta
from pathlib import Path

TOKEN = os.environ["GH_TRAFFIC_TOKEN"]
OWNER = os.environ.get("GITHUB_OWNER", "vwtfafa")
API = "https://api.github.com"
HEADERS = {"Authorization": f"Bearer {TOKEN}", "Accept": "application/vnd.github+json", "X-GitHub-Api-Version": "2022-11-28"}
EMPTY = {"views": 0, "unique_views": 0, "clones": 0, "unique_cloners": 0}

def get(url):
    req = urllib.request.Request(url, headers=HEADERS)
    with urllib.request.urlopen(req, timeout=30) as response:
        return json.load(response)

def pages(url):
    out=[]
    while url:
        req=urllib.request.Request(url, headers=HEADERS)
        with urllib.request.urlopen(req, timeout=30) as response:
            out.extend(json.load(response))
            link=response.headers.get("Link","")
        url=None
        for part in link.split(","):
            if 'rel="next"' in part:
                url=part[part.find("<")+1:part.find(">")]
    return out

def day_key(timestamp):
    return datetime.fromisoformat(timestamp.replace("Z","+00:00")).date().isoformat()

path=Path("data/traffic.json")
old=json.loads(path.read_text()) if path.exists() else {}
by_name={r["name"]:r for r in old.get("repositories",[])}
private_daily=old.get("private_aggregate",{})
private_repo_count=0
repos=pages(f"{API}/user/repos?per_page=100&affiliation=owner&sort=full_name")
today=datetime.now(timezone.utc).date()
cutoff=(today-timedelta(days=400)).isoformat()
# Replace the rolling 14-day window on every run instead of adding it twice.
for offset in range(14):
    d=(today-timedelta(days=offset)).isoformat()
    private_daily[d]=dict(EMPTY)

for repo in repos:
    if repo.get("owner",{}).get("login","").lower()!=OWNER.lower():
        continue
    full=repo["full_name"]
    is_private=repo.get("private",False)
    try:
        views=get(f"{API}/repos/{full}/traffic/views").get("views",[])
        clones=get(f"{API}/repos/{full}/traffic/clones").get("clones",[])
    except urllib.error.HTTPError as e:
        print(f"Skipping {full}: HTTP {e.code}")
        continue
    if is_private:
        private_repo_count += 1
        for item in views:
            d=day_key(item["timestamp"]); row=private_daily.setdefault(d,dict(EMPTY))
            row["views"] += int(item.get("count",0)); row["unique_views"] += int(item.get("uniques",0))
        for item in clones:
            d=day_key(item["timestamp"]); row=private_daily.setdefault(d,dict(EMPTY))
            row["clones"] += int(item.get("count",0)); row["unique_cloners"] += int(item.get("uniques",0))
    else:
        row=by_name.setdefault(repo["name"],{"name":repo["name"],"url":repo["html_url"],"views":{},"clones":{}})
        row["url"]=repo["html_url"]
        for item in views:
            d=day_key(item["timestamp"]); row["views"][d]={"count":int(item.get("count",0)),"uniques":int(item.get("uniques",0))}
        for item in clones:
            d=day_key(item["timestamp"]); row["clones"][d]={"count":int(item.get("count",0)),"uniques":int(item.get("uniques",0))}

for r in by_name.values():
    r["views"]={d:v for d,v in r.get("views",{}).items() if d>=cutoff}
    r["clones"]={d:v for d,v in r.get("clones",{}).items() if d>=cutoff}
private_daily={d:v for d,v in private_daily.items() if d>=cutoff}
result={"owner":OWNER,"updated_at":datetime.now(timezone.utc).isoformat(),"repositories":sorted(by_name.values(),key=lambda x:x["name"].lower()),"private_repo_count":private_repo_count,"private_aggregate":private_daily}
path.parent.mkdir(exist_ok=True)
path.write_text(json.dumps(result,indent=2)+"\n")
print(f"Saved traffic for {len(by_name)} public repos and {private_repo_count} private repos.")
