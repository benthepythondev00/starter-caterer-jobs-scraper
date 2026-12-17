import csv
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "python"))

import caterer_jobs_cli  # noqa: E402

SAMPLE = json.loads((ROOT / "examples/sample-output.json").read_text(encoding="utf-8"))
RAW_ROWS = [
    {key: row[key] for key in caterer_jobs_cli.ACTOR_FIELDS if key in row}
    for row in SAMPLE
]

EDGE_ROW = {
    "job_id": "999",
    "title": "Sous Chef",
    "company": "Test Ltd",
    "location": "Manchester (M1), M1 1AE",
    "url": "https://www.caterer.com/job/sous-chef/test-ltd-job999",
    "posted": "30+ days ago",
    "work_from_home": True,
    "salary": "From £13 to £17 per hour",
    "company_logo": "https://cdn.example.com/logo.png",
    "search": "https://www.caterer.com/jobs/sous-chef/in-manchester",
}

MISSING_ROW = {
    "job_id": None,
    "title": " ",
    "company": "",
    "location": None,
    "url": "not a url",
    "posted": None,
    "work_from_home": None,
    "salary": "Competitive",
    "company_logo": "",
    "search": "",
}

SENTINEL = {
    "status": "no_results",
    "message": "The run finished and found no results for this input.",
}


