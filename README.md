# Carts Registry

The catalog of [pngcart](https://github.com/roinature/pngcart) carts: web games, books, plays, anime
shorts and more, each packed into a single `.cart.png`. Download one and open it in Cart Launcher.

Want to add yours? Read [CONTRIBUTING.md](CONTRIBUTING.md) and open a pull request.

## Catalog

<!-- catalog:start -->

### Games

_Playable web games._

| Cart | Version | Size | Description |
|---|---|---|---|
| [Drug Lord Tycoon](carts/drug-lord-tycoon/drug-lord-tycoon.cart.png) | 1.0.0 | 3.3 MB | A tycoon management game. |
| [Lantern Drift](carts/lantern-drift/lantern-drift.cart.png) | 1.0.0 | 0.2 MB | Drift through the dark by lantern light. |
| [Steel Duel](carts/steel-duel/steel-duel.cart.png) | 1.1.0 | 0.1 MB | A one-on-one duel game. |
| [Underfoot](carts/underfoot/underfoot.cart.png) | 1.1.1 | 2.6 MB | Explore a 3D world on foot. |
| [Void Raiders](carts/void-raiders/void-raiders.cart.png) | 1.2.0 | 0.1 MB | Arcade space shooter. |
| [What the Dust Keeps](carts/what-the-dust-keeps/what-the-dust-keeps.cart.png) | 0.1.0 | 0.6 MB | A story-driven game, work in progress. |

### Books

_Readers for texts and books._

| Cart | Version | Size | Description |
|---|---|---|---|
| [Bible](carts/bible-kjv/bible-kjv.cart.png) | 1.1.0 | 3.2 MB | King James Bible reader. |
| [Quran](carts/quran-reader/quran-reader.cart.png) | 1.1.0 | 1.2 MB | Quran reader. |

### Plays

_Stage plays and interactive theatre._

| Cart | Version | Size | Description |
|---|---|---|---|
| [Paper Theatre](carts/paper-theatre/paper-theatre.cart.png) | 1.1.0 | 2.0 MB | The shared Paper Theatre engine for Shakespeare plays. |
| [Hamlet · Paper Theatre](carts/paper-theatre-hamlet/paper-theatre-hamlet.cart.png) | 1.0.2 | 2.3 MB | Hamlet as paper theatre. |
| [Macbeth · Paper Theatre](carts/paper-theatre-macbeth/paper-theatre-macbeth.cart.png) | 1.0.0 | 2.2 MB | Macbeth as paper theatre. |

### Anime shorts

_Animated story carts._

| Cart | Version | Size | Description |
|---|---|---|---|
| [Before the Star Goes Out](carts/before-the-star-goes-out/before-the-star-goes-out.cart.png) | 1.0.0 | 1.8 MB | An anime short story. |

<!-- catalog:end -->

`index.json` has the same list for tools and launchers.

## Layout

```
carts/<id>/<id>.cart.png   the cart
carts/<id>/entry.json      category, tags, description (registry-only metadata)
categories.json            the allowed categories
index.json                 generated, do not edit
scripts/                   validate.py, add_cart.py, build_index.py (Python 3, no dependencies)
```

Title, version and author come from the cart itself, so there is one source of truth.

## Use it from Cart Launcher

In Cart Launcher open **Browse**; this registry is there by default. Any repo laid out like this one
(or any site serving an `index.json` in the format above) can be added as another registry with
**Add registry**: paste `owner/repo` or the address of its `index.json`.
