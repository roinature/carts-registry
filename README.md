# Carts Registry

The catalog of pngcart carts: web games, books, plays, anime shorts and more, each packed into a
single `.cart.png`. Download one and open it in Cart Launcher.

**Play in your browser: [roinature.github.io/carts-registry](https://roinature.github.io/carts-registry/)**,
the web launcher, with this catalog under **Browse**.

## Get Cart Launcher

The desktop and Android apps are on the [releases page](https://github.com/roinature/carts-registry/releases/latest):

- **macOS** (12 or later): `CartLauncher-<version>-macos-universal.zip`. The app is not notarized, so
  macOS blocks the first launch: open it once, then choose **Open Anyway** in System Settings >
  Privacy & Security.
- **Windows** (64-bit): the installer or the portable exe. They are not code signed, so SmartScreen
  warns on first run.
- **Linux** (x86-64, needs GTK 4.14 and WebKitGTK 6.0): AppImage, deb, rpm, Arch package or plain binary.
- **Android** (11 or later): the APK, or scan this with the phone's camera:

  <img src="docs/android-qr.png" alt="QR code for the Android APK download" width="180">

Want to add yours? Read [CONTRIBUTING.md](CONTRIBUTING.md) and open a pull request.

## Catalog

<!-- catalog:start -->

### Games

_Playable web games._

| Cart | Version | Size | Description |
|---|---|---|---|
| [Cayley Flight Simulator](carts/games/cayley/cayley.cart.png) | 0.1.0 | 2.3 MB | A browser flight simulator with real physics, nine aircraft, a working cockpit and live weather over real terrain. By Lionel Mora. |
| [Drug Lord Tycoon](carts/games/drug-lord-tycoon/drug-lord-tycoon.cart.png) | 1.0.0 | 3.3 MB | A tycoon management game. |
| [Lantern Drift](carts/games/lantern-drift/lantern-drift.cart.png) | 1.0.0 | 0.2 MB | Drift through the dark by lantern light. |
| [Crimson Comet](carts/games/rollercoaster/rollercoaster.cart.png) | 1.0.0 | 1.8 MB | Ride a steel rollercoaster from the front seat: lift hill, loop, corkscrew, tunnel and lake. |
| [Last Call at the Seashell Palms](carts/games/seashell-palms/seashell-palms.cart.png) | 1.0.0 | 0.1 MB | A comedy point-and-type adventure in 16-colour pixel art. Get washed-up crooner Vic Valentine onstage by midnight. |
| [Steel Duel](carts/games/steel-duel/steel-duel.cart.png) | 1.1.0 | 0.1 MB | A one-on-one duel game. |
| [The Cube](carts/games/the-cube/the-cube.cart.png) | 1.0.0 | 0.3 MB | A 3D twisty-puzzle cube game by Boris Sehovac. |
| [Underfoot](carts/games/underfoot/underfoot.cart.png) | 1.1.1 | 2.6 MB | Explore a 3D world on foot. |
| [Void Raiders](carts/games/void-raiders/void-raiders.cart.png) | 1.2.0 | 0.1 MB | Arcade space shooter. |
| [What the Dust Keeps](carts/games/what-the-dust-keeps/what-the-dust-keeps.cart.png) | 0.1.0 | 0.6 MB | A story-driven game, work in progress. |

### Books

_Readers for texts and books._

| Cart | Version | Size | Description |
|---|---|---|---|
| [Bible](carts/books/bible-kjv/bible-kjv.cart.png) | 1.1.0 | 3.2 MB | King James Bible reader. |
| [Quran](carts/books/quran-reader/quran-reader.cart.png) | 1.1.0 | 1.2 MB | Quran reader. |

### Plays

_Stage plays and interactive theatre._

| Cart | Version | Size | Description |
|---|---|---|---|
| [Paper Theatre](carts/plays/paper-theatre/paper-theatre.cart.png) | 1.1.0 | 2.0 MB | The shared Paper Theatre engine for Shakespeare plays. |
| [Hamlet · Paper Theatre](carts/plays/paper-theatre-hamlet/paper-theatre-hamlet.cart.png) | 1.0.2 | 2.3 MB | Hamlet as paper theatre. |
| [Macbeth · Paper Theatre](carts/plays/paper-theatre-macbeth/paper-theatre-macbeth.cart.png) | 1.0.0 | 2.2 MB | Macbeth as paper theatre. |

### Anime shorts

_Animated story carts._

| Cart | Version | Size | Description |
|---|---|---|---|
| [Before the Star Goes Out](carts/anime/before-the-star-goes-out/before-the-star-goes-out.cart.png) | 1.0.0 | 1.8 MB | An anime short story. |

<!-- catalog:end -->

`index.json` has the same list for tools and launchers.

## Layout

```
carts/<category>/<id>/<id>.cart.png               a cart in its category folder
carts/<category>/<id>/entry.json                  category, tags, description (registry-only metadata)
carts/<category>/<id>/dlc/<dlc-id>/<dlc-id>.cart.png  DLC carts nested under their host game
carts/<category>/<id>/dlc/<dlc-id>/entry.json     DLC metadata (category: "dlc")
categories.json                                   the allowed categories
index.json                                        generated, do not edit
scripts/                                          validate.py, add_cart.py, build_index.py (Python 3, no dependencies)
```

Title, version and author come from the cart itself, so there is one source of truth.

## The site

`.github/workflows/pages.yml` publishes everything with GitHub Pages: the web launcher at the root,
`index.json` and `carts/` next to it. The launcher is built from the Cart Launcher sources, which
push each build to the `launcher` branch (replaced every time, never edited by hand) and ask this
repository to deploy. A merge to `main` deploys too, so a new cart is on the site minutes later.

## Use it from Cart Launcher

In Cart Launcher open **Browse**; this registry is there by default, read from
`https://roinature.github.io/carts-registry/index.json`. Any repo laid out like this one
(or any site serving an `index.json` in the format above) can be added as another registry with
**Add registry**: paste `owner/repo` or the address of its `index.json`.
