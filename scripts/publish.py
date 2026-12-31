#!/usr/bin/env python3
"""Publish search results to the page. Standard library only.

    python scripts/publish.py laptops --file day.json   # add one day's results to a search
    python scripts/publish.py laptops --prune           # remove past results that break the current rules
    python scripts/publish.py --sync                    # create or refresh the page of every search
    Add --no-push to any to change the local files only.

Each search is defined in searches/<id>.json (see README.md) and gets its own page,
<id>/index.html. day.json holds:
    {"date": "2026-12-23", "note": "...", "deals": [{"name": "...", "specs": {"ram_gb": 16},
     "condition": "...", "warranty": "...", "price": 279.0, "store": "...", "seller": "...",
     "url": "https://..."}]}
The keys in "specs" are that search's "fields". Publishing a date again replaces
that day. "deals" may be empty.
"""
import argparse
import html
import json
import os
import re
import shutil
import subprocess
import sys
from datetime import date
from pathlib import Path
from string import Template
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parent.parent
SEARCHES = ROOT / "searches"
DATA = ROOT / "data"
ASSETS = ROOT / "assets"
RESERVED = {"assets", "data", "scripts", "searches"}
TEXT = ("name", "condition", "warranty", "store", "seller", "url")
REQUIRED = ("name", "condition", "store", "url")


class Invalid(Exception):
    pass


def is_number(value) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool)


def text(value, name: str, required: bool = False) -> str:
    if not isinstance(value, str) or len(value) > 600:
        raise Invalid(f"{name} must be text")
    if required and not value.strip():
        raise Invalid(f"{name} is missing")
    return value.strip()


def read(path: Path):
    try:
        return json.loads(path.read_text(encoding="utf-8-sig"))
    except (OSError, ValueError) as e:
        raise Invalid(f"cannot read {path}: {e}") from e


def write(path: Path, value) -> None:
    path.parent.mkdir(exist_ok=True)
    path.write_text(json.dumps(value, ensure_ascii=False, indent=1) + "\n",
                    encoding="utf-8", newline="\n")


def load_search(sid: str) -> dict:
    path = SEARCHES / f"{sid}.json"
    if not re.fullmatch(r"[a-z0-9]+(-[a-z0-9]+)*", sid) or sid in RESERVED:
        raise Invalid(f"bad search id {sid!r}: use lowercase letters, digits and dashes, and not a folder of this project")
    if not path.exists():
        known = ", ".join(sorted(p.stem for p in SEARCHES.glob("*.json")))
        raise Invalid(f"no search {sid!r}; there is: {known}")
    s = read(path)
    try:
        for key in ("title", "headline"):
            text(s[key], key, required=True)
        text(s.get("subtitle", ""), "subtitle")
        if not is_number(s["max_price"]) or s["max_price"] <= 0:
            raise Invalid("max_price must be a positive number")
        if "section" in s:
            part = s["section"]
            text(part["title"], "section title", required=True)
            if part["field"] not in [f["key"] for f in s["fields"]]:
                raise Invalid("the section's field is not one of the fields")
            if not is_number(part["min"]) or not is_number(part["max_price"]) or part["max_price"] <= 0:
                raise Invalid("the section's min and max_price must be numbers")
        if not s["stores"] or not all(re.fullmatch(r"[a-z0-9-]+(\.[a-z0-9-]+)+", d) for d in s["stores"].values()):
            raise Invalid('stores must map names to domains, like "MediaMarkt": "mediamarkt.es"')
        if not s["requirements"]:
            raise Invalid("requirements is empty")
        keys = [f["key"] for f in s["fields"]]
        if len(set(keys)) != len(keys):
            raise Invalid("two fields share a key")
        for f in s["fields"]:
            text(f["label"], f"label of field {f['key']}", required=True)
            if "options" in f and (not isinstance(f["options"], list) or not f["options"]):
                raise Invalid(f"options of field {f['key']} must be a list of texts")
    except (KeyError, TypeError, AttributeError) as e:
        raise Invalid(f"{path.name}: missing or wrong {e}") from e
    except Invalid as e:
        raise Invalid(f"{path.name}: {e}") from e
    return s


def clean_specs(specs, fields: list) -> dict:
    if not isinstance(specs, dict):
        raise Invalid("specs must be an object")
    unknown = set(specs) - {f["key"] for f in fields}
    if unknown:
        raise Invalid(f"unknown specs: {', '.join(sorted(unknown))}")
    out = {}
    for f in fields:
        key, value = f["key"], specs.get(f["key"], "")
        if "unit" in f or "min" in f or "max" in f:  # a number field
            limited = "min" in f or "max" in f
            if value in ("", None):
                if limited or f.get("required"):
                    raise Invalid(f"{key} is missing")
                continue
            if not is_number(value):
                raise Invalid(f"{key} must be a number, got {value!r}")
            if value < f.get("min", value) or value > f.get("max", value):
                raise Invalid(f"{key} is {value}, outside the limits of this search")
            out[key] = value
        else:
            value = text(value, key, f.get("required", False))
            if value and "options" in f and value not in f["options"]:
                raise Invalid(f"{key} must be one of: {', '.join(f['options'])}, got {value!r}")
            if value:
                out[key] = value
    return out


