# Pokémon RPG (Android) — Game Design Document (GDD)

> **Status:** Draft v1.0 (for review & approval before implementation)
> **Codebase:** `D:\android_projects\Pokemon-Android`
> **Canvas:** `960×540` logical 16:9 (`pygame.SCALED | FULLSCREEN`), locked landscape, target **60 FPS** on ARM64 Android.
> **Guiding Principle:** Build a complete, replayable mini-RPG (Start → 3 Main Gyms → Championship Finale → Post-Game Secret Quest) by **maximizing reuse of existing maps, sprites, monsters, and audio**, adding only small, high-impact new art (4 pixel-art Gym Badges + runtime palette-shifted Shiny variants).

---

## 1. Existing Assets Audit (What We Already Have)

| Category | Count | Details & Key Observations |
|---|---|---|
| **Maps (`data/maps/*.tmx`)** | 8 | `world.tmx` (86×86), `plant.tmx` (24×34), `water.tmx` (24×34), `fire.tmx` (24×34), `arena.tmx` (24×34 — currently unused duplicate of `fire.tmx`!), `house.tmx` (9×12 — currently empty!), `hospital.tmx` (9×12), `hospital2.tmx` (9×12) |
| **Characters (`graphics/characters/`)** | 10 | `player`, `grass_boss` (**unused!** `plant.tmx` mistakenly uses `purple_girl`), `water_boss`, `fire_boss`, `blond`, `hat_girl`, `purple_girl`, `straw`, `young_girl`, `young_guy` |
| **Monsters (`graphics/monsters/` & `icons/`)** | 16 | Plant: `Larvea`→`Ivieron`→`Cleaf` (check chains); Fire: `Sparchu`→`Cindrill`→`Charmadillo`, `Atrox`, `Jacana`; Water: `Finsta`→`Gulfin`→`Finiette`, `Friolera`; Flying/Other: `Plumette`→`Pluma`, `Pouch`, `Draem` |
| **Battle Backgrounds** | 3 | `forest.png`, `ice.png`, `sand.png` |
| **Audio (`audio/`)** | 10 | `overworld.ogg`, `battle.ogg`, `evolution.mp3`, `notice.wav`, `fire.wav`, `ice.mp3`, `splash.wav`, `green.wav`, `scratch.mp3`, `explosion.wav` *(plus `PyDew-Valley/audio/success.wav` & `Super-Pirate-World/audio/coin.wav`, `pearl.wav` available from sister repos!)* |
| **Known Bugs to Fix First** | 5 | (1) All **308 grass patches** in `world.tmx` (forest/ice/sand) hardcode `Atrox,Pouch` lvl 10! (2) `ATTACK_DATA['heal']['cost'] = 600` (unusable typo; should be `25`). (3) `plant.tmx` boss `px` uses `purple_girl` instead of `grass_boss`. (4) Placeholder/duplicate trainer dialogs (`"I love skating!"`, `"lawyers"`). (5) **Black screen gap** between Android splash screen and Main Menu (synchronous `import_assets()` + `setup()` before first flip). |

---

## 2. Core Story & Progression Loop

**Setting:** The **Verdant Archipelago** — three elemental sanctuaries connected by the central overworld: **Whispering Woods** (East/Center-North, Plant), **Frostbite Shore** (North-West, Water/Ice), and **Cinder Basin** (South-West, Fire/Sand).

**Premise:** The Archipelago's three **Gym Sanctuaries** have closed their trials to all but badge-seekers. An Elder in the player's starting village (`house.tmx`) entrusts the player with their first companion, a **Badge Case**, and a goal: defeat all three Sanctuary Leaders to unlock the **Grand Arena** (`arena.tmx`) and claim the title of **Archipelago Champion**.

### Act Structure

1. **Prologue — Home Village (`house.tmx` & central `world.tmx`):**
   - Player begins inside/outside `house.tmx` with a **Starter Choice** via branching RPG dialogue with **Professor Alder** (using `straw` or `blond` sheet):
     - **Sparchu** (Fire — fast striker)
     - **Finsta** (Water — balanced/durable)
     - **Cleaf** (Plant — tanky/healer)
   - *(Player starts with just 1 starter lvl 8 instead of a pre-filled 7-monster team!)*
   - Player also receives a **Starter Tip** ("Visit the Nurse anytime to heal, and catch wild monsters to balance your team!").
   - A nearby **Mentor NPC** (`o1`) offers an optional **First Practice Battle** or **Tips** via branching dialogue.

