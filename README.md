# Caterer Jobs Scraper Starter: Python and Node.js CLI for UK Hospitality Hiring Data

Export UK hospitality job listings from Caterer.com with the [Caterer Jobs Scraper Apify Actor](https://apify.com/benthepythondev/caterer-jobs-scraper) in one terminal command. Each row returns `job_id`, `title`, `company`, `location`, `url`, `posted`, `work_from_home`, `salary`, `company_logo` and `search`, plus starter fields `job_key`, `job_url_host`, `search_keyword`, `search_location`, `posted_age_days`, `salary_min`, `salary_max`, `salary_period`, `salary_is_range`, `postcode`, `postcode_district`, `has_company_logo`, `logo_host` and run totals. Python 3.9+ and Node.js 18+ clients share the same flags and have no third-party dependencies. You need only a free Apify API token; Caterer.com and the Actor need no account, login or API key from you.

The default input is `{"searchUrls": ["https://www.caterer.com/jobs/chef/in-london"], "maxResults": 3}`. On December 17, 2026 live run `Dxr0MrGoq0U58RNgf` (dataset `LZrQUcXikdBYuZeiZ`, build `1.0.2`, `yfbHl5ddEkzLH3yM6`) returned three chef roles: Elior in South West London (SW12 8NB), Accent Catering Services Ltd in North West London (NW11, salary `£15 per hour`) and Compass Group in South East London (SE1 7FX, salary `£17.37 HOURLY`). The Actor fetches public Caterer.com search-result pages over HTTP or through its Apify Residential GB proxy fallback, parses server-rendered `data-at="job-item"` cards, follows up to 30 result pages per search URL and saves at most `maxResults` rows per search URL or keyword search. `maxResults` is per search, so two URLs with `maxResults: 3` can return up to 6 rows.

Last verified: December 17, 2026 against live Actor `IrQYZoSv7qo0UTu2E`, build `1.0.2`, run `Dxr0MrGoq0U58RNgf` (3 rows, charged events 1 `apify-actor-start` and 3 `apify-default-dataset-item`).

## Quick start

1. Create a free Apify account and copy an API token from [Apify Console - API and Integrations](https://console.apify.com/settings/integrations). The Free plan includes $5 of monthly platform usage.
2. Export the token in your shell:

```bash
export APIFY_TOKEN="apify_api_..."
```

3. Fetch 3 London chef jobs with Python or Node.js:

```bash
python3 python/caterer_jobs_cli.py
node node/caterer_jobs_cli.mjs
```

4. Fetch 10 restaurant manager jobs in Manchester and write JSON plus CSV:

```bash
python3 python/caterer_jobs_cli.py --keyword "restaurant manager" --location Manchester --max-results 10 --output jobs.json --csv jobs.csv
```

5. Preview the request and worst-case charge without calling Apify or reading a token:

```bash
node node/caterer_jobs_cli.mjs --url "https://www.caterer.com/jobs/chef/in-london" --max-results 20 --dry-run
```

Both commands print a JSON array of job rows. Add `--output jobs.json` to save the full rows or `--csv jobs.csv` to write a flat table for a spreadsheet, database or join.

### curl equivalent

```bash
curl -sS -X POST "https://api.apify.com/v2/acts/benthepythondev~caterer-jobs-scraper/run-sync-get-dataset-items?maxTotalChargeUsd=0.00905&memory=512" \
  -H "Authorization: Bearer $APIFY_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"searchUrls":["https://www.caterer.com/jobs/chef/in-london"],"maxResults":3}'
```

For `maxResults=20` on one search URL use `maxTotalChargeUsd=0.06005`. For `maxResults=2000` on one search URL use `maxTotalChargeUsd=6.00005`. For two search URLs with `maxResults=3` use `maxTotalChargeUsd=0.01805`.

## What is included

| File | Purpose |
| --- | --- |
| `python/caterer_jobs_cli.py` | Zero-dependency Python 3.9+ CLI for `run-sync-get-dataset-items`, with repeatable `--url`, `--keyword`, `--location`, dry-run preview, computed charge cap, JSON and CSV output |
| `node/caterer_jobs_cli.mjs` | Zero-dependency Node.js 18+ ESM CLI with the same flags, validation, charge cap, dry-run output and CSV output |
| `examples/sample-input.json` | Ready input for the default 3 London chef jobs |
| `examples/sample-output.json` | Three real rows from live Actor run `Dxr0MrGoq0U58RNgf` on December 17, 2026 (dataset `LZrQUcXikdBYuZeiZ`), plus starter derived fields |
| `tests/test_starter.py` | Offline unit tests for input cleaning, URL and max result clamping, cost caps, salary and postcode parsing, posted age parsing, derived fields, run totals, CSV output, sample contracts and both CLIs in dry-run mode |
| `docs/starter-research.md` | Live pricing, adjacent Caterer.com listings, source behavior, customer voice, data rights and verification notes |
| `schema/input-schema.json` | Input schema copied from the Actor package |
| `schema/dataset-schema.json` | Dataset view schema copied from the Actor package |
| `schema/output-schema.json` | Output schema copied from the Actor package |
| `schema/actor-snapshot.json` | Live Actor identity, per-plan pricing, default run options and sample run snapshot |
| `skills/caterer-jobs-scraper-starter/SKILL.md` | Agent Skill for coding assistants |
| `llms.txt` | Short machine-readable map for coding agents |

## CLI options

| Option | Python | Node.js | Description |
| --- | --- | --- | --- |
| Search URL | `--url URL` | `--url URL` | Caterer.com search-results URL. Repeat for up to 10 URLs. When omitted with no keyword, the default `https://www.caterer.com/jobs/chef/in-london` is used. |
| Keyword | `--keyword "chef"` | `--keyword "chef"` | Job title or keyword for an extra search. The Actor builds `https://<domain>/jobs/<keyword>/in-<location>` and appends it to any supplied `searchUrls`. |
| Location | `--location London` | `--location London` | Location combined with `--keyword`, for example `Manchester`. |
| Domain | `--domain www.caterer.com` | `--domain www.caterer.com` | Domain used for keyword searches. Default `www.caterer.com`. |
| Proxy | `--no-residential-proxy` | `--no-residential-proxy` | Disables the Actor's default Apify Residential GB proxy fallback. Leave the default on for reliable cloud runs. |
| Proxy country | `--proxy-country GB` | `--proxy-country GB` | Residential proxy country for the fallback, default `GB`. |
| Max results | `--max-results 3` | `--max-results 3` | Maximum rows per search URL or keyword search, 1 to 2000 (CLI default 3; schema default 50, prefill 25). |
| Spending cap | `--max-charge 0.02` | `--max-charge 0.02` | Sent as Apify `maxTotalChargeUsd`. Default: computed worst case from the number of searches, `maxResults` and memory. |
| Timeout | `--timeout 300` | `--timeout 300` | Apify run timeout in seconds. |
| Memory | `--memory 512` | `--memory 512` | Apify run memory in MB, 512 to 1024 (default 512, keeps `apify-actor-start` at one event). |
| Token | `--token ...` | `--token ...` | Apify token. Default: `APIFY_TOKEN` environment variable. |
| JSON file | `--output jobs.json` | `--output jobs.json` | Write full rows to a file. |
| CSV file | `--csv jobs.csv` | `--csv jobs.csv` | Write the flat job table. |
| Dry run | `--dry-run` | `--dry-run` | Print the exact request, input and charge cap without calling Apify. |

Examples:

```bash
# Preview the request and spending cap before running
python3 python/caterer_jobs_cli.py --dry-run

# Search by keyword and location, then write JSON plus CSV
node node/caterer_jobs_cli.mjs --keyword "sous chef" --location Birmingham --max-results 25 --output jobs.json --csv jobs.csv

# Scrape two filtered Caterer.com search URLs and cap the run at $0.02
python3 python/caterer_jobs_cli.py --url "https://www.caterer.com/jobs/chef/in-london" --url "https://www.caterer.com/jobs/bar-manager/in-manchester" --max-results 3 --max-charge 0.02

# Fetch the default three rows without the residential proxy fallback
node node/caterer_jobs_cli.mjs --no-residential-proxy
```

The starter clamps `--max-results` to 1 to 2000, deduplicates repeated `--url` values, validates search URLs as HTTP or HTTPS and collapses repeated whitespace in text fields. `--dry-run` never reads `APIFY_TOKEN`.

## Output and derived fields

Every row keeps the Actor fields:

| Field | Meaning |
| --- | --- |
| `job_id` | Numeric Caterer.com job identifier parsed from the listing URL, for example `108466252`; null when the URL has no numeric id. |
| `title` | Job title from the search card, for example `Chef`. |
| `company` | Hiring company, agency or venue group. |
| `location` | Location text as shown on the card, including postcode or area when shown. |
| `url` | Direct Caterer.com job listing URL. |
| `posted` | Relative posting age text from the card, for example `2 days ago` or `1 month ago`. |
| `work_from_home` | True when the card shows the work-from-home marker. |
| `salary` | Salary text when shown, for example `£15 per hour`; null when not shown. |
| `company_logo` | Company logo image URL when available; often null on search cards. |
| `search` | The search URL that produced the row, without page parameters. |

The starter preserves every Actor field and adds deterministic fields that make exports easier to validate, filter, join and load:

| Field | Meaning |
| --- | --- |
| `job_key` | Deduplication key: non-empty `job_id`, otherwise `url`, otherwise null. |
| `job_url_host` | Lowercase hostname of `url`, for example `www.caterer.com`; null when missing or not HTTP(S). |
| `search_keyword` | Slug after `/jobs/` in `search`, for example `chef`; null when absent. |
| `search_location` | Slug after `/in-` in `search`, for example `london`; null when absent. |
| `posted_age_days` | Approximate integer days parsed from `posted` (`2 days ago` is 2, `1 week ago` is 7, `1 month ago` is 30, `today` is 0); null when unparseable. |
| `salary_min` | Lowest numeric amount next to a currency symbol in `salary`, for example `15` for `£15 per hour`; null when no amount is shown. |
| `salary_max` | Highest numeric amount next to a currency symbol in `salary`, for example `17` in `From £13 to £17 per hour`; null when no amount is shown. |
| `salary_period` | Normalized period from `salary`: `hour`, `year`, `month`, `week` or `day`; null when unstated or unparseable. |
| `salary_is_range` | True when `salary_min` and `salary_max` come from at least two distinct amounts. |
| `postcode` | Full UK postcode extracted from `location`, for example `SW12 8NB`; null when the location shows only an outward code. |
| `postcode_district` | Postcode district without the inward code, for example `SW12`; null when no full postcode is present. |
| `has_company_logo` | True when `company_logo` is a non-empty string. |
| `logo_host` | Lowercase hostname of `company_logo` when HTTP(S), else null. |
| `records_returned` | Number of job rows returned in the run. |
| `unique_job_ids` | Distinct non-empty `job_id` values. |
| `unique_companies` | Distinct non-empty `company` strings. |
| `unique_locations` | Distinct non-empty `location` strings. |
| `remote_count` | Rows with `work_from_home` equal to true. |
| `salary_listed_count` | Rows with non-empty `salary` text. |
| `salary_parsed_count` | Rows where `salary_min` was parsed. |
| `company_logo_count` | Rows with a company logo URL. |
| `posted_age_known_count` | Rows where `posted_age_days` was parsed. |
| `search_count` | Distinct non-empty `search` values in the run. |

The starter preserves every Actor field and adds derived fields rather than rewriting them. In CSV files, booleans are written as `true` or `false`, nulls as empty cells and nested values as compact JSON.

## Behavior, coverage and limits

On each run the Actor reads `searchUrls` (the first 10 URLs are used), optional `keyword`, `location`, `domain`, `useResidentialProxy`, `proxyCountry` and `maxResults`. When `keyword` is present it builds `https://<domain>/jobs/<keyword>/in-<location>` (or without the location segment when blank) and adds that URL to the search list. When both `searchUrls` and `keyword` are blank it scrapes `https://www.caterer.com/jobs/chef/in-london`. For every search URL it requests the search page with a desktop browser User-Agent, follows redirects, retries a failed request up to three times with linear backoff of 2 and 4 seconds and times out after 45 seconds per request. It parses server-rendered `data-at="job-item"` cards with lxml after removing `style`, `script` and `noscript` nodes, follows additional result pages with the `page` parameter up to page 30 and stops at `maxResults` new rows per search URL. Duplicate listings across search URLs are skipped by `job_id` (or `url` when no id exists). Results stay in the order Caterer.com returns them rather than relevance or salary order.

`maxResults` is limited to 1 to 2000 per search (schema default 50, prefill 25, CLI default 3). A run with no matching cards still finishes SUCCEEDED and saves one sentinel row `{"status": "no_results", "message": "The run finished and found no results for this input."}`; the starter filters that sentinel out of job rows and prints zero records.

The Actor returns only search-card fields. It does not fetch job detail pages and does not return full job descriptions, expiry dates, employer emails, phone numbers, latitude or longitude, structured salary bands, apply URLs or company profile fields. The starter derives salary amounts and periods only from the salary text the Actor returns and never invents missing values. Caterer.com search cards sometimes omit salary, logo and full postcode, as the sample rows show. Caterer.com occasionally blocks or times out cloud datacenter IPs, so the Actor defaults to an Apify Residential GB proxy fallback; starting without that fallback with `--no-residential-proxy` can fail or return zero rows depending on the network.

## Cost formula

The Actor uses pay-per-event pricing with no monthly fee:

| Event | Free | Bronze | Silver | Gold | Platinum | Diamond |
| --- | --- | --- | --- | --- | --- | --- |
| `apify-actor-start` | $0.00005 | $0.000045 | $0.0000425 | $0.00004 | $0.00004 | $0.00004 |
| `apify-default-dataset-item` | $0.003 | $0.0027 | $0.00255 | $0.0024 | $0.0024 | $0.0024 |

The Free plan price is $3.00 per 1,000 results. The Store page lists "from $2.40 / 1,000 results", which is the Gold plan rate; Platinum and Diamond stay at $0.0024 per result. The start event is charged once per GB of memory with a minimum of one event. The starter requests `memory=512`, so the start event is charged once.

The starter sends `maxTotalChargeUsd` equal to `ceil(memory / 1024) * $0.00005 + searches * maxResults * $0.003` on the Free plan, where `searches` is the number of deduplicated `searchUrls` (capped at 10) plus one when `keyword` is given. Default input caps at `$0.00905`; `maxResults=20` caps at `$0.06005`; `maxResults=2000` caps at `$6.00005`; two search URLs with `maxResults=3` cap at `$0.01805`. The cap is a ceiling, not a fixed charge: Apify charges only for the rows the Actor actually saves. Use `--dry-run` to inspect the exact request and cap before running, and `--max-charge` to set your own lower ceiling.

## What the Actor does, and what it does not do

The Actor validates input, requests each Caterer.com search page, parses job cards, deduplicates listings and saves up to `maxResults` rows per search URL with provenance fields `search`. It uses no browser, no Caterer.com login, no cookies and no paid unblocker beyond the optional Apify Residential proxy fallback.

It does not submit applications, contact employers, scrape job detail pages, read recruiter accounts, bypass logins or improve listings, return structured salary or expiration data, follow external apply links or use relevance ranking. Caterer.com can change page markup, rate-limit requests or block datacenter IPs; if a request fails after retries the Actor logs a warning and moves on, so a run can return fewer rows than requested or zero rows. Check the run log when a run returns less than expected. If you need fields the Actor does not expose, request the Caterer.com search page yourself and respect the site terms below.

## Data rights and attribution

Caterer.com is owned and operated by The Stepstone Group UK Limited. On December 17, 2026 its [robots.txt](https://www.caterer.com/robots.txt) (last updated August 6, 2026) allowed `/jobs/` and `/job/` paths with specific query-parameter restrictions and blocked some named bots, and its [Terms and Conditions](https://www.caterer.com/terms-and-conditions) (effective November 20, 2026) stated in the Jobseeker Terms clause 1.1 that the site information and services are provided for individuals looking for employment opportunities and career information and that users may not otherwise copy, display, transmit or distribute material from the site; clause 6.2.11 also prohibits automated tools for account holders. Its [Privacy Policy](https://www.caterer.com/privacy-policy) is effective November 20, 2026.

The Actor reads public Caterer.com search-result pages without signing in or bypassing access controls. Job listings contain company names, locations and salary text rather than applicant personal data; do not use the output for spam, unsolicited outreach or anything that breaks privacy, employment, anti-spam or platform rules. Preserve `search`, `job_id`, `url` and the observation time when reusing rows, and check current Caterer.com and StepStone Group terms before redistributing job data. This starter is an independent MIT-licensed project and is not affiliated with or endorsed by Caterer.com, StepStone Group or Apify.

## Who is this for?

Hospitality recruiters and staffing agencies monitoring open roles in London and other UK regions; suppliers and B2B teams using active hiring as a buying-intent signal; job-market researchers exporting salary text and company counts to CSV; and developers who want a working Apify run-sync example with a computed charge cap instead of writing an API client by hand.

## FAQ

### What is the Caterer Jobs Scraper API?

It is an Apify Actor that returns Caterer.com hospitality job listings as normalized JSON. Each row contains `job_id`, `title`, `company`, `location`, `url`, `posted`, `work_from_home`, `salary`, `company_logo` and `search`. You call it with a free Apify API token, and Caterer.com needs no account or API key from you.

### What does the default input return?

The default input `{"searchUrls": ["https://www.caterer.com/jobs/chef/in-london"], "maxResults": 3}` returns up to three London chef listings from the first result pages. On December 17, 2026 run `Dxr0MrGoq0U58RNgf` returned Chef at Elior (SW12 8NB), Chef at Accent Catering Services Ltd (£15 per hour, NW11) and Chef at Compass Group (£17.37 HOURLY, SE1 7FX). Listings and ordering change over time; save the run ID with your export.

### How does `maxResults` work with more than one search?

`maxResults` is a per-search limit. The Actor caps each search URL or keyword search at `maxResults` saved rows and deduplicates across searches. Two search URLs with `maxResults: 3` can return up to six rows, and the starter computes the worst-case cap from that total. The schema default is 50, the prefill is 25 and the CLI default is 3 for a cheap sample.

### How do I search by keyword and location?

Use `--keyword "chef" --location London` in either CLI, or send `{"keyword": "chef", "location": "London", "maxResults": 3}` as the input. The Actor builds the same `/jobs/chef/in-london` search URL it uses on the website. If you also supply `--url`, the Actor scrapes those URLs and appends the keyword search as an additional search.

### Does the Actor return full job descriptions or apply URLs?

Not in build `1.0.2`. Each row comes from a search-result card and exposes 10 fields. Full descriptions, expiry dates, employer emails, phone numbers, structured salary bands, coordinates and apply URLs are not part of the output. The starter derives numeric salary hints, postcode and posted age only from the card text the Actor returns.

### Does the Actor need a Caterer.com account or a browser?

No. The Actor requests public search pages over HTTP and parses server-rendered cards. It uses no browser automation, no Caterer.com login and no cookies. You need only a free Apify token.

### Why is there a residential proxy option?

Caterer.com intermittently blocks or times out cloud datacenter IP addresses. The Actor therefore defaults `useResidentialProxy` to true with `proxyCountry` set to `GB` and creates an Apify Residential proxy configuration for requests. The starter leaves that fallback enabled by default and exposes `--no-residential-proxy` for local testing where direct access works.

### How much does a run cost?

On the Apify Free plan, `$0.00005` for the Actor Start event plus `$0.003` per saved result ($3.00 per 1,000 results). With `memory=512`, the start event is charged once. Default input caps at `$0.00905`; `maxResults=20` caps at `$0.06005`; `maxResults=2000` caps at `$6.00005`. The Store page shows "from $2.40 / 1,000 results" on the Gold plan. Apify charges only for rows actually saved, and `--dry-run` previews the request and cap before any run.

### Can I export the rows to CSV?

Yes. Add `--csv jobs.csv` to either CLI. The CSV columns are `job_id, title, company, location, url, posted, work_from_home, salary, company_logo, search, job_key, job_url_host, search_keyword, search_location, posted_age_days, salary_min, salary_max, salary_period, salary_is_range, postcode, postcode_district, has_company_logo, logo_host, records_returned, unique_job_ids, unique_companies, unique_locations, remote_count, salary_listed_count, salary_parsed_count, company_logo_count, posted_age_known_count, search_count`.

### What happens when no jobs match or Caterer.com times out?

A search with no matching cards still finishes SUCCEEDED and saves one sentinel row `{"status": "no_results", "message": "The run finished and found no results for this input."}`. The starter filters that sentinel row out and returns zero jobs. If Caterer.com fails after the Actor's three retry attempts, the Actor logs a warning and can return fewer rows than requested or zero rows, so inspect the run log before treating an empty result as a true zero-match search.

### Can I schedule it or run it from a workflow?

Yes. Save an Apify Task with your `searchUrls`, `keyword`, `location` and `maxResults`, schedule it in Apify, or call the documented Apify API endpoint from your own service, cron job, n8n, Make or Zapier. Both scripts have no third-party dependencies and exit non-zero on input or API errors. Keep each run's dataset ID and run ID if you need a historical trail.

### Is this an official product of Caterer.com or Apify?

No. This is an independent MIT-licensed starter and an independent Apify Actor that reads public Caterer.com search pages. It is not affiliated with or endorsed by Caterer.com, The Stepstone Group UK Limited or Apify. Follow Caterer.com and StepStone Group terms and applicable law when reusing listings.

## Attribution and data source

- Apify Actor: [Caterer Jobs Scraper - UK Hospitality Hiring](https://apify.com/benthepythondev/caterer-jobs-scraper)
- Upstream source: [Caterer.com jobs search](https://www.caterer.com/jobs/chef/in-london)
- Upstream robots: [caterer.com/robots.txt](https://www.caterer.com/robots.txt)
- Upstream terms: [Caterer.com Terms and Conditions](https://www.caterer.com/terms-and-conditions)
- Upstream privacy: [Caterer.com Privacy Policy](https://www.caterer.com/privacy-policy)
- Independent MIT-licensed starter, not an official Caterer.com, StepStone Group or Apify product.

## Related links

- [Caterer Jobs Scraper on Apify Store](https://apify.com/benthepythondev/caterer-jobs-scraper)
- [Actor markdown twin](https://apify.com/benthepythondev/caterer-jobs-scraper.md)
- [Actor OpenAPI definition](https://apify.com/benthepythondev/caterer-jobs-scraper/api/openapi)
- [Apify API token and integrations](https://console.apify.com/settings/integrations)
- [Apify run-sync-get-dataset-items API](https://docs.apify.com/api/v2#/reference/actors/run-collection/run-sync-get-dataset-items)
- [Apify pay-per-event pricing](https://docs.apify.com/actors/monetize/pay-per-event)
- [Other Apify Actors by benthepythondev](https://apify.com/benthepythondev)
- [Reed Jobs Scraper](https://apify.com/benthepythondev/reed-jobs-scraper)
- [Totaljobs Scraper](https://apify.com/benthepythondev/totaljobs-scraper)
- [No Fluff Jobs Scraper](https://apify.com/benthepythondev/nofluffjobs-scraper)
- [StepStone Scraper](https://apify.com/benthepythondev/stepstone-scraper)
- [HiringCafe Scraper](https://apify.com/benthepythondev/hiring-cafe-scraper)
- [iCIMS Jobs Scraper](https://apify.com/benthepythondev/icims-jobs-scraper)
- [YC Jobs Scraper](https://apify.com/benthepythondev/yc-jobs-scraper)

## Development

```bash
python3 -m unittest discover -s tests -p 'test_*.py'
```

The tests call no external API. Live checks use `APIFY_TOKEN`, and `--dry-run` never reads it. MIT licensed.
