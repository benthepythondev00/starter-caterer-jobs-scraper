#!/usr/bin/env python3
"""Zero-dependency CLI starter for the Caterer Jobs Scraper Apify Actor.

Usage:
    export APIFY_TOKEN="apify_api_..."
    python3 python/caterer_jobs_cli.py
    python3 python/caterer_jobs_cli.py --url https://www.caterer.com/jobs/chef/in-london --max-results 10
    python3 python/caterer_jobs_cli.py --keyword "restaurant manager" --location Manchester --max-results 10
    python3 python/caterer_jobs_cli.py --output jobs.json --csv jobs.csv
    python3 python/caterer_jobs_cli.py --dry-run
"""

from __future__ import annotations

import argparse
import csv
import json
import math
import os
import re
import sys
from typing import Any, Dict, List, Optional
from urllib.error import HTTPError, URLError
from urllib.parse import unquote, urlencode, urlparse
from urllib.request import Request, urlopen

ACTOR_ID = "benthepythondev~caterer-jobs-scraper"
API_BASE = "https://api.apify.com/v2"
PRODUCT_URL = "https://apify.com/benthepythondev/caterer-jobs-scraper"
TOKEN_URL = "https://console.apify.com/settings/integrations"
DEFAULT_URL = "https://www.caterer.com/jobs/chef/in-london"
DEFAULT_DOMAIN = "www.caterer.com"
DEFAULT_PROXY_COUNTRY = "GB"
DEFAULT_MAX_RESULTS = 3
MAX_RESULTS_LIMIT = 2000
MAX_SEARCH_URLS = 10
START_EVENT_USD = 0.00005
RESULT_EVENT_USD = 0.003
DEFAULT_MEMORY_MB = 512
MIN_MEMORY_MB = 512
MAX_MEMORY_MB = 1024
CURRENCY_PATTERN = re.compile(r"(?:£|€|\$)\s?(\d[\d,]*(?:\.\d+)?)")
POSTCODE_PATTERN = re.compile(r"\b([A-Z]{1,2}\d[A-Z\d]?\s?\d[A-Z]{2})\b", re.IGNORECASE)
POSTED_AGE_PATTERN = re.compile(r"(\d+)\+?\s*(minute|hour|day|week|month|year)s?\s+ago", re.IGNORECASE)

ACTOR_FIELDS = [
    "job_id",
    "title",
    "company",
    "location",
    "url",
    "posted",
    "work_from_home",
    "salary",
    "company_logo",
    "search",
]

DERIVED_FIELDS = [
    "job_key",
    "job_url_host",
    "search_keyword",
    "search_location",
    "posted_age_days",
    "salary_min",
    "salary_max",
    "salary_period",
    "salary_is_range",
    "postcode",
    "postcode_district",
    "has_company_logo",
    "logo_host",
    "records_returned",
    "unique_job_ids",
    "unique_companies",
    "unique_locations",
    "remote_count",
    "salary_listed_count",
    "salary_parsed_count",
    "company_logo_count",
    "posted_age_known_count",
    "search_count",
]

CSV_COLUMNS = ACTOR_FIELDS + DERIVED_FIELDS


def clean_text(value: Any = None) -> str:
    if value is None:
        return ""
    return " ".join(str(value).split())


def clean_urls(urls: Any = None) -> List[str]:
    """Validate and deduplicate search URLs, keeping their input order."""
    if urls is None:
        return []
    items = urls if isinstance(urls, (list, tuple)) else [urls]
    out: List[str] = []
    for item in items:
        if item is None:
            continue
        raw = str(item).strip()
        if not raw:
            continue
        try:
            parsed = urlparse(raw)
            valid = parsed.scheme in ("http", "https") and bool(parsed.netloc)
        except ValueError:
            valid = False
        if not valid:
            raise ValueError(f"invalid search URL: {raw}")
        if raw not in out:
            out.append(raw)
    return out


def parse_int_strict(value: Any, fallback: int) -> int:
    if isinstance(value, bool):
        return fallback
    if isinstance(value, int):
        return value
    if isinstance(value, float) and math.isfinite(value):
        return int(value)
    if isinstance(value, str) and re.fullmatch(r"[+-]?\d+", value.strip()):
        return int(value.strip())
    return fallback


