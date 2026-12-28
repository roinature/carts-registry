#!/usr/bin/env python3
"""Validate the registry. Run in CI on every PR and by hand before opening one.

  python3 scripts/validate.py                 check every cart
  python3 scripts/validate.py --base origin/main   also require a version bump for changed carts
"""
import argparse, json, re, subprocess, sys, tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from cartlib import CartError, read_cart

ROOT = Path(__file__).resolve().parent.parent
MAX_BYTES = 25 * 1024 * 1024
ID_RE = re.compile(r"^[a-z0-9][a-z0-9.-]*$")
VER_RE = re.compile(r"^\d+\.\d+\.\d+([-+][0-9A-Za-z.-]+)?$")
ENTRY_KEYS = {"category", "tags", "description", "source", "license", "added"}


def ver_tuple(v):
    return tuple(int(x) for x in re.match(r"(\d+)\.(\d+)\.(\d+)", v).groups())


def git_show(base, rel):
    r = subprocess.run(["git", "show", f"{base}:{rel}"], cwd=ROOT, capture_output=True)
    return r.stdout if r.returncode == 0 else None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--base", help="git ref to compare versions against (e.g. origin/main)")
    args = ap.parse_args()
    errors = []

    def err(where, msg):
        errors.append(f"{where}: {msg}")

    cats = json.loads((ROOT / "categories.json").read_text())
    cat_ids = {c["id"] for c in cats}
    carts_root = ROOT / "carts"
    seen_ids = {}
    checked = 0

    def validate_cart_dir(d: Path, expected_cat: str, host_id: str = ""):
        nonlocal checked
        checked += 1
        where = d.relative_to(ROOT).as_posix()
        if not ID_RE.match(d.name):
            err(where, "folder name must be lowercase letters, digits, '.' or '-'")
        if d.name in seen_ids:
            err(where, f"duplicate cart id {d.name!r} (already in {seen_ids[d.name]})")
        else:
            seen_ids[d.name] = where

        entries = sorted(f.name for f in d.iterdir())
        cart_file = f"{d.name}.cart.png"
        allowed = {cart_file, "entry.json"}
        if not host_id and (d / "dlc").is_dir():
            allowed.add("dlc")
        if set(entries) != allowed:
            expected_desc = f"{cart_file} and entry.json" + (" (plus optional dlc/)" if not host_id else "")
            err(where, f"must contain {expected_desc} (found: {', '.join(entries) or 'nothing'})")
            return

        try:
            info = read_cart(d / cart_file)
        except CartError as e:
            err(f"{where}/{cart_file}", str(e))
            return
        m = info["manifest"]
        if info["size"] > MAX_BYTES:
            err(where, f"cart is {info['size'] / 2**20:.1f} MiB, the limit is {MAX_BYTES // 2**20} MiB")
        if m.get("id") != d.name:
            err(where, f"cart id is {m.get('id')!r} but the folder is {d.name!r}")
        for k in ("title", "version"):
            if not m.get(k):
                err(where, f"cart manifest has no {k}")
        if m.get("version") and not VER_RE.match(str(m["version"])):
            err(where, f"version {m['version']!r} is not semver (1.2.3)")

        if host_id:
            if m.get("kind") != "dlc":
                err(where, "cart inside dlc/ must have manifest kind 'dlc'")
            if m.get("extends") != host_id:
                err(where, f"DLC extends {m.get('extends')!r} but sits under {host_id!r}")
        elif expected_cat == "dlc":
            if m.get("kind") != "dlc":
                err(where, "cart in carts/dlc/ must have manifest kind 'dlc'")
            if not m.get("extends"):
                err(where, "DLC cart must set manifest 'extends'")
        elif m.get("kind") == "dlc":
            err(where, f"DLC cart must live under carts/<cat>/{m.get('extends') or '<host>'}/dlc/ or carts/dlc/")

        try:
            entry = json.loads((d / "entry.json").read_text())
        except ValueError as e:
            err(f"{where}/entry.json", f"invalid JSON: {e}")
            return
        if entry.get("category") not in cat_ids:
            err(f"{where}/entry.json", f"category must be one of: {', '.join(sorted(cat_ids))}")
        elif entry.get("category") != expected_cat:
            err(f"{where}/entry.json", f"category is {entry.get('category')!r} but folder is {expected_cat!r}")
        if not str(entry.get("description", "")).strip():
            err(f"{where}/entry.json", "description is required")
        if not isinstance(entry.get("tags", []), list) or not all(isinstance(t, str) for t in entry.get("tags", [])):
            err(f"{where}/entry.json", "tags must be a list of strings")
        extra = set(entry) - ENTRY_KEYS
        if extra:
            err(f"{where}/entry.json", f"unknown keys: {', '.join(sorted(extra))}")

        if args.base and m.get("version") and VER_RE.match(str(m["version"])):
            rel_cart = f"{where}/{cart_file}"
            old = git_show(args.base, rel_cart) or git_show(args.base, f"carts/{d.name}/{cart_file}")
            if old is not None:
                with tempfile.NamedTemporaryFile(suffix=".png") as t:
                    t.write(old); t.flush()
                    try:
                        om = read_cart(t.name)["manifest"]
                    except CartError:
                        om = None
                if om and om.get("version") and VER_RE.match(str(om["version"])):
                    if old != (d / cart_file).read_bytes() and ver_tuple(str(m["version"])) <= ver_tuple(str(om["version"])):
                        err(where, f"cart changed but version is still {m['version']} (was {om['version']}): bump it")

    for top in sorted(carts_root.iterdir()):
        if not top.is_dir():
            err(f"carts/{top.name}", "unexpected file in carts/ (expected category folders)")
            continue
        if top.name not in cat_ids:
            err(f"carts/{top.name}", f"folder must be a category from categories.json: {', '.join(sorted(cat_ids))}")
            continue
        for d in sorted(top.iterdir()):
            if not d.is_dir():
                err(f"carts/{top.name}/{d.name}", "unexpected file in category folder (expected cart folders)")
                continue
            validate_cart_dir(d, top.name)
            dlc_root = d / "dlc"
            if dlc_root.is_dir():
                for dd in sorted(dlc_root.iterdir()):
                    if not dd.is_dir():
                        err(dd.relative_to(ROOT).as_posix(), "unexpected file in dlc/ (expected DLC cart folders)")
                        continue
                    validate_cart_dir(dd, "dlc", host_id=d.name)

    if errors:
        print("\n".join(f"✗ {e}" for e in errors))
        print(f"\n{len(errors)} problem(s) in {checked} cart(s)")
        sys.exit(1)
    print(f"✓ {checked} cart(s) valid")


main()