def clean(deal: dict, search: dict) -> dict:
    out = {k: text(deal.get(k, ""), k, k in REQUIRED) for k in TEXT}
    out["specs"] = clean_specs(deal.get("specs", {}), search["fields"])
    price, limit, part = deal.get("price"), search["max_price"], search.get("section")
    if part and out["specs"].get(part["field"], part["min"] - 1) >= part["min"]:
        limit = part["max_price"]
    if not is_number(price) or not 0 < price <= limit:
        raise Invalid(f"price must be a number up to {limit}, got {price!r}")
    out["price"] = price
    domain = search["stores"].get(out["store"])
    if not domain:
        raise Invalid(f"store must be one of: {', '.join(search['stores'])}")
    link = urlsplit(out["url"])
    host = link.hostname or ""
    if link.scheme != "https" or not (host == domain or host.endswith("." + domain)):
        raise Invalid(f"url must be an https link on {domain}")
    return out


def add_day(sid: str, file: Path) -> str:
    search, day = load_search(sid), read(file)
    try:
        when, found = date.fromisoformat(day["date"]).isoformat(), day["deals"]
        note = text(day.get("note", ""), "note")
        deals = []
        for n, deal in enumerate(found, 1):
            try:
                deals.append(clean(deal, search))
            except Invalid as e:
                raise Invalid(f"deal {n} ({deal.get('name')}): {e}") from e
    except (KeyError, TypeError, AttributeError, ValueError) as e:
        raise Invalid(f"cannot use {file}: {type(e).__name__}: {e}") from e
    path = DATA / f"{sid}.json"
    runs = [r for r in read(path)["runs"] if r["date"] != when] if path.exists() else []
    runs.append({"date": when, "note": note, "deals": deals})
    write(path, {"runs": sorted(runs, key=lambda r: r["date"], reverse=True)})
    return f"{sid} {when}: {len(deals)} deals"


def prune(sid: str) -> str:
    """Remove the past results that the search's current rules would reject. Days and notes stay."""
    search, path, removed = load_search(sid), DATA / f"{sid}.json", 0
    runs = read(path)["runs"]
    for run in runs:
        keep = []
        for deal in run["deals"]:
            try:
                clean(deal, search)
                keep.append(deal)
            except Invalid as e:
                removed += 1
                print(f"Removed {run['date']} {deal['name']}: {e}")
        run["deals"] = keep
    write(path, {"runs": runs})
    return f"{sid}: {removed} past results removed"


def build_pages() -> list:
    """Write one page per search, plus the main page that links to them."""
    page = Template((ASSETS / "search.html").read_text(encoding="utf-8"))
    home = Template((ASSETS / "home.html").read_text(encoding="utf-8"))
    ids, links = sorted(p.stem for p in SEARCHES.glob("*.json")), []
    for sid in ids:
        s = {k: html.escape(v) for k, v in load_search(sid).items() if isinstance(v, str)}
        if not (DATA / f"{sid}.json").exists():
            write(DATA / f"{sid}.json", {"runs": []})
        (ROOT / sid).mkdir(exist_ok=True)
        (ROOT / sid / "index.html").write_text(
            page.substitute(id=sid, title=s["title"], headline=s["headline"], subtitle=s.get("subtitle", "")),
            encoding="utf-8", newline="\n")
        links.append(f'<li><a href="{sid}/">{s["headline"]}</a></li>')
    (ROOT / "index.html").write_text(home.substitute(links="\n".join(links)), encoding="utf-8", newline="\n")
    return ids


def git(*args: str) -> str:
    exe = shutil.which("git") or r"C:\Program Files\Git\cmd\git.exe"
    r = subprocess.run([exe, "-C", str(ROOT), *args], capture_output=True, text=True,
                       encoding="utf-8", env={**os.environ, "GIT_TERMINAL_PROMPT": "0"})
    if r.returncode:
        raise Invalid(f"git {args[0]} failed: {r.stderr.strip()}")
    return r.stdout.strip()


def main() -> None:
    p = argparse.ArgumentParser(description="Publish search results to the page")
    p.add_argument("search", nargs="?", help="search id: the name of a file in searches/")
    p.add_argument("--file", type=Path, help="one day's results")
    p.add_argument("--prune", action="store_true", help="remove past results that break the search's current rules")
    p.add_argument("--sync", action="store_true", help="create or refresh the pages, no new results")
    p.add_argument("--no-push", action="store_true", help="change the local files only")
    a = p.parse_args()
    if a.sync == bool(a.search) or bool(a.search) != (bool(a.file) != a.prune) or (a.file and a.prune):
        p.error("use one of: SEARCH --file day.json, SEARCH --prune, or --sync")
    try:
        if not a.no_push:
            git("pull", "--rebase", "--autostash", "--quiet")
        done = prune(a.search) if a.prune else add_day(a.search, a.file) if a.search else "searches"
        ids = build_pages()
        if a.sync:
            done = f"pages: {', '.join(ids)}"
        if a.no_push:
            print(f"Updated {done} (not pushed)")
            return
        paths = ["index.html", "searches", "data", *ids]
        git("add", "--", *paths)
        if git("status", "--porcelain", "--", *paths):
            git("commit", "--quiet", "-m", f"Update {done}", "--", *paths)
        git("push", "--quiet")  # also sends a commit left over from a failed push
        print(f"Published {done}")
    except Invalid as e:
        sys.exit(f"ERROR: {e}")


if __name__ == "__main__":
    main()