class CatererJobsStarterTests(unittest.TestCase):
    def test_input_cleaning_and_clamping(self) -> None:
        self.assertEqual(
            caterer_jobs_cli.build_input(),
            {"searchUrls": [caterer_jobs_cli.DEFAULT_URL], "maxResults": 3},
        )
        self.assertEqual(
            caterer_jobs_cli.build_input(
                urls=[
                    "  https://www.caterer.com/jobs/chef/in-london  ",
                    "https://www.caterer.com/jobs/chef/in-london",
                ],
                max_results="5000",
            ),
            {
                "searchUrls": ["https://www.caterer.com/jobs/chef/in-london"],
                "maxResults": 2000,
            },
        )
        many = [f"https://www.caterer.com/jobs/role-{i}/in-london" for i in range(12)]
        self.assertEqual(len(caterer_jobs_cli.build_input(urls=many)["searchUrls"]), 10)
        self.assertEqual(
            caterer_jobs_cli.build_input(
                keyword="  restaurant   manager ",
                location=" Manchester ",
                max_results=5,
            ),
            {"keyword": "restaurant manager", "location": "Manchester", "maxResults": 5},
        )
        self.assertEqual(
            caterer_jobs_cli.build_input(
                keyword="chef",
                location="",
                domain="www.caterer.com",
                proxy_country="gb",
            ),
            {"keyword": "chef", "maxResults": 3},
        )
        self.assertEqual(
            caterer_jobs_cli.build_input(
                keyword="chef",
                location="London",
                domain="jobs.caterer.com",
                use_residential_proxy=False,
                proxy_country="ie",
                max_results=4,
            ),
            {
                "keyword": "chef",
                "location": "London",
                "domain": "jobs.caterer.com",
                "useResidentialProxy": False,
                "proxyCountry": "IE",
                "maxResults": 4,
            },
        )
        self.assertEqual(
            caterer_jobs_cli.build_input(
                "https://www.caterer.com/jobs/chef/in-london", max_results=10
            ),
            {
                "searchUrls": ["https://www.caterer.com/jobs/chef/in-london"],
                "maxResults": 10,
            },
        )
        self.assertEqual(
            caterer_jobs_cli.build_input(keyword="   ", max_results=0),
            {"searchUrls": [caterer_jobs_cli.DEFAULT_URL], "maxResults": 1},
        )
        self.assertEqual(
            caterer_jobs_cli.build_input(max_results=-4)["maxResults"],
            1,
        )
        self.assertEqual(
            caterer_jobs_cli.build_input(max_results="not-a-number")["maxResults"],
            3,
        )
        self.assertEqual(
            caterer_jobs_cli.build_input(max_results=10.9)["maxResults"],
            10,
        )
        self.assertEqual(
            caterer_jobs_cli.build_input(max_results=True)["maxResults"],
            3,
        )
        self.assertEqual(
            caterer_jobs_cli.build_input(max_results=None)["maxResults"],
            3,
        )
        with self.assertRaises(ValueError):
            caterer_jobs_cli.build_input(urls=["not-a-url"])

    def test_estimate_cap_and_run_url(self) -> None:
        default = caterer_jobs_cli.build_input()
        self.assertAlmostEqual(caterer_jobs_cli.estimate_cap(default), 0.00905, places=6)
        self.assertEqual(caterer_jobs_cli.max_rows(default), 3)
        twenty = caterer_jobs_cli.build_input(max_results=20)
        self.assertAlmostEqual(caterer_jobs_cli.estimate_cap(twenty), 0.06005, places=6)
        maximum = caterer_jobs_cli.build_input(max_results=2000)
        self.assertAlmostEqual(caterer_jobs_cli.estimate_cap(maximum), 6.00005, places=6)
        two_urls = caterer_jobs_cli.build_input(
            urls=[
                "https://www.caterer.com/jobs/chef/in-london",
                "https://www.caterer.com/jobs/bar-manager/in-manchester",
            ],
            max_results=3,
        )
        self.assertEqual(caterer_jobs_cli.max_rows(two_urls), 6)
        self.assertAlmostEqual(caterer_jobs_cli.estimate_cap(two_urls), 0.01805, places=6)
        keyword_only = caterer_jobs_cli.build_input(keyword="chef", max_results=3)
        self.assertAlmostEqual(caterer_jobs_cli.estimate_cap(keyword_only), 0.00905, places=6)
        both = caterer_jobs_cli.build_input(
            urls=["https://www.caterer.com/jobs/chef/in-london"],
            keyword="sous chef",
            location="London",
            max_results=1,
        )
        self.assertEqual(caterer_jobs_cli.effective_searches(both), 2)
        self.assertAlmostEqual(caterer_jobs_cli.estimate_cap(both), 0.00605, places=6)
        self.assertAlmostEqual(
            caterer_jobs_cli.estimate_cap(default, memory_mb=1024),
            0.00905,
            places=6,
        )
        self.assertAlmostEqual(
            caterer_jobs_cli.estimate_cap(default, memory_mb=2048),
            0.0091,
            places=6,
        )
        url = caterer_jobs_cli.build_run_url(
            max_charge_usd=0.06005, timeout_secs=120, memory_mb=512
        )
        self.assertIn(
            "/acts/benthepythondev~caterer-jobs-scraper/run-sync-get-dataset-items?",
            url,
        )
        self.assertIn("maxTotalChargeUsd=0.06005", url)
        self.assertIn("timeout=120", url)
        self.assertIn("memory=512", url)

    def test_salary_helpers(self) -> None:
        self.assertEqual(
            caterer_jobs_cli.salary_fields("£15 per hour"),
            {
                "salary_min": 15,
                "salary_max": 15,
                "salary_period": "hour",
                "salary_is_range": False,
            },
        )
        self.assertEqual(
            caterer_jobs_cli.salary_fields("£17.37 HOURLY"),
            {
                "salary_min": 17.37,
                "salary_max": 17.37,
                "salary_period": "hour",
                "salary_is_range": False,
            },
        )
        self.assertEqual(
            caterer_jobs_cli.salary_fields("From £13 to £17 per hour"),
            {
                "salary_min": 13,
                "salary_max": 17,
                "salary_period": "hour",
                "salary_is_range": True,
            },
        )
        self.assertEqual(
            caterer_jobs_cli.salary_fields("£30,000 - £35,000 per annum"),
            {
                "salary_min": 30000,
                "salary_max": 35000,
                "salary_period": "year",
                "salary_is_range": True,
            },
        )
        self.assertEqual(caterer_jobs_cli.salary_fields("£2,000 per month")["salary_period"], "month")
        self.assertEqual(caterer_jobs_cli.salary_fields("£500 per week")["salary_period"], "week")
        self.assertEqual(caterer_jobs_cli.salary_fields("£100 per day")["salary_period"], "day")
        for bad in ("Competitive", "", "  ", None, "£ £"):
            info = caterer_jobs_cli.salary_fields(bad)
            self.assertIsNone(info["salary_min"], bad)
            self.assertIsNone(info["salary_max"], bad)
            self.assertIsNone(info["salary_period"], bad)
            self.assertFalse(info["salary_is_range"], bad)

    def test_posted_age_helper(self) -> None:
        self.assertEqual(caterer_jobs_cli.parse_posted_age("2 days ago"), 2)
        self.assertEqual(caterer_jobs_cli.parse_posted_age("1 month ago"), 30)
        self.assertEqual(caterer_jobs_cli.parse_posted_age("1 week ago"), 7)
        self.assertEqual(caterer_jobs_cli.parse_posted_age("4 weeks ago"), 28)
        self.assertEqual(caterer_jobs_cli.parse_posted_age("today"), 0)
        self.assertEqual(caterer_jobs_cli.parse_posted_age("just posted"), 0)
        self.assertEqual(caterer_jobs_cli.parse_posted_age("yesterday"), 1)
        self.assertEqual(caterer_jobs_cli.parse_posted_age("30+ days ago"), 30)
        self.assertEqual(caterer_jobs_cli.parse_posted_age("1 year ago"), 365)
        self.assertEqual(caterer_jobs_cli.parse_posted_age("5 hours ago"), 0)
        self.assertIsNone(caterer_jobs_cli.parse_posted_age("unknown"))
        self.assertIsNone(caterer_jobs_cli.parse_posted_age(None))
        self.assertIsNone(caterer_jobs_cli.parse_posted_age(""))

    def test_postcode_and_search_helpers(self) -> None:
        self.assertEqual(
            caterer_jobs_cli.extract_postcode("South West London (SW12), SW12 8NB"),
            ("SW12 8NB", "SW12"),
        )
        self.assertEqual(
            caterer_jobs_cli.extract_postcode("North West London (NW11)"),
            (None, None),
        )
        self.assertEqual(
            caterer_jobs_cli.extract_postcode("South East London (SE1), SE1 7FX"),
            ("SE1 7FX", "SE1"),
        )
        self.assertEqual(
            caterer_jobs_cli.extract_postcode("Leeds (LS1), ls1 4ap"),
            ("LS1 4AP", "LS1"),
        )
        self.assertEqual(caterer_jobs_cli.extract_postcode(None), (None, None))
        self.assertEqual(
            caterer_jobs_cli.parse_search("https://www.caterer.com/jobs/chef/in-london"),
            ("chef", "london"),
        )
        self.assertEqual(
            caterer_jobs_cli.parse_search("https://www.caterer.com/jobs/sous-chef/in-manchester"),
            ("sous-chef", "manchester"),
        )
        self.assertEqual(
            caterer_jobs_cli.parse_search("https://www.caterer.com/jobs/chef"),
            ("chef", None),
        )
        self.assertEqual(caterer_jobs_cli.parse_search("not a url"), (None, None))
        self.assertEqual(caterer_jobs_cli.parse_search(None), (None, None))
        self.assertEqual(
            caterer_jobs_cli.url_host("https://WWW.Caterer.com/job/x"),
            "www.caterer.com",
        )
        self.assertEqual(
            caterer_jobs_cli.url_host("HTTP://Example.COM:8080/path"),
            "example.com",
        )
        for bad in (None, "", "  ", "not a url", "ftp://example.com/x", "javascript:alert(1)"):
            self.assertIsNone(caterer_jobs_cli.url_host(bad), bad)

    def test_normalize_rows_adds_derived_fields_and_run_totals(self) -> None:
        normalized = caterer_jobs_cli.normalize_rows(RAW_ROWS)
        self.assertEqual(normalized, SAMPLE)
        first = normalized[0]
        self.assertEqual(first["job_key"], "108466252")
        self.assertEqual(first["job_url_host"], "www.caterer.com")
        self.assertEqual(first["search_keyword"], "chef")
        self.assertEqual(first["search_location"], "london")
        self.assertEqual(first["posted_age_days"], 2)
        self.assertIsNone(first["salary_min"])
        self.assertIsNone(first["salary_max"])
        self.assertIsNone(first["salary_period"])
        self.assertFalse(first["salary_is_range"])
        self.assertEqual(first["postcode"], "SW12 8NB")
        self.assertEqual(first["postcode_district"], "SW12")
        self.assertFalse(first["has_company_logo"])
        self.assertIsNone(first["logo_host"])
        self.assertEqual(first["records_returned"], 3)
        self.assertEqual(first["unique_job_ids"], 3)
        self.assertEqual(first["unique_companies"], 3)
        self.assertEqual(first["unique_locations"], 3)
        self.assertEqual(first["remote_count"], 0)
        self.assertEqual(first["salary_listed_count"], 2)
        self.assertEqual(first["salary_parsed_count"], 2)
        self.assertEqual(first["company_logo_count"], 0)
        self.assertEqual(first["posted_age_known_count"], 3)
        self.assertEqual(first["search_count"], 1)
        second = normalized[1]
        self.assertEqual(second["salary_min"], 15)
        self.assertEqual(second["salary_max"], 15)
        self.assertEqual(second["salary_period"], "hour")
        self.assertFalse(second["salary_is_range"])
        self.assertIsNone(second["postcode"])
        third = normalized[2]
        self.assertEqual(third["salary_min"], 17.37)
        self.assertEqual(third["salary_period"], "hour")
        self.assertEqual(third["postcode"], "SE1 7FX")
        self.assertEqual(third["posted_age_days"], 7)

        edge = caterer_jobs_cli.normalize_rows([EDGE_ROW, MISSING_ROW])
        self.assertEqual(edge[0]["records_returned"], 2)
        self.assertEqual(edge[0]["unique_job_ids"], 1)
        self.assertEqual(edge[0]["unique_companies"], 1)
        self.assertEqual(edge[0]["unique_locations"], 1)
        self.assertEqual(edge[0]["remote_count"], 1)
        self.assertEqual(edge[0]["salary_listed_count"], 2)
        self.assertEqual(edge[0]["salary_parsed_count"], 1)
        self.assertEqual(edge[0]["company_logo_count"], 1)
        self.assertEqual(edge[0]["posted_age_known_count"], 1)
        self.assertEqual(edge[0]["search_count"], 1)
        self.assertEqual(edge[0]["job_key"], "999")
        self.assertEqual(edge[0]["search_keyword"], "sous-chef")
        self.assertEqual(edge[0]["search_location"], "manchester")
        self.assertEqual(edge[0]["posted_age_days"], 30)
        self.assertEqual(edge[0]["salary_min"], 13)
        self.assertEqual(edge[0]["salary_max"], 17)
        self.assertEqual(edge[0]["salary_period"], "hour")
        self.assertTrue(edge[0]["salary_is_range"])
        self.assertEqual(edge[0]["postcode"], "M1 1AE")
        self.assertEqual(edge[0]["postcode_district"], "M1")
        self.assertTrue(edge[0]["has_company_logo"])
        self.assertEqual(edge[0]["logo_host"], "cdn.example.com")
        self.assertIsNone(edge[1]["job_url_host"])
        self.assertEqual(edge[1]["job_key"], "not a url")
        self.assertIsNone(edge[1]["search_keyword"])
        self.assertIsNone(edge[1]["search_location"])
        self.assertIsNone(edge[1]["posted_age_days"])
        self.assertIsNone(edge[1]["salary_min"])
        self.assertIsNone(edge[1]["salary_period"])
        self.assertFalse(edge[1]["salary_is_range"])
        self.assertIsNone(edge[1]["postcode"])
        self.assertFalse(edge[1]["has_company_logo"])
        self.assertIsNone(edge[1]["logo_host"])
        self.assertEqual(caterer_jobs_cli.normalize_rows([SENTINEL]), [])
        self.assertEqual(caterer_jobs_cli.normalize_rows([]), [])
        malformed = caterer_jobs_cli.normalize_rows([{"not": "a job"}])
        self.assertEqual(malformed[0]["records_returned"], 1)
        self.assertIsNone(malformed[0]["job_key"])

    def test_csv_output(self) -> None:
        rows = caterer_jobs_cli.normalize_rows(RAW_ROWS)
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "jobs.csv"
            caterer_jobs_cli.write_csv(rows, str(path))
            with path.open(encoding="utf-8", newline="") as handle:
                parsed = list(csv.DictReader(handle))
        self.assertEqual(len(parsed), 3)
        self.assertEqual(
            list(parsed[0].keys()),
            caterer_jobs_cli.ACTOR_FIELDS + caterer_jobs_cli.DERIVED_FIELDS,
        )
        self.assertEqual(parsed[0]["job_id"], "108466252")
        self.assertEqual(parsed[0]["work_from_home"], "false")
        self.assertEqual(parsed[0]["salary"], "")
        self.assertEqual(parsed[0]["salary_min"], "")
        self.assertEqual(parsed[0]["salary_is_range"], "false")
        self.assertEqual(parsed[0]["postcode"], "SW12 8NB")
        self.assertEqual(parsed[0]["job_key"], "108466252")
        self.assertEqual(parsed[0]["posted_age_days"], "2")
        self.assertEqual(parsed[0]["has_company_logo"], "false")
        self.assertEqual(parsed[1]["salary"], "£15 per hour")
        self.assertEqual(parsed[1]["salary_min"], "15")
        self.assertEqual(parsed[1]["salary_period"], "hour")
        self.assertEqual(parsed[1]["postcode"], "")
        self.assertEqual(parsed[2]["salary_min"], "17.37")
        self.assertEqual(parsed[2]["postcode"], "SE1 7FX")
        self.assertEqual(parsed[2]["posted_age_days"], "7")

    def test_cli_dry_run_matches_python_and_node(self) -> None:
        args = [
            "--url",
            "https://www.caterer.com/jobs/chef/in-london",
            "--keyword",
            "sous chef",
            "--location",
            "London",
            "--max-results",
            "20",
            "--max-charge",
            "0.05",
            "--timeout",
            "120",
            "--dry-run",
        ]
        py = subprocess.run(
            [sys.executable, "python/caterer_jobs_cli.py", *args],
            cwd=ROOT,
            text=True,
            capture_output=True,
            check=True,
        )
        node = subprocess.run(
            ["node", "node/caterer_jobs_cli.mjs", *args],
            cwd=ROOT,
            text=True,
            capture_output=True,
            check=True,
        )
        py_payload = json.loads(py.stdout)
        node_payload = json.loads(node.stdout)
        self.assertEqual(py_payload, node_payload)
        self.assertEqual(
            py_payload["input"],
            {
                "searchUrls": ["https://www.caterer.com/jobs/chef/in-london"],
                "keyword": "sous chef",
                "location": "London",
                "maxResults": 20,
            },
        )
        self.assertAlmostEqual(py_payload["max_total_charge_usd"], 0.05, places=6)
        self.assertAlmostEqual(py_payload["estimated_max_charge_usd"], 0.12005, places=6)
        self.assertEqual(py_payload["estimated_max_rows"], 40)
        self.assertIn("memory=512", py_payload["url"])
        self.assertIn("maxTotalChargeUsd=0.05000", py_payload["url"])
        self.assertIn("timeout=120", py_payload["url"])

    def test_cli_default_dry_run_and_errors(self) -> None:
        for cmd in (
            [sys.executable, "python/caterer_jobs_cli.py", "--dry-run"],
            ["node", "node/caterer_jobs_cli.mjs", "--dry-run"],
        ):
            result = subprocess.run(cmd, cwd=ROOT, text=True, capture_output=True, check=True)
            payload = json.loads(result.stdout)
            self.assertEqual(
                payload["input"],
                {"searchUrls": [caterer_jobs_cli.DEFAULT_URL], "maxResults": 3},
            )
            self.assertAlmostEqual(payload["max_total_charge_usd"], 0.00905, places=6)
            self.assertEqual(payload["estimated_max_rows"], 3)
        for cmd in (
            [sys.executable, "python/caterer_jobs_cli.py", "--keyword", "   ", "--dry-run"],
            ["node", "node/caterer_jobs_cli.mjs", "--keyword", "   ", "--dry-run"],
        ):
            result = subprocess.run(cmd, cwd=ROOT, text=True, capture_output=True, check=True)
            self.assertEqual(
                json.loads(result.stdout)["input"],
                {"searchUrls": [caterer_jobs_cli.DEFAULT_URL], "maxResults": 3},
            )
        for cmd in (
            [sys.executable, "python/caterer_jobs_cli.py", "--keyword", "chef", "--location", "London", "--dry-run"],
            ["node", "node/caterer_jobs_cli.mjs", "--keyword", "chef", "--location", "London", "--dry-run"],
        ):
            result = subprocess.run(cmd, cwd=ROOT, text=True, capture_output=True, check=True)
            payload = json.loads(result.stdout)
            self.assertEqual(payload["input"], {"keyword": "chef", "location": "London", "maxResults": 3})
            self.assertAlmostEqual(payload["max_total_charge_usd"], 0.00905, places=6)
        for cmd in (
            [sys.executable, "python/caterer_jobs_cli.py", "--memory", "2048", "--dry-run"],
            ["node", "node/caterer_jobs_cli.mjs", "--memory", "2048", "--dry-run"],
            [sys.executable, "python/caterer_jobs_cli.py", "--max-charge", "0", "--dry-run"],
            ["node", "node/caterer_jobs_cli.mjs", "--max-charge", "0", "--dry-run"],
            [sys.executable, "python/caterer_jobs_cli.py", "--url", "not-a-url", "--dry-run"],
            ["node", "node/caterer_jobs_cli.mjs", "--url", "not-a-url", "--dry-run"],
        ):
            result = subprocess.run(cmd, cwd=ROOT, text=True, capture_output=True)
            self.assertEqual(result.returncode, 2)
            self.assertIn("Input error", result.stderr)
        env = {key: value for key, value in os.environ.items() if key != "APIFY_TOKEN"}
        for cmd in (
            [sys.executable, "python/caterer_jobs_cli.py"],
            ["node", "node/caterer_jobs_cli.mjs"],
        ):
            result = subprocess.run(cmd, cwd=ROOT, text=True, capture_output=True, env=env)
            self.assertEqual(result.returncode, 2)
            self.assertIn("Missing APIFY_TOKEN", result.stderr)

    def test_sample_output_and_snapshot_contract(self) -> None:
        self.assertEqual(
            json.loads((ROOT / "examples/sample-input.json").read_text(encoding="utf-8")),
            {"searchUrls": ["https://www.caterer.com/jobs/chef/in-london"], "maxResults": 3},
        )
        self.assertEqual(len(SAMPLE), 3)
        self.assertEqual(
            [row["job_id"] for row in SAMPLE],
            ["108466252", "108318669", "108430574"],
        )
        self.assertEqual(
            [row["company"] for row in SAMPLE],
            ["Elior", "Accent Catering Services Ltd", "Compass Group"],
        )
        snapshot = json.loads(
            (ROOT / "schema/actor-snapshot.json").read_text(encoding="utf-8")
        )
        self.assertEqual(snapshot["actor"]["id"], "IrQYZoSv7qo0UTu2E")
        self.assertEqual(snapshot["actor"]["fullName"], "benthepythondev/caterer-jobs-scraper")
        self.assertEqual(snapshot["actor"]["title"], "Caterer Jobs Scraper - UK Hospitality Hiring")
        self.assertAlmostEqual(
            snapshot["pricing"]["apify-actor-start"]["FREE"], 0.00005, places=7
        )
        self.assertAlmostEqual(
            snapshot["pricing"]["apify-actor-start"]["GOLD"], 0.00004, places=7
        )
        self.assertAlmostEqual(
            snapshot["pricing"]["apify-default-dataset-item"]["FREE"], 0.003, places=7
        )
        self.assertAlmostEqual(
            snapshot["pricing"]["apify-default-dataset-item"]["GOLD"], 0.0024, places=7
        )
        self.assertEqual(
            set(snapshot["pricing"]["apify-default-dataset-item"]),
            {"FREE", "BRONZE", "SILVER", "GOLD", "PLATINUM", "DIAMOND"},
        )
        self.assertAlmostEqual(
            snapshot["pricing"]["apify-default-dataset-item"]["DIAMOND"], 0.0024, places=7
        )
        self.assertEqual(snapshot["storeOffer"], "from $2.40 / 1,000 results")
        self.assertEqual(snapshot["sampleRun"]["runId"], "Dxr0MrGoq0U58RNgf")
        self.assertEqual(snapshot["sampleRun"]["datasetId"], "LZrQUcXikdBYuZeiZ")
        self.assertEqual(snapshot["sampleRun"]["rows"], 3)
        self.assertEqual(snapshot["sampleRun"]["buildNumber"], "1.0.2")
        self.assertEqual(snapshot["defaultRunOptions"]["memoryMbytes"], 512)
        self.assertEqual(snapshot["defaultRunOptions"]["timeoutSecs"], 300)
        self.assertEqual(snapshot["verifiedAt"], "2026-12-17")

    def test_schema_copies_are_valid(self) -> None:
        input_schema = json.loads(
            (ROOT / "schema/input-schema.json").read_text(encoding="utf-8")
        )
        properties = input_schema["properties"]
        self.assertEqual(
            properties["searchUrls"]["default"],
            ["https://www.caterer.com/jobs/chef/in-london"],
        )
        self.assertEqual(
            properties["searchUrls"]["prefill"],
            ["https://www.caterer.com/jobs/chef/in-london"],
        )
        self.assertEqual(properties["searchUrls"]["maxItems"], 10)
        self.assertEqual(properties["maxResults"]["default"], 50)
        self.assertEqual(properties["maxResults"]["prefill"], 25)
        self.assertEqual(properties["maxResults"]["minimum"], 1)
        self.assertEqual(properties["maxResults"]["maximum"], 2000)
        self.assertTrue(properties["useResidentialProxy"]["default"])
        self.assertEqual(properties["domain"]["default"], "www.caterer.com")
        self.assertEqual(input_schema["required"], [])
        dataset_schema = json.loads(
            (ROOT / "schema/dataset-schema.json").read_text(encoding="utf-8")
        )
        self.assertIn("overview", dataset_schema["views"])
        output_schema = json.loads(
            (ROOT / "schema/output-schema.json").read_text(encoding="utf-8")
        )
        self.assertIn("results", output_schema["properties"])

    def test_readme_and_skill_contract(self) -> None:
        readme = (ROOT / "README.md").read_text(encoding="utf-8")
        for needle in (
            "https://apify.com/benthepythondev/caterer-jobs-scraper",
            "python/caterer_jobs_cli.py",
            "node/caterer_jobs_cli.mjs",
            "maxTotalChargeUsd",
            "searchUrls",
            "maxResults",
            "caterer.com",
            "job_key",
            "salary_min",
            "posted_age_days",
            "postcode",
            "0.00905",
            "0.06005",
            "6.00005",
            "108466252",
            "Dxr0MrGoq0U58RNgf",
        ):
            self.assertIn(needle, readme)
        skill = (
            ROOT / "skills/caterer-jobs-scraper-starter/SKILL.md"
        ).read_text(encoding="utf-8")
        self.assertTrue(skill.startswith("---\nname: caterer-jobs-scraper-starter\n"))
        llms = (ROOT / "llms.txt").read_text(encoding="utf-8")
        self.assertIn("Caterer Jobs Scraper", llms)
        self.assertIn("searchUrls", llms)
        self.assertIn("job_key", llms)
        self.assertIn("no_results", llms)
        self.assertIn("caterer.com", llms)


if __name__ == "__main__":
    unittest.main()