def build_input(
    urls: Any = None,
    keyword: Any = None,
    location: Any = None,
    domain: Any = DEFAULT_DOMAIN,
    use_residential_proxy: bool = True,
    proxy_country: Any = DEFAULT_PROXY_COUNTRY,
    max_results: Any = DEFAULT_MAX_RESULTS,
) -> Dict[str, Any]:
    """Build the Actor input object, keeping only values the input schema accepts."""
    search_urls = clean_urls(urls)
    kw = clean_text(keyword)
    payload: Dict[str, Any] = {}
    if search_urls:
        payload["searchUrls"] = search_urls[:MAX_SEARCH_URLS]
    elif not kw:
        payload["searchUrls"] = [DEFAULT_URL]
    if kw:
        payload["keyword"] = kw
        loc = clean_text(location)
        if loc:
            payload["location"] = loc
        dom = clean_text(domain) or DEFAULT_DOMAIN
        if dom != DEFAULT_DOMAIN:
            payload["domain"] = dom
    if not use_residential_proxy:
        payload["useResidentialProxy"] = False
    pc = (clean_text(proxy_country) or DEFAULT_PROXY_COUNTRY).upper()
    if pc != DEFAULT_PROXY_COUNTRY:
        payload["proxyCountry"] = pc
    max_int = parse_int_strict(max_results, DEFAULT_MAX_RESULTS)
    payload["maxResults"] = max(1, min(MAX_RESULTS_LIMIT, max_int))
    return payload


def effective_searches(actor_input: Dict[str, Any]) -> int:
    """Number of search URLs the Actor will request (searchUrls capped at 10 plus keyword URL)."""
    urls = actor_input.get("searchUrls") or []
    if isinstance(urls, str):
        urls = [urls]
    cleaned = [u for u in urls if isinstance(u, str) and u.strip()][:MAX_SEARCH_URLS]
    count = len(cleaned)
    if clean_text(actor_input.get("keyword")):
        count += 1
    return max(1, count)


def max_rows(actor_input: Dict[str, Any]) -> int:
    """Worst-case saved rows: maxResults is applied per search URL or keyword search."""
    limit = parse_int_strict(actor_input.get("maxResults"), 0)
    if limit <= 0:
        return 0
    return effective_searches(actor_input) * limit


def estimate_cap(actor_input: Dict[str, Any], memory_mb: int = DEFAULT_MEMORY_MB) -> float:
    """Worst-case Free-plan charge: start events plus at most one result per saved row."""
    rows = max(0, max_rows(actor_input))
    start_events = max(1, math.ceil(int(memory_mb) / 1024))
    return round(start_events * START_EVENT_USD + rows * RESULT_EVENT_USD, 6)


def build_run_url(
    max_charge_usd: Optional[float] = None,
    timeout_secs: Optional[int] = None,
    memory_mb: Optional[int] = None,
    api_base: str = API_BASE,
) -> str:
    params: Dict[str, Any] = {}
    if max_charge_usd is not None:
        params["maxTotalChargeUsd"] = f"{float(max_charge_usd):.5f}"
    if timeout_secs is not None:
        params["timeout"] = int(timeout_secs)
    if memory_mb is not None:
        params["memory"] = int(memory_mb)
    query = f"?{urlencode(params)}" if params else ""
    return f"{api_base}/acts/{ACTOR_ID}/run-sync-get-dataset-items{query}"


def _number(value: float) -> Any:
    return int(value) if float(value).is_integer() else value


def salary_amounts(salary: Any) -> List[Any]:
    if not isinstance(salary, str) or not salary.strip():
        return []
    out: List[Any] = []
    for raw in CURRENCY_PATTERN.findall(salary):
        try:
            out.append(_number(float(raw.replace(",", ""))))
        except ValueError:
            continue
    return out


def salary_period(salary: Any) -> Optional[str]:
    if not isinstance(salary, str):
        return None
    text = salary.lower()
    if re.search(r"\b(?:per\s+hour|hourly|an?\s+hour|/hr|/hour|per\s+hr)\b", text):
        return "hour"
    if re.search(r"\b(?:per\s+annum|annum|annual|annually|per\s+year|a\s+year|/year|yearly|pa)\b", text):
        return "year"
    if re.search(r"\b(?:per\s+month|monthly|a\s+month|/month)\b", text):
        return "month"
    if re.search(r"\b(?:per\s+week|weekly|a\s+week|/week)\b", text):
        return "week"
    if re.search(r"\b(?:per\s+day|daily|a\s+day|/day)\b", text):
        return "day"
    return None


