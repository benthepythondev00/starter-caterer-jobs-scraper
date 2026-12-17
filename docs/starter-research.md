# Caterer Jobs Scraper starter: research and verification notes

Checked on 2026-12-17 against the live Apify API, the live Actor build, the Actor source, public Caterer.com pages, the live Actor run log and Apify Store listings.

## Product facts

- Actor: `benthepythondev/caterer-jobs-scraper` (id `IrQYZoSv7qo0UTu2E`), page https://apify.com/benthepythondev/caterer-jobs-scraper
- Live title: "Caterer Jobs Scraper - UK Hospitality Hiring"
- Actor stats from the live API on 2026-12-17 at first check: 159 total runs, 5 total users, 1 user in the last 30 days, 0 ratings, 0 reviews, 0 bookmarks. The public run stats for the last 30 days before this job's run showed 2 total public runs: 1 ABORTED and 1 TIMED-OUT, 0 SUCCEEDED, which matches the Store markdown line "0.0% runs succeeded". This job's live verification run on the latest build returned 3 rows and SUCCEEDED.
- Default run options: build `latest`, timeout 300 seconds, memory 512 MB.
- Latest tagged build is `1.0.2` (`yfbHl5ddEkzLH3yM6`), finished 2026-08-06T17:35:52.650Z, SUCCEEDED. A beta build `1.0.4` (`fzLBjAYGY3aehvoOs`) finished 2026-11-25T01:07:25.221Z and SUCCEEDED; an earlier beta run `FwhX9zsGTa8XIBG7u` TIMED-OUT on 2026-11-25.
- Input schema: `searchUrls` (array of up to 10 Caterer.com search URLs; default and prefill `["https://www.caterer.com/jobs/chef/in-london"]`), `keyword`, `location`, `domain` (default and prefill `www.caterer.com`), `useResidentialProxy` (default and prefill true), `proxyCountry` (default and prefill `GB`) and `maxResults` (integer 1 to 2000, default 50, prefill 25); `required` is empty.
- Output: one row per Caterer.com search card with `job_id`, `title`, `company`, `location`, `url`, `posted`, `work_from_home`, `salary`, `company_logo` and `search`.
- Live sample run used for example rows: run `Dxr0MrGoq0U58RNgf`, dataset `LZrQUcXikdBYuZeiZ`, started 2026-12-17T09:29:34.375Z, finished 2026-12-17T09:29:39.348Z, build `yfbHl5ddEkzLH3yM6` (`1.0.2`), SUCCEEDED, 3 rows for `{"searchUrls":["https://www.caterer.com/jobs/chef/in-london"],"maxResults":3}` with `memory=512`; charged events were 1 `apify-actor-start` and 3 `apify-default-dataset-item`.
- Store markdown twin on 2026-12-17 reports "from $2.40 / 1,000 results" and "Stats: 5 total users, 1 monthly users, 0.0% runs succeeded, 0 bookmarks".

### Live pricing (pay per event, per plan)

| Event | Free | Bronze | Silver | Gold | Platinum | Diamond |
| --- | --- | --- | --- | --- | --- | --- |
| `apify-actor-start` | $0.00005 | $0.000045 | $0.0000425 | $0.00004 | $0.00004 | $0.00004 |
| `apify-default-dataset-item` | $0.003 | $0.0027 | $0.00255 | $0.0024 | $0.0024 | $0.0024 |

The Free plan price is $3.00 per 1,000 results. The Store page offer "from $2.40 / 1,000 results" is the Gold plan rate, and Platinum and Diamond stay at $0.0024 per result. The pricing started on 2026-11-04. The start event is charged once per GB of memory with a minimum of one event, so `memory=512` charges one start event.

## Source behavior verified from caterer-jobs-scraper/apify-actor/src/main.py

