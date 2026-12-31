# AGENTS.md — PayParity EU Kit

Repo-level rules for AI coding agents working in `TrainStanding272/pay-parity-eu-kit`.

## 1. Strict Industry & Brand Isolation
- Completely standalone venture repository. Zero links, emails, slugs, or references to unrelated brands or repositories.
- Support URL: `https://github.com/TrainStanding272/pay-parity-eu-kit/issues`.

## 2. Zero-PII & Security Guardrails
- 100% client-side static tool (`site/`); anonymised CSV only, zero server upload, zero cookies, privacy-first cookieless counts only, zero personal emails or external Drive/Docs/Sheets links.
- Keep non-legal planning disclaimer visible on the site, PDF, workbook, and Gumroad listing.

## 3. Workbook & Formula Quality
- Macro-free `.xlsx` only, recalculated via LibreOffice headless with zero Excel error tokens (`#REF!`, `#NAME?`, `#VALUE!`, `#DIV/0!`, `#N/A`, `#NUM!`, `Err:`).
- Keep Directive (EU) 2023/970 Art. 9 quartile, >=5% trigger, Art. 10 6-month remedy, and Art. 7 2-month deadline formulas accurate.

## 4. Plain English Copy & Listing Gate
- Zero em-dashes (`—`) in Gumroad name/summary; all Discover tags `<= 19` chars.

## 5. Token-Burn Hygiene
- Pipe verbose build/test output through `tail -n 30` or failure `grep`. Use `.antigravityignore` and git-ignored `HANDOFF.md`.