def salary_fields(salary: Any) -> Dict[str, Any]:
    amounts = salary_amounts(salary)
    if not amounts:
        return {
            "salary_min": None,
            "salary_max": None,
            "salary_period": None,
            "salary_is_range": False,
        }
    low, high = min(amounts), max(amounts)
    return {
        "salary_min": low,
        "salary_max": high,
        "salary_period": salary_period(salary),
        "salary_is_range": len(amounts) >= 2 and low != high,
    }


def url_host(value: Any) -> Optional[str]:
    if not isinstance(value, str) or not value.strip():
        return None
    try:
        parsed = urlparse(value.strip())
        if parsed.scheme not in ("http", "https"):
            return None
        host = (parsed.hostname or "").lower()
    except ValueError:
        return None
    return host or None


def job_key(row: Dict[str, Any]) -> Optional[str]:
    for field in ("job_id", "url"):
        value = row.get(field)
        if value is not None and str(value).strip():
            return str(value).strip()
    return None


def extract_postcode(location: Any) -> tuple[Optional[str], Optional[str]]:
    if not isinstance(location, str) or not location.strip():
        return None, None
    matches = POSTCODE_PATTERN.findall(location)
    if not matches:
        return None, None
    compact = re.sub(r"\s+", "", matches[-1]).upper()
    if len(compact) < 5:
        return None, None
    postcode = f"{compact[:-3]} {compact[-3:]}"
    return postcode, compact[:-3]


def parse_posted_age(posted: Any) -> Optional[int]:
    if not isinstance(posted, str) or not posted.strip():
        return None
    text = posted.strip().lower()
    if re.search(r"\b(?:just posted|today|new)\b", text):
        return 0
    if "yesterday" in text:
        return 1
    match = POSTED_AGE_PATTERN.search(text)
    if not match:
        return None
    count = int(match.group(1))
    unit = match.group(2).lower()
    if unit in ("minute", "hour"):
        return 0
    if unit == "day":
        return count
    if unit == "week":
        return count * 7
    if unit == "month":
        return count * 30
    if unit == "year":
        return count * 365
    return None


def parse_search(search: Any) -> tuple[Optional[str], Optional[str]]:
    if not isinstance(search, str) or not search.strip():
        return None, None
    try:
        parsed = urlparse(search.strip())
        if parsed.scheme not in ("http", "https") or not parsed.netloc:
            return None, None
    except ValueError:
        return None, None
    path = unquote(parsed.path or "")
    keyword_match = re.search(r"/jobs/([^/]+)", path)
    location_match = re.search(r"/in-([^/]+)", path)
    keyword = keyword_match.group(1) if keyword_match else None
    location = location_match.group(1) if location_match else None
    return keyword or None, location or None


def _row_fields(row: Dict[str, Any]) -> Dict[str, Any]:
    salary = row.get("salary")
    salary_info = salary_fields(salary)
    postcode, district = extract_postcode(row.get("location"))
    keyword, location = parse_search(row.get("search"))
    logo = row.get("company_logo")
    has_logo = isinstance(logo, str) and bool(logo.strip())
    return {
        "job_key": job_key(row),
        "job_url_host": url_host(row.get("url")),
        "search_keyword": keyword,
        "search_location": location,
        "posted_age_days": parse_posted_age(row.get("posted")),
        "salary_min": salary_info["salary_min"],
        "salary_max": salary_info["salary_max"],
        "salary_period": salary_info["salary_period"],
        "salary_is_range": salary_info["salary_is_range"],
        "postcode": postcode,
        "postcode_district": district,
        "has_company_logo": has_logo,
        "logo_host": url_host(logo) if has_logo else None,
    }


def _clean_string(value: Any) -> str:
    return str(value).strip() if value is not None else ""


