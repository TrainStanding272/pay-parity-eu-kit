#!/usr/bin/env python3
"""Optional zero-PII analytics injector for GitHub Pages deploy (no-op unless configured)."""

from __future__ import annotations

import html
import json
import os
import sys


def main() -> None:
    index_path = sys.argv[1] if len(sys.argv) > 1 else "site/index.html"
    gc_url = os.environ.get("GOATCOUNTER_URL", "").strip()
    cf_token = os.environ.get("CF_ANALYTICS_TOKEN", "").strip()

    if not gc_url and not cf_token:
        print("Analytics not configured (GOATCOUNTER_URL / CF_ANALYTICS_TOKEN unset); deploying untouched.")
        return

    with open(index_path, encoding="utf-8") as fh:
        doc = fh.read()

    snippets: list[str] = []
    if gc_url and gc_url.lower() not in {"off", "none", "false", "0"} and "data-goatcounter=" not in doc:
        snippets.append(f'  <script data-goatcounter="{html.escape(gc_url)}" async src="https://gc.zgo.at/count.js"></script>')
    if cf_token and "static.cloudflareinsights.com/beacon.min.js" not in doc:
        beacon_cfg = html.escape(json.dumps({"token": cf_token}))
        snippets.append(
            f'  <script defer src="https://static.cloudflareinsights.com/beacon.min.js" data-cf-beacon="{beacon_cfg}"></script>'
        )

    if not snippets:
        print("Analytics snippets already present; no changes.")
        return

    marker = "</head>"
    if marker not in doc:
        raise RuntimeError(f"Missing {marker} in {index_path}")

    updated = doc.replace(marker, "\n".join(snippets) + "\n" + marker, 1)
    with open(index_path, "w", encoding="utf-8") as fh:
        fh.write(updated)
    print(f"Injected {len(snippets)} analytics snippet(s) into {index_path}.")


if __name__ == "__main__":
    main()