- Reads `searchUrls` (a string is wrapped into a one-item list, empty strings dropped, first 10 URLs used), `keyword`, `location`, `domain`, `useResidentialProxy`, `proxyCountry` and `maxResults`.
- If `keyword` is truthy it builds `https://<domain>/jobs/<keyword-with-hyphens>` plus `/in-<location-with-hyphens>` when `location` is non-empty, and appends that URL after the supplied `searchUrls`. When both `searchUrls` and `keyword` are blank it uses `https://www.caterer.com/jobs/chef/in-london`.
- Clamps `maxResults` to 1 to 2000, defaulting to 50 when blank. `maxResults` is a per-search cap: the loop resets the saved count for each search URL and follows up to 30 pages (`page` query parameter) for each one.
- Requests each search page with httpx and a desktop Chrome User-Agent, `Accept-Language: en-GB,en;q=0.9,de;q=0.8`, a 45 second request timeout, redirects followed and up to 3 attempts with 2 and 4 second linear backoff on HTTP errors, missing job cards or request exceptions.
- When `useResidentialProxy` is true (the default), creates an Apify proxy configuration with `groups=["RESIDENTIAL"]` and `country_code=proxyCountry` (default `GB`) and passes a new proxy URL per page request. When false, requests go direct without a proxy.
- Drops `style`, `script` and `noscript` nodes, then reads `data-at="job-item"` cards: `job-item-title` text and href, `job-item-company-name`, `job-item-location`, `job-item-timeago`, presence of `job-item-work-from-home`, salary from `job-item-salary`, `job-item-salary-label` or `job-item-salary-info`, and the first non-data company logo `src` or `data-src`.
- Parses `job_id` from the URL with regexes for `job<digits>`, `--<digits>-` or `/<digits>`; resolves relative hrefs against the search URL hostname; deduplicates across all searches on `job_id` (falling back to `url`).
- Adds `search` equal to the unpaged base search URL for each row.
- If the whole run saves zero rows, the Actor wraps its run and pushes one sentinel row `{"status": "no_results", "message": "The run finished and found no results for this input."}` before finishing SUCCEEDED. The starter filters that sentinel row out of job rows.
- Does not fetch detail pages and does not return full descriptions, expiry dates, apply URLs, structured salary bands, latitude or longitude, emails, phone numbers or company profile fields. Uses no browser, no Caterer.com login and no cross-run state.

## Observed fields on the live sample run

- Row 1: job_id `108466252`, title `Chef`, company `Elior`, location `South West London (SW12), SW12 8NB`, posted `2 days ago`, salary null, logo null, search `https://www.caterer.com/jobs/chef/in-london`. Starter derives `postcode` `SW12 8NB`, `postcode_district` `SW12`, `posted_age_days` 2, job URL host `www.caterer.com`.
- Row 2: job_id `108318669`, title `Chef`, company `Accent Catering Services Ltd`, location `North West London (NW11)`, posted `1 month ago`, salary `£15 per hour`, logo null. Starter derives `salary_min` 15, `salary_max` 15, `salary_period` `hour`, `salary_is_range` false, `posted_age_days` 30, postcode null because only the outward code `NW11` is shown.
- Row 3: job_id `108430574`, title `Chef`, company `Compass Group`, location `South East London (SE1), SE1 7FX`, posted `1 week ago`, salary `£17.37 HOURLY`, logo null. Starter derives `postcode` `SE1 7FX`, `postcode_district` `SE1`, `salary_min` 17.37, `salary_max` 17.37, `salary_period` `hour`, `posted_age_days` 7.
- All three rows had `work_from_home: false` and `search: "https://www.caterer.com/jobs/chef/in-london"`. Two of three rows listed salary text; none listed a company logo.

## Live upstream probes (2026-12-17)

- `https://apify.com/benthepythondev/caterer-jobs-scraper`, its `.md` twin and `/api/openapi` endpoint answered HTTP 200; `https://apify.com/benthepythondev` answered HTTP 200.
- `https://www.caterer.com/robots.txt` (last updated 2026-08-06, 5,025 bytes as text), `https://www.caterer.com/terms-and-conditions` (effective 2026-11-20, redirects to `/about/terms-and-conditions`) and `https://www.caterer.com/privacy-policy` (effective 2026-11-20, redirects to `/about/privacy-policy`) answered HTTP 200 through the `r.jina.ai` text proxy. Direct requests from this VPS to `www.caterer.com` timed out or reset HTTP/2, which is why the Actor ships a Residential GB fallback.
- `https://www.caterer.com/jobs/chef/in-london` answered HTTP 200 through the same text proxy.
- `https://docs.apify.com/actors/monetize/pay-per-event` and `https://docs.apify.com/api/v2` answered HTTP 200; `https://console.apify.com/settings/integrations` answered HTTP 200.
- Related Actors that answered HTTP 200 and are linked in the README: `reed-jobs-scraper`, `totaljobs-scraper`, `nofluffjobs-scraper`, `stepstone-scraper`, `hiring-cafe-scraper`, `icims-jobs-scraper` and `yc-jobs-scraper`. `https://apify.com/benthepythondev/nhs-jobs-scraper` and `https://apify.com/benthepythondev/bayt-jobs-scraper` answered HTTP 404 on 2026-12-17, so they are not linked.