def run_stats(rows: List[Dict[str, Any]]) -> Dict[str, Any]:
    job_ids = {_clean_string(row.get("job_id")) for row in rows if _clean_string(row.get("job_id"))}
    companies = {_clean_string(row.get("company")) for row in rows if _clean_string(row.get("company"))}
    locations = {_clean_string(row.get("location")) for row in rows if _clean_string(row.get("location"))}
    searches = {_clean_string(row.get("search")) for row in rows if _clean_string(row.get("search"))}
    return {
        "records_returned": len(rows),
        "unique_job_ids": len(job_ids),
        "unique_companies": len(companies),
        "unique_locations": len(locations),
        "remote_count": sum(1 for row in rows if row.get("work_from_home") is True),
        "salary_listed_count": sum(
            1 for row in rows if isinstance(row.get("salary"), str) and row.get("salary").strip()
        ),
        "salary_parsed_count": sum(1 for row in rows if row.get("salary_min") is not None),
        "company_logo_count": sum(1 for row in rows if row.get("has_company_logo") is True),
        "posted_age_known_count": sum(1 for row in rows if row.get("posted_age_days") is not None),
        "search_count": len(searches),
    }


def normalize_rows(rows: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """Keep every Actor field, drop the no_results sentinel, and add derived fields plus run totals."""
    normalized: List[Dict[str, Any]] = []
    for row in rows:
        if not isinstance(row, dict):
            continue
        if row.get("status") == "no_results" and not row.get("job_id") and not row.get("url"):
            continue
        normalized.append({**row, **_row_fields(row)})
    stats = run_stats(normalized)
    return [{**row, **stats} for row in normalized]


def normalize_row(row: Dict[str, Any]) -> Optional[Dict[str, Any]]:
    rows = normalize_rows([row])
    return rows[0] if rows else None


def _csv_cell(value: Any) -> str:
    if value is None:
        return ""
    if isinstance(value, bool):
        return "true" if value else "false"
    if isinstance(value, (list, tuple)):
        if any(isinstance(item, (dict, list, tuple)) for item in value):
            return json.dumps(value, ensure_ascii=False, separators=(",", ":"))
        return "; ".join(_csv_cell(item) for item in value if item is not None)
    if isinstance(value, dict):
        return json.dumps(value, ensure_ascii=False, separators=(",", ":"))
    return str(value)


def write_csv(rows: List[Dict[str, Any]], path: str) -> None:
    with open(path, "w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle, lineterminator="\n")
        writer.writerow(CSV_COLUMNS)
        for row in rows:
            writer.writerow([_csv_cell(row.get(column)) for column in CSV_COLUMNS])


def fetch(
    actor_input: Dict[str, Any],
    token: str,
    max_charge_usd: Optional[float] = None,
    timeout_secs: Optional[int] = None,
    memory_mb: Optional[int] = None,
) -> List[Dict[str, Any]]:
    url = build_run_url(
        max_charge_usd=max_charge_usd,
        timeout_secs=timeout_secs,
        memory_mb=memory_mb,
    )
    body = json.dumps(actor_input).encode("utf-8")
    request = Request(
        url,
        data=body,
        method="POST",
        headers={
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json",
            "User-Agent": "starter-caterer-jobs-scraper/1.0",
        },
    )
    try:
        with urlopen(request, timeout=900) as response:
            payload = json.loads(response.read().decode("utf-8"))
    except HTTPError as exc:
        detail = exc.read().decode("utf-8", "replace")[:500]
        raise RuntimeError(f"Apify API returned HTTP {exc.code}: {detail}") from exc
    except URLError as exc:
        raise RuntimeError(f"Could not reach the Apify API: {exc.reason}") from exc
    if not isinstance(payload, list):
        raise RuntimeError(f"Unexpected response from the Apify API: {str(payload)[:500]}")
    return payload


def summarize(rows: List[Dict[str, Any]]) -> str:
    if not rows:
        return "0 Caterer.com job records returned"
    stats = run_stats(rows)
    return (
        f"{stats['records_returned']} Caterer.com job record(s), "
        f"{stats['unique_job_ids']} unique job id(s), "
        f"{stats['salary_listed_count']} with salary text"
    )


def parse_args(argv: Optional[List[str]] = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Fetch Caterer.com hospitality job listings with the Caterer Jobs Scraper Apify Actor.",
        epilog=f"Actor page: {PRODUCT_URL}",
    )
    parser.add_argument(
        "--url",
        action="append",
        default=None,
        help=(
            "Caterer.com search-results URL to scrape; repeat for up to 10 URLs "
            f"(default {DEFAULT_URL})"
        ),
    )
    parser.add_argument("--keyword", default=None, help="Job title or keyword for an extra keyword search")
    parser.add_argument("--location", default=None, help="Location used with --keyword, for example London")
    parser.add_argument("--domain", default=DEFAULT_DOMAIN, help=f"Caterer.com domain (default {DEFAULT_DOMAIN})")
    parser.add_argument(
        "--no-residential-proxy",
        action="store_true",
        help="Disable the Actor's Apify Residential GB proxy fallback",
    )
    parser.add_argument(
        "--proxy-country",
        default=DEFAULT_PROXY_COUNTRY,
        help=f"Residential proxy country for keyword runs (default {DEFAULT_PROXY_COUNTRY})",
    )
    parser.add_argument(
        "--max-results",
        type=int,
        default=DEFAULT_MAX_RESULTS,
        help="Maximum rows per search URL or keyword, 1-2000 (default 3)",
    )
    parser.add_argument(
        "--max-charge",
        type=float,
        default=None,
        help="Apify maxTotalChargeUsd cap; defaults to the computed worst case",
    )
    parser.add_argument("--timeout", type=int, default=None, help="Apify run timeout in seconds")
    parser.add_argument(
        "--memory",
        type=int,
        default=DEFAULT_MEMORY_MB,
        help="Apify run memory in MB, 512-1024 (default 512)",
    )
    parser.add_argument("--token", default=None, help="Apify token (default: APIFY_TOKEN environment variable)")
    parser.add_argument("--output", default=None, help="Write the full JSON rows to this file")
    parser.add_argument("--csv", dest="csv_path", default=None, help="Write a flat CSV to this file")
    parser.add_argument("--dry-run", action="store_true", help="Print the request without calling Apify")
    return parser.parse_args(argv)


def main(argv: Optional[List[str]] = None) -> int:
    args = parse_args(argv)
    if args.memory < MIN_MEMORY_MB or args.memory > MAX_MEMORY_MB:
        print(
            f"Input error: --memory must be between {MIN_MEMORY_MB} and {MAX_MEMORY_MB}",
            file=sys.stderr,
        )
        return 2
    try:
        payload = build_input(
            urls=args.url,
            keyword=args.keyword,
            location=args.location,
            domain=args.domain,
            use_residential_proxy=not args.no_residential_proxy,
            proxy_country=args.proxy_country,
            max_results=args.max_results,
        )
    except ValueError as exc:
        print(f"Input error: {exc}", file=sys.stderr)
        return 2
    computed_cap = estimate_cap(payload, args.memory)
    cap = args.max_charge if args.max_charge is not None else computed_cap
    if cap <= 0:
        print("Input error: --max-charge must be greater than 0", file=sys.stderr)
        return 2
    url = build_run_url(max_charge_usd=cap, timeout_secs=args.timeout, memory_mb=args.memory)
    if args.dry_run:
        print(
            json.dumps(
                {
                    "url": url,
                    "input": payload,
                    "max_total_charge_usd": cap,
                    "estimated_max_charge_usd": computed_cap,
                    "estimated_max_rows": max_rows(payload),
                },
                indent=2,
            )
        )
        return 0
    token = args.token or os.environ.get("APIFY_TOKEN", "")
    if not token:
        print(
            f"Missing APIFY_TOKEN. Get a free token at {TOKEN_URL} and export APIFY_TOKEN.",
            file=sys.stderr,
        )
        return 2
    try:
        rows = fetch(
            payload,
            token,
            max_charge_usd=cap,
            timeout_secs=args.timeout,
            memory_mb=args.memory,
        )
    except RuntimeError as exc:
        print(str(exc), file=sys.stderr)
        return 1
    normalized = normalize_rows(rows)
    if args.output:
        with open(args.output, "w", encoding="utf-8") as handle:
            json.dump(normalized, handle, indent=2, ensure_ascii=False)
            handle.write("\n")
    if args.csv_path:
        write_csv(normalized, args.csv_path)
    if args.output or args.csv_path:
        print(summarize(normalized), file=sys.stderr)
        if args.output:
            print(f"JSON: {args.output}", file=sys.stderr)
        if args.csv_path:
            print(f"CSV: {args.csv_path}", file=sys.stderr)
    else:
        print(json.dumps(normalized, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
