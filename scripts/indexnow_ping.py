#!/usr/bin/env python3
"""Ping IndexNow API after GitHub Pages deploy for PayParity EU Kit."""

from __future__ import annotations

import json
import sys
import urllib.error
import urllib.request

HOST = "trainstanding272.github.io"
KEY = "9c2f5a8e1d4b4076a3e9c8f1b2d5a4e7"
URLS = ["https://trainstanding272.github.io/pay-parity-eu-kit/"]


def main() -> None:
    payload = json.dumps({
        "host": HOST,
        "key": KEY,
        "keyLocation": f"https://{HOST}/pay-parity-eu-kit/{KEY}.txt",
        "urlList": URLS,
    }).encode("utf-8")
    req = urllib.request.Request(
        "https://api.indexnow.org/IndexNow",
        data=payload,
        headers={"Content-Type": "application/json; charset=utf-8"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=15) as resp:
            print(f"IndexNow status: {resp.status}")
    except urllib.error.HTTPError as exc:
        print(f"IndexNow HTTP {exc.code}")
        sys.exit(0)
    except Exception as exc:
        print(f"IndexNow warning: {exc}")
        sys.exit(0)


if __name__ == "__main__":
    main()
