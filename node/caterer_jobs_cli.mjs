#!/usr/bin/env node
// Zero-dependency CLI starter for the Caterer Jobs Scraper Apify Actor.
//
// Usage:
//   export APIFY_TOKEN="apify_api_..."
//   node node/caterer_jobs_cli.mjs
//   node node/caterer_jobs_cli.mjs --url https://www.caterer.com/jobs/chef/in-london --max-results 10
//   node node/caterer_jobs_cli.mjs --keyword "restaurant manager" --location Manchester --max-results 10
//   node node/caterer_jobs_cli.mjs --output jobs.json --csv jobs.csv
//   node node/caterer_jobs_cli.mjs --dry-run

import { writeFileSync } from "node:fs";

const ACTOR_ID = "benthepythondev~caterer-jobs-scraper";
const API_BASE = "https://api.apify.com/v2";
const PRODUCT_URL = "https://apify.com/benthepythondev/caterer-jobs-scraper";
const TOKEN_URL = "https://console.apify.com/settings/integrations";
const DEFAULT_URL = "https://www.caterer.com/jobs/chef/in-london";
const DEFAULT_DOMAIN = "www.caterer.com";
const DEFAULT_PROXY_COUNTRY = "GB";
const DEFAULT_MAX_RESULTS = 3;
const MAX_RESULTS_LIMIT = 2000;
const MAX_SEARCH_URLS = 10;
const START_EVENT_USD = 0.00005;
const RESULT_EVENT_USD = 0.003;
const DEFAULT_MEMORY_MB = 512;
const MIN_MEMORY_MB = 512;
const MAX_MEMORY_MB = 1024;
const CURRENCY_PATTERN = /(?:£|€|\$)\s?(\d[\d,]*(?:\.\d+)?)/g;
const POSTCODE_PATTERN = /\b([A-Z]{1,2}\d[A-Z\d]?\s?\d[A-Z]{2})\b/gi;
const POSTED_AGE_PATTERN = /(\d+)\+?\s*(minute|hour|day|week|month|year)s?\s+ago/i;

const ACTOR_FIELDS = [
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
];

const DERIVED_FIELDS = [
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
];

const CSV_COLUMNS = [...ACTOR_FIELDS, ...DERIVED_FIELDS];

function cleanText(value = null) {
  if (value === null || value === undefined) return "";
  return String(value).trim().split(/\s+/).filter(Boolean).join(" ");
}

function cleanUrls(urls = null) {
  if (urls === null || urls === undefined) return [];
  const items = Array.isArray(urls) ? urls : [urls];
  const out = [];
  for (const item of items) {
    if (item === null || item === undefined) continue;
    const raw = String(item).trim();
    if (!raw) continue;
    let valid = false;
    try {
      const parsed = new URL(raw);
      valid = (parsed.protocol === "http:" || parsed.protocol === "https:") && Boolean(parsed.hostname);
    } catch {
      valid = false;
    }
    if (!valid) throw new Error(`invalid search URL: ${raw}`);
    if (!out.includes(raw)) out.push(raw);
  }
  return out;
}

function parseIntStrict(value, fallback) {
  if (typeof value === "boolean") return fallback;
  if (typeof value === "number" && Number.isFinite(value)) return Math.trunc(value);
  if (typeof value === "string" && /^[+-]?\d+$/.test(value.trim())) {
    return Number.parseInt(value.trim(), 10);
  }
  return fallback;
}

function buildInput(
  urls = null,
  keyword = null,
  location = null,
  domain = DEFAULT_DOMAIN,
  useResidentialProxy = true,
  proxyCountry = DEFAULT_PROXY_COUNTRY,
  maxResults = DEFAULT_MAX_RESULTS,
) {
  const searchUrls = cleanUrls(urls);
  const kw = cleanText(keyword);
  const payload = {};
  if (searchUrls.length) {
    payload.searchUrls = searchUrls.slice(0, MAX_SEARCH_URLS);
  } else if (!kw) {
    payload.searchUrls = [DEFAULT_URL];
  }
  if (kw) {
    payload.keyword = kw;
    const loc = cleanText(location);
    if (loc) payload.location = loc;
    const dom = cleanText(domain) || DEFAULT_DOMAIN;
    if (dom !== DEFAULT_DOMAIN) payload.domain = dom;
  }
  if (!useResidentialProxy) payload.useResidentialProxy = false;
  const pc = (cleanText(proxyCountry) || DEFAULT_PROXY_COUNTRY).toUpperCase();
  if (pc !== DEFAULT_PROXY_COUNTRY) payload.proxyCountry = pc;
  const maxInt = parseIntStrict(maxResults, DEFAULT_MAX_RESULTS);
  payload.maxResults = Math.max(1, Math.min(MAX_RESULTS_LIMIT, maxInt));
  return payload;
}

