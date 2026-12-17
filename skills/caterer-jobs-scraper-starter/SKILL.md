---
name: caterer-jobs-scraper-starter
description: Fetch UK hospitality job listings from Caterer.com with the Caterer Jobs Scraper Apify Actor. Returns JSON rows with job_id, title, company, location, url, posted, work_from_home, salary, company_logo, search plus derived job_key, job_url_host, search_keyword, search_location, posted_age_days, salary_min, salary_max, salary_period, salary_is_range, postcode, postcode_district, has_company_logo, logo_host and run totals. Use for UK hospitality hiring data, chef and restaurant job exports, salary text parsing, CSV reports and agent workflows in Python or Node.js. No Caterer.com login needed.
---

# Caterer Jobs Scraper Starter

## What this skill does

This skill runs the public [Caterer Jobs Scraper Apify Actor](https://apify.com/benthepythondev/caterer-jobs-scraper) and returns UK hospitality job listings from Caterer.com as structured JSON. Each row carries `job_id`, `title`, `company`, `location`, `url`, `posted`, `work_from_home`, `salary`, `company_logo` and `search` plus starter fields `job_key`, `job_url_host`, `search_keyword`, `search_location`, `posted_age_days`, `salary_min`, `salary_max`, `salary_period`, `salary_is_range`, `postcode`, `postcode_district`, `has_company_logo`, `logo_host`, `records_returned`, `unique_job_ids`, `unique_companies`, `unique_locations`, `remote_count`, `salary_listed_count`, `salary_parsed_count`, `company_logo_count`, `posted_age_known_count` and `search_count`. Only a free Apify token is needed.

Use it when a task asks for UK hospitality job listings, Caterer.com job data, chef or restaurant manager hiring feeds, employer lead lists, salary text summaries or a starter workflow around the Caterer Jobs Scraper Apify Actor. The Actor scrapes public Caterer.com search-result pages, parses server-rendered `data-at="job-item"` cards, follows up to 30 result pages per search and keeps at most `maxResults` rows per search URL or keyword search. It does not fetch job detail pages or return full descriptions, apply URLs, expiry dates, structured salary bands, employer emails, phone numbers or coordinates.

## Setup

1. Get an Apify API token from [Apify Console](https://console.apify.com/settings/integrations) and export it as `APIFY_TOKEN`.
2. Run the bundled starter from this repository:

```bash
python3 python/caterer_jobs_cli.py --url "https://www.caterer.com/jobs/chef/in-london" --max-results 3 --output jobs.json --csv jobs.csv
```

3. Or call the Actor directly:

```bash
curl -sS -X POST "https://api.apify.com/v2/acts/benthepythondev~caterer-jobs-scraper/run-sync-get-dataset-items?maxTotalChargeUsd=0.00905&memory=512" \
  -H "Authorization: Bearer $APIFY_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"searchUrls":["https://www.caterer.com/jobs/chef/in-london"],"maxResults":3}'
```

4. Or use the Node.js client with the same flags:

```bash
node node/caterer_jobs_cli.mjs --keyword "restaurant manager" --location Manchester --max-results 10 --output jobs.json --csv jobs.csv
```

## Inputs

| Field | Type | Notes |
| --- | --- | --- |
| `searchUrls` | array | Up to 10 Caterer.com search-result URLs. When omitted with no keyword, the Actor uses `https://www.caterer.com/jobs/chef/in-london`. Filter on Caterer.com first, then paste the resulting URL. |
| `keyword` | string | Job title or keyword for an extra search. The Actor builds `https://<domain>/jobs/<keyword>/in-<location>` and adds it to any `searchUrls`. |
| `location` | string | Optional location combined with `keyword`, for example `London` or `Manchester`. |
| `domain` | string | Caterer.com domain for keyword searches, default `www.caterer.com`. |
| `useResidentialProxy` | boolean | Default true. Enables the Apify Residential GB proxy fallback for reliable cloud runs. |
| `proxyCountry` | string | Default `GB`. Residential proxy country for the fallback. |
| `maxResults` | integer | Maximum rows per search URL or keyword search, 1 to 2000. Actor schema default is 50, prefill is 25, CLI default is 3. |

The CLI also accepts `--url` (repeatable), `--keyword`, `--location`, `--domain`, `--no-residential-proxy`, `--proxy-country`, `--max-results`, `--max-charge`, `--timeout`, `--memory` (512 to 1024), `--token`, `--output`, `--csv` and `--dry-run`.

## Output fields

| Field | Meaning |
| --- | --- |
| `job_id` | Numeric Caterer.com job identifier parsed from the listing URL, else null. |
| `title` | Job title from the search card. |
| `company` | Hiring company, agency or venue group. |
| `location` | Location text shown on the card, including postcode or area when present. |
| `url` | Direct Caterer.com job listing URL. |
| `posted` | Relative posting age text, for example `2 days ago`. |
| `work_from_home` | True when the card shows the work-from-home marker. |
| `salary` | Salary text when shown, for example `£15 per hour`, else null. |
| `company_logo` | Logo image URL when available, often null. |
| `search` | Search URL that produced the row, without page parameters. |
| `job_key` | Deduplication key: `job_id` when present, otherwise `url`. |
| `job_url_host` | Lowercase hostname of `url`, else null. |
| `search_keyword` | Slug after `/jobs/` in `search`, else null. |
| `search_location` | Slug after `/in-` in `search`, else null. |
| `posted_age_days` | Approximate integer days parsed from `posted` (`1 week ago` is 7, `1 month ago` is 30), else null. |
| `salary_min` | Lowest number next to a currency symbol in `salary`, else null. |
| `salary_max` | Highest number next to a currency symbol in `salary`, else null. |
| `salary_period` | `hour`, `year`, `month`, `week` or `day` when stated, else null. |
| `salary_is_range` | True when at least two distinct salary amounts were found. |
| `postcode` | Full UK postcode from `location`, else null. |
| `postcode_district` | Postcode district without inward code, else null. |
| `has_company_logo` | True when `company_logo` is non-empty. |
| `logo_host` | Lowercase hostname of `company_logo`, else null. |
| `records_returned` | Job rows returned in the run. |
| `unique_job_ids` | Distinct non-empty `job_id` values. |
| `unique_companies` | Distinct non-empty `company` values. |
| `unique_locations` | Distinct non-empty `location` values. |
| `remote_count` | Rows with `work_from_home` true. |
| `salary_listed_count` | Rows with non-empty `salary` text. |
| `salary_parsed_count` | Rows with parsed `salary_min`. |
| `company_logo_count` | Rows with a logo URL. |
| `posted_age_known_count` | Rows with parsed `posted_age_days`. |
| `search_count` | Distinct non-empty `search` values. |

## Cost rule

The Free Apify plan charges $0.003 per result ($3.00 per 1,000 results) plus a $0.00005 Actor Start event per GB of memory with a minimum of one event. Gold, Platinum and Diamond plans pay $0.0024 per result ($2.40 per 1,000 from the Store page) and $0.00004 per start event; Bronze pays $0.0027 and $0.000045 and Silver pays $0.00255 and $0.0000425. The starter computes `maxTotalChargeUsd` as `ceil(memory / 1024) * $0.00005 + searches * maxResults * $0.003`, sets `memory=512` so the start event is charged once, and prints the request with `--dry-run` before spending. Default input caps at `$0.00905`; `maxResults=20` caps at `$0.06005`; `maxResults=2000` caps at `$6.00005`; two search URLs with `maxResults=3` cap at `$0.01805`. Apify charges only for rows actually saved.

## Limits and data quirks

The Actor reads public Caterer.com search-result pages with direct HTTP requests and an Apify Residential GB proxy fallback, retries failed requests up to three times with linear backoff, and parses server-rendered `data-at="job-item"` cards. It follows up to 30 result pages per search URL and stops at `maxResults` new rows per search URL. Results are in Caterer.com order, not ranked by relevance or salary. `maxResults` is per search, so several search URLs multiply the row ceiling. Duplicate listings across searches are skipped on `job_id` or `url`. A zero-match run saves one `{"status": "no_results", "message": "The run finished and found no results for this input."}` sentinel row; the starter filters it out and returns zero jobs. If requests fail after retries, the Actor logs a warning and can return fewer rows or zero rows; inspect the run log before treating an empty result as a true zero-match search. The Actor output omits full descriptions, expiry dates, apply URLs, structured salary bands, coordinates, emails and phone numbers; the starter never invents them.

## Data rights

Caterer.com is operated by The Stepstone Group UK Limited. Its [robots.txt](https://www.caterer.com/robots.txt) (last updated 2026-08-06) allows `/jobs/` and `/job/` paths with query restrictions, and its [Terms and Conditions](https://www.caterer.com/terms-and-conditions) (effective 2026-11-20) restrict copying, displaying, transmitting or distributing site material beyond individual job seeking. Preserve `search`, `job_id`, `url` and the observation time when reusing rows, do not use the output for spam or unsolicited outreach, and check current Caterer.com and StepStone Group terms before redistributing listings. The Actor reads public search pages without signing in or bypassing access controls. This is an independent MIT-licensed starter, not an official Caterer.com, StepStone Group or Apify product.

## Files

- `python/caterer_jobs_cli.py` and `node/caterer_jobs_cli.mjs`: zero-dependency CLIs with `--url`, `--keyword`, `--location`, `--max-results`, `--dry-run`, `--output` and `--csv`
- `examples/sample-input.json` and `examples/sample-output.json`: real input and three rows from live run `Dxr0MrGoq0U58RNgf`
- `docs/starter-research.md`: live pricing, adjacent listings, source behavior and verification notes
- `schema/`: input, dataset, output and actor snapshot JSON
- `llms.txt`: compact repository map
