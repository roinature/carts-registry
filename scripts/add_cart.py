#!/usr/bin/env python3
"""Add or update a cart in the registry.

  python3 scripts/add_cart.py ../Carts/underfoot.cart.png -c games -d "A first-person ..." -t 3d -t exploration
"""
import argparse, json, shutil, sys
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from cartlib import CartError, read_cart

ROOT = Path(__file__).resolve().parent.parent


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("cart")
    ap.add_argument("-c", "--category", required=True)
    ap.add_argument("-d", "--description")
    ap.add_argument("-t", "--tag", action="append", default=[])
    ap.add_argument("--source", default="")
    ap.add_argument("--license", default="")
    a = ap.parse_args()
    try:
        info = read_cart(a.cart)
    except CartError as e:
        sys.exit(f"✗ {a.cart}: {e}")
    cid = info["manifest"]["id"]
    d = ROOT / "carts" / cid
    d.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(a.cart, d / f"{cid}.cart.png")
    ep = d / "entry.json"
    old = json.loads(ep.read_text()) if ep.exists() else {}
    entry = {
        "category": a.category,
        "description": a.description or old.get("description", ""),
        "tags": a.tag or old.get("tags", []),
        "source": a.source or old.get("source", ""),
        "license": a.license or old.get("license", ""),
        "added": old.get("added", date.today().isoformat()),
    }
    entry = {k: v for k, v in entry.items() if v not in ("", [])}
    ep.write_text(json.dumps(entry, indent=2) + "\n")
    print(f"✓ carts/{cid} ({info['manifest'].get('title')} {info['manifest'].get('version')})")
    print("  next: python3 scripts/validate.py && python3 scripts/build_index.py")


main()