function effectiveSearches(actorInput) {
  const raw = actorInput.searchUrls || [];
  const urls = typeof raw === "string" ? [raw] : raw;
  const cleaned = urls
    .filter((item) => typeof item === "string" && item.trim())
    .slice(0, MAX_SEARCH_URLS);
  let count = cleaned.length;
  if (cleanText(actorInput.keyword)) count += 1;
  return Math.max(1, count);
}

function maxRows(actorInput) {
  const limit = parseIntStrict(actorInput.maxResults, 0);
  if (limit <= 0) return 0;
  return effectiveSearches(actorInput) * limit;
}

function estimateCap(actorInput, memoryMb = DEFAULT_MEMORY_MB) {
  const rows = Math.max(0, maxRows(actorInput));
  const startEvents = Math.max(1, Math.ceil(Number(memoryMb) / 1024));
  return Number((startEvents * START_EVENT_USD + rows * RESULT_EVENT_USD).toFixed(6));
}

function buildRunUrl(maxChargeUsd = null, timeoutSecs = null, memoryMb = null, apiBase = API_BASE) {
  const params = new URLSearchParams();
  if (maxChargeUsd !== null) params.set("maxTotalChargeUsd", Number(maxChargeUsd).toFixed(5));
  if (timeoutSecs !== null) params.set("timeout", String(Number.parseInt(timeoutSecs, 10)));
  if (memoryMb !== null) params.set("memory", String(Number.parseInt(memoryMb, 10)));
  const query = params.toString();
  return `${apiBase}/acts/${ACTOR_ID}/run-sync-get-dataset-items${query ? `?${query}` : ""}`;
}

function numberValue(value) {
  return Number.isInteger(value) ? Math.trunc(value) : value;
}

function salaryAmounts(salary) {
  if (typeof salary !== "string" || !salary.trim()) return [];
  const out = [];
  for (const match of salary.matchAll(CURRENCY_PATTERN)) {
    const parsed = Number.parseFloat(match[1].replaceAll(",", ""));
    if (Number.isFinite(parsed)) out.push(numberValue(parsed));
  }
  return out;
}

function salaryPeriod(salary) {
  if (typeof salary !== "string") return null;
  const text = salary.toLowerCase();
  if (/\b(?:per\s+hour|hourly|an?\s+hour|\/hr|\/hour|per\s+hr)\b/.test(text)) return "hour";
  if (/\b(?:per\s+annum|annum|annual|annually|per\s+year|a\s+year|\/year|yearly|pa)\b/.test(text)) return "year";
  if (/\b(?:per\s+month|monthly|a\s+month|\/month)\b/.test(text)) return "month";
  if (/\b(?:per\s+week|weekly|a\s+week|\/week)\b/.test(text)) return "week";
  if (/\b(?:per\s+day|daily|a\s+day|\/day)\b/.test(text)) return "day";
  return null;
}

function salaryFields(salary) {
  const amounts = salaryAmounts(salary);
  if (!amounts.length) {
    return {
      salary_min: null,
      salary_max: null,
      salary_period: null,
      salary_is_range: false,
    };
  }
  const low = Math.min(...amounts);
  const high = Math.max(...amounts);
  return {
    salary_min: low,
    salary_max: high,
    salary_period: salaryPeriod(salary),
    salary_is_range: amounts.length >= 2 && low !== high,
  };
}

function urlHost(value) {
  if (typeof value !== "string" || !value.trim()) return null;
  let parsed;
  try {
    parsed = new URL(value.trim());
  } catch {
    return null;
  }
  if (!["http:", "https:"].includes(parsed.protocol)) return null;
  const host = (parsed.hostname || "").toLowerCase();
  return host || null;
}

