import io
import json
import unittest
from contextlib import redirect_stderr, redirect_stdout

from ai_roi import calculate, main


class CalculatorTests(unittest.TestCase):
    def estimate(self, **changes):
        options = dict(users=5, saved_min=45, review_min=15, hourly_value="30",
                       monthly_cost="100", rollout_cost="450", currency="eur")
        return calculate(**(options | changes))

    def test_realistic_team(self):
        self.assertEqual(self.estimate(), {
            "currency": "EUR",
            "monthly_gross_hours": "16.25",
            "monthly_review_hours": "5.42",
            "monthly_net_hours": "10.83",
            "monthly_gross_value": "487.50",
            "monthly_review_value": "162.50",
            "monthly_value_after_review": "325.00",
            "monthly_net_value": "225.00",
            "first_year_cost": "1650.00",
            "first_year_net_value": "2250.00",
            "first_year_roi_percent": "136.36",
            "payback_months": "2.00",
        })

    def test_free_tool(self):
        r = self.estimate(monthly_cost=0, rollout_cost=0)
        self.assertIsNone(r["first_year_roi_percent"])
        self.assertEqual(r["payback_months"], "0.00")
        self.assertEqual(r["first_year_net_value"], "3900.00")

    def test_only_rollout_cost(self):
        r = self.estimate(monthly_cost=0, rollout_cost=650)
        self.assertEqual(r["first_year_roi_percent"], "500.00")
        self.assertEqual(r["payback_months"], "2.00")

    def test_review_can_exceed_savings(self):
        r = self.estimate(review_min=75, rollout_cost=0)
        self.assertEqual(r["monthly_net_value"], "-425.00")
        self.assertIsNone(r["payback_months"])

    def test_exact_recurring_break_even(self):
        self.assertIsNone(self.estimate(monthly_cost=325)["payback_months"])
        r = self.estimate(monthly_cost=325, rollout_cost=0)
        self.assertEqual(r["payback_months"], "0.00")
        self.assertEqual(r["first_year_roi_percent"], "0.00")

    def test_rollout_may_take_longer_than_a_year(self):
        r = self.estimate(rollout_cost=5400)
        self.assertEqual(r["payback_months"], "24.00")
        self.assertEqual(r["first_year_net_value"], "-2700.00")

    def test_no_intermediate_rounding(self):
        r = calculate(users=1, saved_min=1, hourly_value="1.50", monthly_cost="0.10")
        self.assertEqual(r["monthly_net_value"], "0.01")
        self.assertEqual(r["first_year_net_value"], "0.10")
        self.assertEqual(r["first_year_roi_percent"], "8.33")

    def test_half_up(self):
        r = self.estimate(rollout_cost="450.005")
        self.assertEqual(r["first_year_cost"], "1650.01")

    def test_invalid_inputs(self):
        for kw in [dict(users=0), dict(users=1.5), dict(saved_min=10081),
                   dict(review_min=-1), dict(monthly_cost="NaN"),
                   dict(rollout_cost="1e200"), dict(hourly_value="infinity"),
                   dict(currency="$"), dict(monthly_cost="abc")]:
            with self.subTest(kw=kw), self.assertRaises(ValueError):
                self.estimate(**kw)

    def test_cli_json(self):
        buf = io.StringIO()
        with redirect_stdout(buf):
            main("--users 2 --saved-min 60 --hourly-value 25 --monthly-cost 0 --json".split())
        r = json.loads(buf.getvalue())
        self.assertEqual(r["first_year_net_value"], "2600.00")
        self.assertIsNone(r["first_year_roi_percent"])

    def test_cli_invalid(self):
        with redirect_stderr(io.StringIO()), self.assertRaises(SystemExit) as error:
            main("--users 0 --saved-min 10 --hourly-value 10 --monthly-cost 5".split())
        self.assertEqual(error.exception.code, 2)


if __name__ == "__main__":
    unittest.main()
