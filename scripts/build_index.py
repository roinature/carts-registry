#!/usr/bin/env python3
"""Generate index.json and the catalog section of README.md from carts/<category>/<id>."""
import hashlib, json, sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from cartlib import read_cart

ROOT = Path(__file__).resolve().parent.parent
START, END = "<!-- catalog:start -->", "<!-- catalog:end -->"


def iter_cart_dirs():
    """Yield (cart_dir, folder_category, host_id) for every cart under carts/."""
    carts_root = ROOT / "carts"
    if not carts_root.is_dir():
        return
    for cat_dir in sorted(p for p in carts_root.iterdir() if p.is_dir()):
        cat = cat_dir.name
        for d in sorted(p for p in cat_dir.iterdir() if p.is_dir()):
            yield d, cat, ""
            dlc_root = d / "dlc"
            if dlc_root.is_dir():
                for dd in sorted(p for p in dlc_root.iterdir() if p.is_dir()):
                    yield dd, "dlc", d.name


def main():
    cats = json.loads((ROOT / "categories.json").read_text())
    items = []
    for d, folder_cat, host_id in iter_cart_dirs():
        cart_file = d / f"{d.name}.cart.png"
        info = read_cart(cart_file)
        m, e = info["manifest"], json.loads((d / "entry.json").read_text())
        rel_path = cart_file.relative_to(ROOT).as_posix()
        item = {
            "id": d.name,
            "title": m["title"],
            "version": m["version"],
            "author": m.get("author", ""),
            "kind": m.get("kind", "game"),
        }
        if m.get("extends"):
            item["extends"] = m["extends"]
        item.update({
            "category": e.get("category") or folder_cat,
            "tags": e.get("tags", []),
            "description": e["description"],
            "source": e.get("source", ""),
            "license": e.get("license", ""),
            "locked": info["locked"],
            "size": info["size"],
            "sha256": hashlib.sha256(cart_file.read_bytes()).hexdigest(),
            "path": rel_path,
        })
        items.append(item)

    items.sort(key=lambda i: i["id"])
    (ROOT / "index.json").write_text(
        json.dumps(
            {
                "registry": json.loads((ROOT / "registry.json").read_text()),
                "categories": cats,
                "carts": items,
            },
            indent=2,
        )
        + "\n"
    )

    by_id = {i["id"]: i for i in items}
    dlcs_by_host = {}
    top_level = []
    for i in items:
        ext = i.get("extends", "")
        if i["kind"] == "dlc" and ext and ext in by_id:
            dlcs_by_host.setdefault(ext, []).append(i)
        else:
            top_level.append(i)

    lines = []
    for c in cats:
        mine = [i for i in top_level if i["category"] == c["id"]]
        if not mine:
            continue
        lines += [
            f"### {c['name']}",
            "",
            f"_{c['description']}_",
            "",
            "| Cart | Version | Size | Description |",
            "|---|---|---|---|",
        ]
        for i in mine:
            lock = " 🔒" if i["locked"] else ""
            dlcs = dlcs_by_host.get(i["id"], [])
            dlc_note = f" _(+{len(dlcs)} DLC)_" if dlcs else ""
            lines.append(
                f"| [{i['title']}]({i['path']}){lock}{dlc_note} | {i['version']} | {i['size'] / 2**20:.1f} MB | {i['description']} |"
            )
            for d in dlcs:
                dlock = " 🔒" if d["locked"] else ""
                lines.append(
                    f"| ↳ [{d['title']}]({d['path']}){dlock} | {d['version']} | {d['size'] / 2**20:.1f} MB | {d['description']} |"
                )
        lines.append("")
    block = f"{START}\n\n" + "\n".join(lines) + f"\n{END}"
    readme = (ROOT / "README.md").read_text()
    a, b = readme.index(START), readme.index(END) + len(END)
    (ROOT / "README.md").write_text(readme[:a] + block + readme[b:])
    print(f"✓ indexed {len(items)} cart(s)")


main()
