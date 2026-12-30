<p align="center">
  <img src="store_assets/banners/github_banner_1280x480.png" alt="Pokemon RPG Banner" width="100%"/>
</p>

<h1 align="center">Pokemon RPG</h1>
<p align="center"><b>Explore. Collect. Battle. Become Champion.</b></p>

<p align="center">
  <a href="https://shivamkr12.itch.io/pokemon"><img src="https://img.shields.io/badge/Download_on-itch.io-FA5C5C?style=for-the-badge&logo=itchdotio&logoColor=white" alt="itch.io"/></a>
  <a href="https://shivamkr12.itch.io/"><img src="https://img.shields.io/badge/More_Games-shivamkr12.itch.io-222222?style=for-the-badge&logo=itchdotio&logoColor=FA5C5C" alt="More Games"/></a>
  <a href="https://github.com/ShivamKR12/Pokemon-Android/releases"><img src="https://img.shields.io/github/v/release/ShivamKR12/Pokemon-Android?style=for-the-badge&label=APK" alt="Latest Release"/></a>
  <img src="https://img.shields.io/badge/Built_with-pygame--ce_2.5.7-4B8BBE?style=for-the-badge&logo=python&logoColor=white" alt="pygame-ce"/>
</p>

**Available Platforms:** Android

## Gameplay Preview

<p align="center">
  <img src="store_assets/gifs/gameplay.gif" alt="Pokemon RPG Gameplay GIF" width="520"/>
</p>

## Screenshots

<table><tr><td align="center"><img src="store_assets/screenshots/01_menu.png" width="220" alt="Menu"/><br/><sub>Menu</sub></td><td align="center"><img src="store_assets/screenshots/02_settings.png" width="220" alt="Settings"/><br/><sub>Settings</sub></td><td align="center"><img src="store_assets/screenshots/03_gameplay_1.png" width="220" alt="Gameplay 1"/><br/><sub>Gameplay 1</sub></td><td align="center"><img src="store_assets/screenshots/04_gameplay_2.png" width="220" alt="Gameplay 2"/><br/><sub>Gameplay 2</sub></td></tr></table>

## Features

- Full RPG story arc (`v2.1.0`): **Prof. Alder** starter choice (`Sparchu` / `Finsta` / `Cleaf`), 3 Gym Sanctuaries (`Leaf`, `Wave`, `Ember` badges), **Grand Arena** finale vs **Champion Vance**, and **Hall of Fame** ending
- Post-game & side quests: **Wanderer Rhea** (secret **Golden Badge** + **Shiny Charm**), **Collector Mira** (`Friolera` → **Shiny `Draem`**), and Gym Leader rematches
- Runtime HSV **Shiny Monster** variants (`+10%` stats, gold `*` badge, `pearl.wav` chime) & **biome-unique wild encounters** across all 308 `world.tmx` patches
- Branching emerald/gold **RPG dialogue box** with tactile 3D choice buttons & atomic **Save/Load** (`CONTINUE` / `NEW GAME`)
- Seamless `#FFFFFF` boot splash with progress bar, lazy interior TMX loading (LRU cache), cached dimmed menu backdrops, and 50+ FPS RLE rendering

## Controls

Drag on the left half for the floating joystick (or switch to D-Pad in Settings). Tap **A** to interact/confirm, **B** to cancel/back, **DEX** for party & Badge Case, and **II** for pause.

## Build from Source

Built automatically via GitHub Actions with **Buildozer + custom `pygame-ce 2.5.7` recipe + 2-tier caching** (~2–3 min per cached push).

```bash
pip install buildozer
buildozer -v android debug
```

## Version Control & Contributing

- [`VERSIONING.md`](VERSIONING.md) — complete SemVer, branching, commit, secret hygiene, and release rules
- [`CONTRIBUTING.md`](CONTRIBUTING.md) — pull request & local verification workflow
- [`CHANGELOG.md`](CHANGELOG.md) — release history (`v2.1.0`, `v2.0.0`, `v1.0.0`)

## More Games & Source

- Play all games: [shivamkr12.itch.io](https://shivamkr12.itch.io/)
- This game on itch.io: [https://shivamkr12.itch.io/pokemon](https://shivamkr12.itch.io/pokemon)
- GitHub repository: [https://github.com/ShivamKR12/Pokemon-Android](https://github.com/ShivamKR12/Pokemon-Android)
