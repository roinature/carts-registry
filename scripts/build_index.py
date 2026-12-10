#!/usr/bin/env python3
"""Generate index.json and the catalog section of README.md from carts/*."""
import hashlib, json, sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from cartlib import read_cart

ROOT = Path(__file__).resolve().parent.parent
START, END = "<!-- catalog:start -->", "<!-- catalog:end -->"


def main():
    cats = json.loads((ROOT / "categories.json").read_text())
    items = []
    for d in sorted((ROOT / "carts").iterdir()):
        if not d.is_dir():
            continue
        info = read_cart(d / f"{d.name}.cart.png")
        m, e = info["manifest"], json.loads((d / "entry.json").read_text())
        items.append({
            "id": d.name,
            "title": m["title"],
            "version": m["version"],
            "author": m.get("author", ""),
            "kind": m.get("kind", "game"),
            "category": e["category"],
            "tags": e.get("tags", []),
            "description": e["description"],
            "source": e.get("source", ""),
            "license": e.get("license", ""),
            "locked": info["locked"],
            "size": info["size"],
            "sha256": hashlib.sha256((d / f"{d.name}.cart.png").read_bytes()).hexdigest(),
            "path": f"carts/{d.name}/{d.name}.cart.png",
        })
    (ROOT / "index.json").write_text(json.dumps({"registry": json.loads((ROOT / "registry.json").read_text()), "categories": cats, "carts": items}, indent=2) + "\n")

    lines = []
    for c in cats:
        mine = [i for i in items if i["category"] == c["id"]]
        if not mine:
            continue
        lines += [f"### {c['name']}", "", f"_{c['description']}_", "",
                  "| Cart | Version | Size | Description |", "|---|---|---|---|"]
        for i in mine:
            lock = " 🔒" if i["locked"] else ""
            lines.append(f"| [{i['title']}]({i['path']}){lock} | {i['version']} | {i['size'] / 2**20:.1f} MB | {i['description']} |")
        lines.append("")
    block = f"{START}\n\n" + "\n".join(lines) + f"\n{END}"
    readme = (ROOT / "README.md").read_text()
    a, b = readme.index(START), readme.index(END) + len(END)
    (ROOT / "README.md").write_text(readme[:a] + block + readme[b:])
    print(f"✓ indexed {len(items)} cart(s)")


main()
