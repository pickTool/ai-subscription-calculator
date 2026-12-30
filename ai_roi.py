"""Estimate the time value of an AI subscription. Requires only Python 3.10+."""

import argparse
import json
import re
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP, localcontext


def _number(value, name, limit):
    try:
        number = Decimal(str(value))
    except InvalidOperation:
        raise ValueError(f"{name} must be a number") from None
    if not number.is_finite() or number < 0 or number > limit:
        raise ValueError(f"{name} must be between 0 and {limit}")
    if number.as_tuple().exponent < -6:
        raise ValueError(f"{name} supports up to six decimal places")
    return number if number else Decimal(0)


def calculate(*, users, saved_min, hourly_value, monthly_cost, review_min=0,
              rollout_cost=0, currency="USD"):
    """Return a JSON-ready estimate. All monetary inputs use the same currency.

    Minutes are weekly per person. Subscription and rollout costs cover the
    entire team. A null ratio or payback time means there is no finite result.
    """
    if type(users) is not int or not 1 <= users <= 1_000_000_000:
        raise ValueError("users must be a whole number from 1 to 1000000000")
    if not isinstance(currency, str) or not re.fullmatch("[A-Za-z]{3}", currency):
        raise ValueError("currency must be a three-letter label such as EUR")
    saved = _number(saved_min, "saved-min", 7 * 24 * 60)
    review = _number(review_min, "review-min", 7 * 24 * 60)
    rate = _number(hourly_value, "hourly-value", 10**15)
    subscription = _number(monthly_cost, "monthly-cost", 10**15)
    rollout = _number(rollout_cost, "rollout-cost", 10**15)

    with localcontext() as ctx:
        ctx.prec = 64
        # Keep values in minute-rate units until division. This avoids
        # rounding drift at break-even when an hour is split into thirds.
        gross_minutes = saved * users * 52
        review_minutes = review * users * 52
        net_minutes = gross_minutes - review_minutes
        annual_cost = subscription * 12 + rollout
        recurring_margin = net_minutes * rate - subscription * 12 * 60
        year_margin = recurring_margin - rollout * 60

        def shown(value):
            amount = value.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
            return str(amount) if amount else "0.00"

        if recurring_margin > 0:
            payback = shown(rollout * 12 * 60 / recurring_margin)
        elif recurring_margin == 0 and rollout == 0:
            payback = "0.00"
        else:
            payback = None

        return {
            "currency": currency.upper(),
            "monthly_gross_hours": shown(gross_minutes / 720),
            "monthly_review_hours": shown(review_minutes / 720),
            "monthly_net_hours": shown(net_minutes / 720),
            "monthly_gross_value": shown(gross_minutes * rate / 720),
            "monthly_review_value": shown(review_minutes * rate / 720),
            "monthly_value_after_review": shown(net_minutes * rate / 720),
            "monthly_net_value": shown(recurring_margin / 720),
            "first_year_cost": shown(annual_cost),
            "first_year_net_value": shown(year_margin / 60),
            "first_year_roi_percent": (
                shown(year_margin * 100 / (annual_cost * 60)) if annual_cost else None
            ),
            "payback_months": payback,
        }


def _report(result):
    unit = result["currency"]
    roi = result["first_year_roi_percent"]
    payback = result["payback_months"]
    print(f"Monthly team estimate ({unit}, 52 weeks per year)")
    for key, label in [("gross", "Gross time saved"), ("review", "Review time"),
                       ("net", "Time after review")]:
        hours = result[f"monthly_{key}_hours"]
        value = result["monthly_value_after_review" if key == "net"
                       else f"monthly_{key}_value"]
        print(f"  {label:<23} {hours:>9} h   {value:>12} {unit}")
    print(f"  After subscription         {result['monthly_net_value']} {unit}")
    print("First year")
    print(f"  Subscription + rollout     {result['first_year_cost']} {unit}")
    print(f"  Net time value             {result['first_year_net_value']} {unit}")
    print("  ROI                        " + (roi + "%" if roi else "N/A (zero cost)"))
    print("  Rollout break-even         " +
          (payback + " months" if payback else "never at this rate"))
    print("Time value is an estimate. Actual cash savings may differ.")


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--users", required=True, type=int, help="number of people using the tool")
    parser.add_argument("--saved-min", required=True, help="gross minutes saved per person per week")
    parser.add_argument("--review-min", default="0", help="extra review minutes per person per week (default 0)")
    parser.add_argument("--hourly-value", required=True, help="value of one person's hour")
    parser.add_argument("--monthly-cost", required=True, help="monthly subscription for the whole team")
    parser.add_argument("--rollout-cost", default="0", help="one-time team setup and training cost (default 0)")
    parser.add_argument("--currency", default="USD", help="three-letter label only, no conversion (default USD)")
    parser.add_argument("--json", action="store_true", help="decimal strings and null for unavailable results")
    args = vars(parser.parse_args(argv))
    as_json = args.pop("json")
    try:
        result = calculate(**args)
    except ValueError as exc:
        parser.error(str(exc))
    if as_json:
        print(json.dumps(result, indent=2))
    else:
        _report(result)


if __name__ == "__main__":
    main()