2. **Act I — Whispering Woods & Plant Gym (`plant.tmx`):**
   - Wild encounters in `forest` grass patches (lvl 6–12): Plant & woodland monsters.
   - Trainers: `o1` (Route), `o4` (Woods), `p1`–`p4` (Gym).
   - **Gym Leader Moss (`px`, fix sprite → `grass_boss.png`):** Team of Plant monsters (lvl 16–20).
   - **Reward:** **Leaf Badge** + `success.wav` fanfare + unlocks/hints at the Frostbite Shore route.

3. **Act II — Frostbite Shore & Water Gym (`water.tmx`):**
   - Wild encounters in `ice` patches (lvl 12–20): Water & Ice monsters.
   - Hospital 2 (`hospital2.tmx`) serves as the northern healing hub + **Side Quest Hub**.
   - Trainers: `o6`, `o7`, `w1`–`w5`.
   - **Gym Leader Marina (`wx`, `water_boss.png`):** Team of Water/Ice monsters (lvl 22–26).
   - **Reward:** **Wave Badge** + dialog acknowledging progress.

4. **Act III — Cinder Basin & Fire Gym (`fire.tmx`):**
   - Wild encounters in `sand` patches (lvl 16–24): Fire & desert monsters.
   - Trainers: `o2`, `o3`, `f1`–`f6`.
   - **Gym Leader Pyro (`fx`, `fire_boss.png`):** Team of Fire monsters (lvl 26–30).
   - **Reward:** **Ember Badge** + opens the **Grand Arena**!

5. **Finale — Grand Arena (`arena.tmx` repurposed!) & Ending:**
   - Once `len(main_badges) == 3`, a glowing archway / gatekeeper NPC outside `house.tmx` (or directly in `world.tmx`) teleports the player into the repurposed **`arena.tmx`** (collision layer added properly).
   - **Final Champion Battle** (e.g., **Champion Vance**, team of 4 balanced high-level monsters incl. 1 evolved **Shiny** ace, lvl 32–36).
   - **Victory Ending Sequence:**
     - Champion congratulatory branching dialog
     - Badge showcase card (all 3 main badges + optional Golden Badge!)
     - Team Hall of Fame summary + playtime / monsters caught / battles won
     - Scrolling pixel-art Credits screen → returns cleanly to Main Menu with **Post-Game Save preserved**!

