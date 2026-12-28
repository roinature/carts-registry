# Contributing a cart

1. Fork this repo and add your cart:

   ```sh
   python3 scripts/add_cart.py path/to/my-game.cart.png -c games -d "One sentence on what it is." -t puzzle -t pixel
   ```

   This creates `carts/<category>/<id>/<id>.cart.png` and `entry.json`. For a DLC cart (`kind: "dlc"`),
   `-c` is optional — `add_cart.py` automatically places it under `carts/<host-category>/<extends>/dlc/<id>/`
   (or `carts/dlc/<id>/` if the host game is in another registry).
2. Check it: `python3 scripts/validate.py`
3. Open a pull request. CI runs the same check and the maintainer reviews it.

## Rules

- The file must be a valid cart (intact `caRt` chunk, matching SHA-256). Locked carts are fine.
- `id` is lowercase letters, digits, `.` and `-`, and matches the folder. Saves are keyed by id, so
  never change it between versions.
- Max 25 MiB per cart.
- Updating a cart means bumping `version` (semver) in its `cart.json`; CI rejects a changed cart with the same version.
- `category` is one of the ids in `categories.json`; `description` is required.
- Only submit what you made or have the right to share. Put the license in `entry.json`
  (`"license": "MIT"`) and a `"source"` URL if the code is public.
- No malware, no carts that load remote code you don't control: keep `allowHosts` as narrow as you can.

## New category

Add it to `categories.json` in the same PR and say why.

If CI says the index is out of date, run `python3 scripts/build_index.py` and commit `index.json` and `README.md`.
