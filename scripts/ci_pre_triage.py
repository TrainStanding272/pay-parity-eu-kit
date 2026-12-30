#!/usr/bin/env python3
"""Optional redacted CI failure pre-triage via unbilled Google AI Studio Flash API."""

from __future__ import annotations

import argparse
import json
import os
import re
import urllib.error
import urllib.request

DEFAULT_MODEL = "gemini-3.8-flash"
LITE_MODEL = "gemini-3.5-flash-lite"
API_BASE = "https://generativelanguage.googleapis.com/v1beta/models"

_PEM_RE = re.compile(r"-----BEGIN [A-Z0-9 ]*PRIVATE KEY-----[\s\S]*?-----END [A-Z0-9 ]*PRIVATE KEY-----")
_GH_TOKEN_RE = re.compile(r"\b(?:gh[pousr]_[A-Za-z0-9_]{20,}|github_pat_[A-Za-z0-9_]{20,})\b")
_GOOGLE_KEY_RE = re.compile(r"\bAIza[0-9A-Za-z_-]{20,}\b")
_BEARER_RE = re.compile(r"\bBearer\s+[A-Za-z0-9._~+/=-]{12,}", re.IGNORECASE)
_SECRET_ASSIGN_RE = re.compile(
    r"(\b(?:[A-Z0-9_]*(?:API_KEY|ACCESS_TOKEN|REFRESH_TOKEN|CLIENT_SECRET|PRIVATE_KEY|SECRET|PASSWORD|TOKEN))\s*[:=]\s*)(['\"]?)([^\s'\"]{4,})\2"
)
_EMAIL_RE = re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b")


def redact_sensitive_text(raw_text: str) -> str:
    text = raw_text or ""
    text = _PEM_RE.sub("[REDACTED_PRIVATE_KEY]", text)
    text = _GH_TOKEN_RE.sub("[REDACTED_GH_TOKEN]", text)
    text = _GOOGLE_KEY_RE.sub("[REDACTED_GOOGLE_KEY]", text)
    text = _BEARER_RE.sub("Bearer [REDACTED_TOKEN]", text)
    text = _SECRET_ASSIGN_RE.sub(r"\1\2[REDACTED]\2", text)
    return _EMAIL_RE.sub("[REDACTED_EMAIL]", text)


def main() -> None:
    ap = argparse.ArgumentParser(description="Pre-triage CI failure log tail via AI Studio Flash API")
    ap.add_argument("--log-file", required=True)
    ap.add_argument("--lite", action="store_true")
    ap.add_argument("--skip-if-no-key", action="store_true")
    args = ap.parse_args()

    api_key = os.environ.get("GEMINI_API_KEY", "").strip()
    if not api_key:
        if args.skip_if_no_key:
            print(json.dumps({"skipped": True, "reason": "GEMINI_API_KEY unset"}))
            return
        raise RuntimeError("GEMINI_API_KEY unset")

    with open(args.log_file, encoding="utf-8", errors="replace") as fh:
        tail = "\n".join(redact_sensitive_text(fh.read()).splitlines()[-120:])[-8000:]

    model = (os.environ.get("GEMINI_MODEL", "") or (LITE_MODEL if args.lite else DEFAULT_MODEL)).strip()
    prompt = (
        "Triage this GitHub Actions failure log tail for pay-parity-eu-kit. "
        "Return strict JSON with keys: step, error_line, needs_code_fix (boolean).\n\n"
        f"LOG TAIL:\n{tail}"
    )
    payload = {
        "contents": [{"parts": [{"text": prompt}]}],
        "generationConfig": {
            "responseMimeType": "application/json",
            "maxOutputTokens": 256,
            "temperature": 0.0,
        },
    }
    req = urllib.request.Request(
        f"{API_BASE}/{model}:generateContent",
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json", "x-goog-api-key": api_key},
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            raw = json.loads(resp.read().decode("utf-8"))
        parts = ((raw.get("candidates") or [{}])[0].get("content") or {}).get("parts") or []
        print("".join(str(p.get("text") or "") for p in parts).strip() or "{}")
    except (urllib.error.URLError, urllib.error.HTTPError, TimeoutError, json.JSONDecodeError) as exc:
        print(json.dumps({"warning": str(exc)[:200]}))


if __name__ == "__main__":
    main()
