#!/usr/bin/env python3
"""Add or update a cart (or DLC) in the registry.

  python3 scripts/add_cart.py ../Carts/underfoot.cart.png -c games -d "Explore a 3D world on foot." -t 3d
  python3 scripts/add_cart.py ../Carts/cityzen-tokyo.cart.png -d "Tokyo city expansion for CityZen." -t asia
"""
import argparse, json, shutil, sys
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from cartlib import CartError, read_cart

ROOT = Path(__file__).resolve().parent.parent


def find_host_dir(host_id: str):
    carts_root = ROOT / "carts"
    if not carts_root.is_dir():
        return None
    for cat_dir in sorted(p for p in carts_root.iterdir() if p.is_dir()):
        candidate = cat_dir / host_id
        if candidate.is_dir() and (candidate / f"{host_id}.cart.png").is_file():
            return candidate
    return None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("cart")
    ap.add_argument("-c", "--category", help="Category ID from categories.json (optional for DLCs)")
    ap.add_argument("-d", "--description")
    ap.add_argument("-t", "--tag", action="append", default=[])
    ap.add_argument("--source", default="")
    ap.add_argument("--license", default="")
    a = ap.parse_args()
    try:
        info = read_cart(a.cart)
    except CartError as e:
        sys.exit(f"✗ {a.cart}: {e}")
    m = info["manifest"]
    cid = m["id"]
    is_dlc = m.get("kind") == "dlc"

    if is_dlc:
        ext = m.get("extends", "")
        host_dir = find_host_dir(ext) if ext else None
        d = (host_dir / "dlc" / cid) if host_dir else (ROOT / "carts" / "dlc" / cid)
        category = "dlc"
    else:
        if not a.category:
            sys.exit("✗ -c/--category is required for non-DLC carts")
        category = a.category
        d = ROOT / "carts" / category / cid

    d.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(a.cart, d / f"{cid}.cart.png")
    ep = d / "entry.json"
    old = json.loads(ep.read_text()) if ep.exists() else {}
    entry = {
        "category": category,
        "description": a.description or old.get("description", ""),
        "tags": a.tag or old.get("tags", []),
        "source": a.source or old.get("source", ""),
        "license": a.license or old.get("license", ""),
        "added": old.get("added", date.today().isoformat()),
    }
    entry = {k: v for k, v in entry.items() if v not in ("", [])}
    ep.write_text(json.dumps(entry, indent=2) + "\n")
    rel = d.relative_to(ROOT).as_posix()
    print(f"✓ {rel} ({m.get('title')} {m.get('version')})")
    print("  next: python3 scripts/validate.py && python3 scripts/build_index.py")


main()
