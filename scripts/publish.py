#!/usr/bin/env python3
"""Add one day's search to data/deals.json, commit and push. Standard library only.

    python scripts/publish.py --file day.json
    python scripts/publish.py --file day.json --no-push   # only update the data file

day.json:
    {"date": "2026-12-23", "note": "...", "deals": [{"model": "...", "cpu": "...",
     "ram_gb": 16, "ssd_gb": 256, "screen": "...", "os": "Windows 11",
     "condition": "...", "warranty": "...", "price": 279.0, "store": "MediaMarkt",
     "seller": "...", "url": "https://..."}]}

Publishing the same date again replaces that day. "deals" may be empty.
"""
import argparse
import json
import os
import shutil
import subprocess
import sys
from datetime import date
from pathlib import Path
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data" / "deals.json"
STORES = {
    "PcComponentes": "pccomponentes.com",
    "MediaMarkt": "mediamarkt.es",
    "El Corte Inglés": "elcorteingles.es",
    "Amazon.es": "amazon.es",
    "Back Market": "backmarket.es",
}
TEXT = ("model", "cpu", "screen", "os", "condition", "warranty", "store", "seller", "url")
REQUIRED = ("model", "cpu", "os", "condition", "store", "url")
MAX_PRICE = 400


def number(value) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool)


def clean(deal: dict, n: int) -> dict:
    def fail(why):
        sys.exit(f"ERROR: deal {n} ({deal.get('model')}): {why}")

    out = {}
    for key in TEXT:
        value = deal.get(key, "")
        if not isinstance(value, str) or len(value) > 600:
            fail(f"{key} must be text")
        out[key] = value.strip()
        if key in REQUIRED and not out[key]:
            fail(f"{key} is missing")
    for key, low, high in (("ram_gb", 16, 1024), ("ssd_gb", 256, 16384), ("price", 1, MAX_PRICE)):
        value = deal.get(key)
        if not number(value) or not low <= value <= high:
            fail(f"{key} must be a number from {low} to {high}, got {value!r}")
        out[key] = value
    domain = STORES.get(out["store"]) or fail(f"store must be one of {list(STORES)}")
    link = urlsplit(out["url"])
    host = link.hostname or ""
    if link.scheme != "https" or not (host == domain or host.endswith("." + domain)):
        fail(f"url must be an https link on {domain}")
    return out


def git(*args: str) -> str:
    exe = shutil.which("git") or r"C:\Program Files\Git\cmd\git.exe"
    r = subprocess.run([exe, "-C", str(ROOT), *args], capture_output=True, text=True,
                       encoding="utf-8", env={**os.environ, "GIT_TERMINAL_PROMPT": "0"})
    if r.returncode:
        sys.exit(f"ERROR: git {args[0]} failed: {r.stderr.strip()}")
    return r.stdout.strip()


def main() -> None:
    p = argparse.ArgumentParser(description="Publish one day's laptop deals")
    p.add_argument("--file", type=Path, required=True)
    p.add_argument("--no-push", action="store_true")
    a = p.parse_args()
    try:
        day = json.loads(a.file.read_text(encoding="utf-8-sig"))
        when = date.fromisoformat(day["date"]).isoformat()
        deals = [clean(d, i) for i, d in enumerate(day["deals"], 1)]
        note = str(day.get("note", "")).strip()
    except (OSError, ValueError, KeyError, TypeError, AttributeError) as e:
        sys.exit(f"ERROR: cannot use {a.file}: {type(e).__name__}: {e}")

    if not a.no_push:
        git("pull", "--rebase", "--autostash", "--quiet")
    runs = json.loads(DATA.read_text(encoding="utf-8"))["runs"] if DATA.exists() else []
    runs = [r for r in runs if r["date"] != when] + [{"date": when, "note": note, "deals": deals}]
    runs.sort(key=lambda r: r["date"], reverse=True)
    DATA.write_text(json.dumps({"runs": runs}, ensure_ascii=False, indent=1) + "\n",
                    encoding="utf-8", newline="\n")
    if a.no_push:
        print(f"Updated {when}: {len(deals)} deals (not pushed)")
        return
    git("add", "data/deals.json")
    if git("status", "--porcelain", "--", "data/deals.json"):
        git("commit", "--quiet", "-m", f"Add deals for {when}", "--", "data/deals.json")
    git("push", "--quiet")  # also sends a commit left over from a failed push
    print(f"Published {when}: {len(deals)} deals")


if __name__ == "__main__":
    main()
