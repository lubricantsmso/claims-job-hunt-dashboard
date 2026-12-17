# Insurance Claims Job Hunt Dashboard (India · WFH first)

A free, single-page dashboard for insurance claims professionals (~5 years: claims handling, FNOL, quality audits, mentoring, reporting) looking for remote, hybrid or Mumbai roles.

**Live site:** https://lubricantsmso.github.io/claims-job-hunt-dashboard/

## What's inside
- **Live openings:** refreshed every day at 06:00 IST by a GitHub Action (`.github/workflows/refresh-jobs.yml` → `jobs.json`), filterable by WFH and by West/North region
- **Hand-picked openings:** curated claims roles with fit rating (snapshot of 17 Dec 2026)
- **Cities (WR & NR):** West and North region cities that hire claims roles, with typical employers and one-click searches
- **Search everywhere:** one-click searches on 14 job sites, pre-filtered for WFH/hybrid and the last 7 days
- **Target companies:** careers pages of 33 brokers, insurers, BPOs, TPAs and insurtechs
- **Courses:** certifications and skills that raise claims salaries, with a 90-day plan
- **Emails & drafts:** public HR email IDs and 5 email templates with placeholders
- **Tracker:** application tracker saved only in your browser

No data is collected; everything runs in the browser.

## Getting more Indian jobs in the daily refresh
Without keys, the refresh uses Himalayas and Remotive (remote jobs only). Add free API keys as repository secrets
(Settings → Secrets and variables → Actions → New repository secret) to include jobs from Indian cities:

| Secret | Get it free at |
|---|---|
| `ADZUNA_APP_ID`, `ADZUNA_APP_KEY` | https://developer.adzuna.com |
| `JOOBLE_KEY` | https://jooble.org/api/about |

Then Actions → "Refresh job openings" → Run workflow, or wait for the next morning.