function jobKey(row) {
  for (const field of ["job_id", "url"]) {
    const value = row[field];
    if (value !== null && value !== undefined && String(value).trim()) {
      return String(value).trim();
    }
  }
  return null;
}

function extractPostcode(location) {
  if (typeof location !== "string" || !location.trim()) return [null, null];
  const matches = [...location.matchAll(POSTCODE_PATTERN)].map((item) => item[1]);
  if (!matches.length) return [null, null];
  const compact = matches[matches.length - 1].replace(/\s+/g, "").toUpperCase();
  if (compact.length < 5) return [null, null];
  const postcode = `${compact.slice(0, -3)} ${compact.slice(-3)}`;
  return [postcode, compact.slice(0, -3)];
}

function parsePostedAge(posted) {
  if (typeof posted !== "string" || !posted.trim()) return null;
  const text = posted.trim().toLowerCase();
  if (/\b(?:just posted|today|new)\b/.test(text)) return 0;
  if (text.includes("yesterday")) return 1;
  const match = text.match(POSTED_AGE_PATTERN);
  if (!match) return null;
  const count = Number.parseInt(match[1], 10);
  const unit = match[2].toLowerCase();
  if (unit === "minute" || unit === "hour") return 0;
  if (unit === "day") return count;
  if (unit === "week") return count * 7;
  if (unit === "month") return count * 30;
  if (unit === "year") return count * 365;
  return null;
}

function decodeComponent(value) {
  try {
    return decodeURIComponent(value);
  } catch {
    return value;
  }
}

function parseSearch(search) {
  if (typeof search !== "string" || !search.trim()) return [null, null];
  let parsed;
  try {
    parsed = new URL(search.trim());
  } catch {
    return [null, null];
  }
  if (!["http:", "https:"].includes(parsed.protocol)) return [null, null];
  const path = decodeComponent(parsed.pathname || "");
  const keywordMatch = path.match(/\/jobs\/([^/]+)/);
  const locationMatch = path.match(/\/in-([^/]+)/);
  const keyword = keywordMatch ? keywordMatch[1] : null;
  const location = locationMatch ? locationMatch[1] : null;
  return [keyword || null, location || null];
}

function rowFields(row) {
  const salaryInfo = salaryFields(row.salary);
  const [postcode, district] = extractPostcode(row.location);
  const [keyword, location] = parseSearch(row.search);
  const logo = row.company_logo;
  const hasLogo = typeof logo === "string" && Boolean(logo.trim());
  return {
    job_key: jobKey(row),
    job_url_host: urlHost(row.url),
    search_keyword: keyword,
    search_location: location,
    posted_age_days: parsePostedAge(row.posted),
    salary_min: salaryInfo.salary_min,
    salary_max: salaryInfo.salary_max,
    salary_period: salaryInfo.salary_period,
    salary_is_range: salaryInfo.salary_is_range,
    postcode,
    postcode_district: district,
    has_company_logo: hasLogo,
    logo_host: hasLogo ? urlHost(logo) : null,
  };
}

function cleanString(value) {
  return value === null || value === undefined ? "" : String(value).trim();
}

function runStats(rows) {
  const jobIds = new Set(rows.map((row) => cleanString(row.job_id)).filter(Boolean));
  const companies = new Set(rows.map((row) => cleanString(row.company)).filter(Boolean));
  const locations = new Set(rows.map((row) => cleanString(row.location)).filter(Boolean));
  const searches = new Set(rows.map((row) => cleanString(row.search)).filter(Boolean));
  return {
    records_returned: rows.length,
    unique_job_ids: jobIds.size,
    unique_companies: companies.size,
    unique_locations: locations.size,
    remote_count: rows.filter((row) => row.work_from_home === true).length,
    salary_listed_count: rows.filter(
      (row) => typeof row.salary === "string" && Boolean(row.salary.trim()),
    ).length,
    salary_parsed_count: rows.filter((row) => row.salary_min !== null && row.salary_min !== undefined).length,
    company_logo_count: rows.filter((row) => row.has_company_logo === true).length,
    posted_age_known_count: rows.filter(
      (row) => row.posted_age_days !== null && row.posted_age_days !== undefined,
    ).length,
    search_count: searches.size,
  };
}