6. **Post-Game & Side Quests:**
   - **Secret Stray Trainer — The Golden Badge (Side Quest #1):**
     - A wandering mystery NPC (using `hat_girl` or palette-shifted `blond` sprite) placed in a tucked-away spot on `world.tmx` (e.g., hidden coast clearing).
     - Offers a tough optional battle (lvl 34–38 mixed team). Winning awards the **Golden Badge** (displayed in the Badge Case with a sparkle icon) + **Shiny Charm** (boosts wild Shiny rate from `1/64` → `1/20`!).
   - **Lost Partner Collector (Side Quest #2 — `hospital2.tmx` / town):**
     - NPC asks the player to catch & show a specific biome monster (e.g., `Friolera` from the ice zone).
     - **Reward:** Trades/gifts a **Shiny high-IV `Draem` or `Jacana` (lvl 25)**!
   - **Gym Rematch Option (Post-Game):**
     - Talking to a defeated Gym Leader opens a branching dialog: `"Challenge again?"` (`YES` → higher-level rematch team / `NO` → friendly lore chat).

---

## 3. Biome-Specific Wild Encounters

Replace the hardcoded `monsters=Atrox,Pouch level=10` across all 308 `world.tmx` patches at runtime in `setup()` (preserving the `.tmx` cleanly and tuning weights easily in `game_data.py`!).

| Biome | Grass Patches | Common (60%) | Uncommon (30%) | Rare (10%) | Level Range |
|---|---|---|---|---|---|
| **`forest`** (Whispering Woods) | 203 | `Larvea`, `Pouch` | `Plumette`, `Cleaf` | `Ivieron`, `Draem` | 6–14 (scales by distance from house) |
| **`ice`** (Frostbite Shore) | 61 | `Finsta`, `Gulfin` | `Friolera`, `Pluma` | `Finiette` | 12–21 |
| **`sand`** (Cinder Basin) | 44 | `Sparchu`, `Atrox` | `Jacana`, `Cindrill` | `Charmadillo` | 15–24 |

> **Distance/Progression Scaling:** Levels softly scale by tile distance from `house` spawn OR by `badges_earned` (`+3` avg per badge in wild grass), keeping early exploration welcoming while making late-game zones exciting.

---

## 4. Branching Multi-Option RPG Dialogue System (`dialog.py` Upgrade)

Upgrade `DialogTree` from linear floating white bubbles to a classic RPG **bottom dialog panel + selectable choice cards**:

- **Visuals (matching `Pokemon-Android`'s dark emerald & gold UI theme):**
  - Rounded bottom panel (`#182C28`, gold border `#E8C15A`, speaker name tag + optional mini portrait icon).
  - Tactile 3D choice buttons (inspired by `Pong-Android/button.py` elevation + press-sink + click SFX) supporting **direct touch tap** AND **joystick/A/B navigation**.
  - Optional typewriter text reveal (tap A or screen to finish line immediately, tap again to advance).
- **Schema in `game_data.py`:**
  ```python
  'npc_id': {
      'name': 'Prof. Alder',
      'dialog_nodes': {
          'start': {
              'text': ['Welcome to Verdant Archipelago!', 'Ready to pick your first partner?'],
              'choices': [
                  {'label': 'Sparchu (Fire)', 'action': 'pick_starter:Sparchu', 'next': 'after_pick'},
                  {'label': 'Finsta (Water)', 'action': 'pick_starter:Finsta',  'next': 'after_pick'},
                  {'label': 'Cleaf (Plant)',  'action': 'pick_starter:Cleaf',   'next': 'after_pick'},
              ]
          },
          'after_pick': {'text': ['Great choice! Defeat all 3 Gym Leaders to enter the Grand Arena.'], 'end': True},
      }
  }
  ```
- **Supported Actions:** `battle`, `heal`, `pick_starter:<name>`, `check_quest:<id>`, `give_reward:<id>`, `open_badges`, `rematch`.
- **Fallback:** Keep simple `default`/`defeated` linear lists working seamlessly so all 20+ existing trainers keep working while every NPC gets fresh, personality-filled lines.

---

## 5. Gym Badge System & New Pixel-Art Sprites

Create 4 crisp **32×32 (or 48×48) pixel-art badge sprites** stored in `graphics/badges/` (styled to match `graphics/icons/` outlines & palette):

1. **`badge_leaf.png`** — **Leaf Badge** (Plant Gym `px`, emerald/lime leaf crest on bronze rim).
2. **`badge_wave.png`** — **Wave Badge** (Water Gym `wx`, sapphire/cyan cresting droplet on silver rim).
3. **`badge_ember.png`** — **Ember Badge** (Fire Gym `fx`, crimson/amber flame crest on brass rim).
4. **`badge_gold.png`** — **Golden Badge** (Secret Stray Trainer side quest, radiant gold crown/star emblem).

**UI Integration:**
- Add a compact **Badges Bar / Tab** inside the **Monster Dex (`DEX`)** screen and on the **Pause Menu** (dimmed silhouettes for unearned badges, glowing colored sprites + tooltip for earned ones).
- On earning a badge: play `success.wav`, show a celebratory **Badge Earned Banner** overlay with floating sparkle particles!

---

## 6. Shiny Monster Variants (Zero Giant Asset Overhead!)

Rather than duplicating 16 full spritesheets on disk, generate **Shiny sprites on demand and cache them** in `support.py` using a fast hue-shift / palette-swap function:
- Every `Monster` gets `self.is_shiny = False` (or `True` if rolled: `1/64` base, `1/20` with **Shiny Charm** from Golden Badge quest, or guaranteed quest reward).
- **Gameplay bonus:** `+10%` base stat sparkle (cosmetic prestige + mild reward for hunting!).
- **Visual signifiers:**
  - Distinct hue-rotated idle/attack/icon surface (cached per `(monster_name, state)` and passed through `to_fast_colorkey()` so **zero FPS penalty!**).
  - Gold `★` prefix/badge beside the monster's name in Battle UI & Monster Dex.
  - Periodic 4-pixel star sparkle particles on battle entry + `pearl.wav` chime!

---

## 7. Startup Black Screen Fix & Per-State Performance Plan

### Root Cause of the Black Screen Between Splash & Main Menu
In [main.py](file:///D:/android_projects/Pokemon-Android/main.py#L34-L115), `pygame.display.set_mode(...)` immediately dismisses Android's native `presplash.png` and opens a **black SDL window**, then synchronously runs:
1. `import_assets()` — loads **all 8 TMX maps**, all 16 monster sheets, builds outlines + white masks, 5 fonts, 3 backgrounds, 10 audio files.
2. `setup(self.tmx_maps['world'], 'house')` — builds terrain chunks + ~1,700 sprites + `to_fast_colorkey()`.
3. Only **then** does `run()` draw the Main Menu and call `pygame.display.flip()`.

### Exact Fix
1. **Immediate Seamless Boot Frame:** Right after `set_mode()` (within `<100 ms`), draw a `#FFFFFF` frame with the centered `player.png` icon (matching `presplash.png` pixel-for-pixel!) + a minimal bottom emerald/gold loading bar and call `pygame.display.flip()`.
2. **Progressive Loading Steps:** Update the progress bar cleanly between asset groups (`Sprites`, `Monsters`, `World`, `Audio`) — never freezes on a black screen!
3. **Lazy Interior TMX Loading:** Load **only `world.tmx`** at boot; load `house`, `hospital`, `hospital2`, `plant`, `water`, `fire`, `arena` on demand when entering their doorway (and cache up to 2 recent interiors). Cuts startup time and peak RAM significantly!
4. **Menu/Battle/Overworld Per-State Optimizations:**
   - **Main Menu:** Freeze or cache dimmed backdrop frame instead of redrawing the entire overworld + full-screen `SRCALPHA` dim (`_dim_menu`) every single frame! (Draws **10× faster** on menu idle!)
   - **Settings / Pause:** Same — snapshot the current frame once on transition and blit the cached dimmed backdrop!
   - **Save/Load System:** Persist party (incl. `is_shiny`, `xp`, `level`), `badges`, `story_flags`, `defeated_trainers`, `quests`, current map + position to `~/.pokemon_rpg_save.json` so players can **Continue** or **New Game** from the Main Menu!

---

## 8. Implementation Phases

| Phase | Scope | Est. Effort |
|---|---|---|
| **P1 — Quick Fixes & Seamless Boot** | Instant white splash frame + progress bar + lazy TMX loading; cached menu/pause backdrops; fix `heal` cost (`600`→`25`), `plant.tmx` `grass_boss`, biome-unique wild encounters in `setup()`; save/load skeleton (`New Game` / `Continue`). | Small |
| **P2 — Badges & Shiny System** | Generate 4 pixel-art badge PNGs (`graphics/badges/`); Badge Case UI in Dex/Pause; runtime hue-shifted Shiny sprites + battle sparkle + `pearl.wav`/`success.wav`. | Small–Medium |
| **P3 — Branching Dialog & Story Arc** | Upgrade `dialog.py` with RPG bottom box, speaker tag, tactile touch choices; add **Prof. Alder** starter choice in `house.tmx`; rewrite trainer dialogs; add 2 side quests + **Golden Badge** stray trainer; wire **Grand Arena** (`arena.tmx`) finale + Ending + Credits. | Medium |
| **P4 — Device QA & Release** | Full playthrough smoke test on `SM-A176B`, verify 50–60 FPS in every state, check zero black-screen flash, bump version → GitHub Release + itch.io deploy. | Small |
