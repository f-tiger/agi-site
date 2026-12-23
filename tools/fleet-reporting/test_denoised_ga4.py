import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

from collect import private_path  # noqa: E402
from denoised_ga4 import (  # noqa: E402
    BOT_RESOLUTIONS,
    DATACENTER_CITIES,
    build_clean_filter,
    build_direct_win1920_audit_filter,
    build_external_non_direct_filter,
    collect_denoised_4sites,
    render_markdown,
)
from google_ga4 import ReadFailure  # noqa: E402


class FakeReader:
    def __init__(self, fail_pid=None):
        self.fail_pid = fail_pid
        self.calls = []

    def request(self, api, path, body=None, params=None):
        self.calls.append((api, path, body))
        if self.fail_pid and f"properties/{self.fail_pid}:runReport" == path:
            raise ReadFailure("google_http_403_PERMISSION_DENIED")
        dims = [d["name"] for d in (body or {}).get("dimensions", [])]
        mets = [m["name"] for m in (body or {}).get("metrics", [])]
        if not dims:
            return {
                "dimensionHeaders": [],
                "metricHeaders": [{"name": m} for m in mets],
                "rows": [{"dimensionValues": [], "metricValues": [{"value": "200"}, {"value": "240"}, {"value": "120"}, {"value": "8600.5"}, {"value": "310"}, {"value": "900"}, {"value": "4"}][: len(mets)]}],
            }
        if dims == ["hostName", "pagePath"]:
            return {
                "dimensionHeaders": [{"name": "hostName"}, {"name": "pagePath"}],
                "metricHeaders": [{"name": m} for m in mets],
                "rows": [
                    {
                        "dimensionValues": [{"value": "getecoback.com"}, {"value": "/waeschetrockner-oder-luftentfeuchter.html"}],
                        "metricValues": [{"value": "40"}, {"value": "45"}, {"value": "30"}, {"value": "2400"}, {"value": "52"}, {"value": "150"}, {"value": "2"}][: len(mets)],
                    }
                ],
            }
        if dims == ["sessionSourceMedium"]:
            return {
                "dimensionHeaders": [{"name": "sessionSourceMedium"}],
                "metricHeaders": [{"name": m} for m in mets],
                "rows": [
                    {
                        "dimensionValues": [{"value": "bing / organic"}],
                        "metricValues": [{"value": "41"}, {"value": "44"}, {"value": "35"}, {"value": "3990"}, {"value": "60"}, {"value": "200"}, {"value": "2"}][: len(mets)],
                    }
                ],
            }
        return {
            "dimensionHeaders": [{"name": d} for d in dims],
            "metricHeaders": [{"name": m} for m in mets],
            "rows": [
                {
                    "dimensionValues": [{"value": "affiliate_click"} for _ in dims],
                    "metricValues": [{"value": "15"}, {"value": "13"}][: len(mets)],
                }
            ],
        }


class DenoisedGA4Tests(unittest.TestCase):
    def test_clean_filter_excludes_bots_and_scopes_hosts(self):
        flt = build_clean_filter(("getecoback.com",))
        exprs = flt["andGroup"]["expressions"]
        self.assertIn("1600x1600", BOT_RESOLUTIONS)
        for city in ("Quincy", "Puteaux", "Reston", "Tallahassee", "Waukesha"):
            self.assertIn(city, DATACENTER_CITIES)
        self.assertEqual(exprs[0]["notExpression"]["filter"]["inListFilter"]["values"], list(BOT_RESOLUTIONS))
        self.assertEqual(exprs[1]["notExpression"]["filter"]["inListFilter"]["values"], list(DATACENTER_CITIES))
        self.assertEqual(exprs[-1]["filter"]["inListFilter"]["values"], ["getecoback.com"])
        raw = str(exprs)
        self.assertIn("Linux", raw)
        self.assertIn("1440x900", raw)
        self.assertIn("390x844", raw)
        self.assertIn("/analytics-assets/", raw)
        ext = build_external_non_direct_filter(("getecoback.com",))
        self.assertEqual(ext["andGroup"]["expressions"][-1]["notExpression"]["filter"]["fieldName"], "sessionDefaultChannelGroup")
        w19 = build_direct_win1920_audit_filter(("getecoback.com",))
        self.assertIn("1920x1080", str(w19))

    def test_collect_computes_avg_engagement_and_markdown(self):
        reader = FakeReader()
        rep = collect_denoised_4sites(reader=reader, days=28)
        self.assertEqual(rep["status"], "success")
        self.assertIn("source", rep["sites"])
        self.assertEqual(rep["sites"]["source"]["hosts"], ["source.agiscorecard.com"])
        self.assertEqual(rep["sites"]["source"]["property_id"], "571005029")
        eco = rep["sites"]["eco"]
        self.assertEqual(eco["clean_summary"]["activeUsers"], 200)
        self.assertEqual(eco["clean_summary"]["avgEngagementSeconds"], 43.0)
        self.assertEqual(eco["external_summary"]["activeUsers"], 200)
        self.assertEqual(eco["direct_win1920_audit"]["activeUsers"], 200)
        self.assertEqual(eco["top_pages"][0]["avgEngagementSeconds"], 60.0)
        md = render_markdown(rep)
        self.assertIn("**200**", md)
        self.assertIn("**43.0s**", md)
        self.assertIn("Direct Win1920", md)

    def test_partial_failure_isolated_per_property(self):
        rep = collect_denoised_4sites(reader=FakeReader(fail_pid="547130808"), days=14)
        self.assertEqual(rep["status"], "partial")
        self.assertEqual(rep["sites"]["tds"]["status"], "failure")
        self.assertEqual(rep["sites"]["eco"]["status"], "success")

    def test_private_path_rejects_git_worktree_and_allows_tmp(self):
        with self.assertRaises(ValueError):
            private_path(HERE / "forbidden-output")
        with tempfile.TemporaryDirectory() as tmp:
            private_path(Path(tmp) / "report")


if __name__ == "__main__":
    unittest.main()