function normalizeRows(rows) {
  const normalized = [];
  for (const row of rows) {
    if (row === null || typeof row !== "object" || Array.isArray(row)) continue;
    if (row.status === "no_results" && !row.job_id && !row.url) continue;
    normalized.push({ ...row, ...rowFields(row) });
  }
  const stats = runStats(normalized);
  return normalized.map((row) => ({ ...row, ...stats }));
}

function csvCell(value) {
  if (value === null || value === undefined) return "";
  if (typeof value === "boolean") return value ? "true" : "false";
  if (Array.isArray(value)) {
    if (value.some((item) => item !== null && typeof item === "object")) {
      return JSON.stringify(value);
    }
    return value
      .filter((item) => item !== null && item !== undefined)
      .map(csvCell)
      .join("; ");
  }
  if (typeof value === "object") return JSON.stringify(value);
  return String(value);
}

function csvValue(text) {
  if (/[",\r\n]/.test(text)) return `"${text.replaceAll('"', '""')}"`;
  return text;
}

function writeCsv(rows, path) {
  const lines = [CSV_COLUMNS.join(",")];
  for (const row of rows) {
    lines.push(CSV_COLUMNS.map((column) => csvValue(csvCell(row[column]))).join(","));
  }
  writeFileSync(path, `${lines.join("\n")}\n`, "utf8");
}

function summarize(rows) {
  if (!rows.length) return "0 Caterer.com job records returned";
  const stats = runStats(rows);
  return (
    `${stats.records_returned} Caterer.com job record(s), ` +
    `${stats.unique_job_ids} unique job id(s), ` +
    `${stats.salary_listed_count} with salary text`
  );
}

function parseArgs(argv) {
  const args = {
    url: null,
    keyword: null,
    location: null,
    domain: DEFAULT_DOMAIN,
    noResidentialProxy: false,
    proxyCountry: DEFAULT_PROXY_COUNTRY,
    maxResults: DEFAULT_MAX_RESULTS,
    maxCharge: null,
    timeout: null,
    memory: DEFAULT_MEMORY_MB,
    token: null,
    output: null,
    csvPath: null,
    dryRun: false,
  };
  const valueFlags = new Map([
    ["--url", "url"],
    ["--keyword", "keyword"],
    ["--location", "location"],
    ["--domain", "domain"],
    ["--proxy-country", "proxyCountry"],
    ["--max-results", "maxResults"],
    ["--max-charge", "maxCharge"],
    ["--timeout", "timeout"],
    ["--memory", "memory"],
    ["--token", "token"],
    ["--output", "output"],
    ["--csv", "csvPath"],
  ]);
  for (let i = 0; i < argv.length; i += 1) {
    const item = argv[i];
    if (item === "--dry-run") {
      args.dryRun = true;
      continue;
    }
    if (item === "--no-residential-proxy") {
      args.noResidentialProxy = true;
      continue;
    }
    if (item === "--help" || item === "-h") {
      printHelp();
      process.exit(0);
    }
    if (!valueFlags.has(item)) {
      fail(`unknown option ${item}`);
    }
    const key = valueFlags.get(item);
    i += 1;
    if (i >= argv.length) fail(`${item} requires a value`);
    const raw = argv[i];
    if (["maxResults", "timeout", "memory"].includes(key)) {
      if (!/^-?\d+$/.test(raw)) fail(`${item} requires an integer`);
      args[key] = Number.parseInt(raw, 10);
    } else if (key === "maxCharge") {
      const num = Number(raw);
      if (!Number.isFinite(num)) fail(`${item} requires a number`);
      args[key] = num;
    } else if (key === "url") {
      if (!Array.isArray(args.url)) args.url = [];
      args.url.push(raw);
    } else {
      args[key] = raw;
    }
  }
  return args;
}

function printHelp() {
  console.log(
    [
      "Fetch Caterer.com hospitality job listings with the Caterer Jobs Scraper Apify Actor.",
      "",
      "Options:",
      "  --url URL               Caterer.com search URL; repeat for up to 10 URLs (default chef in London)",
      "  --keyword TEXT          Job title or keyword for an extra keyword search",
      "  --location TEXT         Location used with --keyword, for example London",
      "  --domain HOST           Caterer.com domain for keyword searches (default www.caterer.com)",
      "  --no-residential-proxy  Disable the Actor's Apify Residential GB proxy fallback",
      "  --proxy-country CC      Residential proxy country (default GB)",
      "  --max-results N         Maximum rows per search, 1-2000 (default 3)",
      "  --max-charge USD        Apify maxTotalChargeUsd cap; defaults to the computed worst case",
      "  --timeout SECS          Apify run timeout in seconds",
      "  --memory MB             Apify run memory in MB, 512-1024 (default 512)",
      "  --token TOKEN           Apify token (default: APIFY_TOKEN environment variable)",
      "  --output FILE           Write the full JSON rows to this file",
      "  --csv FILE              Write a flat CSV to this file",
      "  --dry-run               Print the request without calling Apify",
      "",
      `Actor page: ${PRODUCT_URL}`,
    ].join("\n"),
  );
}

function fail(message) {
  console.error(`Input error: ${message}`);
  process.exit(2);
}

async function fetchRows(actorInput, token, maxChargeUsd, timeoutSecs, memoryMb) {
  const url = buildRunUrl(maxChargeUsd, timeoutSecs, memoryMb);
  let response;
  try {
    response = await fetch(url, {
      method: "POST",
      headers: {
        Authorization: `Bearer ${token}`,
        "Content-Type": "application/json",
        "User-Agent": "starter-caterer-jobs-scraper/1.0",
      },
      body: JSON.stringify(actorInput),
      signal: AbortSignal.timeout(900000),
    });
  } catch (error) {
    throw new Error(`Could not reach the Apify API: ${error.message}`);
  }
  const text = await response.text();
  if (!response.ok) {
    throw new Error(`Apify API returned HTTP ${response.status}: ${text.slice(0, 500)}`);
  }
  let payload;
  try {
    payload = JSON.parse(text);
  } catch {
    throw new Error(`Unexpected response from the Apify API: ${text.slice(0, 500)}`);
  }
  if (!Array.isArray(payload)) {
    throw new Error(`Unexpected response from the Apify API: ${text.slice(0, 500)}`);
  }
  return payload;
}

async function main() {
  const args = parseArgs(process.argv.slice(2));
  if (args.memory < MIN_MEMORY_MB || args.memory > MAX_MEMORY_MB) {
    fail(`--memory must be between ${MIN_MEMORY_MB} and ${MAX_MEMORY_MB}`);
  }
  let payload;
  try {
    payload = buildInput(
      args.url,
      args.keyword,
      args.location,
      args.domain,
      !args.noResidentialProxy,
      args.proxyCountry,
      args.maxResults,
    );
  } catch (error) {
    fail(error.message);
  }
  const computedCap = estimateCap(payload, args.memory);
  const cap = args.maxCharge !== null ? args.maxCharge : computedCap;
  if (!(cap > 0)) fail("--max-charge must be greater than 0");
  const url = buildRunUrl(cap, args.timeout, args.memory);
  if (args.dryRun) {
    console.log(
      JSON.stringify(
        {
          url,
          input: payload,
          max_total_charge_usd: cap,
          estimated_max_charge_usd: computedCap,
          estimated_max_rows: maxRows(payload),
        },
        null,
        2,
      ),
    );
    return;
  }
  const token = args.token || process.env.APIFY_TOKEN || "";
  if (!token) {
    console.error(
      `Missing APIFY_TOKEN. Get a free token at ${TOKEN_URL} and export APIFY_TOKEN.`,
    );
    process.exit(2);
  }
  let rows;
  try {
    rows = await fetchRows(payload, token, cap, args.timeout, args.memory);
  } catch (error) {
    console.error(error.message);
    process.exit(1);
  }
  const normalized = normalizeRows(rows);
  if (args.output) {
    writeFileSync(args.output, `${JSON.stringify(normalized, null, 2)}\n`, "utf8");
  }
  if (args.csvPath) {
    writeCsv(normalized, args.csvPath);
  }
  if (args.output || args.csvPath) {
    console.error(summarize(normalized));
    if (args.output) console.error(`JSON: ${args.output}`);
    if (args.csvPath) console.error(`CSV: ${args.csvPath}`);
  } else {
    console.log(JSON.stringify(normalized, null, 2));
  }
}

await main();
