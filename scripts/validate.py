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
    dirs = sorted(p for p in (ROOT / "carts").iterdir() if p.is_dir())
    for d in dirs:
        where = f"carts/{d.name}"
        if not ID_RE.match(d.name):
            err(where, "folder name must be lowercase letters, digits, '.' or '-'")
        files = sorted(f.name for f in d.iterdir())
        cart_file = f"{d.name}.cart.png"
        if sorted(files) != sorted([cart_file, "entry.json"]):
            err(where, f"must contain exactly {cart_file} and entry.json (found: {', '.join(files) or 'nothing'})")
            continue
        try:
            info = read_cart(d / cart_file)
        except CartError as e:
            err(f"{where}/{cart_file}", str(e))
            continue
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
        try:
            entry = json.loads((d / "entry.json").read_text())
        except ValueError as e:
            err(f"{where}/entry.json", f"invalid JSON: {e}")
            continue
        if entry.get("category") not in cat_ids:
            err(f"{where}/entry.json", f"category must be one of: {', '.join(sorted(cat_ids))}")
        if not str(entry.get("description", "")).strip():
            err(f"{where}/entry.json", "description is required")
        if not isinstance(entry.get("tags", []), list) or not all(isinstance(t, str) for t in entry.get("tags", [])):
            err(f"{where}/entry.json", "tags must be a list of strings")
        extra = set(entry) - ENTRY_KEYS
        if extra:
            err(f"{where}/entry.json", f"unknown keys: {', '.join(sorted(extra))}")

        if args.base and m.get("version") and VER_RE.match(str(m["version"])):
            old = git_show(args.base, f"carts/{d.name}/{cart_file}")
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

    if errors:
        print("\n".join(f"✗ {e}" for e in errors))
        print(f"\n{len(errors)} problem(s) in {len(dirs)} cart(s)")
        sys.exit(1)
    print(f"✓ {len(dirs)} cart(s) valid")


main()
