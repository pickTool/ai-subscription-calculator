# AI subscription calculator

Estimate how much staff time an AI tool frees up after review, how long it takes to cover rollout costs, and how the answer changes when a team spends longer checking the output.

Run the calculator offline with Python 3.10 or newer. It uses only the standard library and makes no network requests. For a quick estimate in a browser, use [PickTool’s AI ROI calculator](https://picktool.io/ai-roi-calculator). This command-line version adds separate inputs for review time and one-time rollout costs.

## Try a five-person team

Save `ai_roi.py` and run the following in the same directory.

```sh
python ai_roi.py --users 5 --saved-min 45 --review-min 15 --hourly-value 30 --monthly-cost 100 --rollout-cost 450 --currency EUR
```

Each person saves 45 minutes per week and spends 15 of those minutes reviewing the output. The team values a working hour at €30, pays €100 per month for all seats and spends €450 once on setup.

| Result | Estimate |
| --- | ---: |
| Usable team hours per month | 10.83 |
| Monthly time value after review | €325.00 |
| Monthly value after the subscription | €225.00 |
| First-year cost with rollout | €1,650.00 |
| First-year net value | €2,250.00 |
| First-year ROI | 136.36% |
| Time to recover the rollout cost | 2 months |

Change `--review-min 15` to `--review-min 35` while keeping the other inputs fixed. The team still saves time, but the first-year net value drops to **−€350**. At that rate the €450 rollout takes 54 months to recover. A short trial that measures checking time can change a renewal decision.

## Use your own numbers

| Flag | Meaning |
| --- | --- |
| `--users` | Number of people who use the tool |
| `--saved-min` | Minutes saved per person per week before additional review |
| `--review-min` | Additional minutes each person spends checking or correcting output each week, default 0 |
| `--hourly-value` | Value of an hour of work |
| `--monthly-cost` | Total monthly subscription across all seats |
| `--rollout-cost` | One-time setup and training cost, default 0 |
| `--currency` | Three-letter display label, default USD. Use the same currency throughout. |
| `--json` | Print machine-readable output with decimal strings and nulls for unavailable ratios or payback periods |

If your time measurement already includes review, leave review minutes at zero. Reclaimed time only becomes a cash saving if the team can actually reduce spend.

## How it works

1. Annual hours equal weekly minutes saved after review × users × 52 ÷ 60.
2. Monthly net value equals annual hours × hourly value ÷ 12, less the monthly bill.
3. First-year net value equals 12 times that monthly amount, less the one-time rollout.
4. First-year ROI divides first-year net value by the combined subscription and rollout cost. When that cost is zero, the ratio is undefined.
5. Rollout payback divides the one-time cost by positive monthly net value. A negative monthly margin never pays back. At exactly zero monthly margin, only a zero rollout breaks even.

Decimal arithmetic preserves intermediate precision. Displayed figures round to two decimal places, with halves rounded away from zero. The estimate assumes a constant team size, workload and price for all 52 weeks.

## Check the calculations

With both Python files in the same directory, run `python -m unittest -v`. Tests cover zero prices, review time exceeding the original saving, fractional amounts, invalid inputs and payback beyond the first year.

Developed by PickTool with AI assistance.
