import os
import tempfile
import unittest
from datetime import date
from unittest.mock import patch

from hub import seo_opportunity_discovery as discovery


class SEOOpportunityDiscoveryTests(unittest.TestCase):
    def test_period_uses_28_complete_days_with_lag(self):
        start, end = discovery.period_dates(date(2026, 12, 1))
        self.assertEqual(start, "2026-11-01")
        self.assertEqual(end, "2026-11-28")

    def test_prioritizes_real_query_page_pairs(self):
        rows = [
            {"keys": ["kids art classes", "https://example.com/classes"], "clicks": 3, "impressions": 180, "ctr": 0.0167, "position": 7.2},
            {"keys": ["craft activities", "https://example.com/blog"], "clicks": 1, "impressions": 90, "ctr": 0.0111, "position": 14.0},
            {"keys": ["too sparse", "https://example.com/sparse"], "clicks": 0, "impressions": 4, "ctr": 0, "position": 6},
            {"keys": ["missing position", "https://example.com/no-position"], "clicks": 1, "impressions": 80, "ctr": 0.01, "position": 0},
        ]
        result = discovery.build_opportunities(rows)
        self.assertEqual(len(result), 2)
        self.assertEqual(result[0]["query"], "kids art classes")
        self.assertEqual(result[0]["category"], "near_page_one")
        self.assertEqual(result[1]["category"], "page_two")
        self.assertGreater(result[0]["priority_score"], 0)

    def test_ignores_malformed_rows(self):
        rows = [
            {"keys": ["x"], "impressions": 100},
            {"keys": ["y", "https://example.com"], "impressions": "bad", "position": 2},
            None,
        ]
        self.assertEqual(discovery.build_opportunities(rows), [])

    def test_missing_credentials_creates_configuration_report_without_network(self):
        with tempfile.TemporaryDirectory() as directory:
            with patch.object(discovery, "REPORT_DIR", __import__("pathlib").Path(directory)), patch.dict(
                os.environ,
                {"GSC_OAUTH_CLIENT_ID": "", "GSC_OAUTH_CLIENT_SECRET": "", "GSC_OAUTH_REFRESH_TOKEN": ""},
                clear=False,
            ):
                with patch.object(discovery, "refresh_access_token") as refresh:
                    self.assertEqual(discovery.main(), 0)
                    refresh.assert_not_called()
            import json
            with open(directory + "/seo-opportunities.json", encoding="utf-8") as handle:
                report = json.load(handle)
            self.assertEqual(report["status"], "needs_configuration")
            self.assertEqual(report["opportunities"], [])

    def test_oauth_refresh_requires_access_token(self):
        class Response:
            def raise_for_status(self):
                return None
            def json(self):
                return {}
        class HTTP:
            @staticmethod
            def post(*args, **kwargs):
                return Response()
        with self.assertRaises(RuntimeError):
            discovery.refresh_access_token("id", "secret", "refresh", http=HTTP)

    def test_quota_exhaustion_is_visible(self):
        class Response:
            status_code = 429
        class HTTP:
            @staticmethod
            def post(*args, **kwargs):
                return Response()
        with self.assertRaisesRegex(RuntimeError, "quota/rate limit"):
            discovery.fetch_search_analytics("token", "https://example.com/", "2026-01-01", "2026-01-28", http=HTTP)


if __name__ == "__main__":
    unittest.main()
