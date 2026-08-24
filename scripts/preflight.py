#!/usr/bin/env python3
"""
preflight.py — refuse to start the verification floor unless it can actually work.

WHY THIS EXISTS. This wiki is operated by asking an assistant to run the scripts; no
human types the pipeline by hand. That makes every implicit precondition a live hazard,
because the failure modes are quiet rather than loud:

  - Wrong interpreter. The floor needs the `openai` SDK, which may not live in the
    default python. Run under the wrong one and the import fails deep inside a call,
    after other work has already happened. Set `WIKI_PY` to the right interpreter.
  - `.env` not sourced. `set -a; source .env; set +a` is easy to forget; the key then
    reads as absent and the script exits 2 with a terse message that looks like a
    credential problem rather than a shell problem.
  - Placeholder key. A `.env` copied from an example file has a key-shaped value in it
    that fails only at request time.
  - Unreachable / renamed model. Model names age out. `--verifier-model` pointing at a
    retired name fails one call into a corpus run.

Every one of those is cheap to detect up front and expensive to diagnose after the
fact. So: check, report all findings at once (not just the first), and exit non-zero
before anything is written.

Usage:
    python3 scripts/preflight.py                      # env + keys + SDK
    python3 scripts/preflight.py --ping gpt-5.4-mini  # also: one-token live call
    python3 scripts/preflight.py --quiet              # only print failures
Exit 0 = safe to proceed. Exit 1 = do not run the floor; fix what it lists.
"""
from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

# Values that look like a key but are not one. A `.env` copied from an example is the
# common way a placeholder reaches a real run.
_PLACEHOLDERS = {"", "changeme", "your-key-here", "sk-xxx", "xxx", "todo", "none", "null"}

OK, BAD = "  ok   ", "  FAIL "


def _load_env() -> None:
    """Read .env into the environment WITHOUT overriding anything already set, so an
    explicitly-exported key still wins. Mirrors verify-page.py's loader on purpose —
    preflight must see exactly what the floor will see, not a different view of it."""
    env = ROOT / ".env"
    if not env.is_file():
        return
    for line in env.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if line and not line.startswith("#") and "=" in line:
            k, v = line.split("=", 1)
            os.environ.setdefault(k.strip(), v.strip().strip('"').strip("'"))


def _key_looks_real(val: str) -> bool:
    return bool(val) and val.strip().lower() not in _PLACEHOLDERS and len(val.strip()) >= 20


def check_all(ping_model: str | None) -> list[tuple[bool, str]]:
    """Return [(passed, message)] for every precondition. Collect them ALL — reporting
    only the first failure turns one fix-and-rerun cycle into four."""
    out: list[tuple[bool, str]] = []

    out.append(((ROOT / ".env").is_file(),
                f".env present at {ROOT}/.env"))
    _load_env()

    # The SDK is the real test of "am I under the right interpreter" — more direct than
    # comparing sys.executable against a hardcoded path that will eventually move.
    try:
        import openai  # noqa: F401
        out.append((True, f"openai SDK importable (python: {sys.executable})"))
    except ImportError:
        out.append((False, f"openai SDK NOT importable under {sys.executable} — "
                           f"set WIKI_PY to an interpreter that has it "
                           f"(pip install openai), or activate that environment"))

    ok_key = _key_looks_real(os.environ.get("OPENAI_API_KEY", ""))
    out.append((ok_key, "OPENAI_API_KEY set and non-placeholder (cross-provider verifier)"
                if ok_key else
                "OPENAI_API_KEY missing/placeholder — run `set -a; source .env; set +a`"))

    # Writer-side key: absent is fine for a verify-only run, so this is informational.
    if not _key_looks_real(os.environ.get("ANTHROPIC_API_KEY", "")):
        out.append((True, "ANTHROPIC_API_KEY absent (fine — only needed for --heal)"))

    if ping_model:
        out.append(_ping(ping_model))
    return out


def _ping(model: str) -> tuple[bool, str]:
    """One-token live call. Catches a retired or misspelled model name now rather than
    one call into a corpus run, and confirms the key is accepted by the server (a
    well-formed but revoked key passes every check above)."""
    try:
        from openai import OpenAI
        client = OpenAI(api_key=os.environ["OPENAI_API_KEY"])
        client.chat.completions.create(
            model=model, messages=[{"role": "user", "content": "ok"}],
            max_completion_tokens=16)
        return True, f"verifier model `{model}` reachable"
    except Exception as e:  # noqa: BLE001
        return False, f"verifier model `{model}` unusable — {str(e)[:160]}"


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--ping", metavar="MODEL", default=None,
                    help="also make a one-token live call to MODEL")
    ap.add_argument("--quiet", action="store_true", help="print only failures")
    args = ap.parse_args()

    results = check_all(args.ping)
    failed = [m for ok, m in results if not ok]
    for ok, msg in results:
        if not args.quiet or not ok:
            print(f"{OK if ok else BAD} {msg}")
    if failed:
        print(f"\npreflight FAILED ({len(failed)} problem(s)) — not safe to run the floor.",
              file=sys.stderr)
        return 1
    if not args.quiet:
        print("preflight ok")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
