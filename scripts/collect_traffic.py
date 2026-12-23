#!/usr/bin/env python3
"""Collect public GitHub analytics snapshots; never publish private repository names."""
import json, os, urllib.request, urllib.error
from datetime import datetime, timezone, timedelta
from pathlib import Path

TOKEN=os.environ["GH_TRAFFIC_TOKEN"]
OWNER=os.environ.get("GITHUB_OWNER","vwtfafa")
API="https://api.github.com"
HEADERS={"Authorization":f"Bearer {TOKEN}","Accept":"application/vnd.github+json","X-GitHub-Api-Version":"2022-11-28"}
EMPTY={"views":0,"unique_views":0,"clones":0,"unique_cloners":0,"stars":0,"forks":0,"watchers":0,"open_issues":0,"commits":0,"releases":0,"release_downloads":0,"contributors":0,"workflow_runs":0,"workflow_success":0,"workflow_failures":0,"workflow_seconds":0}
def get(url):
    req=urllib.request.Request(url,headers=HEADERS)
    with urllib.request.urlopen(req,timeout=30) as r:return json.load(r)
def pages(url):
    out=[]
    while url:
        req=urllib.request.Request(url,headers=HEADERS)
        with urllib.request.urlopen(req,timeout=30) as r:
            out.extend(json.load(r)); link=r.headers.get("Link","")
        url=next((p[p.find("<")+1:p.find(">")] for p in link.split(",") if 'rel="next"' in p),None)
    return out
def day(ts):return datetime.fromisoformat(ts.replace("Z","+00:00")).date().isoformat()
def safe_int(v):return int(v or 0)
path=Path("data/traffic.json")
old=json.loads(path.read_text()) if path.exists() else {}
history=old.get("metrics_history",{})
by_name={r["name"]:r for r in old.get("repositories",[])}
private_daily=old.get("private_aggregate",{})
private_repo_count=0
today=datetime.now(timezone.utc).date()
date=today.isoformat()
yesterday=(today-timedelta(days=1)).isoformat()
for offset in range(14):
    d=(today-timedelta(days=offset)).isoformat()
    private_daily[d]=dict(EMPTY)
repos=pages(f"{API}/user/repos?per_page=100&affiliation=owner&sort=full_name")
public_totals=dict(EMPTY); private_totals=dict(EMPTY); languages={}
for repo in repos:
    if repo.get("owner",{}).get("login","").lower()!=OWNER.lower():continue
    full=repo["full_name"]; private=repo.get("private",False)
    try:
        views=get(f"{API}/repos/{full}/traffic/views").get("views",[])
        clones=get(f"{API}/repos/{full}/traffic/clones").get("clones",[])
    except urllib.error.HTTPError as e:
        print(f"Skipping traffic {full}: HTTP {e.code}"); views=[]; clones=[]
    try:
        lang=get(f"{API}/repos/{full}/languages")
    except Exception:lang={}
    try:
        releases=pages(f"{API}/repos/{full}/releases?per_page=100")
    except Exception:releases=[]
    downloads=sum(safe_int(a.get("download_count")) for rel in releases for a in rel.get("assets",[]))
    try:
        contributor_count=len(pages(f"{API}/repos/{full}/contributors?per_page=100"))
    except Exception:contributor_count=0
    try:
        runs=get(f"{API}/repos/{full}/actions/runs?per_page=100").get("workflow_runs",[])
    except Exception:runs=[]
    try:
        commits=pages(f"{API}/repos/{full}/commits?since={yesterday}T00:00:00Z&per_page=100")
        commit_count=len(commits)
    except Exception:commit_count=0
    values={"stars":safe_int(repo.get("stargazers_count")),"forks":safe_int(repo.get("forks_count")),"watchers":safe_int(repo.get("subscribers_count")),"open_issues":safe_int(repo.get("open_issues_count")),"commits":commit_count,"releases":len(releases),"release_downloads":downloads,"contributors":contributor_count,"workflow_runs":len(runs),"workflow_success":sum(1 for x in runs if x.get("conclusion")=="success"),"workflow_failures":sum(1 for x in runs if x.get("conclusion") in ("failure","timed_out","action_required")),"workflow_seconds":sum(max(0,(datetime.fromisoformat(x["updated_at"].replace("Z","+00:00"))-datetime.fromisoformat(x["created_at"].replace("Z","+00:00"))).total_seconds()) for x in runs if x.get("updated_at") and x.get("created_at"))}
    target=private_totals if private else public_totals
    for k,v in values.items():target[k]+=v
    for name,bytes_count in lang.items():languages[name]=languages.get(name,0)+safe_int(bytes_count)
    if private:
        private_repo_count+=1
        for item in views:
            d=day(item["timestamp"]); row=private_daily.setdefault(d,dict(EMPTY))
            row["views"]+=safe_int(item.get("count"));row["unique_views"]+=safe_int(item.get("uniques"))
        for item in clones:
            d=day(item["timestamp"]); row=private_daily.setdefault(d,dict(EMPTY))
            row["clones"]+=safe_int(item.get("count"));row["unique_cloners"]+=safe_int(item.get("uniques"))
    else:
        row=by_name.setdefault(repo["name"],{"name":repo["name"],"url":repo["html_url"],"views":{},"clones":{},"history":{}})
        row.setdefault("views", {})
        row.setdefault("clones", {})
        row.setdefault("history", {})
        row["url"]=repo["html_url"]
        row["current"]=values|{"language_bytes":lang,"size_kb":safe_int(repo.get("size")),"default_branch":repo.get("default_branch"),"archived":bool(repo.get("archived")),"created_at":repo.get("created_at"),"updated_at":repo.get("updated_at")}
        row["history"][date]=values
        for item in views:
            d=day(item["timestamp"]);row["views"][d]={"count":safe_int(item.get("count")),"uniques":safe_int(item.get("uniques"))}
        for item in clones:
            d=day(item["timestamp"]);row["clones"][d]={"count":safe_int(item.get("count")),"uniques":safe_int(item.get("uniques"))}
    print(f"Collected {full}")
for r in by_name.values():
    r["views"]={d:v for d,v in r.get("views",{}).items() if d>=(today-timedelta(days=400)).isoformat()}
    r["clones"]={d:v for d,v in r.get("clones",{}).items() if d>=(today-timedelta(days=400)).isoformat()}
    r["history"]={d:v for d,v in r.get("history",{}).items() if d>=(today-timedelta(days=400)).isoformat()}
history[date]={"public":public_totals,"private":private_totals,"languages":languages,"repositories":len([r for r in repos if r.get("owner",{}).get("login","").lower()==OWNER.lower()])}
cutoff=(today-timedelta(days=400)).isoformat()
history={d:v for d,v in history.items() if d>=cutoff}
private_daily={d:v for d,v in private_daily.items() if d>=cutoff}
result={"owner":OWNER,"updated_at":datetime.now(timezone.utc).isoformat(),"repositories":sorted(by_name.values(),key=lambda x:x["name"].lower()),"private_repo_count":private_repo_count,"private_aggregate":private_daily,"metrics_history":history,"current":{"public":public_totals,"private":private_totals,"languages":languages}}
path.parent.mkdir(exist_ok=True)
path.write_text(json.dumps(result,indent=2)+"\n")
print(f"Saved analytics for {len(by_name)} public repos and {private_repo_count} private repos.")
