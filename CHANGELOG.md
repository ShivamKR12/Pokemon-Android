# Changelog — `Pokemon-Android`

All notable changes to this project are documented in this file.
Format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/) and versioning follows [Semantic Versioning](https://semver.org/).

## [Unreleased]

### Added
- Complete version control & release governance (`.gitignore`, `.gitattributes`, `VERSIONING.md`, `CONTRIBUTING.md`, `CHANGELOG.md`).

## [2.2.0] - 2026-12-30

### Added & Fixed
- Added seamless deep-emerald edge-to-edge outer wings with brushed-gold hairline dividers around the fixed `960x540` playfield (zero black bars), refreshed on resume.
- Restored classic 4-arrow D-pad alongside floating joystick (`CONTROLS: JOYSTICK / ARROWS` toggle in `SETTINGS`).
- Added `CONTROL SIDE: LEFT / RIGHT` toggle in `SETTINGS` mirroring movement controls and `A`/`B` buttons.
- Hid movement pad and utility pills during active Monster Battles (no invisible top-left pause fallthrough).
- Fixed critical battle touch bug by clearing `ui_rects` at the start of `draw_ui()`, added full direct-touch handling for menus/attacks/switch/targets/`BACK`, spaced out battle icons cleanly without overlap, and switched unselected icons to clean translucent alpha.

## [2.1.0] - 2026-12-30

### Changed & Added
- Complete RPG expansion per `GDD.md`: story, starter choice, 3 gyms, Grand Arena finale, Hall of Fame ending & credits
- 4 new pixel-art Gym Badges (`badge_leaf`, `badge_wave`, `badge_ember`, `badge_gold`) + Badge Case in Dex & Pause
- Shiny monster system + biome-unique wild encounters + `heal` cost fixed (`600 → 25`) + `grass_boss.png` fix
- Branching multi-option RPG dialogue (`dialog.py`) + atomic Save/Load (`save_system.py`)
- Seamless `#FFFFFF` boot splash + lazy interior TMX loading + cached menu backdrops
- Fixed `id(surf)` cache reuse bug in `support.py` (`to_fast_colorkey` / `make_shiny_surface`)

### Fixed (CI)
- Replaced missing `curl`/`unzip` with Python stdlib `urllib.request` + `zipfile` in `.github/workflows/build.yml` for reliable automated itch.io deploys inside `kivy/buildozer:latest`.

## [2.0.0] - 2026-12-29

### Added
- 50+ FPS ARM64 RLE colorkey & spatial-bucketed overworld optimization
- Floating left-thumb joystick, touch-scrollable Monster Dex & bespoke social badges

## [1.0.0]

- Initial Android port packaged with Buildozer + `pygame-ce`.
