# PayParity EU Kit

Free 100% browser-only anonymised CSV gender pay-gap analyser for Directive (EU) 2023/970 Article 9 reporting. Zero server uploads, zero PII.

- **Live tool:** https://trainstanding272.github.io/pay-parity-eu-kit/
- **Companion Excel Pack (£24.99 one-off):** https://gumroad.com/l/eu-pay-transparency-2023-970-gap-analyser-pack
- **Support & issues:** https://github.com/TrainStanding272/pay-parity-eu-kit/issues

## Features
- Computes Art. 9 mean/median base pay gap, complementary/variable pay gap, % receiving variable pay, and Q1-Q4 pay quartiles.
- Flags any job category with a `>=5%` gender pay gap and triggers the Art. 10 6-month joint pay assessment checklist.
- Exports anonymised CSV and JSON compliance summaries directly in the browser.
- Companion macro-free 5-sheet Excel pack verified via LibreOffice Calc recalculation.

## Run Tests Locally
```bash
python3 scripts/build_pack.py
python3 -m unittest discover -s tests -q | tail -n 20
```

Disclaimer: Informational planning utility only. Not legal, HR, or regulatory advice.