## Adjacent and competing Store listings (Apify Store API, 2026-12-17)

The Store search for `caterer` returned 25 listings on the first page. Most are direct Caterer.com scrapers with very small adoption, while StepStone Group multi-portal actors draw more users. Our Actor had 1 monthly user, 5 total users and 0 ratings; the starter's job is to make the first successful run easy, not to claim existing traffic.

| Actor | Monthly users | Total users / runs | Rating | Price | Notes |
| --- | --- | --- | --- | --- | --- |
| [Caterer Job Scraper (shahidirfan)](https://apify.com/shahidirfan/caterer-job-scraper) | 4 | 17 / 402 | 5.00 from 1 rating | Free to use, pay per Apify platform usage | States UK residential proxies are strictly required; returns job title, employer, location, salary, dates, description |
| [Caterer Scraper - UK Hospitality Jobs & Companies (studio-amba)](https://apify.com/studio-amba/caterer-scraper) | 1 | 2 / 200 | 0 ratings | from $2.00 / 1,000 results ($0.005 start + $0.002 result) | Keyword and location input; includes postcode, description snippet, expiry date |
| [Caterer.com UK Hospitality Jobs Scraper (memo23)](https://apify.com/memo23/caterer-scraper) | 1 | 26 / 317 | 0 ratings | from $0.72 / 1,000 results ($0.001 start + $0.0009 result on Free; additional-data $0.001, contact-email $0.05) | 5,900+ jobs, JSON-LD fields, structured salary band, lat/lng, applyUrl, optional email enrichment |
| [Caterer UK Scraper (abotapi)](https://apify.com/abotapi/caterer-com-scraper) | 0 | 1 / 247 | 0 ratings | from $1.70 / 1,000 job results ($0.01 start + $0.002 result + $0.0008 detail enrichment) | 35+ fields, parsed salary min/max/period, optional detail pass |
| [StepStone Group Job Scraper - 18 Portals (blackfalcondata)](https://apify.com/blackfalcondata/stepstone-jobs-feed) | 40 | 229 / 7,959 | 5.00 from 1 rating | from $3.00 / 1,000 results ($0.00005 start + $0.003 result) | Covers 18 StepStone portals including caterer.com; salary, skills, full descriptions, emails and phones |
| [StepStone Scraper - StepStone, Totaljobs & +13 API (memo23)](https://apify.com/memo23/stepstone-group-scraper) | 14 | 57 / 2,173 | 5.00 from 1 rating | from $1.20 / 1,000 jobs ($0.005 start + $0.0015 result on Free) | 15 StepStone boards including Caterer; unified JSON/CSV |
| [Caterer Jobs Scraper (this Actor)](https://apify.com/benthepythondev/caterer-jobs-scraper) | 1 | 5 / 160 after verification | 0 ratings | from $2.40 / 1,000 results ($0.00005 start + $0.003 result on Free) | Search-card fields from Caterer.com with Residential GB fallback; zero-dependency Python and Node.js CLI starter adds salary/date/postcode parsing and cost caps |

The category is price-sensitive: cheap Caterer-specific actors start at $0.72 to $2.00 per 1,000 results, and the multi-portal StepStone actors with real adoption sit at $1.20 to $3.00 per 1,000. Our Actor is priced in line with single-source scrapers on Gold ($2.40 per 1,000) and above the discounters on Free ($3.00 per 1,000), while the starter gives buyers a one-command run with a worst-case charge cap instead of a blank API call.

## Customer voice and market context

- Review by `chartreuse_swiftness` (4 stars, 2026-08-31) on Indeed Jobs Scraper (valig): "good scraper, very fast. lacks any pagination so results are hardcapped at 1000" at https://apify.com/valig/indeed-jobs-scraper/reviews (text review JSON at https://apify.com/api/actor-text-reviews?actorId=TrtlecxAsNRbKl1na). Buyers value speed but hit hard caps on how many rows a run can return.
- Review by `cbuchert` (1 star, 2026-07-09) on Indeed jobs scraper [PPR] (borderline): "This API returns duplicate entries and you pay by the entry. I de-dupe 4x-5x of all responses. That's a pretty crappy way to quietly 5x your cost. No thanks." at https://apify.com/borderline/indeed-scraper/reviews (text review JSON at https://apify.com/api/actor-text-reviews?actorId=MXLpngmVpE8WTESQr). Cost surprises and duplicates are the loudest complaints in job scrapers; the starter adds a positive duplicate key and makes per-run cost math explicit.
- Review by a buyer (5 stars) on UK Jobs Board Scraper (doggo): "works and gives a solid number of jobs" at https://apify.com/doggo/uk-jobs-board-scraper/reviews (text review JSON at https://apify.com/api/actor-text-reviews?actorId=SdlcUciRgXdRUxNBA). A simple working UK jobs feed is valued.
- Review by `westrock-development` (5 stars, 2026-04-28) on StepStone Scraper (memo23): "best actor for api and dev is great" at https://apify.com/memo23/stepstone-search-cheerio-ppr/reviews (text review JSON at https://apify.com/api/actor-text-reviews?actorId=pIVhuvHZkW2Llfjrr). API-first usability is a stated reason buyers like a jobs actor.
- No written reviews exist on this Actor or the direct Caterer.com competitors on 2026-12-17; ratings counts above come from the Store API. Apify buyer preferences recorded in the engine playbook: buyers value clean data, per-run spending caps and easy API or n8n use, and dislike costs that climb at scale and runs without a cost estimate (https://www.trustpilot.com/review/apify.com?page=3 was cited in the playbook; a direct probe from this host answered HTTP 403 on 2026-12-17). Exact category revenue and conversion rates are not public, so this research makes no revenue claim.

## Data rights and attribution

- [Caterer.com robots.txt](https://www.caterer.com/robots.txt) (last updated August 6, 2026) allows `/job/`, `/jobs/`, `/jobs-at/`, `/advice/`, `/salary-checker/` and `/recruiters/` paths with query restrictions, blocks some named bots and blocks several query patterns. The Actor requests plain search-result pages without those blocked marketing parameters.
- [Caterer.com Terms and Conditions](https://www.caterer.com/terms-and-conditions) (effective November 20, 2026) are operated by The Stepstone Group UK Limited (company 04269861). Clause 1.1 of the Jobseeker Terms says the site information and services are for individuals looking for employment opportunities and career information, and that users may not otherwise copy, display, transmit or distribute any material from the site; clause 6.2.11 prohibits automated tools for account holders. The Actor does not create or log into a Caterer.com account; it reads public search pages.
- [Caterer.com Privacy Policy](https://www.caterer.com/privacy-policy) is effective November 20, 2026 and is operated by The Stepstone Group UK Ltd.
- The starter tells users to preserve `search`, `job_id`, `url` and observation time, not to use rows for spam or unsolicited outreach, and to check current Caterer.com and StepStone Group terms before redistributing listings.
- This is an independent MIT-licensed starter, not an official Caterer.com, StepStone Group or Apify product.

## Why a starter for this Actor

- No public starter repository existed for this Actor: `gh api repos/benthepythondev00/starter-caterer-jobs-scraper` returned 404 on 2026-12-17, and no `starter-caterer-jobs-scraper` directory existed under `_marketing/ecosystem/`.
- The Actor had 1 monthly user and 159 total runs before this job while its Store page shows 0.0% public run success in the last 30 days baseline; this job's live run succeeded in 5 seconds with 3 rows. The gap is discovery, a clean first command and an honest cost ceiling rather than missing core fields.
- The default input returns 3 real London chef rows, and the schema accepts 10 search URLs plus an optional keyword and location search, so the starter validates URLs, deduplicates repeated URLs, clamps `maxResults` and computes the worst-case charge from the per-search row cap.
- The Actor returns 10 documented row fields and omits detail-page fields. The starter adds derived `job_key`, `job_url_host`, `search_keyword`, `search_location`, `posted_age_days`, `salary_min`, `salary_max`, `salary_period`, `salary_is_range`, `postcode`, `postcode_district`, `has_company_logo`, `logo_host` and run totals so joins, filtering, salary analysis and spreadsheet exports need less glue code.

## What the starter adds beyond the raw Actor

| Field | Rule |
| --- | --- |
| `job_key` | First non-empty string among `job_id` and `url`, else null |
| `job_url_host` | Lowercase hostname of an HTTP(S) `url`, else null |
| `search_keyword` | URL-decoded segment after `/jobs/` in `search`, else null |
| `search_location` | URL-decoded segment after `/in-` in `search`, else null |
| `posted_age_days` | Integer days from `posted`: today/just posted/today is 0, yesterday is 1, minutes or hours are 0, days times 1, weeks times 7, months times 30, years times 365, trailing `+` allowed; null when unparseable |
| `salary_min` | Lowest number preceded by a currency symbol (£, € or $) in `salary`, as an integer when whole; null when absent |
| `salary_max` | Highest number preceded by a currency symbol in `salary`, as an integer when whole; null when absent |
| `salary_period` | `hour` for per hour/hourly/an hour/hr, `year` for per annum/annum/annual/annually/per year/a year/yearly/pa, `month`, `week` or `day`; null when unstated or no amount was found |
| `salary_is_range` | True when at least two currency amounts were found and the lowest differs from the highest |
| `postcode` | Last full UK postcode matched in `location`, uppercased with a space before the three-character inward code, else null |
| `postcode_district` | Postcode without the inward code, else null |
| `has_company_logo` | True when `company_logo` is a non-empty string |
| `logo_host` | Lowercase HTTP(S) hostname of `company_logo`, else null |
| `records_returned` | Number of job rows in the run after filtering the no_results sentinel |
| `unique_job_ids` | Distinct non-empty `job_id` values in the run |
| `unique_companies` | Distinct non-empty `company` values in the run |
| `unique_locations` | Distinct non-empty `location` values in the run |
| `remote_count` | Rows with `work_from_home` equal to true |
| `salary_listed_count` | Rows with non-empty salary text |
| `salary_parsed_count` | Rows where `salary_min` was parsed |
| `company_logo_count` | Rows with a company logo URL |
| `posted_age_known_count` | Rows where `posted_age_days` was parsed |
| `search_count` | Distinct non-empty `search` values in the run |

The CLIs clamp `--max-results` to 1 to 2000, deduplicate repeated `--url` values, validate URLs as HTTP or HTTPS, collapse whitespace in text fields, compute the Free-plan worst-case `maxTotalChargeUsd` from the number of searches, `maxResults` and memory, support JSON and CSV output and print the exact request with `--dry-run` without reading `APIFY_TOKEN`.

## Verified commands

```bash
python3 -m unittest discover -s tests -p 'test_*.py'
python3 python/caterer_jobs_cli.py --url "https://www.caterer.com/jobs/chef/in-london" --max-results 20 --dry-run
node node/caterer_jobs_cli.mjs --url "https://www.caterer.com/jobs/chef/in-london" --max-results 20 --dry-run
```

## Sources

- https://apify.com/benthepythondev/caterer-jobs-scraper
- https://api.apify.com/v2/acts/IrQYZoSv7qo0UTu2E
- https://apify.com/benthepythondev/caterer-jobs-scraper.md
- https://apify.com/benthepythondev/caterer-jobs-scraper/api/openapi
- https://docs.apify.com/actors/monetize/pay-per-event
- https://docs.apify.com/api/v2
- https://console.apify.com/settings/integrations
- https://www.caterer.com/robots.txt
- https://www.caterer.com/terms-and-conditions
- https://www.caterer.com/privacy-policy
- https://www.caterer.com/jobs/chef/in-london
- https://apify.com/shahidirfan/caterer-job-scraper
- https://apify.com/memo23/caterer-scraper
- https://apify.com/abotapi/caterer-com-scraper
- https://apify.com/studio-amba/caterer-scraper
- https://apify.com/blackfalcondata/stepstone-jobs-feed
- https://apify.com/memo23/stepstone-group-scraper
- https://apify.com/valig/indeed-jobs-scraper/reviews
- https://apify.com/borderline/indeed-scraper/reviews
- https://apify.com/doggo/uk-jobs-board-scraper/reviews
- https://apify.com/memo23/stepstone-search-cheerio-ppr/reviews
