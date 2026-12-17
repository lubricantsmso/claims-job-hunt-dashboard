#!/usr/bin/env python3
"""Fetch fresh insurance-claims job openings and write jobs.json.

Run daily by .github/workflows/refresh-jobs.yml. Uses only sources with
official public APIs:
  * Himalayas  - free, no key (remote jobs open to India / worldwide)
  * Remotive   - free, no key (remote jobs)
  * Adzuna     - India job index; free key, set repo secrets ADZUNA_APP_ID + ADZUNA_APP_KEY
  * Jooble     - India job index; free key, set repo secret JOOBLE_KEY
Sources without a key are skipped, so the script always runs.
"""
import json, os, re, sys, time, html
import urllib.request, urllib.parse
from datetime import datetime, timezone, timedelta

UA = "claims-job-hunt-dashboard/1.0 (+https://github.com/lubricantsmso/claims-job-hunt-dashboard)"
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "jobs.json")
MAX_AGE_DAYS = 30

QUERIES = ["claims specialist", "claims analyst", "claims executive", "claims processor",
           "claims adjudication", "claims quality", "claims auditor", "insurance claims",
           "insurance operations", "claims associate"]
RELEVANT = re.compile(r"claim|adjudicat|insurance (operations|ops|quality|service)|fnol|loss adjust|policy servic", re.I)
EXCLUDE = re.compile(r"developer|engineer|software|architect|guidewire|sales|vp,|vice president|director|nurse|physician|attorney|lawyer|data scientist", re.I)
REMOTE = re.compile(r"remote|work from home|wfh|work-from-home|home based|telecommut", re.I)
HYBRID = re.compile(r"hybrid", re.I)


def get(url, data=None, headers=None, timeout=30):
    h = {"User-Agent": UA, "Accept": "application/json"}
    h.update(headers or {})
    req = urllib.request.Request(url, data=data, headers=h)
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read().decode("utf-8"))


def clean(t):
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", t or ""))).strip()


def mode_of(*texts):
    t = " ".join(x or "" for x in texts)
    return "Remote" if REMOTE.search(t) else "Hybrid" if HYBRID.search(t) else "Office"


def keep(title):
    return bool(RELEVANT.search(title)) and not EXCLUDE.search(title)


def himalayas():
    jobs = []
    for q in ["claims", "claims insurance", "insurance operations", "claims adjudication"]:
        url = "https://himalayas.app/jobs/api/search?" + urllib.parse.urlencode({"q": q, "country": "India"})
        for j in get(url).get("jobs", []):
            locs = j.get("locationRestrictions") or []
            if locs and "India" not in locs:
                continue
            if not keep(j.get("title", "")):
                continue
            jobs.append(dict(title=j["title"], company=j.get("companyName", ""),
                             location="Remote – " + (", ".join(locs) if locs else "Worldwide"),
                             mode="Remote", posted=datetime.fromtimestamp(j.get("pubDate", 0), timezone.utc).date().isoformat(),
                             url=j.get("applicationLink") or j.get("guid", ""), source="Himalayas"))
        time.sleep(1)
    return jobs


def remotive():
    jobs = []
    d = get("https://remotive.com/api/remote-jobs?" + urllib.parse.urlencode({"search": "claims"}))
    for j in d.get("jobs", []):
        loc = j.get("candidate_required_location", "")
        if not re.search(r"worldwide|india|asia|apac|anywhere", loc, re.I) or not keep(j["title"]):
            continue
        jobs.append(dict(title=j["title"], company=j["company_name"], location="Remote – " + loc, mode="Remote",
                         posted=j["publication_date"][:10], url=j["url"], source="Remotive"))
    return jobs


def adzuna():
    aid, akey = os.getenv("ADZUNA_APP_ID"), os.getenv("ADZUNA_APP_KEY")
    if not (aid and akey):
        print("Adzuna: no key, skipped")
        return []
    jobs = []
    for q in QUERIES:
        p = {"app_id": aid, "app_key": akey, "what": q, "results_per_page": 50, "max_days_old": 14,
             "content-type": "application/json"}
        try:
            d = get("https://api.adzuna.com/v1/api/jobs/in/search/1?" + urllib.parse.urlencode(p))
        except Exception as e:
            print("Adzuna", q, e); continue
        for j in d.get("results", []):
            title = clean(j.get("title"))
            if not keep(title):
                continue
            desc = clean(j.get("description"))
            jobs.append(dict(title=title, company=(j.get("company") or {}).get("display_name", ""),
                             location=(j.get("location") or {}).get("display_name", "India"),
                             mode=mode_of(title, desc, (j.get("location") or {}).get("display_name")),
                             posted=(j.get("created") or "")[:10], url=j.get("redirect_url", ""), source="Adzuna",
                             salary=_sal(j.get("salary_min"), j.get("salary_max"))))
        time.sleep(1)
    return jobs


def _sal(lo, hi):
    if not lo and not hi:
        return ""
    f = lambda v: f"₹{v/1e5:.1f}L"
    return f"{f(lo)}–{f(hi)}" if lo and hi and lo != hi else f(lo or hi)


def jooble():
    key = os.getenv("JOOBLE_KEY")
    if not key:
        print("Jooble: no key, skipped")
        return []
    jobs = []
    for q in QUERIES:
        for loc in ["Mumbai", "Work from home", "India"]:
            body = json.dumps({"keywords": q, "location": loc}).encode()
            try:
                d = get(f"https://in.jooble.org/api/{key}", data=body, headers={"Content-Type": "application/json"})
            except Exception as e:
                print("Jooble", q, loc, e); continue
            for j in d.get("jobs", []):
                title = clean(j.get("title"))
                if not keep(title):
                    continue
                snip = clean(j.get("snippet"))
                jobs.append(dict(title=title, company=j.get("company", ""), location=j.get("location", ""),
                                 mode=mode_of(title, snip, j.get("location"), j.get("type")),
                                 posted=(j.get("updated") or "")[:10], url=j.get("link", ""), source="Jooble",
                                 salary=j.get("salary", "")))
            time.sleep(1)
    return jobs


def main():
    all_jobs, counts = [], {}
    for name, fn in [("Himalayas", himalayas), ("Remotive", remotive), ("Adzuna", adzuna), ("Jooble", jooble)]:
        try:
            got = fn()
        except Exception as e:
            print(name, "failed:", e)
            got = []
        counts[name] = len(got)
        all_jobs += got
    cutoff = (datetime.now(timezone.utc) - timedelta(days=MAX_AGE_DAYS)).date().isoformat()
    seen, jobs = set(), []
    for j in sorted(all_jobs, key=lambda x: x.get("posted", ""), reverse=True):
        if j.get("posted") and j["posted"] < cutoff:
            continue
        k = (re.sub(r"\W+", "", j["title"].lower()), re.sub(r"\W+", "", j["company"].lower()))
        if k in seen or not j.get("url"):
            continue
        seen.add(k)
        jobs.append(j)
    order = {"Remote": 0, "Hybrid": 1, "Office": 2}
    jobs.sort(key=lambda j: j.get("posted", ""), reverse=True)
    jobs.sort(key=lambda j: order.get(j["mode"], 3))
    out = {"updated": datetime.now(timezone.utc).isoformat(timespec="minutes"), "counts": counts,
           "total": len(jobs), "jobs": jobs[:400]}
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=1)
    print("Wrote", len(jobs), "jobs", counts)


if __name__ == "__main__":
    sys.exit(main())
