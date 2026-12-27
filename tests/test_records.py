import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from routing_decider import assess_records
from tests.test_entrypoints import run


class Records(unittest.TestCase):
    def setUp(self):
        self.path = Path("examples/config/records.json")
        self.data = json.loads(self.path.read_text())
        self.a, self.b, self.c = self.data["cases"]
        self.first = self.a["attempts"][0]
        self.rates = self.data["models"]["elm"]["tariff"]["rates"]

    def test_installed_example(self):
        self.assertEqual(json.loads(run("--example-records").stdout), self.data)
        del self.data["synthetic"]
        self.assertTrue(assess_records(self.data)["synthetic"])
        cli = run("--records", str(self.path), "--json")
        self.assertEqual(cli.returncode, 0)
        self.assertEqual(json.loads(cli.stdout), assess_records(self.path))
        self.assertIn("rate.cache_write", run("--records", str(self.path)).stdout)
        self.assertEqual(run("--records", str(self.path), "--scenario", "default").returncode, 2)

    def test_known_spend_and_missing_rate(self):
        with patch("socket.socket", side_effect=AssertionError):
            result = assess_records(self.data)
        routine, complex_group = result["groups"]
        self.assertEqual(result["status"], "unpriced")
        self.assertNotIn("winner", result)
        self.assertEqual(routine["observed_bills_usd"], .02)
        self.assertEqual(routine["test_cost_usd"], .06)
        self.assertEqual(routine["projected_monthly_usd"], 48)
        read = routine["cases"][0]["attempts"][0]
        self.assertEqual(read["calculated_usd"], .019)
        self.assertEqual(read["bill_minus_calculated_usd"], .001)
        self.assertEqual(routine["mean_elapsed_ms"], 200)
        self.assertEqual(routine["stages"][1]["usage"]["input"], 16)
        self.assertEqual(complex_group["outcomes"], {"delivered": 1, "failed": 1})
        self.assertEqual(complex_group["support"], 2)
        self.assertEqual(complex_group["attempts"], 7)
        self.assertEqual(complex_group["failed"], 2)
        self.assertEqual(complex_group["mean_elapsed_ms"], 775)
        self.assertEqual(complex_group["observed_bills_usd"], .08)
        self.assertEqual(complex_group["priced_subtotal_usd"], .17)
        self.assertIsNone(complex_group["test_cost_usd"])
        self.assertEqual(complex_group["missing"][0]["fields"], ["rate.cache_write"])
        self.assertEqual([a["source"] for a in complex_group["cases"][0]["attempts"]],
                         ["bill", "bill", "bill", "bill", "effort", "tariff"])
        self.assertIsNone(complex_group["stages"][0]["usage"]["input"])

    def test_supplying_rate_and_weights_separately(self):
        self.rates["cache_write"] = 2
        group = assess_records(self.data)["groups"][1]
        self.assertEqual(group["test_cost_usd"], .192)
        self.assertIsNone(group["projected_monthly_usd"])
        self.b["monthly_requests"] = 99
        self.assertIsNone(assess_records(self.data)["groups"][1]["projected_monthly_usd"])
        self.c["monthly_requests"] = 1
        self.assertEqual(assess_records(self.data)["groups"][1]["projected_monthly_usd"], 16.852)
        del self.data["roles"]["reviewer"]
        group = assess_records(self.data)["groups"][1]
        self.assertEqual(group["missing"][0]["fields"], ["hourly_rate"])
        self.assertIsNone(group["projected_monthly_usd"])

    def test_zero_usage_cannot_create_free_work(self):
        self.first.pop("billed_usd")
        self.first["usage"] = dict.fromkeys(self.first["usage"], 0)
        group = assess_records(self.data)["groups"][0]
        self.assertEqual(group["missing"][0]["fields"], ["billing_basis"])
        self.assertIsNone(group["projected_monthly_usd"])
        self.first["billed_usd"] = 0
        self.assertEqual(assess_records(self.data)["groups"][0]["test_cost_usd"], .04)
        self.first.pop("usage")
        self.assertEqual(assess_records(self.data)["groups"][0]["observed_bills_usd"], 0)

    def test_unknown_counter_and_duplicate_fields(self):
        self.first["usage"].pop("input")
        self.assertEqual(assess_records(self.data)["groups"][0]["test_cost_usd"], .06)
        del self.first["billed_usd"]
        self.assertIn("usage.input", assess_records(self.data)["groups"][0]["missing"][0]["fields"])
        with TemporaryDirectory() as root:
            file = Path(root) / "double.json"
            file.write_text('{"currency":"USD","currency":"USD"}')
            with self.assertRaisesRegex(ValueError, "Duplicate"):
                assess_records(file)

    def test_invalid_inputs(self):
        for row, key, invalid in (
            (self.data, "time_unit", "s"), (self.data, "currency", "EUR"),
            (self.data, "cases", [self.a, self.a]), (self.a, "start_ms", 100),
            (self.a, "attempts", [self.first, self.first]), (self.a, "attempts", [self.first]),
            (self.a, "monthly_requests", -1), (self.first, "revision", "r7"),
            (self.first, "model", "unlisted"), (self.first, "prompt", "blocked"),
            (self.first, "usd", 3), (self.first, "billed_usd", -1),
            (self.first, "currency", "EUR"), (self.first["usage"], "output", 2.5),
            (self.first["usage"], "input", {"value": 1, "fallback": 20}),
            (self.data, "as_of", "2027-01-02")):
            with self.subTest(key=key), self.assertRaises(ValueError):
                old = row.get(key)
                row[key] = invalid
                try:
                    assess_records(self.data)
                finally:
                    if old is None:
                        del row[key]
                    else:
                        row[key] = old
